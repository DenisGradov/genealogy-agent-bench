"""Fetcher logic with fake responses. No network, no requests or pymupdf needed."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tools'))
import hashlib
import pytest
import fetch_volumes as fv

def test_parse_pages():
    assert fv.parse_pages('1-3,7', 10) == [1, 2, 3, 7]
    assert fv.parse_pages(' 5 , 2-3 ,5', 10) == [2, 3, 5]
    assert fv.parse_pages(None, 3) == [1, 2, 3]
    for bad in ('0', '3-2', '11', 'a-b', '1-11', ','):
        with pytest.raises(fv.FetchError):
            fv.parse_pages(bad, 10)

def test_parse_imageinfo():
    data = {'query': {'pages': [{'title': 'File:A.pdf', 'imageinfo': [
        {'url': 'https://upload.wikimedia.org/wikipedia/commons/8/83/A.pdf?utm_source=x',
         'size': 123, 'sha1': 'ab' * 20}]}]}}
    i = fv.parse_imageinfo(data, 'File:A.pdf')
    assert i['url'] == 'https://upload.wikimedia.org/wikipedia/commons/8/83/A.pdf'
    assert i['size'] == 123 and i['sha1'] == 'ab' * 20

def test_parse_imageinfo_missing():
    for data in ({'query': {'pages': [{'title': 'File:B.pdf', 'missing': True}]}},
                 {'query': {'pages': [{'title': 'B', 'invalid': True}]}},
                 {'error': {'code': 'x'}},
                 {'query': {'pages': [{'title': 'File:B.pdf'}]}}):
        with pytest.raises(fv.FetchError):
            fv.parse_imageinfo(data, 'File:B.pdf')

def test_api_params():
    p = fv.api_params('File:A.pdf')
    assert p['iiprop'] == 'url|size|sha1' and p['titles'] == 'File:A.pdf' and p['prop'] == 'imageinfo'

def test_thumb_url():
    u = 'https://upload.wikimedia.org/wikipedia/commons/e/e0/A_(1834).pdf?utm_source=x'
    assert fv.thumb_url(u, 24, 1920) == ('https://upload.wikimedia.org/wikipedia/commons/thumb/'
                                         'e/e0/A_(1834).pdf/page24-1920px-A_(1834).pdf.jpg')
    with pytest.raises(fv.FetchError):
        fv.thumb_url('https://example.org/a.pdf', 1, 100)

def test_retry_after():
    assert fv.retry_after_seconds('120') == 120
    assert fv.retry_after_seconds(None) is None and fv.retry_after_seconds('soon') is None
    assert fv.retry_after_seconds('Wed, 21 Oct 2015 07:28:30 GMT', now=1445412500) == 10
    assert fv.backoff(0) == 5 and fv.backoff(20) == fv.BACKOFF_MAX

def test_resume_action():
    assert fv.resume_action(0, 100) == 'restart'
    assert fv.resume_action(40, 100) == 'continue'
    assert fv.resume_action(100, 100) == 'done'
    assert fv.resume_action(140, 100) == 'restart'
    assert fv.resume_action(40, None) == 'continue'

def test_user_agent():
    assert fv.USER_AGENT.startswith(f'genealogy-agent-bench/{fv.__version__} (https://github.com/')
    assert fv.USER_AGENT.endswith('python-requests')

# Fake session: serves `body` with Range support, optionally failing first.

class Resp:
    def __init__(self, status, body=b'', headers=None):
        self.status_code, self.body, self.headers = status, body, headers or {}
    def iter_content(self, n):
        for i in range(0, len(self.body), n):
            yield self.body[i:i + n]
    def json(self):
        return self.body
    def close(self):
        pass

class Session:
    def __init__(self, body, script=(), honour_range=True):
        self.body, self.script, self.honour_range = body, list(script), honour_range
        self.headers, self.calls = {}, []
    def get(self, url, headers=None, **kw):
        self.calls.append(dict(headers or {}))
        if self.script:
            return self.script.pop(0)
        rng = (headers or {}).get('Range')
        if rng and self.honour_range:
            start = int(rng.split('=')[1].rstrip('-'))
            return Resp(206, self.body[start:])
        return Resp(200, self.body)

def net(session):
    slept = []
    p = fv.Polite('test-agent', session=session, sleep=slept.append, log=lambda *a: None)
    return p, slept

BODY = bytes(range(256)) * 10
SHA = hashlib.sha1(BODY).hexdigest()

def test_download_fresh(tmp_path):
    n, _ = net(Session(BODY))
    dest = str(tmp_path / 'v.pdf')
    assert fv.download(n, 'u', dest, len(BODY), SHA, log=lambda *a: None) == 'downloaded'
    assert open(dest, 'rb').read() == BODY and not os.path.exists(dest + '.part')
    assert fv.download(n, 'u', dest, len(BODY), SHA) == 'present'

def test_download_resumes_with_range(tmp_path):
    dest = str(tmp_path / 'v.pdf')
    open(dest + '.part', 'wb').write(BODY[:1000])
    s = Session(BODY)
    n, _ = net(s)
    fv.download(n, 'u', dest, len(BODY), SHA, log=lambda *a: None)
    assert s.calls[0] == {'Range': 'bytes=1000-'} and open(dest, 'rb').read() == BODY

def test_download_server_ignores_range(tmp_path):
    dest = str(tmp_path / 'v.pdf')
    open(dest + '.part', 'wb').write(BODY[:1000])
    n, _ = net(Session(BODY, honour_range=False))
    fv.download(n, 'u', dest, len(BODY), SHA, log=lambda *a: None)
    assert open(dest, 'rb').read() == BODY

def test_download_complete_part_is_verified_without_request(tmp_path):
    dest = str(tmp_path / 'v.pdf')
    open(dest + '.part', 'wb').write(BODY)
    s = Session(BODY)
    n, _ = net(s)
    fv.download(n, 'u', dest, len(BODY), SHA, log=lambda *a: None)
    assert s.calls == [] and os.path.exists(dest)

def test_download_sha1_mismatch(tmp_path):
    dest = str(tmp_path / 'v.pdf')
    n, _ = net(Session(BODY))
    with pytest.raises(fv.FetchError):
        fv.download(n, 'u', dest, len(BODY), '0' * 40, log=lambda *a: None)
    assert not os.path.exists(dest) and not os.path.exists(dest + '.part')

def test_download_short_body_resumes(tmp_path):
    dest = str(tmp_path / 'v.pdf')
    s = Session(BODY, script=[Resp(200, BODY[:500])])
    n, _ = net(s)
    fv.download(n, 'u', dest, len(BODY), SHA, log=lambda *a: None)
    assert s.calls[1] == {'Range': 'bytes=500-'} and open(dest, 'rb').read() == BODY

def test_polite_obeys_retry_after_and_backs_off():
    s = Session(BODY, script=[Resp(429, headers={'Retry-After': '30'}), Resp(503), Resp(200, b'ok')])
    n, slept = net(s)
    r = n.get('u')
    assert r.status_code == 200 and 30 in slept and fv.backoff(1) in slept
    assert s.headers['User-Agent'] == 'test-agent'

def test_polite_gives_up():
    s = Session(BODY, script=[Resp(500)] * fv.MAX_TRIES)
    n, _ = net(s)
    with pytest.raises(fv.FetchError):
        n.get('u')

def test_polite_delay_cannot_go_below_minimum():
    p = fv.Polite('x', delay=0, session=Session(b''), sleep=lambda s: None)
    assert p.delay == fv.MIN_DELAY

def test_resolve_and_plan():
    data = {'query': {'pages': [{'imageinfo': [{'url': 'https://upload.wikimedia.org/wikipedia/commons/a/ab/A.pdf',
                                                'size': 1, 'sha1': 'c' * 40}]}]}}
    n, _ = net(Session(b'', script=[Resp(200, data)]))
    assert fv.resolve(n, 'File:A.pdf')['size'] == 1
    task = {'volumes': [{'id': 'A'}, {'id': 'B'}]}
    assert [v['id'] for v in fv.plan(task, ['B'])] == ['B'] and len(fv.plan(task, [])) == 2
    with pytest.raises(fv.FetchError):
        fv.plan(task, ['C'])

"""Fetch the volumes of a task from Wikimedia Commons and render pages to JPEG.

Usage:
  python tools/fetch_volumes.py tasks/ternivka-1/task.json --out work/volumes
  python tools/fetch_volumes.py TASK --out DIR --volume DAKO_280-2-687 --pages 20-30 --width 2400
  python tools/fetch_volumes.py TASK --out DIR --dry-run
  python tools/fetch_volumes.py TASK --out DIR --source thumbs --pages 24,598 --width 1920

Output: DIR/<volume id>/NNNN.jpg, NNNN = PDF page number (frame), and the PDF
in DIR/_pdf/<volume id>.pdf. Every step is resumable: a half-downloaded PDF is
continued, pages already rendered are skipped.

--source pdf (default) downloads the whole PDF (0.2-1.7 GB) and renders the
pages. --source thumbs fetches only the asked pages as Commons page images;
Commons may serve a smaller standard width than asked (the 1795 volume of
ternivka-1 is capped at 500 px), so thumbs are for a quick look, not for runs.

Politeness is fixed: one connection, no parallel requests, a descriptive
User-Agent, Retry-After obeyed, backoff on 429 and 5xx, a pause between
requests. No mirrors, no proxies.

Needs: requests, pymupdf (requirements.txt).
"""
import argparse
import email.utils
import hashlib
import json
import os
import sys
import time
import urllib.parse

__version__ = '1.0.1'
API = 'https://commons.wikimedia.org/w/api.php'
USER_AGENT = (f'genealogy-agent-bench/{__version__} '
              '(https://github.com/DenisGradov/genealogy-agent-bench) python-requests')
MIN_DELAY = 1.0        # seconds between requests; cannot be lowered
MAX_TRIES = 8
BACKOFF_START = 5.0    # seconds, doubled after each failure
BACKOFF_MAX = 300.0
CHUNK = 1 << 20


class FetchError(Exception):
    pass


# ---------- pure helpers (tested without network) ----------

def parse_pages(spec, last):
    """'1-3,7' -> [1, 2, 3, 7]. None or '' -> all pages 1..last. Pages are 1-based."""
    if not spec:
        return list(range(1, last + 1))
    out = set()
    for part in spec.split(','):
        part = part.strip()
        if not part:
            continue
        a, sep, b = part.partition('-')
        try:
            lo = int(a)
            hi = int(b) if sep else lo
        except ValueError:
            raise FetchError(f'bad page range: {part!r}')
        if lo < 1 or hi < lo or hi > last:
            raise FetchError(f'page range {part!r} outside 1-{last}')
        out.update(range(lo, hi + 1))
    if not out:
        raise FetchError(f'empty page range: {spec!r}')
    return sorted(out)


def api_params(title):
    return {'action': 'query', 'prop': 'imageinfo', 'iiprop': 'url|size|sha1',
            'titles': title, 'format': 'json', 'formatversion': '2'}


def parse_imageinfo(data, title):
    """Commons API answer -> {'url', 'size', 'sha1', 'pages'}. Raises if the title does not resolve."""
    pages = (data.get('query') or {}).get('pages') or []
    if not pages:
        raise FetchError(f'no answer for {title}: {data.get("error", data)}')
    p = pages[0]
    if p.get('missing') or p.get('invalid'):
        raise FetchError(f'title does not resolve on Commons: {title}')
    info = (p.get('imageinfo') or [None])[0]
    if not info or not info.get('url'):
        raise FetchError(f'no file info for {title}')
    # Commons appends tracking parameters (?utm_source=...); the file URL is the part before them.
    return {'url': info['url'].split('?', 1)[0], 'size': info.get('size'), 'sha1': info.get('sha1'),
            'pages': info.get('pagecount')}


def thumb_url(file_url, page, width):
    """Commons page image of a PDF: .../commons/a/ab/F.pdf -> .../commons/thumb/a/ab/F.pdf/pageN-Wpx-F.pdf.jpg"""
    marker = '/commons/'
    file_url = file_url.split('?', 1)[0]
    if marker not in file_url or '/thumb/' in file_url:
        raise FetchError(f'not a Commons original URL: {file_url}')
    head, tail = file_url.split(marker, 1)
    name = tail.rsplit('/', 1)[-1]
    return f'{head}/commons/thumb/{tail}/page{page}-{width}px-{name}.jpg'


def retry_after_seconds(value, now=None):
    """Retry-After header (seconds or HTTP date) -> seconds to wait, or None."""
    if not value:
        return None
    value = value.strip()
    if value.isdigit():
        return float(value)
    try:
        when = email.utils.parsedate_to_datetime(value).timestamp()
    except (TypeError, ValueError):
        return None
    return max(0.0, when - (time.time() if now is None else now))


def backoff(attempt):
    return min(BACKOFF_MAX, BACKOFF_START * 2 ** attempt)


def resume_action(have, expected_size):
    """What to do with a partial file of `have` bytes: 'done', 'restart' or 'continue'."""
    if expected_size is not None and have == expected_size:
        return 'done'
    if expected_size is not None and have > expected_size:
        return 'restart'
    return 'continue' if have > 0 else 'restart'


def sha1_of(path):
    h = hashlib.sha1()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(CHUNK), b''):
            h.update(block)
    return h.hexdigest()


def frame_name(page):
    return f'{page:04d}.jpg'


# ---------- network ----------

class Polite:
    """One session, one request at a time, a pause between requests, retries with backoff."""

    def __init__(self, user_agent, delay=MIN_DELAY, session=None, sleep=time.sleep, log=print):
        if session is None:
            import requests
            session = requests.Session()
            session.mount('https://', requests.adapters.HTTPAdapter(pool_connections=1, pool_maxsize=1))
        session.headers['User-Agent'] = user_agent
        self.s, self.delay, self.sleep, self.log = session, max(MIN_DELAY, delay), sleep, log
        self.last = None

    def get(self, url, **kw):
        for attempt in range(MAX_TRIES):
            if self.last is not None:
                wait = self.delay - (time.monotonic() - self.last)
                if wait > 0:
                    self.sleep(wait)
            try:
                r = self.s.get(url, timeout=60, **kw)
            except OSError as e:  # requests' ConnectionError and Timeout are OSErrors
                wait = backoff(attempt)
                self.log(f'  network error ({e.__class__.__name__}), retry in {wait:.0f} s')
                self.last = time.monotonic()
                self.sleep(wait)
                continue
            finally:
                self.last = time.monotonic()
            if r.status_code == 429 or r.status_code >= 500:
                wait = retry_after_seconds(r.headers.get('Retry-After')) or backoff(attempt)
                self.log(f'  HTTP {r.status_code}, waiting {wait:.0f} s')
                r.close()
                self.sleep(wait)
                continue
            return r
        raise FetchError(f'gave up after {MAX_TRIES} tries: {url}')


def resolve(net, title):
    r = net.get(API, params=api_params(title))
    if r.status_code != 200:
        raise FetchError(f'Commons API HTTP {r.status_code} for {title}')
    return parse_imageinfo(r.json(), title)


def download(net, url, dest, size, sha1, log=print):
    """Resumable download to dest (via dest + '.part'); verifies size and sha1."""
    if os.path.exists(dest):
        return 'present'
    part = dest + '.part'
    for _ in range(MAX_TRIES):
        have = os.path.getsize(part) if os.path.exists(part) else 0
        action = resume_action(have, size)
        if action == 'restart' and have:
            os.remove(part)
            have = 0
        if action != 'done':
            headers = {'Range': f'bytes={have}-'} if have else {}
            r = net.get(url, headers=headers, stream=True)
            if r.status_code == 416 and have:
                r.close()
            elif r.status_code in (200, 206):
                mode = 'ab' if r.status_code == 206 and have else 'wb'
                if mode == 'wb' and have:
                    log('  server ignored the range, starting over')
                try:
                    with open(part, mode) as f:
                        for block in r.iter_content(CHUNK):
                            f.write(block)
                except OSError as e:  # connection dropped mid-file: resume from what we have
                    log(f'  download interrupted ({e.__class__.__name__}), resuming')
                    continue
                finally:
                    r.close()
            else:
                r.close()
                raise FetchError(f'HTTP {r.status_code} for {url}')
        got = os.path.getsize(part)
        if size is not None and got != size:
            if got < size:
                continue  # connection dropped: resume
            log(f'  size {got} != {size}, starting over')
            os.remove(part)
            continue
        if sha1 and sha1_of(part) != sha1.lower():
            os.remove(part)
            raise FetchError(f'sha1 mismatch for {url}; partial file removed, run again')
        os.replace(part, dest)
        return 'downloaded'
    raise FetchError(f'could not complete {url}')


def render(pdf, out_dir, pages, width, log=print):
    """Render PDF pages to out_dir/NNNN.jpg at `width` px (0 = native size of the page image)."""
    import pymupdf
    os.makedirs(out_dir, exist_ok=True)
    doc = pymupdf.open(pdf)
    done = 0
    for n in pages:
        path = os.path.join(out_dir, frame_name(n))
        if os.path.exists(path):
            continue
        page = doc[n - 1]
        w = width or native_width(page)
        zoom = w / page.rect.width
        pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom))
        pix.save(path + '.tmp', output='jpg', jpg_quality=90)
        os.replace(path + '.tmp', path)
        done += 1
    doc.close()
    log(f'  rendered {done} pages, {len(pages) - done} already there')


def native_width(page):
    """Pixel width of the largest image on the page, else 200 dpi."""
    best = 0
    for img in page.get_images(full=True):
        best = max(best, img[2])
    return best or int(page.rect.width / 72 * 200)


# ---------- main ----------

def plan(task, only):
    vols = task['volumes']
    if only:
        ids = {v['id'] for v in vols}
        unknown = [o for o in only if o not in ids]
        if unknown:
            raise FetchError(f'unknown volume id: {", ".join(unknown)}')
        vols = [v for v in vols if v['id'] in only]
    return vols


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('task', help='path to task.json')
    ap.add_argument('--out', required=True, help='volumes folder (gets <volume id>/NNNN.jpg)')
    ap.add_argument('--volume', action='append', help='volume id; repeat for several (default: all)')
    ap.add_argument('--pages', help="pages to render, e.g. '20-30,598' (default: all)")
    ap.add_argument('--width', type=int,
                    help='page width in px; 0 = native image size (default 2400 for pdf, 1920 for thumbs)')
    ap.add_argument('--source', choices=('pdf', 'thumbs'), default='pdf')
    ap.add_argument('--delay', type=float, default=MIN_DELAY,
                    help=f'seconds between requests, at least {MIN_DELAY}')
    ap.add_argument('--user-agent', default=USER_AGENT)
    ap.add_argument('--allow-changed', action='store_true',
                    help='go on when the Commons file differs from the sha1 in task.json')
    ap.add_argument('--keep-pdf', action='store_true', help='keep the PDF after rendering all pages')
    ap.add_argument('--dry-run', action='store_true',
                    help='resolve the titles (one API call each) and print the plan; download nothing')
    a = ap.parse_args(argv)
    if a.width is None:
        a.width = 2400 if a.source == 'pdf' else 1920
    task = json.load(open(a.task, encoding='utf-8'))
    net = Polite(a.user_agent, a.delay)
    failed = 0
    for v in plan(task, a.volume or []):
        vid = v['id']
        print(f"{vid}: {v['commons_file']}")
        try:
            pages = parse_pages(a.pages, v['pages'])
            info = resolve(net, v['commons_file'])
            if info['pages'] and info['pages'] != v['pages']:
                raise FetchError(f"Commons has {info['pages']} pages, task.json says {v['pages']}")
            changed = v.get('sha1') and info['sha1'] and v['sha1'] != info['sha1']
            if changed and not a.allow_changed:
                raise FetchError('the file on Commons is not the one of the task (sha1 differs); '
                                 'frame numbers may not match the reference. --allow-changed to go on')
            out_dir = os.path.join(a.out, vid)
            have = sum(os.path.exists(os.path.join(out_dir, frame_name(n))) for n in pages)
            print(f"  {info['size']} bytes, sha1 {info['sha1']}, {len(pages)} pages asked, {have} present")
            if a.dry_run:
                todo = 'PDF' if a.source == 'pdf' else f'{len(pages) - have} page images'
                print(f'  would fetch {todo} from {info["url"]}')
                continue
            if have == len(pages):
                continue
            if a.source == 'thumbs':
                os.makedirs(out_dir, exist_ok=True)
                for n in pages:
                    path = os.path.join(out_dir, frame_name(n))
                    if os.path.exists(path):
                        continue
                    r = net.get(thumb_url(info['url'], n, a.width or 1920))
                    if r.status_code != 200 or not r.headers.get('Content-Type', '').startswith('image/'):
                        raise FetchError(f'HTTP {r.status_code} for page {n}')
                    with open(path + '.tmp', 'wb') as f:
                        f.write(r.content)
                    os.replace(path + '.tmp', path)
                print(f'  fetched page images into {out_dir}')
                continue
            pdf_dir = os.path.join(a.out, '_pdf')
            os.makedirs(pdf_dir, exist_ok=True)
            pdf = os.path.join(pdf_dir, vid + '.pdf')
            print('  PDF', download(net, info['url'], pdf, info['size'], info['sha1']))
            render(pdf, out_dir, pages, a.width)
            if not a.keep_pdf and not a.pages:
                os.remove(pdf)
        except FetchError as e:
            print(f'  ERROR: {e}')
            failed += 1
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())

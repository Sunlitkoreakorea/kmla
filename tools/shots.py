"""목록 오른쪽 미리보기 그림을 만든다.

    python -I tools/shots.py                  # TOOLS 배열의 도구 전부
    python -I tools/shots.py kmla-rules       # 고른 것만

index.html의 TOOLS 배열(slug:'...')마다 배포된 사이트를 1280x800 화면으로 찍어
shots/<slug>.webp(480x300, 16:10)로 저장한다. Playwright가 받아 둔
chrome-headless-shell을 쓴다(설치된 Chrome/Edge는 쓰지 않음).
"""
import concurrent.futures as cf
import glob
import os
import pathlib
import re
import subprocess
import sys
import tempfile

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'shots'
SITE = 'https://sunlitkoreakorea.github.io/'
VIEW = (1280, 800)
SIZE = (480, 300)
# 처음 화면이 비어 있는 도구는 예시를 띄우는 주소로 찍는다
QUERY = {'exam-timetable': '?preview', 'final-score-calc': '?preview', 'early-round': '?preview', 'gpa-calc': '?preview'}


def chrome():
    base = os.path.join(os.environ.get('LOCALAPPDATA', ''), 'ms-playwright')
    hits = sorted(glob.glob(os.path.join(base, 'chromium_headless_shell-*', '*', 'chrome-headless-shell.exe')))
    if not hits:
        sys.exit('chrome-headless-shell 을 찾지 못함 (npx playwright install chromium-headless-shell)')
    return hits[-1]


def shoot(slug):
    with tempfile.TemporaryDirectory() as tmp:
        png = os.path.join(tmp, 's.png')
        subprocess.run([
            chrome(), '--headless', '--hide-scrollbars', '--force-device-scale-factor=1',
            '--user-data-dir=' + os.path.join(tmp, 'p'), '--no-first-run', '--mute-audio',
            '--window-size=%d,%d' % VIEW, '--virtual-time-budget=12000',
            '--screenshot=' + png, SITE + slug + '/' + QUERY.get(slug, ''),
        ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
        img = Image.open(png).convert('RGB')
    return img.resize(SIZE, Image.LANCZOS)


def main(args):
    src = (ROOT / 'index.html').read_text(encoding='utf-8')
    slugs = re.findall(r"slug:'([^']+)'", src)
    todo = [s for s in slugs if s in args] if args else slugs
    OUT.mkdir(exist_ok=True)

    def one(slug):
        shoot(slug).save(OUT / (slug + '.webp'), 'WEBP', quality=84, method=6)
        return slug

    with cf.ThreadPoolExecutor(4) as ex:
        futs = {ex.submit(one, s): s for s in todo}
        for f in cf.as_completed(futs):
            try:
                print('ok  ', f.result())
            except Exception as e:  # noqa: BLE001
                print('FAIL', futs[f], e)


if __name__ == '__main__':
    main(sys.argv[1:])

"""리포트 한 파일(..._single.html)을 Playwright로 열어 글자와 오류만 확인해요(스크린샷 X).
사용: python3 tools/report/check_page.py <경기ID>  [확인할 글자 ...]
피드백 파일의 keyFixes 제목은 저절로 확인해요. 문제가 없으면 마지막 줄이 "확인 끝: 문제 없음"이에요."""
import json, os, sys
import shutil
from playwright.sync_api import sync_playwright


def launch(pw):
    # 새 작업 공간에서는 playwright 브라우저를 못 받을 때가 있어서(cdn 403, 12-07) 이미 깔린 크롬을 차례로 찾아요.
    tries = [os.environ.get("CHROME"), None, shutil.which("google-chrome"), shutil.which("chromium"), "/opt/pw-browsers/chromium"]
    err = None
    for path in tries:
        if path is not None and not (path and os.path.exists(path)):
            continue
        try:
            return pw.chromium.launch(executable_path=path)
        except Exception as e:  # 다음 후보로
            err = e
    raise err

HERE = os.path.dirname(os.path.abspath(__file__))
mid = sys.argv[1]
page_path = os.path.join(HERE, f"{mid}_single.html")
want = list(sys.argv[2:])
for fp in (os.path.join(HERE, "private-feedback", mid + ".json"), os.path.join(HERE, "..", "..", "feedback", mid + ".json")):
    if os.path.exists(fp):
        fb = json.load(open(fp, encoding="utf-8"))
        want += [k["title"] for k in fb.get("keyFixes", [])]
        break

with sync_playwright() as pw:
    b = launch(pw)
    pg = b.new_page(viewport={"width": 1600, "height": 1000})
    errs = []
    pg.on("console", lambda m: m.type == "error" and errs.append(m.text))
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto("file://" + page_path)
    pg.wait_for_timeout(2500)
    t = pg.inner_text("body")
    b.close()

bad = []
if "·" in t:
    i = t.find("·")
    bad.append(f"가운뎃점 {t.count('·')}개, 첫 자리: {t[max(0, i - 30):i + 30]!r}")
if errs:
    bad.append(f"오류 {len(errs)}개: {errs[:3]}")
import re
# 피드백 글(자동으로 채운 칸 포함)만 봐요. 화면의 고정 이름표는 보지 않아요.
fbt = ""
def _walk(x):
    global fbt
    if isinstance(x, dict):
        for v in x.values(): _walk(v)
    elif isinstance(x, list):
        for v in x: _walk(v)
    elif isinstance(x, str):
        fbt += x + "\n"
try:
    _walk(fb)
except NameError:
    pass
_ph = os.path.join(HERE, "phrases.json")
if os.path.exists(_ph):
    for ph in json.load(open(_ph, encoding="utf-8"))["list"]:
        m = re.search(ph["bad"], fbt)
        if m:
            bad.append(f"어색한 표현 {m.group(0)!r} → {ph['good']} ({ph['why']}), 자리: {fbt[max(0, m.start() - 25):m.end() + 25]!r}")
miss = [w for w in want if w not in t]
if miss:
    bad.append(f"화면에 없는 글자: {miss}")
print(f"글자 {len(t)}자")
print("\n".join(bad) if bad else "확인 끝: 문제 없음")

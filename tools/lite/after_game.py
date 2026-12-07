# -*- coding: utf-8 -*-
"""게임이 끝나면 기록 프로그램이 켜 주는 도우미 (12-07, 경량 리포트). 윈도우 PC의 저장소 사본에서 돌아요.

  python tools/lite/after_game.py            # 기록 프로그램이 '경기 기록 갱신'을 실행한 직후에 켜요
  python tools/lite/after_game.py --now      # 기다리지 않고 지금 있는 최신 판으로

순서
  1. 깃허브 '경기 기록 갱신'이 끝날 때까지 기다려요(공개 저장소라 토큰 없이 확인, 20초마다, 최대 10분).
  2. git pull → pack.py: 붙여넣을 글을 클립보드에 넣고 알림을 띄워요. 게임 중이면 게임이 끝날 때까지 미뤄요.
  3. 30분 동안 클립보드를 지켜보다가, Claude 답(피드백 JSON)을 복사하면 apply.py로 리포트를 만들어 열어요.
     클립보드 확인은 윈도우 함수로 바뀐 번호만 보는 가벼운 방식이고, 게임이 시작되면 바로 멈춰요(렉 X).
"""
import calendar, json, os, socket, subprocess, sys, time, urllib.request
sys.path.insert(0, os.path.dirname(__file__))
from common import ROOT, WIN, NOWIN, PY, latest_id, pull

REPO = "tigid2/ranked-archive"
SETTINGS = os.path.join(os.path.dirname(__file__), "settings.json")   # 선택: {"claude_url": "https://claude.ai/project/..."}
LOG = os.path.join(ROOT, "tools", "lite", "out", "after_game_log.txt")


def log(msg):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    line = time.strftime("%m-%d %H:%M:%S ") + msg
    print(line)
    open(LOG, "a", encoding="utf-8").write(line + "\n")


def in_game():
    """롤 게임 중이면 내 컴퓨터 2999번 포트가 열려 있어요(기록 프로그램과 같은 확인)."""
    s = socket.socket(); s.settimeout(0.3)
    try:
        return s.connect_ex(("127.0.0.1", 2999)) == 0
    finally:
        s.close()


def wait_update(since, minutes=10):
    url = f"https://api.github.com/repos/{REPO}/actions/workflows/update.yml/runs?per_page=1"
    end = time.time() + minutes * 60
    while time.time() < end:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "ranked-archive-lite", "Accept": "application/vnd.github+json"})
            run = json.load(urllib.request.urlopen(req, timeout=15))["workflow_runs"][0]
            started = calendar.timegm(time.strptime(run["created_at"], "%Y-%m-%dT%H:%M:%SZ"))
            if started >= since - 120 and run["status"] == "completed":
                log(f"경기 기록 갱신 끝: {run['conclusion']}")
                return run["conclusion"] == "success"
        except Exception as e:
            log(f"갱신 확인 실패({e}), 다시 볼게요")
        time.sleep(20)
    log("10분 안에 갱신이 끝나지 않았어요. 지금 있는 판으로 할게요.")
    return False


def notify(title, body):
    if not WIN:
        return
    ps = ("Add-Type -AssemblyName System.Windows.Forms; $n=New-Object System.Windows.Forms.NotifyIcon; "
          "$n.Icon=[System.Drawing.SystemIcons]::Information; $n.Visible=$true; "
          f"$n.ShowBalloonTip(8000,'{title}','{body}',0); Start-Sleep 9; $n.Dispose()")
    subprocess.Popen(["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps], creationflags=NOWIN)


# 윈도우 클립보드를 직접 읽어요(PowerShell을 매번 켜지 않아 가벼워요)
def _clip_funcs():
    import ctypes
    from ctypes import wintypes
    u, k = ctypes.windll.user32, ctypes.windll.kernel32
    u.GetClipboardData.restype = wintypes.HANDLE
    k.GlobalLock.restype = ctypes.c_void_p
    k.GlobalLock.argtypes = [wintypes.HANDLE]
    k.GlobalUnlock.argtypes = [wintypes.HANDLE]

    def seq():
        return u.GetClipboardSequenceNumber()

    def text():
        if not u.OpenClipboard(None):
            return ""
        try:
            h = u.GetClipboardData(13)  # CF_UNICODETEXT
            if not h:
                return ""
            p = k.GlobalLock(h)
            try:
                return ctypes.wstring_at(p)
            finally:
                k.GlobalUnlock(h)
        finally:
            u.CloseClipboard()
    return seq, text


def watch_answer(gid, minutes=30):
    if not WIN:
        log("클립보드 지켜보기는 윈도우에서만 해요. 답을 복사한 뒤 apply.py를 직접 실행해 주세요.")
        return
    seq, text = _clip_funcs()
    last, end = seq(), time.time() + minutes * 60
    while time.time() < end:
        time.sleep(1.5)
        if in_game():
            log("게임이 시작돼서 클립보드 지켜보기를 멈췄어요. 끝나고 리포트_만들기.bat을 눌러 주세요.")
            return
        s = seq()
        if s == last:
            continue
        last = s
        t = text()
        if '"keyDeaths"' in t and '"summary"' in t:
            log("Claude 답을 찾았어요. 리포트를 만들어요.")
            r = subprocess.run([PY, os.path.join(ROOT, "tools", "lite", "apply.py"), "--id", gid],
                               cwd=ROOT, input=t, capture_output=True, text=True, encoding="utf-8", creationflags=NOWIN)
            log((r.stdout + r.stderr).strip())
            if r.returncode == 0:
                notify("리포트 완성", "브라우저에서 열었어요.")
                return
            notify("고칠 곳이 있어요", "클립보드의 글을 Claude에 붙여넣고 새 답을 복사해 주세요.")
    log("30분 동안 답이 오지 않아 지켜보기를 멈췄어요. 나중에 리포트_만들기.bat을 눌러 주세요.")


def main():
    start = time.time()
    if "--now" not in sys.argv:
        wait_update(start)
    pull()
    while in_game():           # 바로 다음 판에 들어갔으면 끝날 때까지 기다려요
        time.sleep(30)
    gid = latest_id()
    r = subprocess.run([PY, os.path.join(ROOT, "tools", "lite", "pack.py"), gid], cwd=ROOT,
                       capture_output=True, text=True, encoding="utf-8", creationflags=NOWIN)
    log((r.stdout + r.stderr).strip())
    if r.returncode != 0:
        notify("리포트 준비 실패", "tools/lite/out/after_game_log.txt를 봐 주세요.")
        return
    notify("롤 복기 준비 완료", "Claude 롤 복기 프로젝트에 Ctrl+V, 답의 복사 버튼을 누르면 리포트가 열려요.")
    url = (json.load(open(SETTINGS, encoding="utf-8")).get("claude_url") if os.path.exists(SETTINGS) else None)
    if url and WIN:
        os.startfile(url)
    watch_answer(gid)


if __name__ == "__main__":
    main()

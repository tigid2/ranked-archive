# -*- coding: utf-8 -*-
"""경량 리포트 도구가 같이 쓰는 부분 (12-07). 윈도우 PC와 리눅스에서 모두 돌아가요."""
import gzip, json, os, re, subprocess, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "tools", "lite", "out")          # 붙여넣을 글과 Claude 답 사본 (저장소에 안 올림)
WORKFILES = r"C:\Users\tstor\Documents\기타\아카이브\ranked-archive-workfiles"
PY = sys.executable
WIN = os.name == "nt"
NOWIN = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def latest_id():
    ids = [f[:-8] for f in os.listdir(os.path.join(ROOT, "raw")) if re.fullmatch(r"KR_\d+\.json\.gz", f)]
    return max(ids, key=lambda s: int(s[3:]))


def is_public(gid):
    pub = json.load(open(os.path.join(ROOT, "tools", "report", "public.json"), encoding="utf-8"))["public"]
    return gid in pub or os.path.exists(os.path.join(ROOT, "feedback", f"{gid}.json"))


def fb_path(gid):
    if is_public(gid):
        return os.path.join(ROOT, "feedback", f"{gid}.json")
    return os.path.join(ROOT, "tools", "report", "private-feedback", f"{gid}.json")


def my_role(gid):
    m = json.load(gzip.open(os.path.join(ROOT, "raw", f"{gid}.json.gz")))["match"]["info"]["participants"]
    me = [p for p in m if p.get("riotIdGameName") == "Certa"]
    return me[0]["teamPosition"] if me else "BOTTOM"


def run(args, quiet=True):
    """저장소 맨 위에서 파이썬 도구를 돌려요. 실패하면 마지막 줄들을 보여 주고 멈춰요."""
    r = subprocess.run([PY] + args, cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", creationflags=NOWIN)
    if r.returncode != 0:
        sys.exit(f"실패: {' '.join(args)}\n" + "\n".join((r.stdout + r.stderr).strip().splitlines()[-8:]))
    if not quiet and r.stdout.strip():
        print(r.stdout.rstrip())
    return r.stdout


def clip_set(text):
    """클립보드에 넣어요. 윈도우는 PowerShell(한글 안전), 그 밖은 xclip/pbcopy가 있을 때만."""
    try:
        if WIN:
            tmp = os.path.join(OUT, "_clip.txt")
            open(tmp, "w", encoding="utf-8").write(text)
            subprocess.run(["powershell", "-NoProfile", "-Command",
                            f"Get-Content -Raw -Encoding UTF8 -LiteralPath '{tmp}' | Set-Clipboard"],
                           check=True, creationflags=NOWIN)
            return True
        for cmd in (["pbcopy"], ["xclip", "-selection", "clipboard"]):
            try:
                subprocess.run(cmd, input=text.encode(), check=True)
                return True
            except FileNotFoundError:
                continue
    except Exception as e:  # 클립보드가 안 돼도 파일은 남아 있어요
        print(f"클립보드에 넣지 못했어요({e}). 파일을 열어 복사해 주세요.")
    return False


def clip_get():
    if WIN:
        r = subprocess.run(["powershell", "-NoProfile", "-Command",
                            "[Console]::OutputEncoding=[Text.Encoding]::UTF8; Get-Clipboard -Raw"],
                           capture_output=True, creationflags=NOWIN)
        return r.stdout.decode("utf-8", "replace")
    for cmd in (["pbpaste"], ["xclip", "-selection", "clipboard", "-o"]):
        try:
            return subprocess.run(cmd, capture_output=True, check=True).stdout.decode()
        except (FileNotFoundError, subprocess.CalledProcessError):
            continue
    return ""


def open_file(path):
    if WIN:
        os.startfile(path)  # noqa: 기본 브라우저로 열려요
    elif sys.platform == "darwin":
        subprocess.run(["open", path])


def pull():
    """새 판 받기. 리포트 도구가 다시 만든 생성 파일(docs/report-data, analysis)은 먼저 되돌려서 pull이 막히지 않게 해요."""
    subprocess.run(["git", "checkout", "-q", "--", "docs/report-data", "analysis"], cwd=ROOT, creationflags=NOWIN,
                   stderr=subprocess.DEVNULL)
    r = subprocess.run(["git", "pull", "-q", "--ff-only"], cwd=ROOT, creationflags=NOWIN, capture_output=True, text=True)
    if r.returncode != 0:
        print("git pull이 안 됐어요(" + (r.stderr.strip().splitlines() or ["?"])[-1] + "). 지금 있는 판으로 할게요.")

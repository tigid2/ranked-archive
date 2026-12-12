# -*- coding: utf-8 -*-
"""경량 리포트 2단계: Claude가 준 피드백 JSON으로 리포트를 만들어 브라우저로 열어요 (12-07).

  python tools/lite/apply.py                 # 클립보드에서 읽기 (Claude 답의 복사 버튼을 누른 뒤)
  python tools/lite/apply.py 답.txt           # 파일에서 읽기
  python tools/lite/apply.py --id KR_...     # 판 고르기 (없으면 마지막으로 pack.py를 돌린 판)
  python tools/lite/apply.py --push          # 공개 판이면 묻지 않고 저장소에 올리기

하는 일: JSON 꺼내기 → 검사(고칠 수 있는 건 고치고, 못 고치면 Claude에 다시 붙여넣을 글을 클립보드에) →
         공개 여부에 맞는 자리에 저장 → 빈 칸 자동 채우기 → 리포트 데이터 → 한 파일 리포트 → 브라우저로 열기.
         비공개 판은 피드백과 리포트 사본을 PC 작업 폴더에도 둬요.
"""
import glob, json, os, re, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(__file__))
from common import ROOT, OUT, WORKFILES, WIN, NOWIN, clip_get, clip_set, fb_path, is_public, my_role, open_file, run

CHECK_BOTTOM = ["의미 없는 죽음 줄이기", "지도 보며 적 위치 생각하기", "성장 챙기기", "기본기 CS/챔피언",
                "백업 없이 앞서지 않기", "오브젝트 전 준비", "핑으로 소통하기", "싸울지 물러날지 판단하기", "유불리에 따른 운영"]


def last_packed():
    fs = glob.glob(os.path.join(OUT, "KR_*_paste.txt"))
    return os.path.basename(max(fs, key=os.path.getmtime)).split("_paste")[0] if fs else None


def extract(text):
    m = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.S)
    body = m.group(1) if m else text[text.find("{"): text.rfind("}") + 1]
    if not body:
        return None, "JSON을 찾지 못했어요"
    try:
        return json.loads(body), None
    except json.JSONDecodeError as e:
        return None, f"JSON 형식이 깨졌어요({e.msg}, {e.lineno}번째 줄)"


def fix_dots(x):
    """가운뎃점은 쉼표로 바꿔요(리포트 글자 규칙). 바꾼 개수도 세요."""
    n = 0
    if isinstance(x, str):
        n = x.count("·")
        return re.sub(r"\s*·\s*", ", ", x), n
    if isinstance(x, list):
        out = []
        for v in x:
            v, k = fix_dots(v); out.append(v); n += k
        return out, n
    if isinstance(x, dict):
        out = {}
        for key, v in x.items():
            v, k = fix_dots(v); out[key] = v; n += k
        return out, n
    return x, 0


def check(fb, gid):
    """Claude에게 다시 부탁해야 하는 문제만 골라요. 사소한 건 고치거나 넘어가요."""
    errs = []
    for k in ["summary", "keyFixes", "checklist", "laneText", "moments", "keyDeaths", "build", "takeaway", "focus"]:
        if not fb.get(k):
            errs.append(f"{k} 칸이 비어 있어요")
    if len(fb.get("keyFixes") or []) != 2:
        errs.append(f"keyFixes는 2개여야 하는데 {len(fb.get('keyFixes') or [])}개예요")
    if my_role(gid) == "BOTTOM":
        names = [c.get("name", "") for c in fb.get("checklist") or []]
        miss = [n for n in CHECK_BOTTOM if not any(x.startswith(n) for x in names)]
        if len(names) != 9 or miss:
            errs.append(f"checklist는 원딜 9개 이름 그대로여야 해요" + (f"(빠진 것: {', '.join(miss)})" if miss else ""))
        bad = [c.get("mark") for c in fb.get("checklist") or [] if c.get("mark") not in ("good", "mid", "bad", "memo")]
        if bad:
            errs.append(f"checklist mark는 good, mid, bad, memo 중 하나예요(지금: {', '.join(map(str, bad))})")
    rep = os.path.join(ROOT, "tools", "report", "private-data", f"{gid}.json")
    if not os.path.exists(rep):
        rep = os.path.join(ROOT, "docs", "report-data", f"{gid}.json")
    times = [x["t"] for x in json.load(open(rep, encoding="utf-8"))["deaths"]["list"]]
    got = [k.get("t") for k in fb.get("keyDeaths") or []]
    if sorted(got) != sorted(times):
        errs.append(f"keyDeaths 시각이 실제 죽음과 달라요(죽음: {', '.join(times)} / 답: {', '.join(map(str, got))})")
    for k in fb.get("keyDeaths") or []:
        if not (k.get("what") and k.get("next") and k.get("tag")):
            errs.append(f"keyDeaths {k.get('t')}에 tag, what, next 중 빈 칸이 있어요")
    return errs


def main():
    argv = sys.argv[1:]
    gid = argv[argv.index("--id") + 1] if "--id" in argv else last_packed()
    files = [a for a in argv if not a.startswith("--") and a != gid]
    if not gid:
        sys.exit("어느 판인지 모르겠어요. 먼저 pack.py를 돌리거나 --id KR_... 를 붙여 주세요.")
    text = open(files[0], encoding="utf-8").read() if files else (clip_get() if sys.stdin.isatty() else sys.stdin.read())
    fb, err = extract(text)
    if err:
        sys.exit(f"{err}. Claude 답의 코드 블록 복사 버튼을 누른 뒤 다시 실행해 주세요.")
    fb, dots = fix_dots(fb)
    fb.setdefault("otherDeaths", {})
    errs = check(fb, gid)
    os.makedirs(OUT, exist_ok=True)
    json.dump(fb, open(os.path.join(OUT, f"{gid}_answer.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if errs:
        ask = "[고쳐 주세요] 방금 준 JSON에 아래 문제가 있어요. 고친 JSON 전체를 같은 형식으로 다시 주세요.\n- " + "\n- ".join(errs)
        ok = clip_set(ask)
        print(ask + ("\n\n(이 글을 클립보드에 넣었어요. " if ok else "\n\n(") + "Claude에 그대로 붙여넣고, 새 답을 복사한 뒤 다시 실행해 주세요.)")
        sys.exit(1)

    path = fb_path(gid)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(fb, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"피드백 저장: {os.path.relpath(path, ROOT)}" + (f"  (가운뎃점 {dots}개를 쉼표로 바꿈)" if dots else ""))
    run(["tools/report/autofill.py", gid], quiet=False)
    run(["tools/report/report_data.py", gid])
    run(["tools/report/single.py", gid])
    html = os.path.join(ROOT, "tools", "report", f"{gid}_single.html")
    title = next((l.split(": ", 1)[1] for l in run(["tools/report/fb_brief.py", gid]).splitlines()
                  if l.startswith("artifact 제목")), gid)
    safe = re.sub(r'[\\/:*?"<>|]', "-", title)
    try:
        import playwright  # noqa: 있을 때만 글자/오류 확인
        print(run(["tools/report/check_page.py", gid]).strip().splitlines()[-1])
    except ImportError:
        pass

    if not is_public(gid) and os.path.isdir(WORKFILES):
        os.makedirs(os.path.join(WORKFILES, "feedback"), exist_ok=True)
        os.makedirs(os.path.join(WORKFILES, "reports"), exist_ok=True)
        shutil.copy(path, os.path.join(WORKFILES, "feedback", f"{gid}.json"))
        dst = os.path.join(WORKFILES, "reports", safe + ".html")
        shutil.copy(html, dst); html = dst
        print(f"PC 작업 폴더에 저장: feedback\\{gid}.json, reports\\{safe}.html")
    elif is_public(gid):
        yes = "--push" in argv or (sys.stdin.isatty() and input("공개 판이에요. 피드백을 저장소에 올릴까요? (y/N) ").strip().lower() == "y")
        if yes:
            rel = os.path.relpath(path, ROOT).replace(os.sep, "/")
            gi = os.path.join(ROOT, ".gitignore")
            if f"!{rel}" not in open(gi, encoding="utf-8").read():   # 새 공개 판은 .gitignore에 ! 줄을 더해요(AGENTS.md 규칙)
                s = open(gi, encoding="utf-8").read()
                open(gi, "w", encoding="utf-8").write(s.replace("!feedback/", f"!{rel}\n!feedback/", 1))
            for cmd in (["git", "add", rel, ".gitignore"], ["git", "commit", "-q", "-m", f"피드백: {title}"], ["git", "push", "-q"]):
                subprocess.run(cmd, cwd=ROOT, check=True, creationflags=NOWIN)
            print("저장소에 올렸어요. 사이트 리포트는 1분쯤 뒤에 바뀌어요.")
    print(f"리포트: {html}")
    open_file(html)


if __name__ == "__main__":
    main()

# -*- coding: utf-8 -*-
"""경량 리포트 1단계: 한 판을 Claude에 붙여넣을 글 한 장으로 만들어 클립보드에 넣어요 (12-07).

  python tools/lite/pack.py            # 가장 최근 판
  python tools/lite/pack.py KR_...     # 고른 판
  python tools/lite/pack.py --pull     # 먼저 git pull (기록 프로그램이 올린 새 판 받기)

붙여넣을 글 = 요청 규칙 + fb_brief 요약 + 그 판 역할의 규칙 장 + 피드백 형식.
이 한 장만 있으면 Claude(일반 채팅, 프로젝트 없이도)가 피드백 JSON을 바로 쓸 수 있어요.
"""
import os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(__file__))
from common import ROOT, OUT, clip_set, latest_id, is_public, my_role, run, pull

HEAD = """[롤 복기] {gid} 피드백 JSON을 만들어 주세요.
- 답은 ```json 코드 블록 하나만 주세요. 블록 앞뒤에 설명을 쓰지 않아요.
- 맨 아래 "형식"의 키만 써요. 룬, 소환사 주문 사실, 아이템 완성 시각, 죽음 근거(evidence)는 비워 두면 PC가 데이터로 채워요.
- 숫자와 시각은 아래 요약에 있는 것만 써요. 요약에 없는 사실은 지어내지 않아요.
- 글자에 가운뎃점(·)을 쓰지 않아요. "/"나 쉼표를 써요.
- 글은 주어를 살린 완전한 문장으로 써요. "자세한 건 04에"처럼 다른 칸을 가리키기만 하는 줄임말은 쓰지 않아요.
- keyDeaths에는 죽음을 하나도 빼지 않고 시각 순서대로 넣어요.
- 요약 숫자를 다시 읊지 말고, 왜 그랬는지와 다음 판에 무엇을 할지에 글자를 써요.
"""


def rules_for(role):
    """prep.sh와 같은 규칙: 글쓰기부터 원딜 체크리스트까지 + 역할에 맞는 장."""
    lines = open(os.path.join(ROOT, "knowledge", "rules.md"), encoding="utf-8").read().splitlines()
    out, on = [], False
    for ln in lines:
        if ln.startswith("## 글쓰기"):
            on = True
        if ln.startswith("### 미드"):
            on = False
        if on:
            out.append(ln)
    want = {"MIDDLE": "### 미드", "UTILITY": "### 서폿"}.get(role)
    if want:
        on = False
        for ln in lines:
            if ln.startswith(want):
                on = True
            elif re.match(r"^##?#? ", ln):
                on = False
            if on:
                out.append(ln)
    return "\n".join(out).strip()


def format_line():
    for ln in open(os.path.join(ROOT, "AGENTS.md"), encoding="utf-8"):
        if ln.startswith("- 피드백 파일 형식:"):
            # Claude Code 작업 메모(파일 이름, 날짜 메모)는 빼고 형식만 남겨요
            s = ln[2:].strip()
            s = re.sub(r"\d\d-\d\d: ?", "", s)
            s = s.replace("`tools/report/autofill.py`가", "PC가").replace("autofill.py가", "PC가")
            return s
    sys.exit("AGENTS.md에서 피드백 형식 줄을 찾지 못했어요.")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--pull" in sys.argv:
        pull()
    gid = args[0] if args else latest_id()
    run(["tools/report/report_data.py", gid])
    brief = run(["tools/report/fb_brief.py", gid]).strip()
    text = "\n\n".join([HEAD.format(gid=gid).strip(),
                        "======== 요약 ========\n" + brief,
                        "======== 규칙 ========\n" + rules_for(my_role(gid)),
                        "======== 형식 ========\n" + format_line()]) + "\n"
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, f"{gid}_paste.txt")
    open(path, "w", encoding="utf-8").write(text)
    ok = clip_set(text)
    title = next((l for l in brief.splitlines() if l.startswith("artifact 제목")), "")
    print(f"{gid}  {'공개' if is_public(gid) else '비공개'}  {len(text):,}자  {title}")
    print(f"붙여넣을 글: {path}" + ("  (클립보드에 넣었어요. Claude 롤 복기 프로젝트에 Ctrl+V)" if ok else ""))


if __name__ == "__main__":
    main()

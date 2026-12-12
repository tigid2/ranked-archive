"""피드백 글에서 데이터로 정해지는 칸을 자동으로 채워요 (12-07, 사용자 승인 '제안 2').

Claude는 판단 글만 쓰고, 숫자를 옮겨 적는 칸은 이 스크립트가 채워요. 쓰는 글이 줄어 시간과 토큰이 줄어요.
비어 있는 칸만 채우고, Claude가 직접 쓴 칸은 건드리지 않아요(예전 피드백 파일도 그대로예요).

채우는 칸
- build.룬: 이번 룬 구성 + 평소(같은 챔피언 최근 판에서 가장 많이 쓴 구성)와 같은지
- build.소환사 주문: 스펠 사용 횟수 + 스펠을 들고 죽은 시각
- build.아이템: '아이템판단'(Claude 글)이 있으면 앞에 완성 시각 사실을 붙여 합쳐요
- keyDeaths[].evidence: 비어 있으면 합류(직전에 보인 위치), 체력이 빠진 속도, 근처 숫자, 안 쓴 스펠로 만들어요

사용: python3 tools/report/autofill.py <경기ID>   (report_data.py를 한 번 돌린 뒤, finish.sh가 불러요)
"""
import glob, gzip, json, os, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
ME_NAME = "Certa"


def josa(word, pair):
    """받침에 맞는 조사. pair = ('은', '는') / ('을', '를') / ('과', '와') / ('이', '가')"""
    last = word.strip()[-1:] if word else ""
    if "가" <= last <= "힣":
        has = (ord(last) - 0xAC00) % 28 != 0
    else:  # 숫자, 영문은 읽는 소리로 대강
        has = last in "013678LMNRlmnr"
    return word + (pair[0] if has else pair[1])


def mmss(sec):
    sec = int(round(sec))
    return f"{sec // 60}:{sec % 60:02d}"


def to_sec(t):
    m, s = str(t).split(":")
    return int(m) * 60 + int(s)


def fb_path(mid):
    p = os.path.join(ROOT, "feedback", mid + ".json")
    return p if os.path.exists(p) else os.path.join(HERE, "private-feedback", mid + ".json")


def rep_path(mid):
    p = os.path.join(ROOT, "docs", "report-data", mid + ".json")
    return p if os.path.exists(p) else os.path.join(HERE, "private-data", mid + ".json")


# ---------- 칸마다 만드는 글 ----------
def items_fact(rep):
    me = rep["build"]["timeline"]["me"][:3]
    if not me:
        return ""
    return ", ".join(f"{i['item']['n']}({mmss(i['t'] / 1000)})" for i in me) + " 순서로 완성했어요."


def perk_ids(p):
    st = p["perks"]["styles"]
    return tuple(x["perk"] for s in st for x in s["selections"])


def runes_text(mid, rep):
    R = rep["build"]["runes"]
    txt = f"{R['keystone']['n']}, {', '.join(x['n'] for x in R['minor'])} / {', '.join(x['n'] for x in R['sub'])}"
    raw = json.load(gzip.open(os.path.join(ROOT, "raw", mid + ".json.gz")))
    me = next(p for p in raw["match"]["info"]["participants"] if p.get("riotIdGameName") == ME_NAME)
    champ, mine = me["championName"], perk_ids(me)
    # 같은 챔피언 최근 30판에서 가장 많이 쓴 구성(이번 판 빼고)
    seen = Counter()
    for f in sorted(glob.glob(os.path.join(ROOT, "raw", "KR_*.json.gz")), reverse=True):
        if f.endswith(mid + ".json.gz") or ".pos." in f:
            continue
        try:
            ps = json.load(gzip.open(f))["match"]["info"]["participants"]
        except Exception:
            continue
        p = next((x for x in ps if x.get("riotIdGameName") == ME_NAME and x["championName"] == champ), None)
        if p:
            seen[perk_ids(p)] += 1
            if sum(seen.values()) >= 30:
                break
    if not seen:
        return txt + "이에요."
    usual, n = seen.most_common(1)[0]
    if usual == mine:
        return txt + "이에요. 평소와 같은 구성이에요."
    sys.path.insert(0, HERE)
    from report_data import perk  # 룬 이름표
    diff = [(perk(a)["n"], perk(b)["n"]) for a, b in zip(usual, mine) if a != b]
    if not diff:
        return txt + "이에요."
    swaps = ", ".join(f"{a} 대신 {b}" for a, b in diff)
    return txt + f"이에요. 평소에 가장 많이 쓴 구성({n}판)과 달리 {josa(swaps, ('을', '를'))} 골랐어요."


def spells_text(rep):
    S = rep["build"]["spells"]
    out = "나는 " + ", ".join(f"{josa(s['n'], ('을', '를'))} {s['casts']}번" for s in S) + " 썼어요."
    held = [(x["t"], s["n"]) for x in rep["deaths"]["list"] for s in (x.get("spells", {}).get("list") or []) if s.get("verdict") == "held"]
    if held:
        by = {}
        for t, n in held:
            by.setdefault(n, []).append(t)
        out += " " + " ".join(f"{', '.join(ts)}에는 {josa(n, ('을', '를'))} 쓰지 않고 죽었어요." for n, ts in by.items())
    return out


def death_evidence(x, live_death):
    sec = x.get("sec") or to_sec(x["t"])
    parts = []
    for r in (x.get("roams") or [])[:2]:
        ago = sec - to_sec(r["minuteMark"])
        parts.append(f"{josa(r['who']['n'], ('은', '는'))} {ago}초 전({r['minuteMark']})에 {r['wasAt']}에 보였어요.")
    hp = (live_death or {}).get("hpFlow") or []
    best = None
    for i in range(len(hp)):
        for j in range(i + 1, len(hp)):
            if hp[j]["t"] - hp[i]["t"] <= 3.2 and hp[i]["hp"] - hp[j]["hp"] >= 30:
                d = hp[i]["hp"] - hp[j]["hp"]
                if not best or d > best[0]:
                    best = (d, hp[i], hp[j])
    if best:
        _, a, b = best
        parts.append(f"내 체력은 {max(1, round(b['t'] - a['t']))}초 만에 {a['hp']}%에서 {b['hp']}%로 떨어졌어요.")
    rc = x.get("recap") or {}
    if rc.get("rows"):
        w = max(rc["rows"], key=lambda r: r["v"])
        top = max(w.get("parts") or [{"n": "", "v": 0}], key=lambda q: q["v"])
        parts.append(f"가장 큰 피해는 {w['who']['n']}에게 받았어요({w['v']:,}" + (f", 그중 {top['n']} {top['v']:,}" if top["n"] else "") + ").")
    al, en = len(x.get("alliesNear") or []), len(x.get("enemiesNear") or [])
    if en:
        parts.append(f"근처에 적 {en}명{', 아군 ' + str(al) + '명' if al else ''}이 있었어요." if al else f"근처에 아군 없이 적 {en}명이 있었어요.")
    held = [s["n"] for s in (x.get("spells", {}).get("list") or []) if s.get("verdict") == "held"]
    down = [s["n"] for s in (x.get("spells", {}).get("list") or []) if s.get("verdict") == "already_down"]
    if held:
        parts.append(f"나는 {josa(', '.join(held), ('을', '를'))} 쓰지 못한 채 죽었어요.")
    if down:
        parts.append(f"{josa(', '.join(down), ('은', '는'))} 이미 쓴 뒤라 없었어요.")
    if (rc.get("me") or {}).get("v"):
        parts.append(f"나는 이 싸움에서 상대에게 피해를 {rc['me']['v']:,} 줬어요.")
    return " ".join(parts)


def main(mid):
    fp = fb_path(mid)
    if not os.path.exists(fp):
        sys.exit(f"피드백 파일이 없어요: {fp}")
    fb = json.load(open(fp, encoding="utf-8"))
    rep = json.load(open(rep_path(mid), encoding="utf-8"))
    lp = os.path.join(ROOT, "raw", mid + ".live.json")
    live = json.load(open(lp, encoding="utf-8")) if os.path.exists(lp) else {}
    filled = []

    b = fb.setdefault("build", {})
    if "아이템판단" in b or "아이템" not in b:
        b["아이템"] = (items_fact(rep) + " " + b.pop("아이템판단", "")).strip()
        filled.append("build.아이템")
    if not b.get("룬"):
        b["룬"] = runes_text(mid, rep)
        filled.append("build.룬")
    if not b.get("소환사 주문"):
        b["소환사 주문"] = spells_text(rep)
        filled.append("build.소환사 주문")

    by_t = {x["t"]: x for x in rep["deaths"]["list"]}
    lives = (live or {}).get("deaths", [])
    for k in fb.get("keyDeaths", []):
        if k.get("evidence") or k.get("t") not in by_t:
            continue
        x = by_t[k["t"]]
        ld = next((d for d in lives if abs(d["t"] - (x.get("sec") or to_sec(x["t"]))) <= 2.5), None)
        ev = death_evidence(x, ld)
        if ev:
            k["evidence"] = ev
            filled.append(f"keyDeaths[{k['t']}].evidence")

    if filled:
        json.dump(fb, open(fp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("자동으로 채운 칸: " + (", ".join(filled) if filled else "없음"))


if __name__ == "__main__":
    main(sys.argv[1])

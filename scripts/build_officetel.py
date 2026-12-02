"""청약홈 오피스텔 원자료(data/officetel_applyhome_raw.json)를
지도 index.html의 S.extra(아파트 DB 미등록 단지)와 같은 형식으로 바꿔
data/officetel_extra.json 으로 저장한다.

좌표는 아파트 청약홈 단지와 같은 방식(시군구 중심, prec="시군구 중심").
사용승인일 대신 입주예정월(mv)을 쓴다(아파트 청약홈 단지와 동일).
실행: python3 scripts/build_officetel.py
"""
import json, re, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
html = (root / "index.html").read_text(encoding="utf-8")
i = html.find('{"built"')
S, _ = json.JSONDecoder().raw_decode(html[i:])
SIDO = {"서울":"11","부산":"26","대구":"27","인천":"28","광주":"29","대전":"30","울산":"31",
        "세종":"36","경기":"41","강원":"42|51","충북":"43","충남":"44","전북":"45|52",
        "전남":"46","경북":"47","경남":"48","제주":"50"}
names = S["sigName"]

ALIAS = {"서해구": "서구"}  # 인천 서구 → 2026 서해구 개편, 지도 경계는 옛 이름
MANUAL = {"나주시": ("46170", 35.0158, 126.7108)}  # 지도 경계 데이터에 전남이 없어 수동 좌표

def sig_of(sido, addr):
    for a, b in ALIAS.items():
        addr = addr.replace(a, b)
    pref = SIDO[sido].split("|")
    toks = re.sub(r"\(.*?\)", " ", addr).split()
    cands = [(c, n) for c, n in names.items() if c[:2] in pref]
    # '수원시 장안구' 같은 2단어 이름 먼저, 그다음 1단어
    for k in range(len(toks) - 1):
        two = toks[k] + " " + toks[k + 1]
        for c, n in cands:
            if n == two or n == (toks[k] + toks[k + 1]):
                return c, n
    for t in toks[1:]:
        for c, n in cands:
            if n == t or (n.startswith(t) and len(t) >= 2 and t.endswith(("시", "군", "구"))):
                return c, n
    if sido == "세종":
        return next(((c, n) for c, n in cands), (None, None))
    return None, None

raw = json.loads((root / "data/officetel_applyhome_raw.json").read_text(encoding="utf-8"))
out, miss = [], []
for hm, sido, name, dev, addr, units, mv, avg, lodging in raw["rows"]:
    sig, sgg = sig_of(sido, addr)
    lat, lng = (S["sigCent"].get(sig) or [None, None]) if sig else (None, None)
    for k, (c, la, ln) in MANUAL.items():
        if not sig and k in addr:
            sig, sgg, lat, lng = c, k, la, ln
    if not sig:
        miss.append(name)
    out.append({
        "grp": "생활숙박시설(청약홈)" if lodging else "오피스텔(청약홈)",
        "kind": "생활숙박시설" if lodging else "오피스텔",
        "n": name, "kn": None, "kc": None,
        "sido": sido, "sgg": sgg or "", "sigc": sig,
        "hh": units, "unitLabel": "실",
        "mv": mv, "avgArea": avg,
        "con": "", "dev": dev, "addr": addr,
        "link": f"https://www.applyhome.co.kr/ai/aia/selectPRMOLttotPblancDetailView.do?houseManageNo={hm}&pblancNo={hm}&houseSecd={'04' if lodging else '02'}",
        "top": False, "lat": lat, "lng": lng, "prec": "시군구 중심",
        "src": "청약홈", "ev": [],
    })
(root / "data/officetel_extra.json").write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")
print(len(out), "건 저장, 시군구 못 찾음:", miss)

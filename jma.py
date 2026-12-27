"""気象庁の予報JSON（非公式エンドポイント）から1週間の予報を取り出す"""
import datetime as dt, json, re, urllib.request

OFFICE, AREA, STATION = "340000", "340010", "広島"   # 広島県 / 南部 / 気温の地点
URL = f"https://www.jma.go.jp/bosai/forecast/data/forecast/{OFFICE}.json"
WORDS = {"晴れ": "晴", "くもり": "曇", "曇り": "曇", "雨": "雨", "雪": "雪", "大雨": "大雨", "大雪": "大雪",
         "霧雨": "小雨", "みぞれ": "みぞれ", "霧": "霧", "暴風雨": "暴風雨", "暴風雪": "暴風雪", "雷雨": "雷雨"}

def shorten(text):
    """'くもり　昼過ぎ　から　晴れ　所により…' → '曇のち晴'"""
    toks = re.split(r"[\s　]+", text.strip())
    terms, joins, join, either = [], [], None, False
    for t in toks:
        if t.startswith(("所により", "ところにより")): break
        if t in WORDS:
            if either and terms: terms[-1] += "か" + WORDS[t]
            elif not terms or terms[-1] != WORDS[t]:
                if terms: joins.append(join or "のち")
                terms.append(WORDS[t])
            join, either = None, False
        elif t == "か": either = True
        elif t in ("時々", "一時", "のち"): join = t
        if len(terms) == 3: terms.pop(); joins.pop(); break
    if not terms: return None
    if len(terms) == 1: return {"晴": "晴れ", "曇": "くもり"}.get(terms[0], terms[0])
    return terms[0] + joins[0] + terms[1]

def icon_of(text):
    if "雪" in text or "みぞれ" in text: return "snow"
    if "雨" in text: return "rain"
    if "晴" in text: return "partly" if "曇" in text else "sun"
    return "cloud"

RAIN = {102,103,106,107,108,112,113,114,118,119,120,121,122,123,124,125,126,127,128,129,140,
        202,203,206,207,208,212,213,214,218,219,220,221,222,224,225,226,240}
SNOW = {104,105,115,116,117,160,170,181,204,205,215,216,217,228,229,230,250,260,270,281,303,309,314,322}
PLAIN = {100: "sun", 123: "sun", 124: "sun", 130: "sun", 131: "sun", 200: "cloud", 209: "cloud", 231: "cloud"}

def icon_of_code(c):
    c = int(c)
    if c in PLAIN: return PLAIN[c]
    if c >= 400 or c in SNOW: return "snow"
    if c >= 300 or c in RAIN: return "rain"
    return "partly"

def pick(areas, key):
    return next(a for a in areas if key in (a["area"]["code"], a["area"]["name"]))

def num(v):
    try: return float(v)
    except (TypeError, ValueError): return None

def parse(data, now, dates):
    """{date: {text, icon, hi, lo, pop}}。分からない項目は入れない"""
    P = dt.datetime.fromisoformat
    out = {d: {} for d in dates}
    short, week = data[0], (data[1] if len(data) > 1 else None)
    ts = short["timeSeries"]
    for t, w in zip(ts[0]["timeDefines"], pick(ts[0]["areas"], AREA)["weathers"]):
        d = P(t).date()
        s = shorten(w) if d in out else None
        if s: out[d].update(text=s, icon=icon_of(s), raw=w)
    pops = pick(ts[1]["areas"], AREA)["pops"]
    for t, p in zip(ts[1]["timeDefines"], pops):          # 6時間ごと。終わった時間帯は除く
        s, p = P(t), num(p)
        if s.date() in out and p is not None and s + dt.timedelta(hours=6) > now:
            out[s.date()]["pop"] = max(out[s.date()].get("pop", 0), int(p))
    # 0時=最低 / 9時=最高。当日朝以降の発表では当日0時に最高値が重複して入るので最低は使わない
    report = P(short["reportDatetime"])
    for t, v in zip(ts[2]["timeDefines"], pick(ts[2]["areas"], STATION)["temps"]):
        s, v = P(t), num(v)
        if s.date() not in out or v is None: continue
        if s.hour == 9: out[s.date()]["hi"] = v
        elif s.hour == 0 and s.date() > report.date(): out[s.date()]["lo"] = v
    if week:                                              # 足りない分は週間予報で埋める
        a = pick(week["timeSeries"][0]["areas"], AREA) if any(
            AREA == x["area"]["code"] for x in week["timeSeries"][0]["areas"]) else week["timeSeries"][0]["areas"][0]
        for t, p, c in zip(week["timeSeries"][0]["timeDefines"], a["pops"], a["weatherCodes"]):
            d = P(t).date()
            if d in dates[2:] and c: out[d]["icon"] = icon_of_code(c)
            if d in out and num(p) is not None: out[d].setdefault("pop", int(num(p)))
        b = next((x for x in week["timeSeries"][1]["areas"] if x["area"]["name"] == STATION), None)
        if b:
            for t, lo, hi in zip(week["timeSeries"][1]["timeDefines"], b["tempsMin"], b["tempsMax"]):
                d = P(t).date()
                if d not in out: continue
                if num(lo) is not None: out[d].setdefault("lo", num(lo))
                if num(hi) is not None: out[d].setdefault("hi", num(hi))
    return out

def fetch(now, dates):
    req = urllib.request.Request(URL, headers={"User-Agent": "kindle-dashboard"})
    data = json.load(urllib.request.urlopen(req, timeout=30))
    report = dt.datetime.fromisoformat(data[0]["reportDatetime"])
    if now - report > dt.timedelta(hours=24): raise ValueError(f"古い予報: {report}")
    print("jma report:", report)
    return parse(data, now, dates)

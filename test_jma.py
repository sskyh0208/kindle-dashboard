import datetime as dt
from jma import shorten, icon_of, icon_of_code, parse
J = dt.timezone(dt.timedelta(hours=9)); D = dt.date
for t, e, i in [("雪　のち　くもり", "雪のち曇", "snow"), ("くもり　昼過ぎ　から　晴れ", "曇のち晴", "partly"),
             ("晴れ　時々　くもり　所により　雨", "晴時々曇", "partly"), ("晴れ", "晴れ", "sun"), ("くもり", "くもり", "cloud"),
             ("雨　か　雪　のち　くもり", "雨か雪のち曇", "snow"), ("くもり　夜　雨　所により　雷　を伴う", "曇のち雨", "rain"),
             ("くもり　一時　雨　のち　晴れ", "曇一時雨", "rain")]:
    assert (shorten(t), icon_of(shorten(t))) == (e, i), (t, shorten(t))
def z(d, h): return f"2026-12-{d}T{h:02}:00:00+09:00"
def mk(rep, w, p, t):
    A = {"name": "南部", "code": "340010"}
    f = lambda x: [a for a, _ in x]; g = lambda x: [b for _, b in x]
    return [{"reportDatetime": rep, "timeSeries": [
        {"timeDefines": f(w), "areas": [{"area": A, "weathers": g(w)}]},
        {"timeDefines": f(p), "areas": [{"area": A, "pops": g(p)}]},
        {"timeDefines": f(t), "areas": [{"area": {"name": "広島", "code": "67437"}, "temps": g(t)}]}]},
     {"timeSeries": [{"timeDefines": [z(28, 0), z(29, 0), z(30, 0)], "areas": [{"area": A, "pops": ["", "20", "40"], "weatherCodes": ["400", "211", "202"]}]},
        {"timeDefines": [z(28, 0), z(29, 0), z(30, 0)], "areas": [{"area": {"name": "広島", "code": "67437"}, "tempsMin": ["", "4", "5"], "tempsMax": ["", "11", "12"]}]}]}]
dd = [D(2026, 12, 28), D(2026, 12, 29), D(2026, 12, 30)]
assert [icon_of_code(c) for c in (100, 101, 200, 201, 202, 204, 300, 311, 400)] == ['sun','partly','cloud','partly','rain','snow','rain','rain','snow']
# 0:07 実行（前日17時発表）
r = parse(mk(z(27, 17), [(z(27, 17), "くもり"), (z(28, 0), "雪　のち　くもり"), (z(29, 0), "くもり　のち　晴れ")],
    [(z(27, 18), "10"), (z(28, 0), "60"), (z(28, 6), "30"), (z(28, 12), "30"), (z(28, 18), "20")],
    [(z(28, 0), "1"), (z(28, 9), "10")]), dt.datetime(2026, 12, 28, 0, 7, tzinfo=J), dd)
assert (r[dd[0]]["lo"], r[dd[0]]["hi"], r[dd[0]]["pop"], r[dd[1]]["hi"], r[dd[1]]["pop"]) == (1, 10, 60, 11, 20), r
assert r[dd[2]] == dict(icon="rain", pop=40, lo=5, hi=12), r
# 11:07 実行（当日11時発表。当日最低は不明のまま）
r = parse(mk(z(28, 11), [(z(28, 11), "くもり"), (z(29, 0), "晴れ")],
    [(z(28, 6), "30"), (z(28, 12), "20"), (z(28, 18), "10"), (z(29, 0), "0")],
    [(z(28, 9), "10"), (z(28, 0), "10"), (z(29, 0), "4"), (z(29, 9), "9")]), dt.datetime(2026, 12, 28, 12, 1, tzinfo=J), dd)
assert "lo" not in r[dd[0]] and (r[dd[0]]["hi"], r[dd[0]]["pop"], r[dd[1]]["lo"], r[dd[1]]["hi"]) == (10, 20, 4, 9), r
print("ok")

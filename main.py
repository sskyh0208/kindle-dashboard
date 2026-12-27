"""天気・ゴミの日・豆知識を集めて dashboard.png を作る"""
import datetime as dt, json, sys, time, urllib.request
from zoneinfo import ZoneInfo
import jma
from render import render

LAT, LON = 34.35, 132.45   # 広島市付近（おおまかな値）
URL = ("https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s"
       "&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max"
       "&timezone=Asia%%2FTokyo&forecast_days=8" % (LAT, LON))

def kind(c):
    for codes, r in (((0,), ("快晴", "sun")), ((1,), ("晴れ", "sun")), ((2,), ("晴れ時々曇", "partly")),
                     ((3,), ("くもり", "cloud")), ((45, 48), ("霧", "cloud")), ((51, 53, 55, 56, 57, 61), ("小雨", "rain")),
                     ((63, 66), ("雨", "rain")), ((65, 67), ("大雨", "rain")), ((80, 81, 82), ("にわか雨", "rain")),
                     ((71, 73, 75, 77, 85, 86), ("雪", "snow")), ((95, 96, 99), ("雷雨", "rain"))):
        if c in codes: return r
    return ("不明", "cloud")

def retry(name, fn):
    for i in range(3):
        try: return fn()
        except Exception as e:
            print(f"{name} error: {e!r}", file=sys.stderr); time.sleep(10 if i < 2 else 0)

def open_meteo(dates):
    daily = json.load(urllib.request.urlopen(URL, timeout=30))["daily"]
    out = {}
    for d in dates:
        i = daily["time"].index(d.isoformat()); text, ic = kind(daily["weather_code"][i])
        out[d] = dict(text=text, icon=ic, hi=daily["temperature_2m_max"][i],
                      lo=daily["temperature_2m_min"][i], pop=daily["precipitation_probability_max"][i])
    return out

def weather(now, dates):
    """気象庁を優先し、足りない項目だけ Open-Meteo で補う"""
    main = retry("jma", lambda: jma.fetch(now, dates)) or {}
    sub = retry("open-meteo", lambda: open_meteo(dates)) or {}
    print("jma:", main); print("open-meteo:", sub)
    empty = dict(text="取得できず", icon="cloud", hi=None, lo=None, pop=None)
    out = []
    for label, d in zip(["今日", "明日"] + [None]*5, dates):
        w = {**empty, **sub.get(d, {}), **main.get(d, {}), "label": label, "date": d}
        # 出どころが違うと最低>最高になり得るので、その場合は並べ替える
        if None not in (w["hi"], w["lo"]) and w["lo"] > w["hi"]: w["hi"], w["lo"] = w["lo"], w["hi"]
        out.append(w)
    return out

def trash(dates):
    t = json.load(open("trash.json", encoding="utf-8"))
    return [(f"{l}のゴミ", "要・日程更新" if d.isoformat() > t["valid_until"] else t["days"].get(d.isoformat(), "なし"))
            for l, d in zip(("今日", "明日"), dates)]

if __name__ == "__main__":
    now = dt.datetime.now(ZoneInfo("Asia/Tokyo"))
    if len(sys.argv) > 1: now = dt.datetime.fromisoformat(sys.argv[1]).replace(tzinfo=now.tzinfo)
    dates = [now.date() + dt.timedelta(days=i) for i in range(7)]
    tips = [l.strip() for l in open("trivia.txt", encoding="utf-8") if l.strip()]
    render(now, weather(now, dates), trash(dates), tips[now.toordinal() % len(tips)], "dashboard.png")

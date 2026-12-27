"""天気・ゴミの日・豆知識を集めて dashboard.png を作る"""
import datetime as dt, json, sys, time, urllib.request
from zoneinfo import ZoneInfo
from render import render

LAT, LON = 34.35, 132.45   # 広島市付近（おおまかな値）
URL = ("https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s"
       "&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max"
       "&timezone=Asia%%2FTokyo&forecast_days=3" % (LAT, LON))

def kind(c):
    for codes, r in (((0,), ("快晴", "sun")), ((1,), ("晴れ", "sun")), ((2,), ("晴れ時々曇", "partly")),
                     ((3,), ("くもり", "cloud")), ((45, 48), ("霧", "cloud")), ((51, 53, 55, 56, 57, 61), ("小雨", "rain")),
                     ((63, 66), ("雨", "rain")), ((65, 67), ("大雨", "rain")), ((80, 81, 82), ("にわか雨", "rain")),
                     ((71, 73, 75, 77, 85, 86), ("雪", "snow")), ((95, 96, 99), ("雷雨", "rain"))):
        if c in codes: return r
    return ("不明", "cloud")

def weather(dates):
    daily = None
    for i in range(3):
        try:
            daily = json.load(urllib.request.urlopen(URL, timeout=30))["daily"]; break
        except Exception as e:
            print("weather error:", e, file=sys.stderr); time.sleep(10 if i < 2 else 0)
    out = []
    for label, d in zip(("今日", "明日"), dates):
        if daily and d.isoformat() in daily["time"]:
            i = daily["time"].index(d.isoformat()); text, ic = kind(daily["weather_code"][i])
            out.append(dict(label=label, text=text, icon=ic, hi=daily["temperature_2m_max"][i],
                            lo=daily["temperature_2m_min"][i], pop=daily["precipitation_probability_max"][i]))
        else:
            out.append(dict(label=label, text="取得できず", icon="cloud", hi=None, lo=None, pop=None))
    return out

def trash(dates):
    t = json.load(open("trash.json", encoding="utf-8"))
    return [(f"{l}のゴミ", "要・日程更新" if d.isoformat() > t["valid_until"] else t["days"].get(d.isoformat(), "なし"))
            for l, d in zip(("今日", "明日"), dates)]

if __name__ == "__main__":
    now = dt.datetime.now(ZoneInfo("Asia/Tokyo"))
    if len(sys.argv) > 1: now = dt.datetime.fromisoformat(sys.argv[1])
    dates = [now.date(), now.date() + dt.timedelta(days=1)]
    tips = [l.strip() for l in open("trivia.txt", encoding="utf-8") if l.strip()]
    render(now, weather(dates), trash(dates), tips[now.toordinal() % len(tips)], "dashboard.png")

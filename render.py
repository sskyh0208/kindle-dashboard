"""Kindle Paperwhite 3 (1072x1448) 用ダッシュボード画像"""
import datetime as dt
import re
from PIL import Image, ImageDraw, ImageFont

W, H, M = 1072, 1448, 64
D = "/usr/share/fonts/opentype/noto/NotoSansCJK-%s.ttc"
def F(size, w="Bold"): return ImageFont.truetype(D % w, size, index=0)
WD = "月火水木金土日"

def deg(v): return "--" if v is None else f"{round(v)}°"

def icon(kind, s=210):
    k = 4; im = Image.new("L", (s*k, s*k), 255); d = ImageDraw.Draw(im); u = s*k/100
    def sun(cx, cy, r, rays=range(0, 360, 45)):
        import math
        for a in rays:
            c, n = math.cos(math.radians(a)), math.sin(math.radians(a))
            d.line([((cx+c*r*1.4)*u, (cy+n*r*1.4)*u), ((cx+c*r*1.85)*u, (cy+n*r*1.85)*u)], fill=0, width=int(5*u))
        d.ellipse([(cx-r)*u, (cy-r)*u, (cx+r)*u, (cy+r)*u], fill=0)
    def cloud(dx, dy, g):
        def body(e, f):
            for x, y, r in ((30, 56, 17), (50, 43, 23), (71, 55, 18)):
                d.ellipse([(x+dx-r-e)*u, (y+dy-r-e)*u, (x+dx+r+e)*u, (y+dy+r+e)*u], fill=f)
            d.rectangle([(30+dx)*u, (50+dy)*u, (71+dx)*u, (73+dy+e)*u], fill=f)
        body(7, 255); body(0, g)
    if kind == "sun": sun(50, 50, 24)
    elif kind == "partly": sun(66, 32, 16, (225, 270, 315, 0)); cloud(-4, 12, 110)
    elif kind == "cloud": cloud(0, 2, 110)
    else:
        cloud(0, -14, 90)
        for x in (32, 50, 68):
            if kind == "rain": d.line([(x*u, 68*u), ((x-7)*u, 90*u)], fill=0, width=int(5*u))
            else: d.ellipse([(x-4)*u, 74*u, (x+4)*u, 82*u], fill=0)
    return im.resize((s, s), Image.LANCZOS)

def wrap(d, text, font, width):
    lines, cur = [], ""
    for ch in re.findall(r"[0-9A-Za-z.%]+|.", text):
        if d.textlength(cur+ch, font=font) > width and ch not in "、。」":
            lines.append(cur); cur = ch
        else: cur += ch
    return lines + [cur]

def render(now, days, trash, trivia, out):
    im = Image.new("L", (W, H), 255); d = ImageDraw.Draw(im)
    # 日付
    d.text((M-16, 440), str(now.day), font=F(440, "Black"), fill=0, anchor="ls")
    d.text((W-M, 240), f"{now.month}月", font=F(130), fill=0, anchor="rs")
    d.text((W-M, 440), WD[now.weekday()]+"曜日", font=F(130), fill=0, anchor="rs")
    d.line([(M, 510), (W-M, 510)], fill=0, width=4)
    # 天気
    cw = (W-2*M)//2
    for i, w in enumerate(days):
        x = M + i*cw + (36 if i else 0)
        d.text((x, 585), f"{w['label']}  {w['text']}", font=F(48), fill=0, anchor="ls")
        im.paste(icon(w["icon"]), (x-10, 610))
        d.text((x+220, 715), deg(w["hi"]), font=F(104), fill=0, anchor="ls")
        d.text((x+220, 805), deg(w["lo"]), font=F(72, "Medium"), fill=70, anchor="ls")
        d.text((x, 885), "降水確率 " + ("--" if w["pop"] is None else str(w["pop"])) + "%", font=F(46, "Medium"), fill=0, anchor="ls")
    d.line([(M+cw, 545), (M+cw, 890)], fill=150, width=3)
    # ゴミ（左が今日、右が明日）
    d.rectangle([0, 940, W, 1090], fill=0)
    for i, (label, name) in enumerate(trash):
        x = M + i*cw + (36 if i else 0)
        d.text((x, 985), label, font=F(34, "Medium"), fill=200, anchor="lm")
        size = 64
        while d.textlength(name, font=F(size)) > cw-40: size -= 2
        d.text((x, 1042), name, font=F(size), fill=255, anchor="lm")
    d.line([(M+cw, 965), (M+cw, 1065)], fill=140, width=3)
    # 豆知識
    d.text((M, 1175), "きょうの豆知識", font=F(38), fill=70, anchor="ls")
    f = F(50, "Medium")
    for i, l in enumerate(wrap(d, trivia, f, W-2*M)[:3]):
        d.text((M, 1250+i*72), l, font=f, fill=0, anchor="ls")
    im.save(out)


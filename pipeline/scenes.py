"""Scene library for AirDocter shorts.

Every scene is a function f(ctx, t, d, args) that draws one frame.
  ctx  - cairo context, canvas 1080x1920, visual area roughly x 90..990, y 420..1280
  t    - seconds since the scene started
  d    - scene duration in seconds
  args - dict of optional parameters from the script file
Add a new scene by writing a function and registering it in SCENES.
"""
import math
import random
import cairo

W, H = 1080, 1920
CX, CY = 540, 850  # centre of the visual area

COL = {
    "bg": "#0d1726", "bg2": "#13233a", "grid": "#1c3150",
    "white": "#f1f5f9", "muted": "#94a3b8", "metal": "#64748b", "metal2": "#475569",
    "dark": "#1e293b", "cool": "#38bdf8", "cool2": "#7dd3fc", "warm": "#fb923c",
    "red": "#ef4444", "green": "#22c55e", "yellow": "#facc15", "grease": "#d97706",
    "skin": "#f2c29b", "water": "#60a5fa", "algae": "#4d7c0f", "smoke": "#cbd5e1",
}


# ---------- helpers ----------
def rgb(c, a=1.0):
    c = COL.get(c, c).lstrip("#")
    return tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)) + (a,)


def src(ctx, c, a=1.0):
    ctx.set_source_rgba(*rgb(c, a))


def lerp(a, b, u):
    return a + (b - a) * u


def lerpc(c1, c2, u):
    a, b = rgb(c1), rgb(c2)
    return tuple(lerp(a[i], b[i], u) for i in range(3))


def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))


def ease(u):
    u = clamp(u)
    return u * u * (3 - 2 * u)


def seg(p, a, b):
    """0..1 progress of p within the window a..b."""
    return ease((p - a) / (b - a)) if b > a else float(p >= a)


def pop(u):
    """Overshoot scale for things that pop in."""
    u = clamp(u)
    return 1 + 0.25 * math.sin(u * math.pi) if u < 1 else 1.0


def rrect(ctx, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()


def box(ctx, x, y, w, h, fill, r=18, stroke=None, lw=6, a=1.0):
    rrect(ctx, x, y, w, h, r)
    src(ctx, fill, a)
    if stroke:
        ctx.fill_preserve()
        src(ctx, stroke, a)
        ctx.set_line_width(lw)
        ctx.stroke()
    else:
        ctx.fill()


def circle(ctx, x, y, r, fill, a=1.0):
    ctx.arc(x, y, r, 0, 2 * math.pi)
    src(ctx, fill, a)
    ctx.fill()


def line(ctx, x1, y1, x2, y2, c, w=6, a=1.0, cap=cairo.LINE_CAP_ROUND):
    ctx.move_to(x1, y1)
    ctx.line_to(x2, y2)
    src(ctx, c, a)
    ctx.set_line_width(w)
    ctx.set_line_cap(cap)
    ctx.stroke()


def font(ctx, size, weight="bold"):
    ctx.select_font_face("Inter", cairo.FONT_SLANT_NORMAL,
                         cairo.FONT_WEIGHT_BOLD if weight == "bold" else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)


def text(ctx, s, x, y, size, c="white", a=1.0, align="center", weight="bold"):
    font(ctx, size, weight)
    ext = ctx.text_extents(s)
    if align == "center":
        x -= ext.x_advance / 2
    elif align == "right":
        x -= ext.x_advance
    ctx.move_to(x, y + size * 0.35)
    src(ctx, c, a)
    ctx.show_text(s)
    return ext.x_advance


def arrow(ctx, x1, y1, x2, y2, c, w=14, head=36, a=1.0):
    ang = math.atan2(y2 - y1, x2 - x1)
    bx, by = x2 - head * 0.8 * math.cos(ang), y2 - head * 0.8 * math.sin(ang)
    line(ctx, x1, y1, bx, by, c, w, a)
    ctx.move_to(x2, y2)
    for s in (1, -1):
        ctx.line_to(x2 - head * math.cos(ang + s * 0.5), y2 - head * math.sin(ang + s * 0.5))
    ctx.close_path()
    src(ctx, c, a)
    ctx.fill()


def red_x(ctx, x, y, s, u):
    if u <= 0:
        return
    k = s * pop(u) * min(1, u * 3)
    circle(ctx, x, y, k, "red", 0.92)
    line(ctx, x - k * 0.45, y - k * 0.45, x + k * 0.45, y + k * 0.45, "white", k * 0.18)
    line(ctx, x + k * 0.45, y - k * 0.45, x - k * 0.45, y + k * 0.45, "white", k * 0.18)


def check(ctx, x, y, s, u, c="green"):
    if u <= 0:
        return
    k = s * pop(u) * min(1, u * 3)
    circle(ctx, x, y, k, c, 0.95)
    ctx.move_to(x - k * 0.45, y)
    ctx.line_to(x - k * 0.1, y + k * 0.35)
    ctx.line_to(x + k * 0.5, y - k * 0.35)
    src(ctx, "white")
    ctx.set_line_width(k * 0.18)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.stroke()


def fan(ctx, x, y, r, angle, c="cool", hub="dark", blades=5):
    for i in range(blades):
        a = angle + i * 2 * math.pi / blades
        ctx.save()
        ctx.translate(x, y)
        ctx.rotate(a)
        ctx.scale(1, 0.38)
        ctx.arc(r * 0.52, 0, r * 0.48, 0, 2 * math.pi)
        ctx.restore()
        src(ctx, c)
        ctx.fill()
    circle(ctx, x, y, r * 0.18, hub)


def flow(ctx, pts, t, n=10, speed=0.35, c="cool", r=9, a=1.0, seed=0):
    """Particles moving along a polyline."""
    lens = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    total = sum(lens)
    rnd = random.Random(seed)
    for i in range(n):
        u = (t * speed + i / n) % 1.0
        dist = u * total
        for j, L in enumerate(lens):
            if dist <= L:
                k = dist / L
                x = lerp(pts[j][0], pts[j + 1][0], k)
                y = lerp(pts[j][1], pts[j + 1][1], k)
                off = rnd.uniform(-14, 14)
                fade = min(1, u * 6, (1 - u) * 6)
                horiz = abs(pts[j + 1][0] - pts[j][0]) >= abs(pts[j + 1][1] - pts[j][1])
                circle(ctx, x + (0 if horiz else off), y + (off if horiz else 0), r, c, a * fade)
                break
            dist -= L


def label(ctx, s, x, y, c="muted", size=38, a=1.0):
    text(ctx, s, x, y, size, c, a)


def pill(ctx, s, x, y, fill="cool", c="bg", size=34, a=1.0):
    font(ctx, size)
    w = ctx.text_extents(s).x_advance + size * 1.3
    box(ctx, x - w / 2, y - size * 0.95, w, size * 1.9, fill, r=size, a=a)
    text(ctx, s, x, y, size, c, a)


# ---------- scenes ----------
def vent_close(ctx, t, d, a):
    p = t / d
    box(ctx, 90, 1080, 900, 26, "metal2", r=6)  # floor
    shut = seg(p, 0.25, 0.55)
    # air rising out of the vent
    for i in range(14):
        u = (t * 0.6 + i / 14) % 1
        x = 340 + (i * 53) % 400
        y = 960 - u * 420
        circle(ctx, x + 12 * math.sin(u * 8 + i), y, 10, "cool", (1 - u) * (1 - shut))
    box(ctx, 290, 960, 500, 140, "dark", r=14, stroke="metal", lw=8)
    for i in range(9):
        y = 980 + i * 13
        line(ctx, 315, y, 765, y, "metal", lerp(4, 13, shut), cap=cairo.LINE_CAP_BUTT)
    # hand slides in from the right
    hx = lerp(1150, 720, seg(p, 0.05, 0.3)) if p < 0.6 else lerp(720, 1150, seg(p, 0.6, 0.8))
    box(ctx, hx, 905, 260, 110, "skin", r=50)
    for i in range(3):
        box(ctx, hx - 70 + i * 6, 912 + i * 30, 110, 30, "skin", r=15)
    red_x(ctx, 540, 700, 110, seg(p, 0.6, 0.75))
    label(ctx, "Closed vent", 540, 1180, "muted", 42, seg(p, 0.3, 0.45))


def blower_ducts(ctx, t, d, a):
    p = t / d
    box(ctx, 110, 560, 260, 520, "metal2", r=20, stroke="metal")
    label(ctx, "BLOWER", 240, 600, "white", 30)
    fan(ctx, 240, 820, 95, t * 9, "cool")
    box(ctx, 370, 700, 600, 110, "metal", r=10)
    vents = [520, 690, 860]
    closed = a.get("closed", 2) if p > 0.4 else 0
    for i, vx in enumerate(vents):
        box(ctx, vx - 45, 810, 90, 230, "metal", r=6)
        shut = i < closed
        box(ctx, vx - 70, 1040, 140, 30, "red" if shut else "dark", r=8)
        if not shut:
            flow(ctx, [(vx, 830), (vx, 1150)], t, n=4, speed=0.9, c="cool", r=9, seed=i)
    flow(ctx, [(380, 755), (950, 755)], t, n=14, speed=0.6, c="cool", r=11)
    # pressure gauge
    g = seg(p, 0.4, 0.9) if a.get("gauge", True) else 0
    gx, gy = 800, 520
    circle(ctx, gx, gy, 95, "dark")
    for k, c in ((0, "green"), (1, "yellow"), (2, "red")):
        ctx.arc(gx, gy, 75, math.pi + k * math.pi / 3, math.pi + (k + 1) * math.pi / 3)
        src(ctx, c)
        ctx.set_line_width(18)
        ctx.stroke()
    ang = math.pi + lerp(0.15, 0.88, g) * math.pi + 0.04 * math.sin(t * 20) * g
    line(ctx, gx, gy, gx + 70 * math.cos(ang), gy + 70 * math.sin(ang), "white", 8)
    label(ctx, "Duct pressure", gx, gy + 130, "muted", 32)


def duct_leak(ctx, t, d, a):
    p = t / d
    label(ctx, a.get("where", "ATTIC"), 540, 470, "muted", 40)
    box(ctx, 90, 760, 900, 160, "metal", r=12)
    flow(ctx, [(100, 840), (980, 840)], t, n=16, speed=0.5, c="cool", r=12)
    glow = seg(p, 0.1, 0.4)
    for sx in (330, 540, 750):
        pulse = 0.6 + 0.4 * math.sin(t * 7)
        box(ctx, sx - 10, 745, 20, 190, "red", r=6, a=glow * pulse)
        for i in range(5):
            u = (t * 0.8 + i / 5 + sx) % 1
            for sgn in (-1, 1):
                y = 840 + sgn * (90 + u * 260)
                circle(ctx, sx + 30 * math.sin(u * 6 + i), y, 10 * (1 - u) + 3, "cool", glow * (1 - u))
    label(ctx, "Air lost through leaky joints", 540, 1200, "white", 40, seg(p, 0.35, 0.5))


def coil_frost(ctx, t, d, a):
    p = t / d
    f = seg(p, 0.1, 0.8)
    for sgn in (-1, 1):
        ctx.save()
        ctx.translate(CX + sgn * 110, 870)
        ctx.rotate(sgn * 0.42)
        r, g, b = lerpc("cool", "white", f)
        rrect(ctx, -60, -260, 120, 520, 14)
        ctx.set_source_rgb(r, g, b)
        ctx.fill()
        for i in range(16):
            line(ctx, -60, -240 + i * 32, 60, -240 + i * 32, "metal2", 4, 0.6 * (1 - f) + 0.2)
        ctx.restore()
    rnd = random.Random(3)
    for i in range(int(40 * f)):
        x, y = rnd.uniform(360, 720), rnd.uniform(620, 1110)
        for k in range(3):
            ang = k * math.pi / 3
            line(ctx, x - 14 * math.cos(ang), y - 14 * math.sin(ang), x + 14 * math.cos(ang), y + 14 * math.sin(ang), "white", 4)
    # weak airflow arrows
    s = 1 - 0.7 * f
    for x in (260, 820):
        arrow(ctx, x, 1180, x, 1180 - 260 * s, "cool", 14, 34, 0.9)
    label(ctx, "Frozen coil", 540, 470, "cool2", 46, seg(p, 0.4, 0.55))


def ac_puddle(ctx, t, d, a):
    p = t / d
    box(ctx, 290, 480, 500, 420, "metal2", r=24, stroke="metal")
    for i in range(6):
        line(ctx, 340, 540 + i * 50, 740, 540 + i * 50, "metal", 6)
    box(ctx, 90, 1180, 900, 20, "metal2", r=6)
    for i in range(4):
        u = (t * 1.2 + i / 4) % 1
        y = lerp(905, 1165, u * u)
        circle(ctx, 540, y, 13, "water", 1 - u * 0.2)
    pw = lerp(40, 340, seg(p, 0, 0.9))
    ctx.save()
    ctx.translate(540, 1175)
    ctx.scale(1, 0.18)
    ctx.arc(0, 0, pw, 0, 2 * math.pi)
    ctx.restore()
    src(ctx, "water", 0.8)
    ctx.fill()
    text(ctx, "?", 860, 560, 140, "yellow", seg(p, 0.15, 0.3))


def condense(ctx, t, d, a):
    p = t / d
    box(ctx, 470, 520, 140, 620, "cool", r=12)
    for i in range(18):
        line(ctx, 470, 545 + i * 33, 610, 545 + i * 33, "metal2", 3, 0.6)
    label(ctx, "COLD COIL", 540, 470, "cool2", 34)
    for i in range(12):
        u = (t * 0.45 + i / 12) % 1
        y = 560 + (i * 47) % 560
        if u < 0.5:
            x = lerp(120, 470, u * 2)
            circle(ctx, x + 6 * math.sin(t * 4 + i), y, 12, "warm", min(1, u * 8))
        else:
            k = (u - 0.5) * 2
            circle(ctx, 625, y + k * k * 300, 11, "water", 1 - k * 0.4)
    label(ctx, "warm, humid air", 260, 1220, "warm", 34)
    label(ctx, "water", 800, 1220, "water", 34, seg(p, 0.2, 0.35))


def drain_pan(ctx, t, d, a):
    p = t / d
    box(ctx, 440, 460, 200, 500, "cool", r=12)
    box(ctx, 360, 990, 360, 70, "metal", r=10)  # pan
    box(ctx, 720, 1015, 270, 30, "metal2", r=6)  # pipe
    lvl = seg(p, 0, 0.3) * 30
    box(ctx, 372, 1050 - lvl, 336, lvl, "water", r=4)
    for i in range(5):
        u = (t * 1.1 + i / 5) % 1
        circle(ctx, 470 + i * 35, lerp(965, 1040, u), 10, "water", 1 - u * 0.4)
    flow(ctx, [(720, 1030), (985, 1030)], t, n=6, speed=0.8, c="water", r=9)
    label(ctx, "drain pan", 540, 1120, "muted", 34)
    label(ctx, "condensate line", 855, 1120, "muted", 34)


def pipe_clog(ctx, t, d, a):
    p = t / d
    box(ctx, 440, 460, 200, 500, "cool", r=12)
    box(ctx, 360, 990, 360, 70, "metal", r=10)
    box(ctx, 720, 1015, 270, 30, "metal2", r=6)
    g = seg(p, 0.05, 0.45)
    for i in range(7):
        rr = lerp(4, 22, g) * (0.6 + 0.4 * ((i * 37) % 10) / 10)
        circle(ctx, 760 + i * 30, 1030 + 6 * math.sin(i * 2), rr, "algae", min(1, g * 2))
    lvl = lerp(20, 70, seg(p, 0.3, 0.7))
    box(ctx, 372, 1055 - lvl, 336, lvl, "water", r=4)
    if p > 0.65:
        for i in range(6):
            u = (t * 1.3 + i / 6) % 1
            for x in (355, 725):
                circle(ctx, x + (i % 2) * 8, lerp(1000, 1190, u), 10, "water", 1 - u)
        pw = lerp(30, 380, seg(p, 0.65, 1))
        ctx.save()
        ctx.translate(540, 1200)
        ctx.scale(1, 0.15)
        ctx.arc(0, 0, pw, 0, 2 * math.pi)
        ctx.restore()
        src(ctx, "water", 0.8)
        ctx.fill()
    label(ctx, "Clog", 855, 950, "green", 42, seg(p, 0.15, 0.3))


def house(ctx, x, y, s, c="metal"):
    ctx.move_to(x - s, y)
    ctx.line_to(x, y - s * 0.85)
    ctx.line_to(x + s, y)
    ctx.close_path()
    src(ctx, "red")
    ctx.fill()
    box(ctx, x - s * 0.8, y, s * 1.6, s * 1.1, c, r=6)
    box(ctx, x - s * 0.2, y + s * 0.45, s * 0.4, s * 0.65, "dark", r=4)


def big_ac_house(ctx, t, d, a):
    p = t / d
    box(ctx, 90, 1160, 900, 20, "metal2", r=6)
    house(ctx, 260, 980, 130)
    k = lerp(0.3, 1, ease(seg(p, 0.05, 0.4))) * pop(seg(p, 0.05, 0.4))
    w = 480 * k
    x0, y0 = 760 - w / 2, 1160 - w
    box(ctx, x0, y0, w, w, "metal", r=20 * k, stroke="metal2")
    circle(ctx, 760, y0 + w / 2, w * 0.36, "dark")
    fan(ctx, 760, y0 + w / 2, w * 0.3, t * 10, "metal2", "metal")
    label(ctx, "Oversized", 760, 470, "red", 48, seg(p, 0.4, 0.55))


def cycle_timeline(ctx, t, d, a):
    p = t / d
    rows = [("Oversized", "red", [(0, 0.08), (0.18, 0.26), (0.36, 0.44), (0.54, 0.62), (0.72, 0.8), (0.9, 0.98)]),
            ("Right-sized", "green", [(0, 0.45), (0.6, 1.0)])]
    reveal = seg(p, 0, 0.85)
    for r, (name, c, bars) in enumerate(rows):
        y = 640 + r * 340
        text(ctx, name, 110, y - 80, 44, c, align="left")
        box(ctx, 110, y, 860, 120, "dark", r=12)
        for s, e in bars:
            if s < reveal:
                e2 = min(e, reveal)
                box(ctx, 110 + 860 * s, y, 860 * (e2 - s), 120, c, r=12)
                if e2 - s > 0.05:
                    text(ctx, "ON", 110 + 860 * (s + e2) / 2, y + 60, 30, "bg")
    label(ctx, "time  →", 540, 1240, "muted", 36)


def meters(ctx, t, d, a):
    p = t / d
    # thermometer
    box(ctx, 250, 520, 70, 480, "dark", r=35, stroke="metal")
    lvl = lerp(80, 220, seg(p, 0, 0.3))
    box(ctx, 262, 990 - lvl, 46, lvl, "cool", r=23)
    circle(ctx, 285, 1020, 65, "cool")
    check(ctx, 285, 1170, 55, seg(p, 0.25, 0.4))
    label(ctx, "72°F", 285, 470, "white", 48)
    # humidity
    hx = 780
    ctx.move_to(hx, 520)
    ctx.curve_to(hx + 170, 760, hx + 150, 960, hx, 960)
    ctx.curve_to(hx - 150, 960, hx - 170, 760, hx, 520)
    src(ctx, "water", 0.9)
    ctx.fill()
    hum = int(lerp(50, 68, seg(p, 0.3, 0.7)))
    text(ctx, f"{hum}%", hx, 820, 64, "white")
    red_x(ctx, hx, 1170, 55, seg(p, 0.55, 0.7))
    label(ctx, "Humidity", hx, 470, "white", 48)


def hood_smoke(ctx, t, d, a):
    p = t / d
    # hood
    ctx.move_to(260, 480)
    ctx.line_to(820, 480)
    ctx.line_to(940, 680)
    ctx.line_to(140, 680)
    ctx.close_path()
    src(ctx, "metal")
    ctx.fill()
    box(ctx, 440, 380, 200, 110, "metal2", r=4)
    # cooktop
    box(ctx, 200, 1080, 680, 60, "metal2", r=10)
    box(ctx, 220, 1140, 640, 120, "dark", r=10)
    for i in range(3):
        box(ctx, 290 + i * 180, 1050, 140, 30, "dark", r=8)
    for i in range(18):
        u = (t * 0.4 + i / 18) % 1
        x = 300 + (i * 97) % 480 + 40 * math.sin(u * 6 + i)
        y = lerp(1040, 690, u)
        circle(ctx, x, y, lerp(14, 40, u), "smoke", 0.45 * (1 - u))
    for i in range(6):
        u = (t * 3 + i / 6) % 1
        circle(ctx, 330 + i * 90, 1060 - u * 30, 5, "yellow", 1 - u)


def grease_filter(ctx, t, d, a):
    p = t / d
    dirty0 = a.get("dirty", 0.0)
    dirt = lerp(dirty0, 1.0 if a.get("clog") else 0.55, seg(p, 0, 0.8))
    fx, fy, fw, fh = 330, 520, 420, 560
    box(ctx, fx, fy, fw, fh, "metal", r=12, stroke="metal2", lw=10)
    r_, g_, b_ = lerpc("metal", "#3b2a12", dirt)
    for i in range(7):
        x = fx + 35 + i * 55
        ctx.move_to(x, fy + 25)
        for k in range(8):
            ctx.line_to(x + (25 if k % 2 == 0 else 0), fy + 25 + (k + 1) * 64)
        ctx.set_source_rgb(r_, g_, b_)
        ctx.set_line_width(14)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.stroke()
    for i in range(14):
        u = (t * 0.7 + i / 14) % 1
        circle(ctx, lerp(fx + 40, fx + fw - 40, (i * 0.37) % 1), lerp(1250, fy + fh - 10, u), 9, "grease", 1 - u * 0.3)
    passing = 1 - dirt
    for x in (200, 880):
        arrow(ctx, x, 1100, x, 1100 - 400 * max(0.15, passing), "smoke", 14, 34, 0.8)
    if a.get("clog"):
        u = seg(p, 0.55, 0.7)
        if u > 0:
            ctx.save()
            ctx.translate(540, 420)
            ctx.scale(pop(u), pop(u))
            ctx.move_to(0, -80)
            ctx.line_to(80, 60)
            ctx.line_to(-80, 60)
            ctx.close_path()
            src(ctx, "yellow")
            ctx.fill()
            text(ctx, "!", 0, 15, 90, "bg")
            ctx.restore()
    else:
        label(ctx, "Grease filter", 540, 450, "white", 46)


def checklist(ctx, t, d, a):
    p = t / d
    items = a.get("items", ["Step one", "Step two", "Step three"])
    box(ctx, 130, 460, 820, 120 + 150 * len(items), "bg2", r=28, stroke="grid", lw=4)
    for i, it in enumerate(items):
        u = seg(p, 0.1 + i * 0.8 / len(items), 0.1 + (i + 0.6) * 0.8 / len(items))
        y = 560 + i * 150
        box(ctx, 190, y - 40, 80, 80, "dark", r=16, stroke="metal", lw=4)
        check(ctx, 230, y, 44, u)
        text(ctx, it, 310, y, 52, "white", 0.4 + 0.6 * u, align="left")


def filter_pull(ctx, t, d, a):
    p = t / d
    box(ctx, 110, 540, 360, 620, "metal2", r=20, stroke="metal")
    box(ctx, 450, 700, 40, 300, "dark", r=6)  # slot
    fx = lerp(370, 610, seg(p, 0.05, 0.45))
    box(ctx, fx, 690, 360, 320, "#6b6b63", r=8, stroke="metal", lw=8)
    for i in range(12):
        line(ctx, fx + 20 + i * 28, 705, fx + 20 + i * 28, 995, "#4a4a44", 5)
    rnd = random.Random(1)
    for i in range(40):
        circle(ctx, fx + rnd.uniform(20, 340), rnd.uniform(705, 995), rnd.uniform(3, 7), "#3b3b36")
    label(ctx, "$5 filter", 790, 1090, "yellow", 46, seg(p, 0.45, 0.6))


def blower_strain(ctx, t, d, a):
    p = t / d
    slow = seg(p, 0, 0.6)
    box(ctx, 380, 520, 560, 620, "metal2", r=24, stroke="metal")
    ang = t * lerp(10, 2.5, slow)
    fan(ctx, 660, 830, 190, ang, "cool")
    box(ctx, 250, 520, 90, 620, "#6b6b63", r=8)
    for i in range(12):
        line(ctx, 260, 545 + i * 50, 330, 545 + i * 50, "#4a4a44", 6)
    pulse = (0.5 + 0.5 * math.sin(t * 6)) * slow
    rrect(ctx, 380, 520, 560, 620, 24)
    src(ctx, "red", 0.5 * pulse)
    ctx.set_line_width(14)
    ctx.stroke()
    for i in range(3):
        u = (t * 0.5 + i / 3) % 1
        text(ctx, "$", 160 + i * 380 if i != 1 else 900, lerp(1240, 480, u), 70, "green", (1 - u) * seg(p, 0.4, 0.55))


def filter_arrow(ctx, t, d, a):
    p = t / d
    box(ctx, 230, 560, 620, 460, "#e5e7eb", r=10, stroke="metal", lw=14)
    for i in range(14):
        line(ctx, 270 + i * 40, 590, 270 + i * 40, 990, "#cbd5e1", 6)
    pill(ctx, a.get("size", "16 x 25 x 1"), 540, 1080, "yellow", "bg", 44, seg(p, 0.05, 0.25))
    u = seg(p, 0.3, 0.5)
    pulse = 1 + 0.08 * math.sin(t * 8)
    if u > 0:
        arrow(ctx, 540, 900, 540, lerp(900, 640, u) - 20 * (pulse - 1) * 10, "cool", 34, 80)
    label(ctx, "AIRFLOW → toward the unit", 540, 470, "cool2", 42, u)


def calendar(ctx, t, d, a):
    p = t / d
    months = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
    m = months[int(t / 0.55) % 12]
    box(ctx, 290, 500, 500, 560, "white", r=30)
    box(ctx, 290, 500, 500, 150, "red", r=30)
    box(ctx, 290, 600, 500, 50, "red", r=0)
    text(ctx, m, 540, 575, 76, "white")
    for r in range(4):
        for c in range(5):
            circle(ctx, 360 + c * 90, 720 + r * 85, 16, "metal" if (r * 5 + c) else "cool")
    for x in (380, 700):
        box(ctx, x - 14, 460, 28, 90, "metal2", r=14)
    pill(ctx, a.get("note", "Check monthly"), 540, 1170, "cool", "bg", 46, seg(p, 0.1, 0.3))


def closing_card(ctx, t, d, a):
    p = t / d
    u = seg(p, 0, 0.25)
    circle(ctx, 540, 700, 150 * pop(u), "cool")
    for k in range(3):
        ctx.arc(540, 700, 40 + k * 32, t * 2 + k, t * 2 + k + 3.6)
        src(ctx, "bg")
        ctx.set_line_width(14)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.stroke()
    text(ctx, "AirDocter", 540, 950, 74, "white", u)
    label(ctx, a.get("tagline", "One HVAC tip a day"), 540, 1040, "muted", 44, u)
    s = 1 + 0.06 * math.sin(t * 6)
    ctx.save()
    ctx.translate(540, 1180)
    ctx.scale(s, s)
    pill(ctx, "FOLLOW", 0, 0, "red", "white", 52, seg(p, 0.2, 0.35))
    ctx.restore()


def text_card(ctx, t, d, a):
    p = t / d
    lines = a.get("lines", ["…"])
    for i, s in enumerate(lines):
        text(ctx, s, 540, 760 + i * 100, 72, "white", seg(p, i * 0.1, i * 0.1 + 0.2))


SCENES = {f.__name__: f for f in [
    vent_close, blower_ducts, duct_leak, coil_frost, ac_puddle, condense, drain_pan, pipe_clog,
    big_ac_house, cycle_timeline, meters, hood_smoke, grease_filter, checklist, filter_pull,
    blower_strain, filter_arrow, calendar, closing_card, text_card]}

"""Open-sea environment: night / storm / day / dusk, wide or close shot, boat with crew on deck."""
import math, random
from ..core import W, H, TAU, hexc, OUT, ease, lerp, font, YEL
from ..rig import Actor, draw_person, HAND
from ..fit import fit_actors

random.seed(7)
STARS = [(random.uniform(0, W), random.uniform(0, 950), random.uniform(1.2, 3.2), random.uniform(0, TAU)) for _ in range(90)]
RAIN = [(random.uniform(-300, W + 300), random.uniform(0, H), random.uniform(0.8, 1.3)) for _ in range(170)]
CLOUDS = [(i * 260, 160 + (i % 3) * 120, 0.8 + 0.3 * (i % 2)) for i in range(7)]

PAL = {
    'night': dict(sky=('#0c1222', '#26365a'), sea=('#1a2742', '#070b16'), line=(0.55, 0.68, 0.9, 0.55), amp=1.0),
    'storm': dict(sky=('#090c15', '#1f2738'), sea=('#1b2538', '#05080f'), line=(0.6, 0.72, 0.88, 0.6), amp=2.1),
    'day': dict(sky=('#4ea6df', '#cdeaf6'), sea=('#3f8fc6', '#0f3f6b'), line=(1, 1, 1, 0.55), amp=0.8),
    'overcast': dict(sky=('#5d6b7d', '#a9b4bf'), sea=('#3d5a73', '#132536'), line=(0.9, 0.95, 1, 0.5), amp=1.1),
    'dusk': dict(sky=('#2b2d5c', '#f2905e'), sea=('#4d4f88', '#14173a'), line=(1, 0.85, 0.7, 0.5), amp=0.9),
}


def _sky(ctx, top, bot, horizon):
    import cairo
    g = cairo.LinearGradient(0, 0, 0, horizon)
    g.add_color_stop_rgba(0, *hexc(top))
    g.add_color_stop_rgba(1, *hexc(bot))
    ctx.set_source(g)
    ctx.rectangle(-500, -500, W + 1000, horizon + 500)
    ctx.fill()


def wave_y(x, t, base, amp, wl, speed, ph):
    return base + amp * math.sin(TAU * x / wl - t * speed + ph) + amp * 0.35 * math.sin(TAU * x / (wl * 0.53) + t * speed * 0.7 + ph * 1.7)


def _row(i, rows, horizon, amp0):
    k = i / max(1, rows - 1)
    return k, horizon + 18 + (k ** 1.35) * (H + 300 - horizon), amp0 * (0.35 + 0.9 * k), 160 + 260 * k, 1.1 + 0.9 * k, i * 1.37


def _sea(ctx, t, horizon, rows, amp0, pal, a, b):
    top, bot = hexc(pal['sea'][0]), hexc(pal['sea'][1])
    for i in range(a, b):
        k, base, amp, wl, sp, ph = _row(i, rows, horizon, amp0)
        ctx.new_path()
        ctx.move_to(-520, H + 700)
        x = -520
        while x <= W + 520:
            ctx.line_to(x, wave_y(x, t, base, amp, wl, sp, ph))
            x += 12
        ctx.line_to(W + 520, H + 700)
        ctx.close_path()
        ctx.set_source_rgba(*[top[j] + (bot[j] - top[j]) * k for j in range(4)])
        ctx.fill()
        ctx.new_path()
        x = -520
        ctx.move_to(x, wave_y(x, t, base, amp, wl, sp, ph))
        while x <= W + 520:
            x += 12
            ctx.line_to(x, wave_y(x, t, base, amp, wl, sp, ph))
        lc = pal['line']
        ctx.set_source_rgba(lc[0], lc[1], lc[2], lc[3] * (0.5 + 0.5 * k))
        ctx.set_line_width(2.5 + 3 * k)
        ctx.stroke()


def _boat(ctx, s, t, lamp=None, deck_water=0, crew=None, props=None):
    ctx.save()
    ctx.scale(s, s)
    # flat deck at y=-132 from stern to x=380, then the bow rises
    ctx.new_path()
    ctx.move_to(-470, -132); ctx.line_to(380, -132)
    ctx.curve_to(420, -132, 455, -150, 475, -172)
    ctx.curve_to(450, -60, 400, 20, 330, 60); ctx.line_to(-400, 60)
    ctx.curve_to(-440, 20, -460, -60, -470, -132); ctx.close_path()
    ctx.set_source_rgba(*hexc('#d8443a')); ctx.fill_preserve()
    ctx.set_source_rgba(*OUT); ctx.set_line_width(5); ctx.stroke()
    ctx.new_path()
    ctx.move_to(-462, -96); ctx.line_to(430, -96); ctx.line_to(440, -74); ctx.line_to(-455, -74); ctx.close_path()
    ctx.set_source_rgba(*hexc('#f3efe6')); ctx.fill()
    ctx.rectangle(-470, -132, 850, 14); ctx.fill()
    # small console/cabin (Alvarenga had an open fibreglass skiff: keep it low)
    ctx.rectangle(-400, -250, 190, 120)
    ctx.set_source_rgba(*hexc('#eef0f2')); ctx.fill_preserve()
    ctx.set_source_rgba(*OUT); ctx.set_line_width(5); ctx.stroke()
    ctx.rectangle(-418, -268, 226, 22)
    ctx.set_source_rgba(*hexc('#2f3a55')); ctx.fill_preserve(); ctx.set_source_rgba(*OUT); ctx.stroke()
    for i in range(2):
        ctx.rectangle(-382 + i * 82, -228, 60, 44)
        ctx.set_source_rgba(*hexc('#7fb8e0')); ctx.fill_preserve()
        ctx.set_source_rgba(*OUT); ctx.set_line_width(4); ctx.stroke()
    # outboard motor
    ctx.rectangle(-520, -170, 60, 90)
    ctx.set_source_rgba(*hexc('#3a3f4b')); ctx.fill_preserve(); ctx.set_source_rgba(*OUT); ctx.stroke()
    ctx.set_source_rgba(*OUT); ctx.set_line_width(8)
    ctx.move_to(-300, -268); ctx.line_to(-300, -470); ctx.stroke()
    if lamp is not None:
        ang, alpha = lamp
        import cairo
        ctx.save(); ctx.translate(-300, -470); ctx.rotate(ang)
        g = cairo.LinearGradient(0, 0, 1500, 0)
        g.add_color_stop_rgba(0, 1, 0.97, 0.8, 0.55 * alpha)
        g.add_color_stop_rgba(1, 1, 0.97, 0.8, 0.0)
        ctx.set_source(g)
        ctx.move_to(0, -10); ctx.line_to(1500, -170); ctx.line_to(1500, 170); ctx.line_to(0, 10); ctx.close_path(); ctx.fill()
        ctx.restore()
        ctx.arc(-300, -470, 16, 0, TAU); ctx.set_source_rgba(1, 0.95, 0.75, 1); ctx.fill_preserve()
        ctx.set_source_rgba(*OUT); ctx.set_line_width(4); ctx.stroke()
    if deck_water > 0:
        ctx.new_path(); x = -440; ctx.move_to(x, -132)
        while x <= 380:
            ctx.line_to(x, -132 - deck_water + 6 * math.sin(x / 40 + t * 5)); x += 10
        ctx.line_to(380, -132); ctx.close_path()
        ctx.set_source_rgba(0.35, 0.6, 0.85, 0.55); ctx.fill()
    if props:
        props(ctx)
    if crew:
        crew(ctx)
    ctx.restore()


PROP_POS = {}


def _prop(ctx, p, t):
    """Deck props, drawn in boat space (deck surface at y=-132). Records an anchor for callouts."""
    kind, x = p['kind'], p.get('x', 0)
    y = -132
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(p.get('scale', 1), p.get('scale', 1))
    ctx.set_line_width(4)
    if kind == 'bucket':
        f0, f1 = p.get('fill', [0, 0])
        lvl = p.get('level', 0.15) + (0.75 - p.get('level', 0.15)) * ease((t - f0) / max(0.1, f1 - f0)) if f1 > f0 else p.get('level', 0.4)
        ctx.new_path(); ctx.arc(0, -96, 46, math.pi, 0); ctx.set_source_rgba(*OUT); ctx.set_line_width(3); ctx.stroke(); ctx.set_line_width(4)
        ctx.new_path(); ctx.move_to(-46, -96); ctx.line_to(46, -96); ctx.line_to(36, 0); ctx.line_to(-36, 0); ctx.close_path()
        ctx.set_source_rgba(*hexc('#8a96a8')); ctx.fill_preserve(); ctx.set_source_rgba(*OUT); ctx.stroke()
        ctx.rectangle(-46, -100, 92, 8); ctx.set_source_rgba(*hexc('#b7c1cf')); ctx.fill_preserve(); ctx.set_source_rgba(*OUT); ctx.stroke()
        h = 90 * lvl
        top_w = 36 + 10 * lvl
        ctx.new_path(); ctx.move_to(-top_w + 4, -h); ctx.line_to(top_w - 4, -h); ctx.line_to(32, -4); ctx.line_to(-32, -4); ctx.close_path()
        ctx.set_source_rgba(0.3, 0.6, 0.9, 0.9); ctx.fill()
        ctx.set_source_rgba(1, 1, 1, 0.7); ctx.set_line_width(3)
        for i in range(3):  # ripples from drops
            ph = (t * 1.3 + i * 0.33) % 1
            ctx.save(); ctx.translate(-18 + i * 18, -h); ctx.scale(1, 0.3); ctx.arc(0, 0, 4 + 16 * ph, 0, TAU); ctx.restore()
            ctx.set_source_rgba(1, 1, 1, 0.7 * (1 - ph)); ctx.stroke()
        anchor = (0, -100)
    elif kind == 'jug':
        lvl = p.get('level', 0.5)
        ctx.new_path(); ctx.move_to(-30, -100); ctx.line_to(30, -100); ctx.curve_to(40, -100, 40, 0, 30, 0); ctx.line_to(-30, 0)
        ctx.curve_to(-40, 0, -40, -100, -30, -100); ctx.close_path()
        ctx.set_source_rgba(0.85, 0.93, 1, 0.6); ctx.fill_preserve(); ctx.set_source_rgba(*OUT); ctx.stroke()
        ctx.rectangle(-30, -6 - 88 * lvl, 60, 88 * lvl); ctx.set_source_rgba(0.3, 0.6, 0.9, 0.85); ctx.fill()
        ctx.rectangle(-12, -118, 24, 18); ctx.set_source_rgba(*hexc('#2f6fb3')); ctx.fill_preserve(); ctx.set_source_rgba(*OUT); ctx.stroke()
        anchor = (0, -120)
    elif kind == 'icebox':
        ctx.rectangle(-90, -110, 180, 110); ctx.set_source_rgba(*hexc('#eef0f2')); ctx.fill_preserve(); ctx.set_source_rgba(*OUT); ctx.stroke()
        ctx.rectangle(-98, -128, 196, 22); ctx.set_source_rgba(*hexc('#4a7fb5')); ctx.fill_preserve(); ctx.set_source_rgba(*OUT); ctx.stroke()
        anchor = (0, -130)
    elif kind == 'fish':
        for i in range(p.get('count', 3)):
            ctx.save(); ctx.translate(-40 + i * 34, -12 - (i % 2) * 10); ctx.rotate(math.radians(90 + 10 * math.sin(t * 6 + i)))
            ctx.save(); ctx.scale(2.2, 1); ctx.arc(0, 0, 12, 0, TAU); ctx.restore()
            ctx.set_source_rgba(*hexc('#9fc3d6')); ctx.fill_preserve(); ctx.set_source_rgba(*OUT); ctx.set_line_width(3); ctx.stroke()
            ctx.restore()
        anchor = (0, -40)
    elif kind == 'turtle':
        sw = 8 * math.sin(t * 2.4)
        for fx, fy, ang in ((-60, -14, 200 + sw), (60, -14, -20 - sw), (-44, -6, 160 - sw), (44, -6, 20 + sw)):
            ctx.save(); ctx.translate(fx, fy); ctx.rotate(math.radians(ang)); ctx.scale(1.9, 0.7)
            ctx.arc(14, 0, 14, 0, TAU); ctx.restore()
            ctx.set_source_rgba(*hexc('#8fb07a')); ctx.fill_preserve(); ctx.set_source_rgba(*OUT); ctx.stroke()
        ctx.save(); ctx.scale(1.6, 0.85); ctx.arc(0, -10, 56, math.pi, 0); ctx.close_path(); ctx.restore()
        ctx.set_source_rgba(*hexc('#5b8a4a')); ctx.fill_preserve(); ctx.set_source_rgba(*OUT); ctx.stroke()
        ctx.set_line_width(3); ctx.set_source_rgba(*hexc('#3f6b35'))
        for cx_, cy_, r_ in ((0, -40, 18), (-44, -26, 14), (44, -26, 14), (-22, -14, 10), (22, -14, 10)):
            ctx.new_path()
            for k in range(6):
                ang = k * TAU / 6
                (ctx.move_to if k == 0 else ctx.line_to)(cx_ + r_ * math.cos(ang), cy_ + r_ * 0.7 * math.sin(ang))
            ctx.close_path(); ctx.stroke()
        hx = 104 + 4 * math.sin(t * 2)
        ctx.save(); ctx.translate(hx, -22); ctx.scale(1.3, 1); ctx.arc(0, 0, 20, 0, TAU); ctx.restore()
        ctx.set_source_rgba(*hexc('#8fb07a')); ctx.fill_preserve(); ctx.set_source_rgba(*OUT); ctx.set_line_width(4); ctx.stroke()
        ctx.arc(hx + 10, -28, 3.5, 0, TAU); ctx.set_source_rgba(*OUT); ctx.fill()
        anchor = (0, -70)
    elif kind == 'bird':
        bob = 3 * math.sin(t * 4)
        ctx.save(); ctx.translate(0, -40 + bob); ctx.scale(1.4, 1); ctx.arc(0, 0, 18, 0, TAU); ctx.restore()
        ctx.set_source_rgba(*hexc('#e9ecef')); ctx.fill_preserve(); ctx.set_source_rgba(*OUT); ctx.stroke()
        ctx.arc(22, -58 + bob, 11, 0, TAU); ctx.set_source_rgba(*hexc('#e9ecef')); ctx.fill_preserve(); ctx.set_source_rgba(*OUT); ctx.stroke()
        ctx.move_to(32, -58 + bob); ctx.line_to(46, -54 + bob); ctx.set_source_rgba(*hexc('#f2a93b')); ctx.set_line_width(5); ctx.stroke()
        anchor = (0, -80)
    else:
        anchor = (0, -60)
    if p.get('label'):
        PROP_POS[p['label']] = ctx.user_to_device(*anchor)
    ctx.restore()


def callout(ctx, text, ax, ay, alpha, side=1):
    """Infographic label: dot on the object, leader line, dark pill with yellow text."""
    font(ctx, 34)
    w = ctx.text_extents(text).x_advance + 44
    lx = ax + side * 140
    lx = min(max(lx, 30 + w / 2), W - 30 - w / 2)
    ly = ay - 170
    ctx.set_source_rgba(*YEL[:3], alpha); ctx.set_line_width(4)
    ctx.set_dash([10, 8]); ctx.move_to(ax, ay); ctx.line_to(lx, ly + 26); ctx.stroke(); ctx.set_dash([])
    ctx.arc(ax, ay, 9, 0, TAU); ctx.fill()
    x, y, h = lx - w / 2, ly - 26, 54
    ctx.new_path(); ctx.arc(x + h / 2, y + h / 2, h / 2, math.pi / 2, 3 * math.pi / 2)
    ctx.arc(x + w - h / 2, y + h / 2, h / 2, -math.pi / 2, math.pi / 2); ctx.close_path()
    ctx.set_source_rgba(0.06, 0.07, 0.10, 0.88 * alpha); ctx.fill_preserve()
    ctx.set_source_rgba(*YEL[:3], alpha); ctx.set_line_width(3); ctx.stroke()
    ctx.move_to(lx - (w - 44) / 2, y + 38); ctx.show_text(text)


class Sea:
    def __init__(self, scene, dur):
        self.s = scene
        self.dur = dur
        self.time = scene.get('time', 'night')
        self.pal = PAL[self.time]
        self.shot = scene.get('shot', 'wide')
        self.actors = [Actor(a) for a in scene.get('actors', [])]
        # deck: walkable from the cabin's right wall (-192) to where the bow starts rising (380)
        self.notes = fit_actors(self.actors, dur, area=(-185, 372), blocked=[(-425, -185)])
        self.drops = []
        self.lightning = scene.get('lightning', [1.0, 4.9] if self.time == 'storm' else [])
        z = scene.get('zoom', [1.0, 1.08])
        self.z0, self.z1 = z

    def ambience(self):
        out = [('sea', 0.35 if self.time != 'storm' else 0.6)]
        if self.s.get('rain') and self.time != 'storm':
            out.append(('rain', 0.12))
        if self.time == 'storm':
            out += [('rain', 0.2)] + [('thunder', lt) for lt in self.lightning]
        return out

    def draw(self, ctx, t):
        pal, shot = self.pal, self.shot
        horizon = 980 if shot == 'wide' else 760
        rows = 9 if shot == 'wide' else 8
        amp0 = (16 if shot == 'wide' else 15) * pal['amp']
        boat_row = 4 if shot == 'wide' else 3
        bscale = self.s.get('boat_scale', 0.58 if shot == 'wide' else 0.95)
        z = lerp(self.z0, self.z1, ease(t / self.dur))
        flash = 0.0
        for lt in self.lightning:
            if lt <= t < lt + 0.35:
                d = t - lt
                flash = max(flash, (1 - d / 0.35) * (0.9 if d < 0.05 or 0.1 < d < 0.15 else 0.4))
        ctx.save()
        ctx.translate(W / 2, H * 0.52); ctx.scale(z, z); ctx.translate(-W / 2, -H * 0.52)
        _sky(ctx, pal['sky'][0], pal['sky'][1], horizon + 40)
        if self.time == 'night':
            for (x, y, r, ph) in STARS:
                ctx.set_source_rgba(1, 1, 0.95, 0.45 + 0.55 * (0.5 + 0.5 * math.sin(t * 2.2 + ph)))
                ctx.arc(x, y, r, 0, TAU); ctx.fill()
            ctx.arc(880, 230, 70, 0, TAU); ctx.set_source_rgba(0.98, 0.95, 0.82, 1); ctx.fill()
            ctx.arc(905, 215, 62, 0, TAU); ctx.set_source_rgba(*hexc('#141c32')); ctx.fill()
        if self.time in ('day', 'dusk'):
            sx, sy, sr = (820, 300, 80) if self.time == 'day' else (720, horizon - 60, 110)
            import cairo
            g = cairo.RadialGradient(sx, sy, sr * 0.6, sx, sy, sr * 3)
            col = (1, 0.97, 0.75) if self.time == 'day' else (1, 0.7, 0.4)
            g.add_color_stop_rgba(0, *col, 0.55); g.add_color_stop_rgba(1, *col, 0)
            ctx.set_source(g); ctx.arc(sx, sy, sr * 3, 0, TAU); ctx.fill()
            ctx.arc(sx, sy, sr, 0, TAU); ctx.set_source_rgba(*col, 1); ctx.fill()
        if self.time in ('storm', 'day'):
            for (cx0, cy, sc) in CLOUDS:
                cx = (cx0 + t * (30 if self.time == 'storm' else 12)) % (W + 500) - 250
                c = (0.16, 0.19, 0.26, 0.92) if self.time == 'storm' else (1, 1, 1, 0.85)
                ctx.set_source_rgba(*c)
                for dx, dy, r in ((0, 0, 110), (110, 20, 90), (-110, 25, 85), (50, -40, 80)):
                    ctx.arc(cx + dx * sc, cy + dy * sc, r * sc, 0, TAU); ctx.fill()
        if flash > 0:
            ctx.set_source_rgba(0.85, 0.9, 1, flash * 0.6); ctx.rectangle(-500, -500, W + 1000, horizon + 540); ctx.fill()
            if flash > 0.3:
                ctx.set_source_rgba(1, 1, 0.9, flash); ctx.set_line_width(6)
                ctx.move_to(260, 120); ctx.line_to(220, 300); ctx.line_to(280, 320); ctx.line_to(210, 560); ctx.stroke()
        if self.time == 'dusk':
            # sun reflection
            for i in range(10):
                yy = horizon + 30 + i * 40
                ctx.set_source_rgba(1, 0.75, 0.45, 0.35 * (1 - i / 10))
                w = 120 - i * 6 + 20 * math.sin(t * 2 + i)
                ctx.rectangle(720 - w / 2, yy, w, 8); ctx.fill()
        _sea(ctx, t, horizon, rows, amp0, pal, 0, boat_row)
        k, base, amp, wl, sp, ph = _row(boat_row, rows, horizon, amp0)
        bx = W / 2 + self.s.get('boat_dx', -40 if shot == 'wide' else 40) + self.s.get('drift', 0) * t
        a2, w2, s2 = (amp, wl, sp) if shot == 'wide' else (amp * 0.9, wl * 2.2, sp * 0.8)
        by = wave_y(bx, t, base, a2, w2, s2, ph)
        dy = (wave_y(bx + 40, t, base, a2, w2, s2, ph) - wave_y(bx - 40, t, base, a2, w2, s2, ph)) / 80
        ang = math.atan(dy) * 0.8 * (1.4 if shot == 'close' else 1.0)
        if self.time == 'storm':
            ang += math.radians(3 * math.sin(t * 1.7))
        lamp = None
        if self.s.get('lamp'):
            lamp = (math.radians(2 + 24 * math.sin(t * 0.9)), 1.0)
        dw = self.s.get('deck_water')
        level = 0
        if dw:
            level = dw[2] * ease((t - dw[0]) / max(0.1, dw[1] - dw[0]))
        states = [(a, a.state(t)) for a in self.actors]

        def crew(c):
            for i, (a, (x, pose)) in enumerate(states):
                draw_person(c, x, -132, pose, a.who, a.flip, a.scale, key=i)

        ctx.save()
        ctx.translate(bx, by + (18 if shot == 'wide' else 30))
        ctx.rotate(ang)
        props = self.s.get('props', [])
        _boat(ctx, bscale, t, lamp, level, crew, (lambda c: [_prop(c, p, t) for p in props]) if props else None)
        ctx.restore()
        _sea(ctx, t, horizon, rows, amp0, pal, boat_row, rows)
        if self.time == 'storm' or self.s.get('rain'):
            ctx.set_source_rgba(0.75, 0.82, 0.95, 0.35 if self.time == 'storm' else 0.3); ctx.set_line_width(2.5)
            for (x, y, s) in RAIN:
                yy = (y + t * 1500 * s) % (H + 200) - 100
                xx = (x - t * 380 * s) % (W + 600) - 300
                ctx.move_to(xx, yy); ctx.line_to(xx - 14, yy + 56)
            ctx.stroke()
        ctx.restore()
        for c in self.s.get('callouts', []):
            t0, t1 = c.get('t', [0.3, self.dur])
            a = ease((t - t0) / 0.3) * (1 - ease((t - (t1 - 0.3)) / 0.3))
            if a > 0 and c['label'] in PROP_POS:
                ax, ay = PROP_POS[c['label']]
                callout(ctx, c['text'], ax, ay, a, c.get('side', 1))
        # splashes in device space
        for i, (a, (x, pose)) in enumerate(states):
            if pose.get('splash') and i in HAND:
                hx, hy = HAND[i]
                if not self.drops or t - self.drops[-1][4] > 0.5:
                    for _ in range(5):
                        self.drops.append([hx, hy, random.uniform(5, 14), random.uniform(-12, -4), t])
        ctx.set_source_rgba(*hexc('#7cbcf0'))
        for d in self.drops:
            age = t - d[4]
            if 0 <= age < 1.0:
                ctx.arc(d[0] + d[2] * age * 30, d[1] + d[3] * age * 30 + 700 * age * age, 8, 0, TAU); ctx.fill()

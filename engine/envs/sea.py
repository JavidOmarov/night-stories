"""Open-sea environment: night / storm / day / dusk, wide or close shot, boat with crew on deck."""
import math, random
from ..core import W, H, TAU, hexc, OUT, ease, lerp
from ..rig import Actor, draw_person, HAND

random.seed(7)
STARS = [(random.uniform(0, W), random.uniform(0, 950), random.uniform(1.2, 3.2), random.uniform(0, TAU)) for _ in range(90)]
RAIN = [(random.uniform(-300, W + 300), random.uniform(0, H), random.uniform(0.8, 1.3)) for _ in range(170)]
CLOUDS = [(i * 260, 160 + (i % 3) * 120, 0.8 + 0.3 * (i % 2)) for i in range(7)]

PAL = {
    'night': dict(sky=('#0c1222', '#26365a'), sea=('#1a2742', '#070b16'), line=(0.55, 0.68, 0.9, 0.55), amp=1.0),
    'storm': dict(sky=('#090c15', '#1f2738'), sea=('#1b2538', '#05080f'), line=(0.6, 0.72, 0.88, 0.6), amp=2.1),
    'day': dict(sky=('#4ea6df', '#cdeaf6'), sea=('#3f8fc6', '#0f3f6b'), line=(1, 1, 1, 0.55), amp=0.8),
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


def _boat(ctx, s, t, lamp=None, deck_water=0, crew=None):
    ctx.save()
    ctx.scale(s, s)
    ctx.new_path()
    ctx.move_to(-470, -120); ctx.line_to(470, -150)
    ctx.curve_to(450, -60, 400, 20, 330, 60); ctx.line_to(-400, 60)
    ctx.curve_to(-440, 20, -460, -60, -470, -120); ctx.close_path()
    ctx.set_source_rgba(*hexc('#d8443a')); ctx.fill_preserve()
    ctx.set_source_rgba(*OUT); ctx.set_line_width(5); ctx.stroke()
    ctx.new_path()
    ctx.move_to(-462, -92); ctx.line_to(462, -120); ctx.line_to(456, -98); ctx.line_to(-455, -72); ctx.close_path()
    ctx.set_source_rgba(*hexc('#f3efe6')); ctx.fill()
    ctx.rectangle(-470, -132, 940, 14); ctx.fill()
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
        while x <= 440:
            ctx.line_to(x, -132 - deck_water + 6 * math.sin(x / 40 + t * 5)); x += 10
        ctx.line_to(440, -132); ctx.close_path()
        ctx.set_source_rgba(0.35, 0.6, 0.85, 0.55); ctx.fill()
    if crew:
        crew(ctx)
    ctx.restore()


class Sea:
    def __init__(self, scene, dur):
        self.s = scene
        self.dur = dur
        self.time = scene.get('time', 'night')
        self.pal = PAL[self.time]
        self.shot = scene.get('shot', 'wide')
        self.actors = [Actor(a) for a in scene.get('actors', [])]
        self.drops = []
        self.lightning = scene.get('lightning', [1.0, 4.9] if self.time == 'storm' else [])
        z = scene.get('zoom', [1.0, 1.08])
        self.z0, self.z1 = z

    def ambience(self):
        out = [('sea', 0.35 if self.time != 'storm' else 0.6)]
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
        _boat(ctx, bscale, t, lamp, level, crew)
        ctx.restore()
        _sea(ctx, t, horizon, rows, amp0, pal, boat_row, rows)
        if self.time == 'storm':
            ctx.set_source_rgba(0.75, 0.82, 0.95, 0.35); ctx.set_line_width(2.5)
            for (x, y, s) in RAIN:
                yy = (y + t * 1500 * s) % (H + 200) - 100
                xx = (x - t * 380 * s) % (W + 600) - 300
                ctx.move_to(xx, yy); ctx.line_to(xx - 14, yy + 56)
            ctx.stroke()
        ctx.restore()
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

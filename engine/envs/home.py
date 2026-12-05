"""Inside a small family house: plaster wall with cracks and stains, plank wainscot, a window with a
swaying tree and drifting clouds, fluttering curtains, a light shaft with floating dust, terracotta
floor tiles, a shelf with clay pots, a framed picture, a table with cups and a flickering candle.
Characters stand on the floor (foot line y=1380).
Scene keys: time (day|evening), shot (wide|close), wall (hex colour, for different houses), zoom,
actors, table (true/false, default true)."""
import math, random, cairo
from ..core import W, H, TAU, hexc, OUT, ease, lerp
from ..rig import Actor, draw_person, resolve_spec, resolve_time
from ..fit import fit_actors

random.seed(11)
CRACKS = [[(random.uniform(-40, 40), random.uniform(0, 1)) for _ in range(5)] for _ in range(6)]
CRACK_POS = [(random.uniform(60, W - 60), random.uniform(260, 900)) for _ in range(6)]
STAINS = [(random.uniform(0, W), random.uniform(200, 1000), random.uniform(40, 120)) for _ in range(10)]
DUST = [(random.uniform(0, 1), random.uniform(0, 1), random.uniform(1.5, 3.5), random.uniform(0, TAU)) for _ in range(46)]
GRAIN = [(random.uniform(0, 1), random.uniform(-0.4, 0.4)) for _ in range(40)]
FOOT_Y = 1380
WAIN_Y = 1040          # top of the plank wainscot
FLOOR_Y = 1250         # where the wall meets the floor
TABLE = (250, 470)     # table, x relative to the centre (solid)


class Home:
    def __init__(self, scene, dur):
        self.s, self.dur = dict(scene), dur
        if self.s.get('plane'):
            segs = scene.get('_segs', [])
            self.s['plane'] = [resolve_time(self.s['plane'][0], segs), resolve_time(self.s['plane'][1], segs, end=True)]
        self.time = scene.get('time', 'day')
        self.wall = scene.get('wall', '#d9c3a0')
        self.table = scene.get('table', True)
        self.actors = [Actor(resolve_spec(a, scene.get('_segs', []))) for a in scene.get('actors', [])]
        blocked = [TABLE] if self.table else []
        self.notes = fit_actors(self.actors, dur, area=(-430, 430), blocked=blocked)
        z = scene.get('zoom', [1.0, 1.06])
        k = 1.22 if scene.get('shot') == 'close' else 1.0
        self.z0, self.z1 = z[0] * k, z[1] * k

    def ambience(self):
        return [('room', 0.25)]

    # ---- pieces ----
    def _window(self, ctx, t, x0, y0, w, h):
        day = self.time == 'day'
        g = cairo.LinearGradient(0, y0, 0, y0 + h)
        if day:
            g.add_color_stop_rgba(0, *hexc('#6fb4e0')); g.add_color_stop_rgba(1, *hexc('#d4ecf5'))
        else:
            g.add_color_stop_rgba(0, *hexc('#2b2d5c')); g.add_color_stop_rgba(1, *hexc('#e08a5c'))
        ctx.rectangle(x0, y0, w, h); ctx.set_source(g); ctx.fill()
        ctx.save(); ctx.rectangle(x0, y0, w, h); ctx.clip()
        # drifting clouds
        for i in range(3):
            cx = x0 + ((i * 140 + t * 12) % (w + 200)) - 100
            cy = y0 + 50 + i * 38
            ctx.set_source_rgba(1, 1, 1, 0.75 if day else 0.25)
            for dx, r in ((-20, 18), (0, 24), (22, 17)):
                ctx.arc(cx + dx, cy, r, 0, TAU); ctx.fill()
        pl = self.s.get('plane')
        if pl:  # an airliner crossing the window sky between t0 and t1
            t0, t1 = pl
            k = (t - t0) / max(0.1, t1 - t0)
            if 0 <= k <= 1:
                px = x0 - 120 + (w + 240) * k; py = y0 + 120 - 50 * k
                ctx.save(); ctx.translate(px, py); ctx.rotate(-0.12); ctx.scale(1.1, 1.1)
                ctx.set_source_rgba(1, 1, 1, 0.6); ctx.set_line_width(5)
                ctx.move_to(-60, 2); ctx.line_to(-60 - 260 * min(1, k * 3), 2); ctx.stroke()  # contrail
                ctx.new_path(); ctx.move_to(-60, -8); ctx.curve_to(0, -14, 50, -12, 64, 0); ctx.curve_to(50, 10, 0, 10, -60, 8); ctx.close_path()
                ctx.set_source_rgba(*hexc('#eef0f2')); ctx.fill_preserve(); ctx.set_source_rgba(*OUT); ctx.set_line_width(3); ctx.stroke()
                ctx.new_path(); ctx.move_to(-8, 0); ctx.line_to(-30, 34); ctx.line_to(-16, 34); ctx.line_to(14, 2); ctx.close_path()
                ctx.set_source_rgba(*hexc('#c9d0d8')); ctx.fill_preserve(); ctx.set_source_rgba(*OUT); ctx.stroke()
                ctx.new_path(); ctx.move_to(-50, -6); ctx.line_to(-64, -30); ctx.line_to(-52, -30); ctx.line_to(-38, -6); ctx.close_path()
                ctx.set_source_rgba(*hexc('#3b6fb3')); ctx.fill_preserve(); ctx.set_source_rgba(*OUT); ctx.stroke()
                for i in range(5):
                    ctx.arc(-30 + i * 14, -3, 2.5, 0, TAU); ctx.set_source_rgba(*OUT); ctx.fill()
                ctx.restore()
        # hills
        ctx.new_path(); ctx.move_to(x0, y0 + h * 0.72)
        ctx.curve_to(x0 + w * 0.3, y0 + h * 0.55, x0 + w * 0.6, y0 + h * 0.8, x0 + w, y0 + h * 0.62)
        ctx.line_to(x0 + w, y0 + h); ctx.line_to(x0, y0 + h); ctx.close_path()
        ctx.set_source_rgba(*hexc('#5f8f4f' if day else '#3c4a4a')); ctx.fill_preserve()
        ctx.set_source_rgba(*OUT); ctx.set_line_width(3); ctx.stroke()
        # tree (or cactus for the 'dry' view) swaying outside
        if self.s.get('view') == 'dry':
            self._cactus(ctx, t, x0, y0, w, h)
        else:
            sway = 6 * math.sin(t * 1.1)
            tx, ty = x0 + w * 0.72, y0 + h
            ctx.set_source_rgba(*hexc('#6b4a2a')); ctx.set_line_width(14)
            ctx.move_to(tx, ty); ctx.curve_to(tx, ty - 80, tx + sway, ty - 140, tx + sway, ty - 170); ctx.stroke()
            for i, (dx, dy, r) in enumerate(((-30, -180, 46), (24, -200, 50), (0, -235, 44))):
                ctx.arc(tx + sway * 1.3 + dx, ty + dy, r, 0, TAU)
                ctx.set_source_rgba(*hexc('#4f8a45' if day else '#34503c')); ctx.fill_preserve()
                ctx.set_source_rgba(*OUT); ctx.set_line_width(3); ctx.stroke()
        ctx.restore()
        # frame + cross bars
        ctx.set_source_rgba(*hexc('#8a6440')); ctx.set_line_width(16)
        ctx.rectangle(x0, y0, w, h); ctx.stroke()
        ctx.set_line_width(10); ctx.move_to(x0 + w / 2, y0); ctx.line_to(x0 + w / 2, y0 + h)
        ctx.move_to(x0, y0 + h / 2); ctx.line_to(x0 + w, y0 + h / 2); ctx.stroke()
        ctx.set_source_rgba(*OUT); ctx.set_line_width(4)
        ctx.rectangle(x0 - 8, y0 - 8, w + 16, h + 16); ctx.stroke()
        ctx.rectangle(x0 + 8, y0 + 8, w - 16, h - 16); ctx.stroke()
        # sill
        ctx.rectangle(x0 - 30, y0 + h + 8, w + 60, 22); ctx.set_source_rgba(*hexc('#9a7148')); ctx.fill_preserve()
        ctx.set_source_rgba(*OUT); ctx.stroke()
        # curtains, fluttering
        for side in (-1, 1):
            bx = x0 - 20 if side < 0 else x0 + w + 20
            ctx.new_path(); ctx.move_to(bx, y0 - 30)
            ctx.line_to(bx + side * -70, y0 - 30)
            for k in range(9):
                yy = y0 - 30 + (h + 60) * k / 8
                f = 10 * math.sin(t * 2.2 + k * 0.9) * (k / 8)
                ctx.line_to(bx + side * -(60 - 26 * (k / 8)) + f, yy)
            ctx.line_to(bx, y0 + h + 30); ctx.close_path()
            ctx.set_source_rgba(*hexc(self.s.get('curtain', '#c9443a' if day else '#9a3a34'))); ctx.fill_preserve()
            ctx.set_source_rgba(*OUT); ctx.set_line_width(4); ctx.stroke()
            ctx.set_line_width(2)
            for k in range(3):
                xx = bx + side * -(14 + 16 * k)
                ctx.move_to(xx, y0 - 20); ctx.line_to(xx + 4 * math.sin(t * 2 + k), y0 + h + 20); ctx.stroke()
        ctx.set_source_rgba(*hexc('#5a4a3c')); ctx.set_line_width(8)
        ctx.move_to(x0 - 110, y0 - 34); ctx.line_to(x0 + w + 110, y0 - 34); ctx.stroke()

    def _cactus(self, ctx, t, x0, y0, w, h):
        cx, base = x0 + w * 0.7, y0 + h
        sw = 2 * math.sin(t * 0.9)
        for (dx, hh, wd) in ((0, 200, 34), (-70, 110, 24)):
            ctx.new_path(); ctx.move_to(cx + dx - wd, base); ctx.line_to(cx + dx - wd, base - hh)
            ctx.arc(cx + dx + sw, base - hh, wd, math.pi, 0); ctx.line_to(cx + dx + wd, base); ctx.close_path()
            ctx.set_source_rgba(*hexc('#5c8a52')); ctx.fill_preserve(); ctx.set_source_rgba(*OUT); ctx.set_line_width(3.5); ctx.stroke()
            ctx.set_line_width(2)
            for q in (-0.4, 0.4):
                ctx.move_to(cx + dx + q * wd, base - 10); ctx.line_to(cx + dx + q * wd + sw, base - hh); ctx.stroke()
        # arm
        ctx.new_path(); ctx.move_to(cx + 30, base - 110); ctx.line_to(cx + 70, base - 110); ctx.line_to(cx + 70 + sw, base - 160)
        ctx.set_source_rgba(*hexc('#5c8a52')); ctx.set_line_width(26); ctx.stroke()
        # adobe village roofs
        for i in range(3):
            rx = x0 + 30 + i * 90
            ctx.rectangle(rx, base - 60 - 10 * i, 70, 60 + 10 * i); ctx.set_source_rgba(*hexc('#c98a5a')); ctx.fill_preserve()
            ctx.set_source_rgba(*OUT); ctx.set_line_width(3); ctx.stroke()
            ctx.rectangle(rx + 24, base - 40 - 10 * i, 18, 22); ctx.set_source_rgba(*hexc('#5a3a2a')); ctx.fill()

    def _shelf_and_picture(self, ctx, t):
        # shelf with clay pots (right)
        ctx.rectangle(700, 560, 300, 16); ctx.set_source_rgba(*hexc('#8a6440')); ctx.fill_preserve()
        ctx.set_source_rgba(*OUT); ctx.set_line_width(4); ctx.stroke()
        for i, (x, h, c) in enumerate(((740, 70, '#b5653a'), (820, 52, '#c98a4a'), (900, 84, '#9a5a3a'), (965, 44, '#d4a060'))):
            ctx.new_path(); ctx.move_to(x - 20, 560); ctx.curve_to(x - 34, 560 - h * 0.5, x - 22, 560 - h, x - 10, 560 - h)
            ctx.line_to(x + 10, 560 - h); ctx.curve_to(x + 22, 560 - h, x + 34, 560 - h * 0.5, x + 20, 560); ctx.close_path()
            ctx.set_source_rgba(*hexc(c)); ctx.fill_preserve(); ctx.set_source_rgba(*OUT); ctx.set_line_width(3.5); ctx.stroke()
            ctx.move_to(x - 22, 560 - h * 0.4); ctx.line_to(x + 22, 560 - h * 0.4); ctx.set_line_width(2); ctx.stroke()
        if self.s.get('picture', True) is False:
            # a painted clay plate hanging on the wall instead of the sea picture
            ctx.save(); ctx.translate(150, 470)
            ctx.arc(0, 0, 62, 0, TAU); ctx.set_source_rgba(*hexc('#e8d8b8')); ctx.fill_preserve()
            ctx.set_source_rgba(*OUT); ctx.set_line_width(4); ctx.stroke()
            ctx.arc(0, 0, 44, 0, TAU); ctx.set_source_rgba(*hexc('#3f7a9a')); ctx.set_line_width(6); ctx.stroke()
            for i in range(8):
                a = i * TAU / 8 + 0.2 * math.sin(t * 0.3)
                ctx.arc(28 * math.cos(a), 28 * math.sin(a), 6, 0, TAU); ctx.set_source_rgba(*hexc('#c9443a')); ctx.fill()
            ctx.arc(0, 0, 12, 0, TAU); ctx.set_source_rgba(*hexc('#e0a23b')); ctx.fill()
            ctx.restore()
            return
        # framed picture of the sea (left)
        ctx.save(); ctx.translate(150, 470); ctx.rotate(math.radians(-2))
        ctx.rectangle(-70, -60, 140, 110); ctx.set_source_rgba(*hexc('#7fb8e0')); ctx.fill()
        ctx.new_path(); ctx.move_to(-70, 10); ctx.curve_to(-30, 0, 20, 20, 70, 6); ctx.line_to(70, 50); ctx.line_to(-70, 50); ctx.close_path()
        ctx.set_source_rgba(*hexc('#2f86bf')); ctx.fill()
        ctx.set_source_rgba(*hexc('#7a5634')); ctx.set_line_width(14); ctx.rectangle(-70, -60, 140, 110); ctx.stroke()
        ctx.set_source_rgba(*OUT); ctx.set_line_width(4); ctx.rectangle(-78, -68, 156, 126); ctx.stroke()
        ctx.restore()
        ctx.set_source_rgba(*OUT); ctx.set_line_width(2)
        ctx.move_to(150, 400); ctx.line_to(110, 412); ctx.move_to(150, 400); ctx.line_to(190, 410); ctx.stroke()

    def _table(self, ctx, t):
        cx = W / 2 + (TABLE[0] + TABLE[1]) / 2
        top = FOOT_Y - 150
        half = (TABLE[1] - TABLE[0]) / 2
        ctx.set_source_rgba(*hexc('#7a5634'))
        for lx in (cx - half + 20, cx + half - 34):
            ctx.rectangle(lx, top + 20, 14, 150 - 20); ctx.fill_preserve(); ctx.set_source_rgba(*OUT); ctx.set_line_width(4); ctx.stroke()
            ctx.set_source_rgba(*hexc('#7a5634'))
        ctx.rectangle(cx - half, top, half * 2, 24); ctx.set_source_rgba(*hexc('#9a7148')); ctx.fill_preserve()
        ctx.set_source_rgba(*OUT); ctx.set_line_width(4.5); ctx.stroke()
        ctx.set_line_width(1.5); ctx.set_source_rgba(0.3, 0.2, 0.1, 0.5)
        for k in range(4):
            ctx.move_to(cx - half + 10, top + 6 + k * 4); ctx.line_to(cx + half - 10, top + 6 + k * 4 + math.sin(k) * 2); ctx.stroke()
        # two cups and a candle
        for dx in (-60, 10):
            ctx.new_path(); ctx.move_to(cx + dx - 14, top); ctx.line_to(cx + dx - 12, top - 30); ctx.line_to(cx + dx + 12, top - 30)
            ctx.line_to(cx + dx + 14, top); ctx.close_path(); ctx.set_source_rgba(*hexc('#eef0f2')); ctx.fill_preserve()
            ctx.set_source_rgba(*OUT); ctx.set_line_width(3.5); ctx.stroke()
            ctx.set_source_rgba(1, 1, 1, 0.5); ctx.set_line_width(3)  # steam
            ctx.move_to(cx + dx, top - 36); ctx.curve_to(cx + dx - 8, top - 50, cx + dx + 8 + 4 * math.sin(t * 2 + dx), top - 62, cx + dx, top - 78); ctx.stroke()
        kx = cx + 70
        ctx.rectangle(kx - 9, top - 46, 18, 46); ctx.set_source_rgba(*hexc('#f3efe6')); ctx.fill_preserve()
        ctx.set_source_rgba(*OUT); ctx.set_line_width(3); ctx.stroke()
        fl = 1 + 0.12 * math.sin(t * 13) + 0.08 * math.sin(t * 7.3)
        g = cairo.RadialGradient(kx, top - 60, 4, kx, top - 60, 120 * fl)
        g.add_color_stop_rgba(0, 1, 0.85, 0.5, 0.45 if self.time != 'day' else 0.2); g.add_color_stop_rgba(1, 1, 0.85, 0.5, 0)
        ctx.set_source(g); ctx.arc(kx, top - 60, 120 * fl, 0, TAU); ctx.fill()
        ctx.save(); ctx.translate(kx, top - 50); ctx.scale(1, fl)
        ctx.new_path(); ctx.move_to(0, 0); ctx.curve_to(-9, -8, -4, -20, 0, -26); ctx.curve_to(4, -20, 9, -8, 0, 0)
        ctx.set_source_rgba(1, 0.75, 0.3, 1); ctx.fill_preserve(); ctx.set_source_rgba(*OUT); ctx.set_line_width(2); ctx.stroke()
        ctx.restore()

    def draw(self, ctx, t):
        day = self.time == 'day'
        z = lerp(self.z0, self.z1, ease(t / self.dur))
        ctx.save()
        ctx.translate(W / 2, H * 0.6); ctx.scale(z, z); ctx.translate(-W / 2, -H * 0.6)
        # wall
        g = cairo.LinearGradient(0, 0, 0, WAIN_Y)
        base = hexc(self.wall)
        dark = tuple(c * (0.78 if day else 0.55) for c in base[:3])
        g.add_color_stop_rgba(0, *dark, 1); g.add_color_stop_rgba(1, *(c * (1.0 if day else 0.75) for c in base[:3]), 1)
        ctx.set_source(g); ctx.rectangle(-300, -300, W + 600, WAIN_Y + 300); ctx.fill()
        for (x, y, r) in STAINS:
            rg = cairo.RadialGradient(x, y, 0, x, y, r)
            rg.add_color_stop_rgba(0, 0.35, 0.25, 0.15, 0.10); rg.add_color_stop_rgba(1, 0.35, 0.25, 0.15, 0)
            ctx.set_source(rg); ctx.arc(x, y, r, 0, TAU); ctx.fill()
        ctx.set_source_rgba(0.25, 0.18, 0.12, 0.55); ctx.set_line_width(2.2)
        for (px, py), cr in zip(CRACK_POS, CRACKS):
            ctx.move_to(px, py)
            for (dx, k) in cr:
                px += dx; py += 14 + 18 * k; ctx.line_to(px, py)
            ctx.stroke()
        self._window(ctx, t, 330, 330, 360, 400)
        self._shelf_and_picture(ctx, t)
        # wainscot planks
        ctx.rectangle(-300, WAIN_Y, W + 600, FLOOR_Y - WAIN_Y)
        ctx.set_source_rgba(*hexc('#8a6440' if day else '#6b4a30')); ctx.fill_preserve()
        ctx.set_source_rgba(*OUT); ctx.set_line_width(4.5); ctx.stroke()
        ctx.set_line_width(3)
        for i in range(-2, 16):
            x = i * 80
            ctx.move_to(x, WAIN_Y); ctx.line_to(x, FLOOR_Y); ctx.stroke()
        ctx.set_source_rgba(0.2, 0.12, 0.06, 0.35); ctx.set_line_width(1.5)
        for (k, d) in GRAIN:
            x = k * W
            ctx.move_to(x, WAIN_Y + 20); ctx.curve_to(x + d * 30, WAIN_Y + 80, x - d * 30, FLOOR_Y - 80, x + d * 10, FLOOR_Y - 10); ctx.stroke()
        ctx.rectangle(-300, WAIN_Y - 14, W + 600, 16); ctx.set_source_rgba(*hexc('#a47a4e')); ctx.fill_preserve()
        ctx.set_source_rgba(*OUT); ctx.set_line_width(4); ctx.stroke()
        # floor tiles in perspective
        g = cairo.LinearGradient(0, FLOOR_Y, 0, H)
        g.add_color_stop_rgba(0, *hexc('#b8673f' if day else '#8a4e34')); g.add_color_stop_rgba(1, *hexc('#8e4a2e' if day else '#5e3424'))
        ctx.rectangle(-300, FLOOR_Y, W + 600, H - FLOOR_Y + 300); ctx.set_source(g); ctx.fill()
        ctx.set_source_rgba(*OUT); ctx.set_line_width(4); ctx.move_to(-300, FLOOR_Y); ctx.line_to(W + 300, FLOOR_Y); ctx.stroke()
        ctx.set_source_rgba(0.2, 0.08, 0.04, 0.5); ctx.set_line_width(2.5)
        vx, vy = W / 2, FLOOR_Y - 900
        for i in range(-8, 9):
            bx = W / 2 + i * 150
            k = (FLOOR_Y - vy) / (H + 300 - vy)
            ctx.move_to(vx + (bx - vx) * k, FLOOR_Y); ctx.line_to(bx, H + 300); ctx.stroke()
        y, step = FLOOR_Y, 28
        while y < H + 300:
            ctx.move_to(-300, y); ctx.line_to(W + 300, y); ctx.stroke()
            y += step; step *= 1.35
        # light shaft from the window with floating dust
        a = (0.16 if day else 0.07) * (1 + 0.1 * math.sin(t * 0.8))
        ctx.new_path(); ctx.move_to(330, 330); ctx.line_to(690, 330); ctx.line_to(820, 1500); ctx.line_to(360, 1500); ctx.close_path()
        ctx.set_source_rgba(1, 0.93, 0.7, a); ctx.fill()
        for (u, v, r, ph) in DUST:
            k = (v + t * 0.025) % 1.0
            yy = 340 + k * 1100
            xx = 340 + (u * 340) + (yy - 340) * 0.1 + 10 * math.sin(t * 0.9 + ph)
            ctx.arc(xx, yy, r, 0, TAU); ctx.set_source_rgba(1, 0.95, 0.8, 0.55 * math.sin(math.pi * k)); ctx.fill()
        if self.table:
            self._table(ctx, t)
        for a_ in self.actors:
            x, pose = a_.state(t)
            # soft contact shadow
            ctx.save(); ctx.translate(W / 2 + x, FOOT_Y + 2); ctx.scale(1, 0.18)
            ctx.arc(0, 0, 60 * a_.scale, 0, TAU); ctx.set_source_rgba(0, 0, 0, 0.18); ctx.fill(); ctx.restore()
            draw_person(ctx, W / 2 + x, FOOT_Y, pose, a_.who, a_.flip, a_.scale)
        ctx.restore()
        if not day:  # warm evening vignette
            g = cairo.RadialGradient(W * 0.7, FOOT_Y - 200, 100, W * 0.5, H * 0.5, H * 0.8)
            g.add_color_stop_rgba(0, 1, 0.7, 0.4, 0.08); g.add_color_stop_rgba(1, 0.05, 0.03, 0.02, 0.35)
            ctx.set_source(g); ctx.paint()

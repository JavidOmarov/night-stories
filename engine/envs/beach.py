"""Tropical beach: sky, sea with waves washing in, wet/dry sand with texture, swaying palms.
Characters stand on the sand (foot line y=1380). Scene keys: time (day|dusk), zoom, actors,
props (drawn on the sand, same kinds as sea._prop), boat_far (tiny boat on the horizon)."""
import math, random, cairo
from ..core import W, H, TAU, hexc, OUT, ease, lerp
from ..rig import Actor, draw_person, resolve_spec
from ..fit import fit_actors
from .sea import _prop, wave_y

random.seed(5)
GRAIN = [(random.uniform(-100, W + 100), random.uniform(0, 1), random.uniform(1.2, 3.2)) for _ in range(420)]
SHELLS = [(random.uniform(60, W - 60), random.uniform(0.2, 0.9)) for _ in range(9)]
PAL = {
    'day': dict(sky=('#4ea6df', '#d6eef8'), sea=('#2f86bf', '#5bb3d6'), sand=('#f0d9a0', '#e2c27f'), wet='#c9a86a', sun=(1, 0.97, 0.75)),
    'dusk': dict(sky=('#2b2d5c', '#f2905e'), sea=('#4d4f88', '#6a6aa0'), sand=('#d9b98a', '#b8946a'), wet='#9a7a58', sun=(1, 0.7, 0.4)),
}
FOOT_Y = 1380


class Beach:
    def __init__(self, scene, dur):
        self.s, self.dur = scene, dur
        self.pal = PAL[scene.get('time', 'day')]
        self.actors = [Actor(resolve_spec(a, scene.get('_segs', []))) for a in scene.get('actors', [])]
        self.notes = fit_actors(self.actors, dur, area=(-430, 430))
        z = scene.get('zoom', [1.0, 1.06])
        k = 1.6 if scene.get('shot') == 'close' else 1.0  # close: tighter on the characters
        self.z0, self.z1 = z[0] * k, z[1] * k
        # zoom centre: the characters' middle in close shots (feet stay above the captions)
        self.cy = 1250 if scene.get('shot') == 'close' else H * 0.55

    def ambience(self):
        return [('sea', 0.3)]

    def _palm(self, ctx, x, y, h, t, ph, lean):
        sway = 5 * math.sin(t * 1.2 + ph)
        ctx.set_source_rgba(*hexc('#7a5a3a')); ctx.set_line_width(22)
        tx, ty = x + lean + sway, y - h
        ctx.move_to(x, y); ctx.curve_to(x + lean * 0.2, y - h * 0.5, tx - 10, ty + 60, tx, ty); ctx.stroke()
        ctx.set_source_rgba(*OUT); ctx.set_line_width(3)
        for i in range(9):  # trunk rings
            k = i / 9
            px = x + (tx - x) * k; py = y + (ty - y) * k
            ctx.move_to(px - 11, py); ctx.line_to(px + 11, py - 4); ctx.stroke()
        for a in range(7):
            ang = -2.9 + a * 0.5 + 0.06 * math.sin(t * 1.8 + a + ph)
            ctx.save(); ctx.translate(tx, ty); ctx.rotate(ang)
            ctx.new_path(); ctx.move_to(0, 0); ctx.curve_to(70, -40, 150, -30, 200, 30); ctx.curve_to(140, 4, 70, 8, 0, 0)
            ctx.set_source_rgba(*hexc('#3f7a3f')); ctx.fill_preserve(); ctx.set_source_rgba(*OUT); ctx.set_line_width(4); ctx.stroke()
            ctx.set_line_width(2); ctx.move_to(10, 0); ctx.curve_to(70, -22, 140, -14, 190, 26); ctx.stroke()
            ctx.restore()
        for cx in (-14, 10, 0):
            ctx.arc(tx + cx, ty + 14, 13, 0, TAU); ctx.set_source_rgba(*hexc('#6b4a2a')); ctx.fill_preserve()
            ctx.set_source_rgba(*OUT); ctx.set_line_width(3); ctx.stroke()

    def draw(self, ctx, t):
        pal = self.pal
        horizon = 860
        z = lerp(self.z0, self.z1, ease(t / self.dur))
        ctx.save()
        ctx.translate(W / 2, self.cy); ctx.scale(z, z); ctx.translate(-W / 2, -self.cy)
        g = cairo.LinearGradient(0, 0, 0, horizon)
        g.add_color_stop_rgba(0, *hexc(pal['sky'][0])); g.add_color_stop_rgba(1, *hexc(pal['sky'][1]))
        ctx.set_source(g); ctx.rectangle(-300, -300, W + 600, horizon + 300); ctx.fill()
        sx, sy = (800, 300) if self.s.get('time', 'day') == 'day' else (760, horizon - 50)
        rg = cairo.RadialGradient(sx, sy, 50, sx, sy, 260)
        rg.add_color_stop_rgba(0, *pal['sun'], 0.5); rg.add_color_stop_rgba(1, *pal['sun'], 0)
        ctx.set_source(rg); ctx.arc(sx, sy, 260, 0, TAU); ctx.fill()
        ctx.arc(sx, sy, 78, 0, TAU); ctx.set_source_rgba(*pal['sun'], 1); ctx.fill()
        # sea
        g = cairo.LinearGradient(0, horizon, 0, 1180)
        g.add_color_stop_rgba(0, *hexc(pal['sea'][0])); g.add_color_stop_rgba(1, *hexc(pal['sea'][1]))
        ctx.set_source(g); ctx.rectangle(-300, horizon, W + 600, 400); ctx.fill()
        for i in range(6):
            y0 = horizon + 14 + i * i * 9
            ctx.new_path(); x = -300; ctx.move_to(x, y0)
            while x <= W + 300:
                ctx.line_to(x, y0 + (3 + i * 1.5) * math.sin(x / (80 + i * 30) - t * (1 + i * 0.3) + i)); x += 12
            ctx.set_source_rgba(1, 1, 1, 0.35 + 0.08 * i); ctx.set_line_width(2 + i * 0.5); ctx.stroke()
        if self.s.get('boat_far'):
            bx = self.s.get('boat_far_x', 250) - 6 * t
            ctx.save(); ctx.translate(bx, horizon + 8); ctx.rotate(math.radians(2 * math.sin(t)))
            ctx.new_path(); ctx.move_to(-46, -10); ctx.line_to(46, -14); ctx.line_to(34, 8); ctx.line_to(-38, 8); ctx.close_path()
            ctx.set_source_rgba(*hexc('#d8443a')); ctx.fill_preserve(); ctx.set_source_rgba(*OUT); ctx.set_line_width(3); ctx.stroke()
            ctx.rectangle(-36, -26, 22, 14); ctx.set_source_rgba(*hexc('#eef0f2')); ctx.fill_preserve(); ctx.set_source_rgba(*OUT); ctx.stroke()
            ctx.restore()
        sh = self.s.get('ship_far')
        if sh:  # a ship on the horizon (e.g. the one that takes him to hospital)
            sx = sh.get('x', 700) - sh.get('speed', 8) * t
            ctx.save(); ctx.translate(sx, horizon + 4); ctx.scale(sh.get('scale', 0.45), sh.get('scale', 0.45))
            ctx.new_path(); ctx.move_to(-260, -40); ctx.line_to(240, -40); ctx.line_to(210, 0); ctx.line_to(-235, 0); ctx.close_path()
            ctx.set_source_rgba(*hexc('#2c3a4f')); ctx.fill_preserve(); ctx.set_source_rgba(*OUT); ctx.set_line_width(5); ctx.stroke()
            ctx.rectangle(-180, -110, 200, 70); ctx.set_source_rgba(*hexc('#eef0f2')); ctx.fill_preserve(); ctx.set_source_rgba(*OUT); ctx.stroke()
            for i in range(5):
                ctx.rectangle(-165 + i * 38, -95, 24, 20); ctx.set_source_rgba(*hexc('#7fb8e0')); ctx.fill_preserve(); ctx.set_source_rgba(*OUT); ctx.set_line_width(3); ctx.stroke()
            ctx.rectangle(60, -150, 40, 110); ctx.set_source_rgba(*hexc('#c9443a')); ctx.fill_preserve(); ctx.set_source_rgba(*OUT); ctx.set_line_width(5); ctx.stroke()
            ctx.set_source_rgba(1, 1, 1, 0.5); ctx.set_line_width(10); ctx.move_to(80, -155)
            ctx.curve_to(70, -190 - 10 * math.sin(t), 110, -210, 100 + 20 * math.sin(t * 0.5), -250); ctx.stroke()
            ctx.restore()
        # wash: wet sand + foam line moving in and out
        wash = 1180 + 40 * math.sin(t * 0.9)
        ctx.new_path(); ctx.move_to(-300, wash); x = -300
        while x <= W + 300:
            ctx.line_to(x, wash + 10 * math.sin(x / 70 + t * 1.5)); x += 12
        ctx.line_to(W + 300, H + 300); ctx.line_to(-300, H + 300); ctx.close_path()
        ctx.set_source_rgba(*hexc(pal['wet'])); ctx.fill()
        ctx.new_path(); x = -300; ctx.move_to(x, wash)
        while x <= W + 300:
            ctx.line_to(x, wash + 10 * math.sin(x / 70 + t * 1.5)); x += 12
        ctx.set_source_rgba(1, 1, 1, 0.85); ctx.set_line_width(7); ctx.stroke()
        # dry sand
        dry = 1250
        g = cairo.LinearGradient(0, dry, 0, H)
        g.add_color_stop_rgba(0, *hexc(pal['sand'][0])); g.add_color_stop_rgba(1, *hexc(pal['sand'][1]))
        ctx.new_path(); ctx.move_to(-300, dry); ctx.curve_to(300, dry - 30, 700, dry + 20, W + 300, dry - 10)
        ctx.line_to(W + 300, H + 300); ctx.line_to(-300, H + 300); ctx.close_path()
        ctx.set_source(g); ctx.fill_preserve(); ctx.set_source_rgba(*OUT); ctx.set_line_width(4); ctx.stroke()
        for (x, k, r) in GRAIN:
            ctx.arc(x, dry + 20 + k * (H - dry), r, 0, TAU); ctx.set_source_rgba(0.4, 0.3, 0.15, 0.18); ctx.fill()
        for (x, k) in SHELLS:
            y = dry + 60 + k * 400
            ctx.save(); ctx.translate(x, y); ctx.scale(1, 0.7); ctx.arc(0, 0, 10, math.pi, 0); ctx.restore()
            ctx.set_source_rgba(*hexc('#f6efe2')); ctx.fill_preserve(); ctx.set_source_rgba(*OUT); ctx.set_line_width(2.5); ctx.stroke()
        # palms framing the shot
        self._palm(ctx, -70, 1500, 700, t, 0.0, 100)
        self._palm(ctx, W + 30, 1460, 700, t, 1.7, -110)
        # props + actors on the sand
        for p in self.s.get('props', []):
            ctx.save(); ctx.translate(W / 2, FOOT_Y + 132); _prop(ctx, p, t); ctx.restore()
        for a in self.actors:
            x, pose = a.state(t)
            draw_person(ctx, W / 2 + x, FOOT_Y, pose, a.who, a.flip, a.scale)
        ctx.restore()

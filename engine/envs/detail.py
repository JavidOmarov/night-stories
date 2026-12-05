"""Detail cutaway: a big close-up of one object on a surface (deck, table, floor, sand, rock, snow).

Used through a scene's "cuts" list: while a cut is active, this shot replaces the scene's main shot.
spec keys: surface, bg, prop (kind), fill [0..1 from..to over the cut], level, rain, label, text, zoom.
"""
import math, random, cairo
from ..core import W, H, TAU, hexc, OUT, ease, lerp, font, YEL
from .sea import _prop

BG = {
    'sea_day': ('#7cc0e8', '#3f8fc6'),
    'sea_overcast': ('#8b98a6', '#3d5a73'),
    'sea_night': ('#1a2742', '#070b16'),
    'storm': ('#2a3346', '#0a0e18'),
    'cave': ('#2b2622', '#0f0d0c'),
    'snow': ('#c9d6e2', '#8fa3b5'),
    'jungle': ('#3f6b45', '#1d3522'),
    'desert': ('#f0c98c', '#c98f52'),
    'indoor': ('#3a3530', '#1c1916'),
    'beach': ('#6fb4e0', '#2f86bf'),
}
SURF = {
    'deck': ('#eef0f2', '#c9ced6', None),
    'wood': ('#a8774c', '#7d5434', 'planks'),
    'table': ('#a8774c', '#7d5434', 'planks'),
    'floor': ('#6b5a4a', '#4a3d32', 'planks'),
    'sand': ('#e6c58f', '#c9a46a', 'grain'),
    'rock': ('#77706a', '#4d4844', 'cracks'),
    'snow': ('#f4f8fb', '#cfdbe6', 'grain'),
    'metal': ('#8a96a8', '#5b6575', 'rivets'),
}
random.seed(11)
DROPS = [(random.uniform(0, W), random.uniform(0, H), random.uniform(0.8, 1.3)) for _ in range(120)]
GRAIN = [(random.uniform(0, W), random.uniform(0, 1), random.uniform(1, 3)) for _ in range(260)]


class Detail:
    def __init__(self, spec, dur):
        self.s = spec
        self.dur = dur

    def draw(self, ctx, t):
        s = self.s
        horizon = 980
        z = lerp(*(s.get('zoom', [1.0, 1.07])), ease(t / max(0.1, self.dur)))
        ctx.save()
        ctx.translate(W / 2, H * 0.55); ctx.scale(z, z); ctx.translate(-W / 2, -H * 0.55)
        top, bot = BG.get(s.get('bg', 'sea_day'))
        g = cairo.LinearGradient(0, 0, 0, horizon)
        g.add_color_stop_rgba(0, *hexc(top)); g.add_color_stop_rgba(1, *hexc(bot))
        ctx.set_source(g); ctx.rectangle(-300, -300, W + 600, horizon + 300); ctx.fill()
        bgk = s.get('bg', 'sea_day')
        if bgk.startswith('sea') or bgk in ('storm', 'beach'):
            # distant sea behind the rail: animated wave lines
            sea_top = 640
            ctx.set_source_rgba(*hexc(bot)); ctx.rectangle(-300, sea_top, W + 600, horizon - sea_top); ctx.fill()
            for i in range(6):
                y0 = sea_top + 10 + i * 58
                ctx.new_path(); x = -300
                ctx.move_to(x, y0)
                while x <= W + 300:
                    ctx.line_to(x, y0 + (6 + i * 2) * math.sin(x / (90 + i * 30) - t * (1 + i * 0.2) + i))
                    x += 12
                ctx.set_source_rgba(1, 1, 1, 0.25 + 0.05 * i); ctx.set_line_width(2 + i * 0.6); ctx.stroke()
            # boat rail in the foreground edge (not on a beach)
            if bgk != 'beach':
                ctx.set_source_rgba(*hexc('#d8443a')); ctx.rectangle(-300, horizon - 44, W + 600, 44); ctx.fill()
                ctx.set_source_rgba(*hexc('#f3efe6')); ctx.rectangle(-300, horizon - 58, W + 600, 16); ctx.fill()
            else:  # surf line where the sea meets the sand
                ctx.new_path(); x = -300; ctx.move_to(x, horizon - 6)
                while x <= W + 300:
                    ctx.line_to(x, horizon - 6 + 6 * math.sin(x / 60 + t * 1.6)); x += 12
                ctx.set_source_rgba(1, 1, 1, 0.9); ctx.set_line_width(8); ctx.stroke()
        else:
            for i in range(5):
                y = 300 + i * 150 + 20 * math.sin(t * 0.8 + i)
                ctx.set_source_rgba(1, 1, 1, 0.04)
                ctx.rectangle(-300, y, W + 600, 40 + 10 * math.sin(t + i)); ctx.fill()
        # surface in perspective
        c1, c2, tex = SURF.get(s.get('surface', 'deck'))
        g = cairo.LinearGradient(0, horizon, 0, H)
        g.add_color_stop_rgba(0, *hexc(c2)); g.add_color_stop_rgba(1, *hexc(c1))
        ctx.set_source(g)
        ctx.move_to(-300, horizon); ctx.line_to(W + 300, horizon); ctx.line_to(W + 300, H + 300); ctx.line_to(-300, H + 300)
        ctx.close_path(); ctx.fill()
        ctx.set_source_rgba(*OUT); ctx.set_line_width(5)
        ctx.move_to(-300, horizon); ctx.line_to(W + 300, horizon); ctx.stroke()
        ctx.set_line_width(3)
        if tex is None:
            for i in range(1, 6):
                yy = horizon + i * i * 34
                ctx.move_to(-300, yy); ctx.line_to(W + 300, yy)
            ctx.set_source_rgba(0, 0, 0, 0.08); ctx.stroke()
        if tex == 'planks':
            for i in range(-6, 8):
                ctx.move_to(W / 2 + i * 60, horizon); ctx.line_to(W / 2 + i * 260, H + 300)
            ctx.set_source_rgba(0, 0, 0, 0.35); ctx.stroke()
        elif tex == 'cracks':
            ctx.set_source_rgba(0, 0, 0, 0.35)
            for i in range(6):
                x = 120 + i * 170
                ctx.move_to(x, horizon + 40); ctx.line_to(x + 40, horizon + 200); ctx.line_to(x - 20, horizon + 420)
            ctx.stroke()
        elif tex in ('grain',):
            for (x, k, r) in GRAIN:
                y = horizon + 20 + k * (H - horizon)
                ctx.arc(x, y, r, 0, TAU); ctx.set_source_rgba(0, 0, 0, 0.12); ctx.fill()
        elif tex == 'rivets':
            for i in range(9):
                ctx.arc(80 + i * 115, horizon + 60, 8, 0, TAU); ctx.set_source_rgba(0, 0, 0, 0.35); ctx.fill()
        # the object, big, centred
        p = dict(kind=s.get('prop', 'bucket'), x=0, scale=s.get('scale', 3.4), label='detail')
        if 'fill' in s:
            p['fill'] = [s['fill'][0] * self.dur, s['fill'][1] * self.dur]
            p['level'] = s.get('level', 0.15)
        elif 'level' in s:
            p['level'] = s['level']
        if 'count' in s:
            p['count'] = s['count']
        ctx.save()
        ctx.translate(W / 2, 1400 + 132)  # object's base sits at y=1400
        # soft contact shadow
        ctx.save(); ctx.translate(0, -132 + 6); ctx.scale(1, 0.16)
        ctx.arc(0, 0, 230, 0, TAU); ctx.set_source_rgba(0, 0, 0, 0.18); ctx.fill(); ctx.restore()
        _prop(ctx, p, t)
        ctx.restore()
        if s.get('rain'):
            ctx.set_source_rgba(0.85, 0.9, 1, 0.45); ctx.set_line_width(3)
            for (x, y, sp) in DROPS:
                yy = (y + t * 1700 * sp) % (H + 200) - 100
                xx = (x - t * 300 * sp) % (W + 400) - 200
                ctx.move_to(xx, yy); ctx.line_to(xx - 16, yy + 64)
            ctx.stroke()
        ctx.restore()
        if s.get('text'):
            a = ease((t - 0.15) / 0.3)
            font(ctx, 46)
            w = ctx.text_extents(s['text']).x_advance + 60
            x, y, h = W / 2 - w / 2, 440, 72
            ctx.new_path(); ctx.arc(x + h / 2, y + h / 2, h / 2, math.pi / 2, 3 * math.pi / 2)
            ctx.arc(x + w - h / 2, y + h / 2, h / 2, -math.pi / 2, math.pi / 2); ctx.close_path()
            ctx.set_source_rgba(0.06, 0.07, 0.10, 0.88 * a); ctx.fill_preserve()
            ctx.set_source_rgba(*YEL[:3], a); ctx.set_line_width(3); ctx.stroke()
            ctx.move_to(W / 2 - (w - 60) / 2, y + 50); ctx.show_text(s['text'])

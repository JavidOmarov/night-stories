"""Character rig: jointed flat-vector person + motion cycles.

Angles in degrees. Limbs hang along +y; positive angle swings the limb
backwards (-x), negative swings it forwards (+x). Characters face +x
unless 'flip' is set. lean > 0 tilts the torso forwards.
"""
import math
from .core import hexc, OUT, ease, TAU

SKIN = hexc('#f0c49a')
OUTFITS = {
    'jose': dict(top=hexc('#f2a93b'), sleeve=hexc('#d48a22'), pants=hexc('#2f3a55'), hat=hexc('#f2a93b'), boots=hexc('#1c2130')),
    'ezequiel': dict(top=hexc('#4fa36b'), sleeve=hexc('#3b8656'), pants=hexc('#5a4a3c'), hat=hexc('#c9443a'), boots=hexc('#1c2130')),
    'rescuer': dict(top=hexc('#e24b3b'), sleeve=hexc('#c23a2c'), pants=hexc('#2f3a55'), hat=hexc('#f7c948'), boots=hexc('#1c2130')),
    'islander': dict(top=hexc('#e8e2d0'), sleeve=hexc('#d6cfba'), pants=hexc('#3d6b8a'), hat=hexc('#2a2420'), boots=hexc('#6b4a2a'), style='bare'),
    'islander2': dict(top=hexc('#c9583f'), sleeve=hexc('#b04a33'), pants=hexc('#3a3f4b'), hat=hexc('#2a2420'), boots=hexc('#6b4a2a'), style='bare'),
    'mother': dict(top=hexc('#8a5a9a'), sleeve=hexc('#764a86'), pants=hexc('#5a3f6a'), hat=hexc('#3a2a22'), boots=hexc('#2a2420'), style='hair'),
    'mother2': dict(top=hexc('#3f6f8a'), sleeve=hexc('#335c73'), pants=hexc('#2f3a55'), hat=hexc('#8f8a84'), boots=hexc('#2a2420'), style='hair'),
    'father': dict(top=hexc('#e9e4d8'), sleeve=hexc('#d8d2c4'), pants=hexc('#4a4038'), hat=hexc('#8f8a84'), boots=hexc('#2a2420'), style='bare'),
    'daughter': dict(top=hexc('#e06a7a'), sleeve=hexc('#c95a6a'), pants=hexc('#2f3a55'), hat=hexc('#2a2420'), boots=hexc('#2a2420'), style='hair'),
    'generic': dict(top=hexc('#5b7bd6'), sleeve=hexc('#4a66b8'), pants=hexc('#2f3a55'), hat=hexc('#2f3a55'), boots=hexc('#1c2130')),
}

HAND = {}


def _limb(ctx, length, width, color, angle):
    ctx.rotate(math.radians(angle))
    r = width / 2
    ctx.new_path()
    ctx.arc(0, 0, r, math.pi, 0)
    ctx.line_to(r, length)
    ctx.arc(0, length, r, 0, math.pi)
    ctx.close_path()
    ctx.set_source_rgba(*color)
    ctx.fill_preserve()
    ctx.set_source_rgba(*OUT)
    ctx.set_line_width(4)
    ctx.stroke()
    ctx.translate(0, length)


def _bucket(ctx, tilt, water):
    ctx.save()
    ctx.rotate(math.radians(tilt))
    ctx.new_path()
    ctx.move_to(-26, 6); ctx.line_to(26, 6); ctx.line_to(20, 56); ctx.line_to(-20, 56); ctx.close_path()
    ctx.set_source_rgba(*hexc('#8a96a8')); ctx.fill_preserve()
    ctx.set_source_rgba(*OUT); ctx.set_line_width(4); ctx.stroke()
    if water:
        ctx.rectangle(-22, 10, 44, 8); ctx.set_source_rgba(*hexc('#4f8fc9')); ctx.fill()
    ctx.restore()


def _radio(ctx):
    ctx.rectangle(-12, -40, 24, 46)
    ctx.set_source_rgba(*hexc('#2b2f3a')); ctx.fill_preserve()
    ctx.set_source_rgba(*OUT); ctx.set_line_width(3); ctx.stroke()
    ctx.move_to(6, -40); ctx.line_to(6, -68); ctx.set_line_width(4); ctx.stroke()


def _fish(ctx, wiggle):
    ctx.save()
    ctx.rotate(math.radians(wiggle))
    ctx.new_path()
    ctx.save(); ctx.translate(0, 34); ctx.scale(1, 2.2); ctx.arc(0, 0, 14, 0, TAU); ctx.restore()
    ctx.set_source_rgba(*hexc('#9fc3d6')); ctx.fill_preserve()
    ctx.set_source_rgba(*OUT); ctx.set_line_width(3); ctx.stroke()
    ctx.move_to(0, 62); ctx.line_to(-14, 80); ctx.line_to(14, 80); ctx.close_path()
    ctx.set_source_rgba(*hexc('#7aa6bd')); ctx.fill_preserve(); ctx.set_source_rgba(*OUT); ctx.stroke()
    ctx.restore()


def _bottle(ctx, level=0.6, tilt=0):
    ctx.save()
    ctx.rotate(math.radians(tilt))
    ctx.new_path()
    ctx.move_to(-16, 0); ctx.line_to(16, 0); ctx.line_to(16, 62); ctx.curve_to(16, 70, -16, 70, -16, 62); ctx.close_path()
    ctx.set_source_rgba(0.85, 0.93, 1, 0.55); ctx.fill_preserve()
    ctx.set_source_rgba(*OUT); ctx.set_line_width(3.5); ctx.stroke()
    if level > 0:
        ctx.rectangle(-13, 66 - 62 * level, 26, 62 * level - 2)
        ctx.set_source_rgba(0.3, 0.6, 0.9, 0.85); ctx.fill()
    ctx.rectangle(-8, -10, 16, 10); ctx.set_source_rgba(*hexc('#2f6fb3')); ctx.fill_preserve()
    ctx.set_source_rgba(*OUT); ctx.stroke()
    ctx.restore()


def draw_person(ctx, x, foot_y, pose, who='jose', flip=False, scale=1.0, key=None):
    o = OUTFITS.get(who, OUTFITS['generic'])
    thigh, shin, up, fore, torso_h = 62, 60, 52, 50, 110
    ctx.save()
    ctx.translate(x, foot_y)
    ctx.scale(-scale if flip else scale, scale)
    if pose.get('seat'):
        # wooden crate to sit on
        ctx.rectangle(-58, -62, 76, 62)
        ctx.set_source_rgba(*hexc('#9a6b43')); ctx.fill_preserve()
        ctx.set_source_rgba(*OUT); ctx.set_line_width(4); ctx.stroke()
        ctx.move_to(-58, -31); ctx.line_to(18, -31); ctx.set_line_width(3); ctx.stroke()
    ctx.translate(0, -(thigh + shin) - 12 + pose['hip_bob'])

    def leg(th, sh):
        ctx.save()
        _limb(ctx, thigh, 30, o['pants'], th)
        _limb(ctx, shin, 26, o['pants'], sh)
        ctx.rotate(-math.radians(th + sh))
        ctx.new_path()
        ctx.move_to(-14, -10); ctx.line_to(26, -10); ctx.line_to(26, 10); ctx.line_to(-14, 10); ctx.close_path()
        ctx.set_source_rgba(*o['boots']); ctx.fill_preserve(); ctx.set_source_rgba(*OUT); ctx.set_line_width(4); ctx.stroke()
        ctx.restore()

    def arm(u, f, prop):
        ctx.save()
        ctx.translate(0, -torso_h + 18)
        _limb(ctx, up, 24, o['sleeve'], u)
        _limb(ctx, fore, 22, o['sleeve'], f)
        ctx.arc(0, 4, 12, 0, TAU)
        ctx.set_source_rgba(*SKIN); ctx.fill_preserve(); ctx.set_source_rgba(*OUT); ctx.set_line_width(4); ctx.stroke()
        if prop:
            ctx.rotate(-math.radians(u + f + pose['lean']))
            if key is not None:
                HAND[key] = ctx.user_to_device(0, 40)
            kind = prop[0]
            if kind == 'bucket':
                _bucket(ctx, prop[1], prop[2])
            elif kind == 'radio':
                _radio(ctx)
            elif kind == 'fish':
                _fish(ctx, prop[1])
            elif kind == 'bottle':
                _bottle(ctx, prop[1] if len(prop) > 1 else 0.6, prop[2] if len(prop) > 2 else 0)
        ctx.restore()

    leg(pose['thighR'], pose['shinR'])
    ctx.save()
    ctx.rotate(math.radians(pose['lean']))
    arm(pose['armR_u'], pose['armR_f'], None)
    ctx.new_path()
    ctx.move_to(-30, 6); ctx.line_to(30, 6); ctx.line_to(26, -torso_h)
    ctx.curve_to(20, -torso_h - 14, -20, -torso_h - 14, -26, -torso_h)
    ctx.close_path()
    ctx.set_source_rgba(*o['top']); ctx.fill_preserve(); ctx.set_source_rgba(*OUT); ctx.set_line_width(4.5); ctx.stroke()
    # head
    ctx.save()
    ctx.translate(4, -torso_h - 44)
    ctx.rotate(math.radians(pose.get('head', 0)))
    ctx.arc(0, 0, 34, 0, TAU)
    ctx.set_source_rgba(*SKIN); ctx.fill_preserve(); ctx.set_source_rgba(*OUT); ctx.stroke()
    style = o.get('style', 'cap')
    if style == 'hair':  # long hair: cap of hair over the crown, falling behind the neck
        ctx.new_path(); ctx.arc(0, -2, 38, math.pi * 0.95, math.pi * 2.0); ctx.curve_to(30, -20, 6, -24, -6, -16)
        ctx.curve_to(-18, 0, -30, 20, -40, 46); ctx.curve_to(-46, 20, -44, 0, -37, -14); ctx.close_path()
        ctx.set_source_rgba(*o['hat']); ctx.fill_preserve(); ctx.set_source_rgba(*OUT); ctx.stroke()
    elif style == 'bare':  # short hair
        ctx.new_path(); ctx.arc(0, -4, 36, math.pi * 1.05, math.pi * 1.95); ctx.curve_to(24, -22, -20, -26, -34, -14); ctx.close_path()
        ctx.set_source_rgba(*o['hat']); ctx.fill_preserve(); ctx.set_source_rgba(*OUT); ctx.stroke()
    else:
        ctx.new_path(); ctx.arc(0, -4, 37, math.pi * 1.02, math.pi * 1.98); ctx.close_path()
        ctx.set_source_rgba(*o['hat']); ctx.fill_preserve(); ctx.set_source_rgba(*OUT); ctx.stroke()
        ctx.move_to(14, -12); ctx.line_to(48, -10); ctx.set_line_width(7); ctx.set_source_rgba(*o['hat']); ctx.stroke()
    ctx.arc(18, 2, 4.5, 0, TAU); ctx.set_source_rgba(*OUT); ctx.fill()
    mouth = pose.get('mouth', 0)
    if mouth:
        ctx.arc(20, 18, 5, 0, TAU); ctx.fill()
    else:
        ctx.move_to(10, 18); ctx.line_to(24, 16); ctx.set_line_width(3.5); ctx.stroke()
    ctx.restore()
    arm(pose['armL_u'], pose['armL_f'], pose.get('prop'))
    ctx.restore()
    leg(pose['thighL'], pose['shinL'])
    ctx.restore()


# ---------------- motion cycles ----------------

def idle(t):
    b = math.sin(t * TAU / 3.2)
    return dict(hip_bob=1.5 * b, lean=2 + 1.5 * b, thighL=-4, shinL=4, thighR=4, shinR=2,
                armL_u=6 + 2 * b, armL_f=-10, armR_u=4 - 2 * b, armR_f=-8, prop=None, head=2 * b)


def walk(t):
    p = t * TAU / 0.9
    s = math.sin(p)
    return dict(hip_bob=-6 * abs(math.cos(p)), lean=4, thighL=-26 * s, shinL=max(0, s) * 34, thighR=26 * s,
                shinR=max(0, -s) * 34, armL_u=22 * s, armL_f=-18, armR_u=-22 * s, armR_f=-18, prop=None, head=0)


def bail(t):
    u = (t % 1.2) / 1.2
    if u < 0.4:
        k = ease(u / 0.4); lean = 8 + 36 * k; aw = -10 - 34 * k; tilt = 0; water = k > 0.85
    elif u < 0.7:
        k = ease((u - 0.4) / 0.3); lean = 44 - 32 * k; aw = -44 - 74 * k; tilt = -95 * ease((k - 0.6) / 0.4); water = k < 0.75
    else:
        k = ease((u - 0.7) / 0.3); lean = 12 - 4 * k; aw = -118 + 108 * k; tilt = -95 * (1 - k); water = False
    knee = lean * 0.55
    return dict(hip_bob=lean * 0.35, lean=lean, thighL=-knee, shinL=knee * 1.7, thighR=-knee * 0.5 + 8, shinR=knee * 1.3,
                armL_u=aw - lean, armL_f=-18, armR_u=aw - lean + 10, armR_f=-24, prop=('bucket', tilt, water),
                head=0, splash=0.6 < u < 0.67)


def radio(t):
    b = math.sin(t * TAU / 0.5)
    talk = (t % 1.6) < 1.1
    return dict(hip_bob=0, lean=3, thighL=-4, shinL=4, thighR=6, shinR=2, armL_u=-150, armL_f=-35, armR_u=10, armR_f=-20,
                prop=('radio',), head=-4, mouth=1 if talk and b > 0 else 0)


def reach(t):
    """Kneel at the rail, plunge an arm into the water, pull up a fish."""
    u = (t % 2.0) / 2.0
    if u < 0.45:
        k = ease(u / 0.45); arm = -10 - 5 * k; lean = 40 + 25 * k; fish = False
    elif u < 0.7:
        k = ease((u - 0.45) / 0.25); arm = -15 - 115 * k; lean = 65 - 45 * k; fish = True
    else:
        k = ease((u - 0.7) / 0.3); arm = -130 + 30 * math.sin(k * 6); lean = 20; fish = True
    return dict(overboard=True, hip_bob=70, lean=lean, thighL=-80, shinL=95, thighR=-60, shinR=110, armL_u=arm - lean, armL_f=-10,
                armR_u=-20 - lean, armR_f=-20, prop=('fish', 25 * math.sin(t * 18)) if fish else None, head=0)


def sit(t):
    b = math.sin(t * TAU / 3.5)
    return dict(seat=True, hip_bob=58, lean=6 + b, thighL=-88, shinL=88, thighR=-82, shinR=86, armL_u=-30, armL_f=-40,
                armR_u=-25, armR_f=-40, prop=None, head=b * 2)


def slump(t):
    b = math.sin(t * TAU / 4.5)
    return dict(seat=True, hip_bob=58, lean=30 + 2 * b, thighL=-86, shinL=86, thighR=-80, shinR=84, armL_u=-40, armL_f=-60,
                armR_u=-38, armR_f=-55, prop=None, head=25)


def lie(t):
    """Lying on the back along the deck, head toward -x (facing direction is +x)."""
    b = math.sin(t * TAU / 4.0)
    return dict(hip_bob=100, lean=-86, thighL=-90, shinL=0, thighR=-86, shinR=6, armL_u=6, armL_f=-6, armR_u=10,
                armR_f=-4, prop=None, head=-8 + 2 * b)


def wave_arms(t):
    s = math.sin(t * TAU / 0.6)
    return dict(hip_bob=0, lean=-2, thighL=-4, shinL=2, thighR=6, shinR=2, armL_u=-160 + 25 * s, armL_f=-10,
                armR_u=-150 - 25 * s, armR_f=-10, prop=None, head=-10, mouth=1 if s > 0 else 0)


def drink(t):
    """Lift a bottle to the mouth, tip it, lower it."""
    u = (t % 3.0) / 3.0
    if u < 0.25:
        k = ease(u / 0.25)
    elif u < 0.7:
        k = 1
    else:
        k = 1 - ease((u - 0.7) / 0.3)
    head = -18 * k
    return dict(seat=True, hip_bob=58, lean=4 - 6 * k, thighL=-88, shinL=88, thighR=-82, shinR=86, armL_u=-40 - 95 * k,
                armL_f=-60 - 40 * k, armR_u=-25, armR_f=-40, prop=('bottle', 0.6 - 0.3 * k, 120 * k + 180 * (1 - k)),
                head=head)


def swim(t):
    """Front crawl, body horizontal (only head/arms show above the water line)."""
    p = t * TAU / 1.4
    return dict(hip_bob=118, lean=84, thighL=-80 + 14 * math.sin(p * 2), shinL=-4, thighR=-80 - 14 * math.sin(p * 2), shinR=-4,
                armL_u=-90 - 90 * (0.5 + 0.5 * math.sin(p)) - 84, armL_f=-10, armR_u=-90 - 90 * (0.5 - 0.5 * math.sin(p)) - 84,
                armR_f=-10, prop=None, head=-60 + 8 * math.sin(p), water=True)


def talk(t):
    pose = sit(t)
    pose['mouth'] = 1 if (t % 0.5) < 0.25 and (t % 3.0) < 2.2 else 0
    pose['head'] = 6
    return pose


def push(t):
    """Kneeling, both arms pushing forward at floor level."""
    k = 0.5 + 0.5 * math.sin(t * TAU / 1.6)
    lean = 38 + 8 * k
    return dict(hip_bob=56, lean=lean, thighL=-80, shinL=95, thighR=-60, shinR=110, armL_u=-78 - lean + 6 * k,
                armL_f=-6, armR_u=-70 - lean + 6 * k, armR_f=-8, prop=None, head=-6)


def gesture(t):
    """Standing, explaining with both hands (no shared language): arms move in turn, mouth moves."""
    a = math.sin(t * TAU / 1.4); b = math.sin(t * TAU / 1.4 + 1.9)
    return dict(hip_bob=0, lean=4 + 2 * a, thighL=-4, shinL=4, thighR=6, shinR=2, armL_u=-70 + 30 * a, armL_f=-50 + 20 * b,
                armR_u=-40 + 25 * b, armR_f=-60 + 15 * a, prop=None, head=3 * a, mouth=1 if (t % 0.4) < 0.2 and (t % 2.4) < 1.6 else 0)


def point(t):
    """Standing, one arm pointing out toward the horizon."""
    b = math.sin(t * TAU / 3.0)
    return dict(hip_bob=0, lean=3, thighL=-4, shinL=4, thighR=6, shinR=2, armL_u=-98 + 4 * b, armL_f=-4, armR_u=6, armR_f=-10,
                prop=None, head=-4)


def hug(t):
    """Standing embrace: both arms forward and around, gentle sway."""
    b = math.sin(t * TAU / 2.6)
    return dict(hip_bob=1, lean=8 + 2 * b, thighL=-4, shinL=4, thighR=6, shinR=2, armL_u=-84 + 4 * b, armL_f=-48, armR_u=-76 + 4 * b,
                armR_f=-56, prop=None, head=8)


CYCLES = dict(gesture=gesture, point=point, hug=hug, push=push, swim=swim, talk=talk, drink=drink, idle=idle, walk=walk, bail=bail, radio=radio, reach=reach, sit=sit, slump=slump, lie=lie, wave=wave_arms)


def _mix(a, b, k):
    out = {}
    for key in set(a) | set(b):
        va, vb = a.get(key, 0), b.get(key, 0)
        if isinstance(va, (int, float)) and isinstance(vb, (int, float)) and not isinstance(va, bool):
            out[key] = va + (vb - va) * k
        else:
            out[key] = vb if k > 0.5 else va
    return out


def resolve_time(v, segs, end=False):
    """A time in seconds, or a line reference {"line": i, "frac": f | "end": true} resolved against the scene's lines."""
    if isinstance(v, dict) and 'line' in v and segs:
        sg = segs[v['line']]
        if 'frac' in v:
            return sg['start'] + (sg['end'] - sg['start']) * v['frac']
        return sg['end'] if (end or v.get('end')) else sg['start']
    return v


def resolve_spec(spec, segs):
    spec = dict(spec)
    spec['actions'] = [[resolve_time(a[0], segs)] + list(a[1:]) for a in spec.get('actions', [[0, 'idle']])]
    return spec


class Actor:
    """actions: list of [start_time, action, (optional) target_x]. 'walk' moves toward target_x."""

    def __init__(self, spec):
        self.who = spec.get('who', 'generic')
        self.x0 = spec.get('x', 0)
        self.flip = spec.get('flip', False)
        self.scale = spec.get('scale', 1.0)
        self.actions = spec.get('actions', [[0, 'idle']])
        self.touch = spec.get('touch', False)  # intended contact (pushing, carrying, helping)

    def shift(self, dx):
        self.x0 += dx
        self.actions = [[a[0], a[1], a[2] + dx] + list(a[3:]) if len(a) > 2 else a for a in self.actions]

    def state(self, t):
        x = self.x0
        cur, prev, t_cur = self.actions[0], None, 0
        for i, a in enumerate(self.actions):
            start = a[0]
            end = self.actions[i + 1][0] if i + 1 < len(self.actions) else 1e9
            if len(a) > 2:
                span = end - start if end < 1e8 else 2.0
                k = max(0, min(1, (t - start) / span))
                if t >= start:
                    x = x + (a[2] - x) * k
            if t >= start:
                prev, cur, t_cur = (self.actions[i - 1] if i else None), a, start
        pose = CYCLES[cur[1]](t)
        if prev is not None and t - t_cur < 0.3:
            pose = _mix(CYCLES[prev[1]](t), pose, ease((t - t_cur) / 0.3))
        return x, pose

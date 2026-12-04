"""Keep characters inside their world: measure every pose a character takes during a scene and
move/flag it so it never leaves the walkable area, never enters solid objects (cabin), never
overlaps another character and never sinks below the floor.

Used automatically by environments (see Sea.__init__). Any change is recorded in `notes`
and printed by the build, so the run log shows what was corrected.
"""
import cairo
from .rig import draw_person

_cache = {}


def pose_extents(pose, who, flip=False, scale=1.0):
    """Ink bbox (x0, y0, x1, y1) of a person drawn at foot point (0, 0)."""
    key = (tuple(sorted((k, round(v, 1) if isinstance(v, (int, float)) else str(v)) for k, v in pose.items())), who, flip, scale)
    if key in _cache:
        return _cache[key]
    rs = cairo.RecordingSurface(cairo.CONTENT_COLOR_ALPHA, None)
    ctx = cairo.Context(rs)
    draw_person(ctx, 0, 0, pose, who, flip, scale)
    x, y, w, h = rs.ink_extents()
    ext = (x, y, x + w, y + h)
    _cache[key] = ext
    return ext


def actor_span(actor, dur, step=0.1):
    """Union of horizontal extents relative to the actor's x, the lowest point, over the scene."""
    lo, hi, low_y, over = 1e9, -1e9, -1e9, False
    t = 0.0
    while t <= dur + 1e-6:
        x, pose = actor.state(t)
        if pose.get('overboard'):
            over = True  # reaching over the side: the arm may leave the deck, the body may not
            lo, hi = min(lo, x - 60), max(hi, x + 60)
        else:
            x0, y0, x1, y1 = pose_extents(pose, actor.who, actor.flip, actor.scale)
            lo, hi, low_y = min(lo, x + x0), max(hi, x + x1), max(low_y, y1)
        t += step
    return lo, hi, low_y, over


def fit_actors(actors, dur, area, blocked=(), floor_tolerance=12):
    """area: (xmin, xmax) walkable range; blocked: list of (x0, x1) solid ranges (e.g. cabin).
    Shifts whole actors (all their x positions) as needed. Returns notes."""
    notes = []
    spans = []
    for a in actors:
        lo, hi, low_y, over = actor_span(a, dur)
        shift = 0.0
        if over:
            # put the body right at the rail on the side it faces, so the arm clears the hull
            target_hi = area[0] + 120 if a.flip else area[1]
            shift = (target_hi - hi) if not a.flip else (area[0] - lo)
        if lo < area[0]:
            shift = area[0] - lo
        if hi + shift > area[1]:
            shift = area[1] - hi
        for b0, b1 in blocked:
            if lo + shift < b1 and hi + shift > b0:  # overlaps a solid object: push to the free side
                right = b1 - (lo + shift)
                left = (hi + shift) - b0
                shift += right if right <= left or lo + shift + right <= area[1] else -left
        if abs(shift) > 0.5:
            a.shift(shift)
            notes.append(f'{a.who}: moved {shift:+.0f}px to stay on the walkable area')
        if low_y > floor_tolerance:
            notes.append(f'{a.who}: something reaches {low_y:.0f}px below the floor (pose too low)')
        spans.append([lo + shift, hi + shift, a])
    # separate overlapping characters: push pairs apart, keep everyone inside the area
    spans.sort(key=lambda sp: sp[0])
    moved = {id(sp[2]): 0.0 for sp in spans}
    for _ in range(40):
        changed = False
        for i in range(1, len(spans)):
            l, r = spans[i - 1], spans[i]
            gap = r[0] - l[1]
            if gap < 10:
                need = 10 - gap
                room_r = area[1] - r[1]
                room_l = l[0] - area[0]
                dr = min(room_r, need / 2 if room_l >= need / 2 else need - room_l)
                dl = min(room_l, need - dr)
                if dr > 0.1:
                    r[0] += dr; r[1] += dr; r[2].shift(dr); moved[id(r[2])] += dr; changed = True
                if dl > 0.1:
                    l[0] -= dl; l[1] -= dl; l[2].shift(-dl); moved[id(l[2])] -= dl; changed = True
        if not changed:
            break
    for i in range(1, len(spans)):
        if spans[i][0] - spans[i - 1][1] < 0:
            notes.append(f'{spans[i][2].who} and {spans[i - 1][2].who} still overlap: not enough room, reduce actors or use a wide shot')
    for sp in spans:
        if abs(moved[id(sp[2])]) > 0.5:
            notes.append(f'{sp[2].who}: moved {moved[id(sp[2])]:+.0f}px to keep clear of the other character')
    return notes

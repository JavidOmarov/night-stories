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


def actor_span(actor, dur, step=0.1, until=None):
    """Union of horizontal extents relative to the actor's x, the lowest point, over the scene."""
    lo, hi, low_y, over = 1e9, -1e9, -1e9, False
    t = 0.0
    end = dur if until is None else min(dur, until)
    while t <= end + 1e-6:
        x, pose = actor.state(t)
        if pose.get('overboard'):
            over = True  # reaching over the side: the arm may leave the deck, the body may not
            lo, hi = min(lo, x - 60), max(hi, x + 60)
        else:
            x0, y0, x1, y1 = pose_extents(pose, actor.who, actor.flip, actor.scale)
            lo, hi, low_y = min(lo, x + x0), max(hi, x + x1), max(low_y, y1)
        t += step
    return lo, hi, low_y, over


def fit_actors(actors, dur, area, blocked=(), floor_tolerance=12, untils=None):
    """area: (xmin, xmax) walkable range; blocked: list of (x0, x1) solid ranges (e.g. cabin).
    Shifts whole actors (all their x positions) as needed. Returns notes."""
    notes = []
    spans = []
    for ai, a in enumerate(actors):
        lo, hi, low_y, over = actor_span(a, dur, until=(untils[ai] if untils else None))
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
    # separate characters that overlap AT THE SAME MOMENT (sampled every 0.1 s)
    def tracks(a, until):
        out = []
        t, end = 0.0, dur if until is None else min(dur, until)
        while t <= end + 1e-6:
            x, pose = a.state(t)
            if pose.get('overboard'):
                out.append((t, x - 60, x + 60))
            else:
                x0, _, x1, _ = pose_extents(pose, a.who, a.flip, a.scale)
                out.append((t, x + x0, x + x1))
            t += 0.1
        return out
    tr = [tracks(a, untils[i] if untils else None) for i, a in enumerate(actors)]
    order = sorted(range(len(actors)), key=lambda i: sum((s_[1] + s_[2]) / 2 for s_ in tr[i]) / max(1, len(tr[i])))
    moved = {i: 0.0 for i in order}
    for _ in range(30):
        changed = False
        for oi in range(1, len(order)):
            li, ri = order[oi - 1], order[oi]
            if actors[li].touch or actors[ri].touch:
                continue
            lt = {round(s_[0], 1): s_ for s_ in tr[li]}
            worst = -1e9
            for s_ in tr[ri]:
                o = lt.get(round(s_[0], 1))
                if o:
                    worst = max(worst, (o[2] + moved[li]) - (s_[1] + moved[ri]))
            need = worst + 4  # allow touching, not overlapping
            if need > 0.5:
                room_r = area[1] - (max(s_[2] for s_ in tr[ri]) + moved[ri])
                room_l = (min(s_[1] for s_ in tr[li]) + moved[li]) - area[0]
                dr = max(0, min(room_r, need / 2 if room_l >= need / 2 else need - room_l))
                dl = max(0, min(room_l, need - dr))
                if dr + dl > 0.5:
                    moved[ri] += dr; moved[li] -= dl; changed = True
        if not changed:
            break
    for i in order:
        if abs(moved[i]) > 0.5:
            actors[i].shift(moved[i])
            notes.append(f'{actors[i].who}: moved {moved[i]:+.0f}px to keep clear of the other character')
    for oi in range(1, len(order)):
        li, ri = order[oi - 1], order[oi]
        if actors[li].touch or actors[ri].touch:
            continue
        lt = {round(s_[0], 1): s_ for s_ in tr[li]}
        if any(lt.get(round(s_[0], 1)) and (lt[round(s_[0], 1)][2] + moved[li]) - (s_[1] + moved[ri]) > 6 for s_ in tr[ri]):
            notes.append(f'{actors[ri].who} and {actors[li].who} still overlap: not enough room, reduce actors or use a wide shot')
    return notes

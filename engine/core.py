"""Shared drawing helpers: colours, easing, text, captions, pills, vignette."""
import cairo, math

W, H, FPS = 1080, 1920, 30
TAU = math.tau


def hexc(h, a=1.0):
    h = h.lstrip('#')
    return (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, a)


OUT = hexc('#141824')
YEL = hexc('#f7c948')
RED = hexc('#ff4a3d')
WHITE = (1, 1, 1, 1)


def ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def lerp(a, b, k):
    return a + (b - a) * k


def font(ctx, size, weight='ExtraBold'):
    ctx.select_font_face('Inter ' + weight, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)


def stroke_text(ctx, parts, cx, y, size, stroke=11):
    font(ctx, size)
    full = ''.join(p[0] for p in parts)
    x = cx - ctx.text_extents(full).x_advance / 2
    for txt, col in parts:
        ctx.move_to(x, y)
        ctx.text_path(txt)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.set_source_rgba(0.04, 0.05, 0.08, 1)
        ctx.set_line_width(stroke)
        ctx.stroke_preserve()
        ctx.set_source_rgba(*col)
        ctx.fill()
        x += ctx.text_extents(txt).x_advance


def draw_captions(ctx, t, caps, cy):
    """caps: list of (start, end, [(text, colour)])."""
    for i, (a, b, parts) in enumerate(caps):
        if i + 1 < len(caps) and caps[i + 1][0] - b < 0.6:
            b = caps[i + 1][0]
        if a <= t < b:
            s = 0.86 + 0.14 * ease((t - a) / 0.12)
            ctx.save()
            ctx.translate(W / 2, cy)
            ctx.scale(s, s)
            ctx.translate(-W / 2, -cy)
            stroke_text(ctx, parts, W / 2, cy, 76)
            ctx.restore()


def pill(ctx, text, cx, cy, alpha, size=40):
    font(ctx, size)
    ext = ctx.text_extents(text)
    w, h = ext.x_advance + 64, size + 34
    x, y, r = cx - w / 2, cy - h / 2, (size + 34) / 2
    ctx.new_path()
    ctx.arc(x + r, y + r, r, math.pi / 2, 3 * math.pi / 2)
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, math.pi / 2)
    ctx.close_path()
    ctx.set_source_rgba(0.06, 0.07, 0.10, 0.85 * alpha)
    ctx.fill_preserve()
    ctx.set_source_rgba(*YEL[:3], 0.9 * alpha)
    ctx.set_line_width(3)
    ctx.stroke()
    ctx.move_to(cx - ext.x_advance / 2, cy + size * 0.36)
    ctx.set_source_rgba(*YEL[:3], alpha)
    ctx.show_text(text)


def hook(ctx, t, lines, until):
    if t >= until:
        return
    a = ease(t / 0.25) * (1 - ease((t - (until - 0.3)) / 0.3))
    s = 0.7 + 0.3 * ease(t / 0.3)
    ctx.save()
    ctx.translate(W / 2, 540)
    ctx.scale(s, s)
    ctx.translate(-W / 2, -540)
    ctx.push_group()
    stroke_text(ctx, [(lines[0], YEL)], W / 2, 540, 150, 16)
    if len(lines) > 1:
        stroke_text(ctx, [(lines[1], WHITE)], W / 2, 630, 66, 12)
    ctx.pop_group_to_source()
    ctx.paint_with_alpha(a)
    ctx.restore()


def vignette(ctx):
    g = cairo.RadialGradient(W / 2, H * 0.48, H * 0.25, W / 2, H * 0.48, H * 0.75)
    g.add_color_stop_rgba(0, 0, 0, 0, 0)
    g.add_color_stop_rgba(1, 0, 0, 0, 0.55)
    ctx.set_source(g)
    ctx.paint()


def fade(ctx, t, dur, fin=0.25, fout=0.25):
    a = 0.0
    if fin and t < fin:
        a = 1 - t / fin
    if fout and t > dur - fout:
        a = max(a, (t - (dur - fout)) / fout)
    if a > 0:
        ctx.set_source_rgba(0, 0, 0, min(1, a) * 0.65)
        ctx.paint()

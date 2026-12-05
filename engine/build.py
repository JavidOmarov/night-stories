"""Build one episode: episode JSON -> narration (Kokoro) -> scenes -> mp4 + cover + metadata.

usage: python -m engine.build episodes/<id>.json [--stills]
"""
import json, os, sys, re, subprocess, math, random
from multiprocessing import Pool
import numpy as np
import soundfile as sf
import cairo
from scipy.signal import butter, sosfilt

from .core import W, H, FPS, RED, WHITE, draw_captions, hook, pill, vignette, fade, ease
from .envs import ENVS
from .envs.detail import Detail

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SR = 24000
START_PAD, GAP, END_PAD = 0.35, 0.28, 0.45


# ---------------- narration ----------------
_kokoro = None


def tts(text, voice, speed):
    global _kokoro
    if _kokoro is None:
        from kokoro_onnx import Kokoro
        _kokoro = Kokoro(os.path.join(ROOT, 'models/kokoro.onnx'), os.path.join(ROOT, 'models/voices.bin'))
    s, _ = _kokoro.create(text, voice=voice, speed=speed, lang='en-us')
    idx = np.where(np.abs(s) > 0.01)[0]
    return s[max(0, idx[0] - 240): idx[-1] + 480]


def plan_timing(ep):
    voice, speed = ep.get('voice', 'am_michael'), ep.get('speed', 0.92)
    timeline, audio_parts, t0 = [], [], 0.0
    n = len(ep['scenes'])
    for si, sc in enumerate(ep['scenes']):
        t = START_PAD
        segs = []
        for line in sc['lines']:
            say = line['say'] if isinstance(line, dict) else line
            show = line.get('show', say) if isinstance(line, dict) else line
            a = tts(say, voice, speed)
            d = len(a) / SR
            segs.append(dict(start=t, end=t + d, show=show, hook=isinstance(line, dict) and line.get('hook', False)))
            audio_parts.append((t0 + t, a))
            t += d + GAP
        dur = t - GAP + END_PAD + (sc.get('tail', 0) or (2.2 if si == n - 1 else 0))
        dur = math.ceil(dur * FPS) / FPS
        timeline.append(dict(start=t0, dur=dur, segs=segs))
        t0 += dur
    return timeline, audio_parts, t0


def chunk_captions(segs, red_words):
    red = {w.lower().strip('.,!?') for w in red_words}
    caps = []
    for s in segs:
        words, chunks, cur = s['show'].split(), [], []
        for w in words:
            cur.append(w)
            if len(cur) == 3 or w[-1] in ',.!?:;':
                chunks.append(cur); cur = []
        if cur:
            chunks.append(cur)
        tot = sum(len(' '.join(c)) for c in chunks)
        t = s['start']
        for c in chunks:
            d = (s['end'] - s['start']) * len(' '.join(c)) / tot
            parts = [(w + (' ' if i < len(c) - 1 else ''), RED if w.lower().strip('.,!?"\'') in red else WHITE) for i, w in enumerate(c)]
            caps.append((t, t + d, parts))
            t += d
    return caps


# ---------------- rendering ----------------
def render_scene(args):
    ep, si, tl, out, stills = args
    sc = dict(ep['scenes'][si])
    sc['_segs'] = tl['segs']
    env = ENVS[sc['env']](sc, tl['dur'])
    for n in getattr(env, 'notes', []):
        print(f'[fit] scene {si}: {n}', flush=True)
    caps = chunk_captions(tl['segs'], sc.get('red', []))
    cap_y = sc.get('caption_y', 1560)
    hook_until = None
    if si == 0 and ep.get('hook'):
        hs = [s for s in tl['segs'] if s['hook']]
        hook_until = (hs[-1]['end'] + 0.2) if hs else 2.8
    frames = int(round(tl['dur'] * FPS))
    # detail cutaways: {"line": i, "detail": {...}} or {"t": [a, b], "detail": {...}}
    cuts = []
    for c in sc.get('cuts', []):
        if 'line' in c:
            sg = tl['segs'][c['line']]
            a, b = max(0.0, sg['start'] - 0.1), min(tl['dur'], sg['end'] + 0.15)
        else:
            a, b = c['t']
        cuts.append((a, b, Detail(c['detail'], b - a)))
    badges = []
    for b in sc.get('badges', []):
        if 'line' in b:
            sg = tl['segs'][b['line']]
            ba, bb = sg['start'], sg['end'] + 0.4
        else:
            ba, bb = b['t']
        badges.append((ba, min(bb, tl['dur']), b['text'], b.get('y', 430)))
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    last = si == len(ep['scenes']) - 1

    def frame(f):
        t = f / FPS
        ctx = cairo.Context(surf)
        cut = next((c for c in cuts if c[0] <= t < c[1]), None)
        if cut:
            cut[2].draw(ctx, t - cut[0])
        else:
            env.draw(ctx, t)
        vignette(ctx)
        if hook_until:
            hook(ctx, t, ep['hook'], hook_until)
        if sc.get('chapter'):
            a = ease(t / 0.3) * (1 - ease((t - 2.4) / 0.4))
            if a > 0:
                pill(ctx, sc['chapter'], W / 2, 300, a)
        for (ba, bb, text, by) in ([] if cut else badges):  # a cutaway carries its own label
            a = ease((t - ba) / 0.25) * (1 - ease((t - (bb - 0.25)) / 0.25))
            if a > 0 and ba <= t < bb:
                s_ = 0.8 + 0.2 * ease((t - ba) / 0.25)
                ctx.save(); ctx.translate(W / 2, by); ctx.scale(s_, s_); ctx.translate(-W / 2, -by)
                pill(ctx, text, W / 2, by, a, 64)
                ctx.restore()
        draw_captions(ctx, t, caps, 1690 if cut else cap_y)
        if last and ep.get('end_pill'):
            te = tl['dur'] - 2.0
            if t > te:
                pill(ctx, ep['end_pill'], W / 2, 640, ease((t - te) / 0.3), 52)
        fade(ctx, t, tl['dur'], 0.25 if si else 0.0, 0.25 if not last else 0.5)

    if stills:
        for f in stills:
            for g in range(0, f, 3):
                frame(g)  # warm up stateful effects
            frame(f)
            surf.write_to_png(f'{out}_{f}.png')
        return
    tmp = out[:-4] + '.tmp.mp4'
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS),
                          '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', '-r', str(FPS), tmp],
                         stdin=subprocess.PIPE)
    for f in range(frames):
        frame(f)
        surf.flush()
        p.stdin.write(bytes(surf.get_data()))
    p.stdin.close()
    if p.wait() == 0:
        os.replace(tmp, out)


# ---------------- sound ----------------
def _filt(x, kind, f):
    sos = butter(2, f, btype=kind, fs=SR, output='sos')
    return sosfilt(sos, x)


def ambience(ep, timeline, total):
    n = int(total * SR) + SR
    out = np.zeros(n, dtype=np.float32)
    rng = np.random.default_rng(3)
    for si, (sc, tl) in enumerate(zip(ep['scenes'], timeline)):
        sc = dict(sc); sc['_segs'] = tl['segs']
        env = ENVS[sc['env']](sc, tl['dur'])
        a, L = int(tl['start'] * SR), int(tl['dur'] * SR)
        tt = np.arange(L) / SR
        env_fade = np.minimum(1, np.minimum(tt / 0.3, (tl['dur'] - tt) / 0.3))
        for item in env.ambience():
            kind, val = item
            if kind == 'sea':
                x = _filt(np.cumsum(rng.standard_normal(L)) * 0.02, 'highpass', 20)
                x = _filt(x, 'lowpass', 500)
                x = x / (np.abs(x).max() + 1e-9) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.33 * tt))
                out[a:a + L] += (x * val * env_fade).astype(np.float32)
            elif kind == 'room':  # quiet room tone with a faint outdoor breeze
                x = _filt(np.cumsum(rng.standard_normal(L)) * 0.02, 'highpass', 30)
                x = _filt(x, 'lowpass', 300)
                x = x / (np.abs(x).max() + 1e-9) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.15 * tt))
                out[a:a + L] += (x * val * env_fade).astype(np.float32)
            elif kind == 'rain':
                x = _filt(_filt(rng.standard_normal(L), 'highpass', 1800), 'lowpass', 7000)
                out[a:a + L] += (x / (np.abs(x).max() + 1e-9) * val * env_fade).astype(np.float32)
            elif kind == 'thunder':
                s0 = a + int(val * SR); m = int(2.5 * SR)
                x = _filt(np.cumsum(rng.standard_normal(m)) * 0.02, 'highpass', 20)
                x = _filt(x, 'lowpass', 140)
                e = np.minimum(1, np.arange(m) / (0.05 * SR)) * np.exp(-np.arange(m) / (0.8 * SR))
                x = x / (np.abs(x).max() + 1e-9) * e * 0.8
                end = min(n, s0 + m); out[s0:end] += x[:end - s0].astype(np.float32)
        if si:  # whoosh into each new scene
            m = int(0.7 * SR); s0 = max(0, a - int(0.45 * SR))
            x = _filt(_filt(rng.standard_normal(m), 'highpass', 400), 'lowpass', 2500)
            e = np.sin(np.linspace(0, np.pi, m)) ** 2
            out[s0:s0 + m] += (x / (np.abs(x).max() + 1e-9) * e * 0.25).astype(np.float32)
    return out


def build(ep_path, stills=False):
    ep = json.load(open(ep_path))
    eid = ep['id']
    od = os.path.join(ROOT, 'out', eid)
    os.makedirs(od, exist_ok=True)
    timeline, parts, total = plan_timing(ep)
    jobs = []
    for si, tl in enumerate(timeline):
        if stills:
            mid = int(tl['dur'] * FPS * 0.6)
            jobs.append((ep, si, tl, os.path.join(od, f's{si:02d}'), [mid]))
        else:
            jobs.append((ep, si, tl, os.path.join(od, f's{si:02d}.mp4'), None))
    with Pool(os.cpu_count() or 2) as pool:
        pool.map(render_scene, jobs)
    if stills:
        return od
    # audio
    voice = np.zeros(int(total * SR) + SR, dtype=np.float32)
    for t, a in parts:
        i = int(t * SR); voice[i:i + len(a)] += a
    voice = voice / (np.abs(voice).max() + 1e-9) * 0.85
    mix = voice + ambience(ep, timeline, total)[:len(voice)] * 0.5
    mix = np.tanh(mix * 1.1) * 0.95
    fo = int(0.6 * SR); end = int(total * SR)
    mix[end - fo:end] *= np.linspace(1, 0, fo)
    sf.write(os.path.join(od, 'audio.wav'), mix[:end], SR)
    with open(os.path.join(od, 'list.txt'), 'w') as f:
        for si in range(len(timeline)):
            f.write(f"file 's{si:02d}.mp4'\n")
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', os.path.join(od, 'list.txt'), '-c', 'copy',
                    os.path.join(od, 'video.mp4')], check=True)
    final = os.path.join(od, f'{eid}.mp4')
    # loudness: gentle compression + limiter + loudnorm lands at about -14.5 LUFS, true peak <= -1.5 dB
    lnf = 'acompressor=threshold=-20dB:ratio=3:attack=5:release=80:makeup=2,alimiter=limit=0.84,loudnorm=I=-13:TP=-1.5:LRA=7'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', os.path.join(od, 'video.mp4'), '-i', os.path.join(od, 'audio.wav'),
                    '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-af', lnf, '-ar', '48000', '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart',
                    final], check=True)
    # cover = frame at 1.0 s (hook on screen)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', '1.2', '-i', final, '-frames:v', '1', '-q:v', '3',
                    os.path.join(od, 'cover.jpg')], check=True)
    meta = dict(id=eid, duration=round(total, 2), file=final, cover=os.path.join(od, 'cover.jpg'),
                title=ep.get('title'), caption=ep.get('caption'), tags=ep.get('tags', []))
    json.dump(meta, open(os.path.join(od, 'meta.json'), 'w'), indent=1, ensure_ascii=False)
    return meta


if __name__ == '__main__':
    print(build(sys.argv[1], stills='--stills' in sys.argv))

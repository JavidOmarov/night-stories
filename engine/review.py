"""Prepare review material for the reviewer agent: contact sheets of the final video + a technical report.

usage: python -m engine.review episodes/<id>.json
writes out/<id>/review/sheet_NN.jpg and out/<id>/review/report.json
"""
import json, os, re, subprocess, sys, glob
import cairo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TW, TH, COLS, ROWS, STEP = 270, 480, 4, 3, 2.0


def sh(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def main(ep_path):
    ep = json.load(open(ep_path))
    eid = ep['id']
    od = os.path.join(ROOT, 'out', eid)
    rd = os.path.join(od, 'review')
    os.makedirs(rd, exist_ok=True)
    for f in glob.glob(os.path.join(rd, '*')):
        os.remove(f)
    video = os.path.join(od, f'{eid}.mp4')
    probe = json.loads(sh(['ffprobe', '-v', 'error', '-show_entries', 'format=duration,size:stream=width,height,r_frame_rate,codec_type',
                           '-of', 'json', video]).stdout)
    dur = float(probe['format']['duration'])
    # frames every STEP seconds
    sh(['ffmpeg', '-loglevel', 'error', '-y', '-i', video, '-vf', f'fps=1/{STEP},scale={TW}:{TH}', os.path.join(rd, 'f_%03d.png')])
    frames = sorted(glob.glob(os.path.join(rd, 'f_*.png')))
    per = COLS * ROWS
    for si in range(0, len(frames), per):
        surf = cairo.ImageSurface(cairo.FORMAT_RGB24, COLS * TW, ROWS * (TH + 34))
        ctx = cairo.Context(surf)
        ctx.set_source_rgb(1, 1, 1); ctx.paint()
        for k, fp in enumerate(frames[si:si + per]):
            x, y = (k % COLS) * TW, (k // COLS) * (TH + 34)
            img = cairo.ImageSurface.create_from_png(fp)
            ctx.set_source_surface(img, x, y + 34); ctx.paint()
            ctx.set_source_rgb(0, 0, 0); ctx.select_font_face('Inter', 0, 1); ctx.set_font_size(22)
            ctx.move_to(x + 8, y + 26); ctx.show_text(f't = {(si + k) * STEP:.0f}s')
        surf.write_to_png(os.path.join(rd, f'sheet_{si // per:02d}.png'))
        sh(['ffmpeg', '-loglevel', 'error', '-y', '-i', os.path.join(rd, f'sheet_{si // per:02d}.png'), '-q:v', '3',
            os.path.join(rd, f'sheet_{si // per:02d}.jpg')])
        os.remove(os.path.join(rd, f'sheet_{si // per:02d}.png'))
    for fp in frames:
        os.remove(fp)
    # loudness + silences
    ln = sh(['ffmpeg', '-i', video, '-af', 'loudnorm=print_format=json', '-f', 'null', '-']).stderr
    m = re.search(r'\{[^{}]*"input_i"[^{}]*\}', ln, re.S)
    loud = json.loads(m.group(0)) if m else {}
    sil = sh(['ffmpeg', '-i', video, '-af', 'silencedetect=noise=-40dB:d=1.5', '-f', 'null', '-']).stderr
    silences = [float(x) for x in re.findall(r'silence_duration: ([\d.]+)', sil)]
    scenes = ep['scenes']
    v = next(s for s in probe['streams'] if s['codec_type'] == 'video')
    report = dict(
        id=eid, duration_s=round(dur, 2), size_mb=round(int(probe['format']['size']) / 1e6, 1),
        width=v['width'], height=v['height'], fps=v['r_frame_rate'],
        integrated_loudness_lufs=loud.get('input_i'), true_peak_db=loud.get('input_tp'),
        silences_over_1_5s=silences,
        scenes=len(scenes),
        cutaways=sum(len(s.get('cuts', [])) for s in scenes),
        callouts=sum(len(s.get('callouts', [])) for s in scenes),
        chapters=sum(1 for s in scenes if s.get('chapter')),
        shots=[f"{s.get('env')}/{s.get('time', '')}/{s.get('shot', '')}" for s in scenes],
        spoken_words=sum(len((l['say'] if isinstance(l, dict) else l).split()) for s in scenes for l in s['lines']),
        title=ep.get('title'), title_len=len(ep.get('title', '')),
        hashtags=len(re.findall(r'#\w+', ep.get('caption', ''))),
        sources=ep.get('sources', []),
        sheets=sorted(os.path.basename(p) for p in glob.glob(os.path.join(rd, 'sheet_*.jpg'))),
    )
    json.dump(report, open(os.path.join(rd, 'report.json'), 'w'), indent=1, ensure_ascii=False)
    print(json.dumps(report, ensure_ascii=False))


if __name__ == '__main__':
    main(sys.argv[1])

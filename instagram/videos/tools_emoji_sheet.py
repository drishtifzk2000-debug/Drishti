# Turns animated WebP emoji into sprite sheets (PNG grid) + frame timing JSON, so the
# editor can show the exact frame for any video time. Usage: python3 -I tools_emoji_sheet.py <out_dir> <name=path.webp> ...
import sys, json, math
from PIL import Image, ImageSequence
out = sys.argv[1]; meta = {}
for arg in sys.argv[2:]:
    name, path = arg.split('=', 1)
    im = Image.open(path); frames = []; durs = []
    for fr in ImageSequence.Iterator(im):
        frames.append(fr.convert('RGBA').resize((256, 256), Image.LANCZOS)); durs.append(fr.info.get('duration', 40) or 40)
    step = max(1, len(frames) // 60)  # cap ~60 frames per sheet
    frames = frames[::step]; durs = [sum(durs[i:i + step]) for i in range(0, len(durs), step)][:len(frames)]
    cols = 8; rows = math.ceil(len(frames) / cols)
    sheet = Image.new('RGBA', (cols * 256, rows * 256))
    for i, f in enumerate(frames): sheet.paste(f, ((i % cols) * 256, (i // cols) * 256))
    sheet.save(f'{out}/{name}.png', optimize=True)
    meta[name] = {'n': len(frames), 'cols': cols, 'durs': durs}
    print(name, len(frames), sum(durs), 'ms')
json.dump(meta, open(f'{out}/emoji.json', 'w'))

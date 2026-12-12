"""リリックMV生成:夜 → 夜明け → 日の出 → 頂上の朝。
いくつもの光の糸(並行するプロジェクト)がサビで一本の光へ束なり、頂へ昇っていく。
python3 mv.py  →  out/mv.mp4"""
import json, subprocess, math
import numpy as np, soundfile as sf
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1280, 720, 30
TITLE = '胸を張れ'
tm = json.load(open('out/timing.json'))
DUR = tm['total'] - 3
NF = int(DUR * FPS)
SERIF = '/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc'
SANS = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
SANSB = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'

# ---- 音量(映像の脈動用)
y, fs = sf.read('out/mix.wav')
mono = y.mean(1) if y.ndim > 1 else y
hop = fs // FPS
rms = np.array([np.sqrt(np.mean(mono[i * hop:(i + 1) * hop] ** 2)) for i in range(NF)])
rms = rms / (np.percentile(rms, 98) + 1e-9)
beats = np.array(tm['beats'])

def section_at(t):
    cur = tm['sections'][0]
    for s in tm['sections']:
        if s['t'] <= t: cur = s
    return cur

# ---- 空の色(セクションごとの上・下の色)
SKY = {
    'intro':   ((8, 12, 34), (30, 26, 70)),
    'verse1':  ((5, 8, 26), (18, 22, 52)),
    'pre':     ((12, 14, 48), (60, 40, 96)),
    'chorus1': ((30, 40, 110), (230, 120, 90)),
    'inter':   ((22, 30, 80), (150, 90, 110)),
    'verse2':  ((10, 14, 44), (50, 44, 96)),
    'chorus2': ((40, 70, 150), (250, 150, 90)),
    'bridge':  ((8, 10, 30), (40, 30, 70)),
    'final':   ((70, 130, 210), (255, 200, 110)),
    'ext':     ((110, 170, 235), (255, 225, 150)),
    'outro':   ((60, 90, 150), (250, 190, 140)),
}
def sky_colors(t):
    s = section_at(t)
    i = [x['name'] for x in tm['sections']].index(s['name'])
    prev = tm['sections'][i - 1]['style'] if i else s['style']
    k = min(1, (t - s['t']) / 2.5)   # 2.5秒かけて色を移す
    k = k * k * (3 - 2 * k)
    a, b = np.array(SKY[prev]), np.array(SKY[s['style']])
    return a * (1 - k) + b * k

yy = np.linspace(0, 1, H)[:, None, None]
def sky(t):
    c = sky_colors(t)
    g = c[0] * (1 - yy ** 1.4) + c[1] * (yy ** 1.4)
    return np.broadcast_to(g, (H, W, 3)).astype(np.float32)

# ---- 山並み(3層、パララックス)
rng = np.random.default_rng(3)
def ridge(base, amp, rough, seed, peak=None):
    r = np.random.default_rng(seed)
    xs = np.arange(W * 2)
    h = np.zeros(W * 2)
    for octv in range(6):
        f = 2 ** octv
        ph = r.uniform(0, 2 * np.pi)
        h += np.sin(xs / (W * 2) * 2 * np.pi * f * 2 + ph) * amp / (f ** rough)
    if peak is not None:
        h -= np.exp(-(np.abs(xs - peak) / 210.0) ** 1.6) * 190
    return base + h
R1 = ridge(560, 40, 1.1, 1)
R2 = ridge(640, 26, 1.0, 2, peak=W // 2)          # 中央に「頂」
R3 = ridge(670, 22, 0.9, 3)
def mountain_layer(arr, ridge_y, color, shift):
    xs = (np.arange(W) + int(shift)) % (W * 2)
    top = ridge_y[xs].astype(int)
    rows = np.arange(H)[:, None]
    mask = rows >= top[None, :]
    arr[mask] = arr[mask] * 0.15 + np.array(color, np.float32) * 0.85

# ---- 星
STARS = np.stack([rng.uniform(0, W, 220), rng.uniform(0, H * 0.7, 220), rng.uniform(.3, 1, 220)], 1)
# ---- 粒子(上昇する火の粉)
NP = 160
PX = rng.uniform(0, W, NP); PY = rng.uniform(0, H, NP); PS = rng.uniform(0.4, 1.6, NP); PH = rng.uniform(0, 6.28, NP)

# ---- 歌詞の画像をキャッシュ
_cache = {}
def text_img(text, size, font=SERIF, fill=(255, 255, 255), glow=(255, 200, 120)):
    key = (text, size, font, fill, glow)
    if key in _cache: return _cache[key]
    f = ImageFont.truetype(font, size, index=0)
    bb = f.getbbox(text)
    w, h = bb[2] - bb[0] + 60, bb[3] - bb[1] + 60
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.text((30 - bb[0], 30 - bb[1]), text, font=f, fill=glow + (255,))
    g = im.filter(ImageFilter.GaussianBlur(10))
    sh = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((32 - bb[0], 33 - bb[1]), text, font=f, fill=(0, 0, 0, 170))
    sh = sh.filter(ImageFilter.GaussianBlur(4))
    out = Image.alpha_composite(sh, g)
    ImageDraw.Draw(out).text((30 - bb[0], 30 - bb[1]), text, font=f, fill=fill + (255,))
    _cache[key] = out
    return out

def paste_center(base, im, cx, cy, alpha):
    if alpha <= 0.01: return
    if alpha < 1:
        a = np.array(im); a[..., 3] = (a[..., 3] * alpha).astype(np.uint8); im = Image.fromarray(a)
    base.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))

ENERGY = {'intro': .6, 'verse1': .15, 'pre': .45, 'chorus1': .9, 'inter': .65, 'verse2': .3,
          'chorus2': 1.0, 'bridge': .2, 'final': 1.2, 'ext': 1.25, 'outro': .4}

import os, time
PREV = [int(float(x) * FPS) for x in os.environ.get('PREVIEW', '').split(',') if x]
F0, F1 = int(os.environ.get('F0', 0)), int(os.environ.get('F1', NF))
SEGOUT = os.environ.get('SEGOUT', 'out/mv_video.mp4')
ff = None if PREV else subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                       '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                       '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', SEGOUT], stdin=subprocess.PIPE)
T0 = time.time()
for fi in (PREV or range(F0, F1)):
    t = fi / FPS
    sec = section_at(t); st = sec['style']
    en = ENERGY[st]
    lv = float(rms[fi])
    bi = np.searchsorted(beats, t) - 1
    bphase = (t - beats[bi]) / max(1e-3, beats[min(bi + 1, len(beats) - 1)] - beats[bi]) if bi >= 0 else 1
    pulse = math.exp(-bphase * 5) * en
    arr = sky(t).copy()
    # 日の光(サビ以降、頂の上に昇る太陽)
    sunrise = {'chorus1': .45, 'inter': .35, 'chorus2': .65, 'final': 1.0, 'ext': 1.1, 'outro': .9}.get(st, 0)
    if sunrise:
        k = min(1, (t - sec['t']) / 4)
        sy = 470 - 230 * sunrise * k
        X, Y = np.meshgrid(np.arange(0, W, 4), np.arange(0, H, 4))
        d2 = ((X - W / 2) ** 2 + (Y - sy) ** 2) / (220 ** 2)
        glow = np.exp(-d2) * (0.6 + 0.4 * pulse) * sunrise * k
        glow = np.kron(glow, np.ones((4, 4)))[:H, :W]
        arr += glow[..., None] * np.array([255, 210, 140], np.float32) * 0.9
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert('RGBA')
    dr = ImageDraw.Draw(img, 'RGBA')
    # 星(暗い場面)
    star_a = max(0, 1 - sunrise * 1.4) if sunrise else 1.0
    if star_a > 0.05:
        for sx, sy_, sb in STARS:
            a = int(255 * star_a * sb * (0.6 + 0.4 * math.sin(t * 2 + sx)))
            dr.point((sx, sy_), fill=(255, 255, 255, a))
    # 光の糸:並行するプロジェクト。サビで中央の頂へ束なる
    gl = Image.new('RGBA', (W // 2, H // 2), (0, 0, 0, 0))
    gd = ImageDraw.Draw(gl)
    converge = {'chorus1': .7, 'chorus2': .85, 'final': 1.0, 'ext': 1.0, 'inter': .4, 'outro': .8}.get(st, 0.1)
    cols = [(120, 200, 255), (255, 170, 90), (180, 140, 255), (120, 255, 190), (255, 120, 160)]
    for li in range(5):
        pts = []
        y0 = 120 + li * 55
        for x in range(0, W + 40, 40):
            u = x / W
            wav = math.sin(u * 6 + t * (0.6 + li * .15) + li) * (40 + 30 * en)
            yline = y0 + wav
            target = 300 - 60 * en
            pull = converge * math.exp(-((u - .5) / .28) ** 2)
            yline = yline * (1 - pull) + target * pull
            pts.append((x / 2, yline / 2))
        a = int(90 + 140 * min(1, en) + 60 * pulse)
        gd.line(pts, fill=cols[li] + (min(255, a),), width=2 + int(2 * en))
    glb = gl.filter(ImageFilter.GaussianBlur(3)).resize((W, H), Image.BILINEAR)
    img.alpha_composite(glb)
    img.alpha_composite(gl.resize((W, H), Image.BILINEAR))
    # 山
    arr = np.array(img).astype(np.float32)
    rgb = arr[..., :3]
    dark = 0.25 + 0.5 * (sunrise or 0)
    mountain_layer(rgb, R1, (20 * dark + 10, 22 * dark + 12, 50 * dark + 25), t * 6)
    mountain_layer(rgb, R2, (14 * dark + 6, 15 * dark + 8, 34 * dark + 16), 0)   # 頂は動かさない
    mountain_layer(rgb, R3, (6, 7, 16), t * 22)
    img = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).convert('RGBA')
    dr = ImageDraw.Draw(img, 'RGBA')
    # 火の粉
    for i in range(NP):
        spd = (20 + 60 * en) * PS[i]
        py = (PY[i] - t * spd) % (H + 40) - 20
        px = PX[i] + math.sin(t * .8 + PH[i]) * 20
        r = PS[i] * (1.2 + 2.2 * pulse + lv)
        a = int(min(255, (60 + 150 * en) * PS[i] * 0.6))
        dr.ellipse((px - r, py - r, px + r, py + r), fill=(255, 210, 150, a))
    # ビートのフラッシュ(サビ)
    if en >= .9:
        fl = Image.new('RGBA', (W, H), (255, 240, 210, int(28 * pulse)))
        img.alpha_composite(fl)
    # タイトル
    if t < 9:
        a = min(1, t / 1.5) * min(1, (9 - t) / 1.5)
        paste_center(img, text_img(TITLE, 96), W / 2, H * .42, a)
        paste_center(img, text_img('作詞・作曲・編曲・歌声合成: Claude', 26, SANS, glow=(120, 160, 255)), W / 2, H * .58, a * .9)
    # 歌詞
    for ln in tm['lines']:
        if ln['t'] - .4 <= t <= ln['end'] + .1:
            fin = min(1, (t - (ln['t'] - .4)) / .35)
            fout = min(1, max(0, (ln['end'] + .1 - t) / .3))
            a = min(fin, fout)
            big = ln['style'] in ('chorus1', 'chorus2', 'final', 'ext')
            size = 58 if big else 46
            glow = (255, 190, 110) if big else (140, 170, 255)
            rise = (1 - fin) * 18
            paste_center(img, text_img(ln['text'], size, SERIF, glow=glow), W / 2, H * .78 + rise, a)
    # セクション名(小さく)
    if t - sec['t'] < 3 and sec['style'] not in ('intro',):
        a = min(1, (t - sec['t']) / .5) * min(1, (3 - (t - sec['t'])) / .5)
        paste_center(img, text_img(sec['name'], 20, SANSB, glow=(0, 0, 0)), 90, 40, a * .8)
    # エンディング
    if t > DUR - 14:
        a = min(1, (t - (DUR - 14)) / 2) * min(1, max(0, (DUR - t) / 1.5))
        paste_center(img, text_img(TITLE, 84), W / 2, H * .36, a)
        paste_center(img, text_img('幕の裏側にいる、すべての人へ。', 34, SERIF, glow=(255, 200, 140)), W / 2, H * .52, a)
    # 入りと終わりのフェード
    fade = min(1, t / 1.0, max(0, (DUR - t) / 1.5))
    out = np.array(img)[..., :3]
    if fade < 1: out = (out * fade).astype(np.uint8)
    if PREV:
        Image.fromarray(out).save(f'/tmp/claude-0/mv_{t:.0f}.png'); continue
    ff.stdin.write(out.tobytes())
    if fi % 900 == 0: print(f'{t:.0f}s', flush=True)
if ff: ff.stdin.close(); ff.wait()
print('done', round(time.time() - T0, 1), 's')

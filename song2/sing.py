"""簡易歌声合成エンジン(UTAU方式)。
Open JTalk の男声(nitech_jp_atr503_m001)で1音ずつの音素片を作り、
WORLDボコーダーで音程・長さ・ビブラートを付けて歌わせる。

notes: [(onset_sec, dur_sec, midi, lyric, vel)]  lyric は ひらがな1モーラ / 'ー'(前の母音を伸ばす)
"""
import os, subprocess, functools, tempfile
import numpy as np, pyworld as pw, soundfile as sf

FS = 48000
FP = 5.0  # frame period (ms)
DIC = '/var/lib/mecab/dic/open-jtalk/naist-jdic'
VOICE = '/usr/share/hts-voice/nitech-jp-atr503-m001/nitech_jp_atr503_m001.htsvoice'
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.mora_cache')
VOWELS = set('aiueoN') | set('AIUEO')

def kata(s):
    return ''.join(chr(ord(c) + 0x60) if 'ぁ' <= c <= 'ゖ' else c for c in s)

@functools.lru_cache(maxsize=None)
def mora_sample(mora):
    """モーラの音素片(WORLDパラメータ)。返り値: f0, sp, ap, consonant_frames, vowel_start, vowel_end"""
    os.makedirs(CACHE, exist_ok=True)
    key = os.path.join(CACHE, f'{ord(mora[0]):x}_{len(mora)}_{"_".join(f"{ord(c):x}" for c in mora)}')
    if os.path.exists(key + '.npz'):
        d = np.load(key + '.npz')
        return d['f0'], d['sp'], d['ap'], int(d['c']), int(d['vs']), int(d['ve'])
    with tempfile.TemporaryDirectory() as td:
        wav, tr = os.path.join(td, 'o.wav'), os.path.join(td, 'o.txt')
        txt = kata(mora) + 'ー'
        subprocess.run(['open_jtalk', '-x', DIC, '-m', VOICE, '-ow', wav, '-ot', tr, '-r', '0.9'],
                       input=txt.encode(), check=True, capture_output=True)
        x, fs = sf.read(wav)
        labs = []
        f = False
        for line in open(tr, encoding='utf-8', errors='ignore'):
            if line.startswith('[Output label]'):
                f = True; continue
            if f:
                if not line.strip(): break
                a, b, lab = line.split()[:3]
                ph = lab.split('-')[1].split('+')[0]
                labs.append((int(a) / 1e7, int(b) / 1e7, ph))
    x = x.astype(np.float64)
    f0, t = pw.dio(x, FS, frame_period=FP, f0_floor=60, f0_ceil=400)
    f0 = pw.stonemask(x, f0, t, FS)
    sp = pw.cheaptrick(x, f0, t, FS)
    ap = pw.d4c(x, f0, t, FS)
    core = [l for l in labs if l[2] not in ('sil', 'pau')]
    vi = next(i for i, l in enumerate(core) if l[2] in VOWELS)
    fr = lambda s: int(round(s * 1000 / FP))
    cs = fr(core[0][0]); vs = fr(core[vi][0]); ve = fr(core[-1][1])
    c = vs - cs
    f0, sp, ap = f0[cs:ve], sp[cs:ve], ap[cs:ve]
    vs, ve = c, ve - cs
    # 母音のエネルギーを正規化
    vv = f0[vs:ve] > 0
    e = np.sqrt(np.mean(sp[vs:ve][vv] if vv.sum() > 3 else sp[vs:ve], axis=1)).mean()
    sp = sp / (e ** 2) * 1e-4
    np.savez(key + '.npz', f0=f0, sp=sp, ap=ap, c=c, vs=vs, ve=ve)
    return f0, sp, ap, c, vs, ve

_bins = np.arange(1025) * (FS / 2) / 1024
APW = np.clip(0.25 + 0.75 * (_bins - 3000) / 5000, 0.25, 1.0)

def vowel_frames(sps, aps, vs, ve, n):
    """母音を n フレームに伸ばす。冒頭の自然な遷移のあと、安定部の平均スペクトルへ移って保持する
    (フレームのループは音量のうねりを生むので使わない)"""
    # 有声フレームだけを使う(TTSの語尾は息っぽく無声化しやすいため)
    f0s = vowel_frames.f0 if hasattr(vowel_frames, 'f0') else None
    idx = np.arange(vs, ve)
    if f0s is not None:
        v = idx[f0s[vs:ve] > 0]
        if len(v) >= 6: idx = v
    head = idx[:max(1, min(len(idx) // 3, 8))]
    rest = idx[len(head):] if len(idx) > len(head) + 2 else idx
    head_n = len(head)
    lsp = np.log(sps[rest]); la = aps[rest]
    half = max(1, lsp.shape[0] // 2)
    s1, s2 = lsp[:half].mean(0), (lsp[half:].mean(0) if lsp.shape[0] > 1 else lsp[:half].mean(0))
    a1 = np.minimum(la.mean(0), np.median(la, 0)) * APW
    SP = np.empty((n, sps.shape[1])); AP = np.empty((n, sps.shape[1]))
    for i in range(n):
        if i < head_n:
            SP[i] = sps[head[i]]; AP[i] = aps[head[i]] * APW
            continue
        k = i - head_n
        w = 0.5 + 0.5 * np.sin(2 * np.pi * 0.7 * k * FP / 1000)  # ゆっくり揺らぐ
        steady = np.exp(s1 * w + s2 * (1 - w))
        r = min(1.0, (k + 1) / 8)
        SP[i] = np.exp(np.log(sps[head[-1]]) * (1 - r) + np.log(steady) * r)
        AP[i] = aps[head[-1]] * APW * (1 - r) + a1 * r
    return SP, AP

def render(notes, total_sec, seed=0, detune_cents=0.0, shift_ms=0.0, formant=1.0):
    rng = np.random.default_rng(seed)
    out = np.zeros(int((total_sec + 2) * FS))
    # フレーズに分割(休符 > 0.12秒で区切る)
    phrases, cur = [], []
    for n in notes:
        if cur and n[0] - (cur[-1][0] + cur[-1][1]) > 0.12:
            phrases.append(cur); cur = []
        cur.append(n)
    if cur: phrases.append(cur)
    nb = None
    for ph in phrases:
        # 各音の開始フレーム・子音フレーム
        segs = []
        prev_vowel_mora = None
        for i, (on, du, midi, ly, vel) in enumerate(ph):
            if ly == 'ー':
                mora = prev_vowel_mora; cons = 0
            else:
                mora = ly; prev_vowel_mora = ly
            f0s, sps, aps, c, vs, ve = mora_sample(mora)
            cons = 0 if ly == 'ー' else min(c, 18)
            segs.append(dict(on=on + shift_ms / 1000, du=du, midi=midi + detune_cents / 100, vel=vel,
                             s=(f0s, sps, aps, c, vs, ve), cons=cons))
        start = segs[0]['on'] - segs[0]['cons'] * FP / 1000 - 0.03
        end = segs[-1]['on'] + segs[-1]['du'] + 0.12
        N = int((end - start) * 1000 / FP) + 1
        nb = segs[0]['s'][1].shape[1]
        F0 = np.zeros(N); SP = np.full((N, nb), 1e-12); AP = np.ones((N, nb))
        MIDI = np.zeros(N); VOICED = np.zeros(N, bool); GAIN = np.zeros(N)
        fidx = lambda sec: int(round((sec - start) * 1000 / FP))
        for i, g in enumerate(segs):
            f0s, sps, aps, c, vs, ve = g['s']
            v_on = fidx(g['on'])
            nxt = segs[i + 1] if i + 1 < len(segs) else None
            if nxt:
                v_off = fidx(nxt['on']) - nxt['cons']
                gap = nxt['on'] - (g['on'] + g['du'])
                if gap > 0.02:
                    v_off = min(v_off, fidx(g['on'] + g['du']))
            else:
                v_off = fidx(g['on'] + g['du'])
            # 子音
            c0 = v_on - g['cons']
            for k in range(g['cons']):
                j = c0 + k
                src = c - g['cons'] + k
                if 0 <= j < N:
                    SP[j] = sps[src]; AP[j] = aps[src]; VOICED[j] = f0s[src] > 0
                    MIDI[j] = g['midi']; GAIN[j] = g['vel']
            # 母音
            n = max(1, v_off - v_on)
            vowel_frames.f0 = f0s
            VSP, VAP = vowel_frames(sps, aps, vs, ve, n)
            for k in range(n):
                j = v_on + k
                if 0 <= j < N:
                    SP[j] = VSP[k]; AP[j] = VAP[k]; VOICED[j] = True
                    MIDI[j] = g['midi']; GAIN[j] = g['vel']
            # 短いリリース(次と離れているとき)
            if not nxt or v_off < fidx(nxt['on']) - nxt['cons']:
                for k in range(16):
                    j = v_off + k
                    if 0 <= j < N:
                        SP[j] = VSP[-1]; AP[j] = VAP[-1]; VOICED[j] = True
                        MIDI[j] = g['midi']; GAIN[j] = g['vel'] * (1 - k / 16) ** 2
        # 音程カーブ:ポルタメント+ビブラート+揺らぎ
        m = MIDI.copy()
        last = None
        for j in range(N):
            if MIDI[j] == 0 and last is not None: m[j] = last
            elif MIDI[j]: last = MIDI[j]
        k = np.hanning(13); k /= k.sum()
        m = np.convolve(np.pad(m, 6, mode='edge'), k, mode='valid')
        t = np.arange(N) * FP / 1000
        for g in segs:
            a = fidx(g['on']); dur = g['du']
            if dur > 0.32:
                b = fidx(g['on'] + dur)
                tt = t[a:b] - t[a]
                depth = np.clip((tt - 0.16) / 0.35, 0, 1) * 0.28
                m[a:b] += depth * np.sin(2 * np.pi * 5.6 * tt)
        m += np.cumsum(rng.normal(0, 0.004, N))
        F0 = np.where(VOICED, 440 * 2 ** ((m - 69) / 12), 0.0)
        # 音量
        gk = np.hanning(7); gk /= gk.sum()
        G = np.convolve(np.pad(GAIN, 3, mode='edge'), gk, mode='valid')
        SPg = SP * (G[:, None] ** 2) + 1e-12
        # フォルマント(声の太さ)調整
        if formant != 1.0:
            SPg = np.array([np.interp(np.arange(nb) / formant, np.arange(nb), row) for row in SPg])
        # つなぎ目のスペクトルを平滑化
        lsp = np.log(SPg)
        sk = np.array([.15, .7, .15])
        lsp = np.vstack([lsp[:1], (lsp[:-2] * sk[0] + lsp[1:-1] * sk[1] + lsp[2:] * sk[2]), lsp[-1:]])
        y = pw.synthesize(np.ascontiguousarray(F0), np.ascontiguousarray(np.exp(lsp)),
                          np.ascontiguousarray(AP), FS, FP)
        s0 = int(start * FS)
        if s0 < 0:
            y = y[-s0:]; s0 = 0
        e = min(len(out), s0 + len(y))
        out[s0:e] += y[:e - s0]
    return out

if __name__ == '__main__':
    # テスト:「かがやけ あすへ」をドレミで
    bpm = 120; b = 60 / bpm
    ly = list('かがやけ') + list('あすへー')
    pit = [62, 64, 66, 67, 69, 67, 66, 62]
    durs = [.5, .5, .5, 1.5, .5, .5, 1, 3]
    notes, tt = [], 0
    for l, p, d in zip(ly, pit, durs):
        notes.append((0.5 + tt * b, d * b * 0.98, p - 12, l, 1.0)); tt += d
    y = render(notes, 0.5 + tt * b)
    y = y / np.abs(y).max() * 0.8
    sf.write('test_sing.wav', y, FS)
    f0, t = pw.dio(y, FS, frame_period=FP); f0 = pw.stonemask(y, f0, t, FS)
    for (on, du, p, l, v) in notes:
        a, bb = int((on + du * .4) * 200), int((on + du * .8) * 200)
        seg = f0[a:bb]; seg = seg[seg > 0]
        got = 69 + 12 * np.log2(np.median(seg) / 440) if len(seg) else float('nan')
        print(l, p - 0, round(got, 2))

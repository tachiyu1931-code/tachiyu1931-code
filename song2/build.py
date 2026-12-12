"""新曲をまるごと生成:伴奏MIDI → 音源化、歌声合成、ミックス、歌詞タイミング(MV用)。
python3 build.py  →  out/song.mp3, out/instrumental.mid, out/timing.json"""
import re, json, random, struct, subprocess, os
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve
from score import SECTIONS, TEMPO, tr_mel
from lyrics import section_morae
import sing

random.seed(11)
OUT = 'out'; os.makedirs(OUT, exist_ok=True)
TPB = 480
PC = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
QUAL = {'': [0, 4, 7], 'm': [0, 3, 7], 'maj7': [0, 4, 7, 11], 'm7': [0, 3, 7, 10], '7': [0, 4, 7, 10],
        'sus4': [0, 5, 7], 'm6': [0, 3, 7, 9], 'add9': [0, 4, 7, 14], 'sus2': [0, 2, 7]}
CH_RE = re.compile(r'^([A-G][b#]?)(maj7|m7|m6|sus4|sus2|add9|m|7)?(?:/([A-G][b#]?))?$')

def pc(n):
    p = PC[n[0]]
    for a in n[1:]: p += 1 if a == '#' else -1
    return p % 12

def chord(sym):
    r, q, b = CH_RE.match(sym).groups()
    return pc(r), QUAL[q or ''], pc(b) if b else pc(r)

def note(s):
    m = re.match(r'([A-G][#b]?)(-?\d)', s)
    return 12 * (int(m.group(2)) + 1) + pc(m.group(1))

def parse_chords(bar):
    toks = bar.split()
    return [(t, 4 / len(toks)) for t in toks]

# ---------------- アコギのフォーム(標準チューニング、カポなし) ----------------
OPEN = [40, 45, 50, 55, 59, 64]
SHAPES = {
    'D': 'xx0232', 'A/C#': 'x42220', 'Bm7': 'x20202', 'G': '320033', 'A': 'x02220', 'D/F#': '2x0232',
    'Em7': '022030', 'Asus4': 'x02230', 'F#m7': '2x2220', 'Bb': 'x13331', 'C': 'x32010',
    'D7/F#': '2x0212', 'Gm6': '3x2333', 'D/A': 'x00232', 'Em7/A': 'x02030', 'A7': 'x02020',
    'Bm': 'x24432', 'F#7': '242322',
    'E': '022100', 'B/D#': 'x6444x', 'C#m7': 'x46454', 'E/G#': '4x2100', 'Bsus4': 'x24452',
    'B': 'x24442', 'E7/G#': '4x0100', 'Am6': 'x02212', 'E/B': 'x22100', 'F#m7/B': 'x2x222',
    'B7': 'x21202', 'G#m7': '4x444x', 'Esus4': '022200',
}
def gtr(sym):
    return [OPEN[i] + int(f) for i, f in enumerate(SHAPES[sym]) if f != 'x']
for sym in SHAPES:
    r, ivs, b = chord(sym)
    assert {p % 12 for p in gtr(sym)} <= {(r + i) % 12 for i in ivs} | {b}, sym

# ---------------- 時間軸 ----------------
BARS = []      # (bar_index, section_idx, bar_in_section, start_beat, [(sym, dur)])
SEC_START = []
bt = 0
for si, (name, chs, me, st) in enumerate(SECTIONS):
    SEC_START.append(bt)
    for bi, c in enumerate(chs):
        BARS.append((len(BARS), si, bi, bt, parse_chords(c)))
        bt += 4
TOTAL_BEATS = bt
NBARS = len(BARS)
RIT = [130, 118, 104, 88]
TEMPO_EV = [(0, TEMPO)] + [((NBARS - 4 + i) * 4, RIT[i]) for i in range(4)]
for sym in {s for b in BARS for s, _ in b[4]}:
    assert sym in SHAPES, sym

def b2s(beat):
    s, prev_b, prev_t = 0.0, 0, TEMPO_EV[0][1]
    for b0, t0 in TEMPO_EV[1:]:
        if beat <= b0: break
        s += (b0 - prev_b) * 60 / prev_t; prev_b, prev_t = b0, t0
    return s + (beat - prev_b) * 60 / prev_t

SEG = [(b[3] + sum(d for _, d in b[4][:k]), d, s) for b in BARS for k, (s, d) in enumerate(b[4])]
def chord_at(beat):
    cur = SEG[0][2]
    for st, d, s in SEG:
        if st <= beat + 1e-9: cur = s
        else: break
    return cur

# ---------------- MIDI イベント ----------------
CH = dict(agtr=0, egtr=1, piano=2, strings=3, bass=4, brass=5, lead=6, choir=7, timp=8, drums=9)
PROG = dict(agtr=25, egtr=30, piano=0, strings=48, bass=34, brass=61, lead=30, choir=52, timp=47)
EV = {k: [] for k in CH}

def add(trk, start, dur, p, v):
    v = max(1, min(127, int(v + random.randint(-4, 4))))
    s = int(round(start * TPB)); e = int(round((start + dur) * TPB)) - 6
    EV[trk].append((s, 0x90 | CH[trk], p, v)); EV[trk].append((max(e, s + 1), 0x80 | CH[trk], p, 0))

def voice(root, ivs, low):
    return sorted({low + ((root + iv - low) % 12) + (12 if iv >= 12 else 0) for iv in ivs})

def bn(pcv, low=28):
    return low + ((pcv - low) % 12)

STYLE = {
    #          agtr     egtr      piano    strings bass     drums      extra
    'intro':  dict(ag='strum', eg='power', pn='block', st=70, bs='eight', dr='rock', lead=True, lv=96),
    'verse1': dict(ag='arp', pn='arp', bs='whole', dr='v1', lv=60),
    'pre':    dict(ag='strum', eg='chug', pn='block', st=64, bs='eight', dr='pre', lv=84),
    'chorus1': dict(ag='power', eg='power', pn='block', st=86, bs='push', dr='rock', lv=100),
    'inter':  dict(ag='strum', eg='power', pn='block', st=70, bs='eight', dr='rock', lead=True, lv=96),
    'verse2': dict(ag='strum', eg='chug', pn='arp', st=50, bs='eight', dr='v2', lv=74),
    'chorus2': dict(ag='power', eg='power', pn='block', st=96, bs='push', dr='rock2', brass=True, lv=108),
    'bridge': dict(ag='arp', pn='arp', st=76, bs='whole', dr='bridge', lv=72),
    'final':  dict(ag='power', eg='power', pn='block', st=110, bs='push', dr='rock2', brass=True, choir=True, timp=True, lv=116),
    'ext':    dict(ag='power', eg='power', pn='block', st=112, bs='push', dr='rock2', brass=True, choir=True, timp=True, lv=118),
    'outro':  dict(ag='arp', pn='arp', st=60, bs='whole', dr='outro', lead=True, lv=70),
}
LEAD_MEL = {  # イントロ・間奏・アウトロのリード(サビの旋律を先に/もう一度聴かせる)
    'intro': [tr_mel(b, 12) for b in SECTIONS[3][2][:8]],
    'inter': [tr_mel(b, 12) for b in SECTIONS[3][2][:4]] * 2,
    'outro': [tr_mel(b, 14) for b in SECTIONS[3][2][:3]] + ['A5:4', 'G#5:2 E5:2', 'C6:2 A5:2', 'A5:4', 'G#5:4'],
}

STR_GAP = 0.03
def stroke(t, sym, kind, vel, dur):
    ns = gtr(sym)
    if kind == 'U': ns = list(reversed(ns[-4:])); vel -= 8
    if kind == 'X':
        for k, p in enumerate(ns): add('agtr', t + k * 0.02, 0.12, p, vel * 0.55)
        return
    for k, p in enumerate(ns): add('agtr', t + k * STR_GAP, max(.2, dur - k * STR_GAP), p, vel - k * 2)

PAT = {
    'strum': [('D', 0), (None, 0), ('D', 0), ('U', 0), (None, 0), ('U', 0), ('D', 0), ('U', 0)],
    'power': [('D', 1), (None, 0), ('X', 0), ('U', 0), ('D', 0), ('U', 1), ('X', 0), ('U', 1)],
}

def is_last_bar(bi, si):
    return bi == len(SECTIONS[si][1]) - 1

for (gi, si, bi, t, chords) in BARS:
    name, _, _, stname = SECTIONS[si]
    S = STYLE[stname]
    final_bar = gi == NBARS - 1
    ring = 8 if final_bar else 0
    vel = S['lv']
    changes = {round(st - t, 3) for st, d, s in SEG if t <= st < t + 4}
    push_ok = S['ag'] == 'power' and not final_bar
    # --- アコギ
    if final_bar:
        stroke(t, chords[0][0], 'D', 100, 4 + ring)
    elif S['ag'] == 'arp':
        bt_ = t
        for sym, d in chords:
            ns = gtr(sym); order = [ns[0], ns[-3], ns[-2], ns[-1], ns[1], ns[-1], ns[-2], ns[-3]]
            for i in range(int(d * 2)):
                add('agtr', bt_ + i * .5, d - i * .5, order[i % 8], vel - 8 + (8 if i == 0 else 0))
            bt_ += d
    else:
        pat = PAT['power' if S['ag'] == 'power' else 'strum']
        for i, (kind, acc) in enumerate(pat):
            pos = i * .5
            changed = pos in changes and pos > 0
            if kind is None and not changed: continue
            if changed and kind in (None, 'X', 'U'): kind, acc = 'D', 1
            sym = chord_at(t + 4) if (i == 7 and push_ok) else chord_at(t + pos)
            nxt = next((j for j in range(i + 1, 8) if pat[j][0] is not None), 8)
            stroke(t + pos, sym, kind, vel - 14 + (20 if acc else 0), (nxt - i) * .5)
    # --- エレキ(パワーコード)
    eg = S.get('eg')
    if eg and not final_bar:
        if eg == 'chug':
            for i in range(8):
                sym = chord_at(t + i * .5); r = bn(chord(sym)[2], 40)
                for p in (r, r + 7): add('egtr', t + i * .5, .3, p, vel - 18 + (10 if i % 2 == 0 else 0))
        else:
            hits = sorted({0, 2.5, 3.5} | {c for c in changes if c > 0})
            for k, h in enumerate(hits):
                sym = chord_at(t + 4) if (h == 3.5 and push_ok) else chord_at(t + h)
                r = bn(chord(sym)[2], 40)
                nxt = hits[k + 1] if k + 1 < len(hits) else 4.5
                for p in (r, r + 7, r + 12): add('egtr', t + h, nxt - h - .05, p, vel - 16)
    elif eg and final_bar:
        r = bn(chord(chords[0][0])[2], 40)
        for p in (r, r + 7, r + 12): add('egtr', t, 4 + ring, p, 100)
    # --- ピアノ・ストリングス・ブラス・クワイア
    bt_ = t
    for sym, d in chords:
        root, ivs, bass = chord(sym); L = d + ring
        if S['pn'] == 'arp':
            vc = voice(root, ivs, 60) + [voice(root, [0], 72)[0]]
            add('piano', bt_, L, bn(bass, 40), vel - 10)
            for i in range(int(d * 2)):
                add('piano', bt_ + i * .5, .5, vc[[0, 1, 2, 3, 2, 1, 2, 3][i % 8] % len(vc)], vel - 20)
        else:
            add('piano', bt_, L, bn(bass, 40), vel - 16)
            for i in range(int(d)):
                for p in voice(root, ivs, 62): add('piano', bt_ + i, 1 if not ring else L - i, p, vel - 22 - (0 if i % 2 == 0 else 8))
        if 'st' in S:
            for p in voice(root, ivs, 60): add('strings', bt_, L, p, S['st'] - 10)
            if S['st'] > 85:
                add('strings', bt_, L, voice(root, ivs, 72)[-1], S['st'] - 18)
        if S.get('choir'):
            for p in voice(root, ivs[:3], 57): add('choir', bt_, L, p, 70)
        if S.get('timp') and bt_ == t:
            add('timp', bt_, 1.5, bn(root, 36), 100)
        bt_ += d
    if S.get('brass') and not final_bar:
        for h in (2.5, 3.5):
            sym = chord_at(t + 4) if h == 3.5 else chord_at(t + h)
            r, ivs, _ = chord(sym)
            for p in voice(r, ivs[:3], 58): add('brass', t + h, .35, p, 86 if stname == 'chorus2' else 98)
    elif S.get('brass') and final_bar:
        r, ivs, _ = chord(chords[0][0])
        for p in voice(r, ivs[:3], 58): add('brass', t, 4 + ring, p, 100)
    # --- ベース
    bs = S['bs']
    if bs == 'whole' or final_bar:
        bt_ = t
        for sym, d in chords:
            add('bass', bt_, d + ring, bn(chord(sym)[2]), vel - 6); bt_ += d
    else:
        for i in range(8):
            pos = i * .5
            sym = chord_at(t + 4) if (i == 7 and bs == 'push') else chord_at(t + pos)
            acc = bs == 'push' and (i in (0, 5, 7) or pos in changes)
            add('bass', t + pos, .45, bn(chord(sym)[2]), vel - 10 + (12 if acc else 0))
    # --- ドラム
    K, SN, SS, HH, OH, RD, CR, T1, T2, T3 = 36, 38, 37, 42, 46, 51, 49, 50, 47, 43
    dr = S['dr']
    last = is_last_bar(bi, si)
    def d(beat, p, v, L=.25): add('drums', t + beat, L, p, v)
    if bi == 0 and dr in ('rock', 'rock2', 'pre'):
        d(0, CR, 112, 2)
    if final_bar:
        d(0, CR, 124, 6); d(0, K, 124); d(0, T3, 110)
    elif dr in ('rock', 'rock2'):
        hard = dr == 'rock2'
        for h in (0, 1.5, 2.5) + ((3.5,) if bs == 'push' else ()):
            d(h, K, 110 if h in (0, 3.5) else 96)
        for h in (1, 3): d(h, SN, 118 if hard else 108)
        cym = RD if hard else HH
        for i in range(8): d(i * .5, cym, 76 + (14 if i % 2 == 0 else 0))
        if bi % 4 == 0 and bi: d(0, CR, 108, 2)
        if bs == 'push' and bi % 8 == 7 and not last:
            d(3.5, CR, 120, 2)   # キメ:食いでクラッシュ
        if last:
            for i in range(8, 16): d(i * .25, SN if i < 12 else [T1, T1, T2, T3][i - 12], 70 + i * 3)
    elif dr == 'v1':
        if bi >= 8:
            d(0, K, 80); d(2, K, 72)
            for h in (1, 3): d(h, SS, 70)
            for i in range(8): d(i * .5, HH, 48 + (8 if i % 2 == 0 else 0))
            if last:
                for i in range(12, 16): d(i * .25, SN, 70 + i * 2)
    elif dr == 'v2':
        d(0, K, 96); d(1.5, K, 80); d(2.5, K, 88)
        for h in (1, 3): d(h, SN, 98)
        for i in range(8): d(i * .5, HH, 60 + (10 if i % 2 == 0 else 0))
        if last:
            for i in range(12, 16): d(i * .25, SN, 80 + i * 2)
    elif dr == 'pre':
        for h in (0, 1, 2, 3): d(h, K, 92)
        for h in (1, 3): d(h, SN, 100)
        for i in range(8): d(i * .5, T3 if bi < 4 else HH, 64 + bi * 3)
        if bi >= 6:
            for i in range(16): d(i * .25, SN, 60 + bi * 4 + i * 2)
    elif dr == 'bridge':
        if bi >= 8:
            d(0, K, 80 + (bi - 8) * 4)
            if bi >= 10: d(2, K, 80 + (bi - 8) * 4)
            n = 4 if bi < 12 else 8 if bi < 14 else 16
            for i in range(n): d(i * 4 / n, SN, 54 + (bi - 8) * 7 + i)
            if bi == 15:
                for i in range(8, 16): d(i * .25, [T1, T1, T2, T2, T3, T3, SN, SN][i - 8], 100 + i)
    elif dr == 'outro':
        if bi < 4:
            d(0, K, 90); d(2, SN, 96)
            for i in range(4): d(i, RD, 70)
            if bi == 0: d(0, CR, 110, 2)
    # --- リード
    if S.get('lead') and stname in LEAD_MEL:
        mel = LEAD_MEL[stname][bi]
        mt = t
        for tok in mel.split():
            nm, du = tok.split(':'); du = float(du)
            if nm not in ('r', '~'):
                add('lead', mt, du * .95 + (ring if final_bar else 0), note(nm), 92 if stname != 'outro' else 70)
            mt += du

# ---------------- MIDI 書き出し ----------------
def vlq(n):
    b = [n & 0x7F]; n >>= 7
    while n: b.append(0x80 | (n & 0x7F)); n >>= 7
    return bytes(reversed(b))

def track(name, evs, pre=b''):
    data = b'\x00\xff\x03' + vlq(len(name.encode())) + name.encode() + pre
    last = 0
    for e in sorted(evs, key=lambda e: (e[0], 0 if e[1] == 'meta' else (1 if (e[1] & 0xF0) == 0x80 else 2))):
        data += vlq(e[0] - last); last = e[0]
        data += e[2] if e[1] == 'meta' else bytes([e[1], e[2], e[3]])
    return b'MTrk' + struct.pack('>I', len(data) + 4) + data + b'\x00\xff\x2f\x00'

meta = [(0, 'meta', b'\xff\x58\x04\x04\x02\x18\x08')]
for b0, t0 in TEMPO_EV:
    meta.append((b0 * TPB, 'meta', b'\xff\x51\x03' + int(60e6 / t0).to_bytes(3, 'big')))
for si, (name, *_ ) in enumerate(SECTIONS):
    nb_ = name.encode(); meta.append((SEC_START[si] * TPB, 'meta', b'\xff\x06' + vlq(len(nb_)) + nb_))
chunks = [track('Tempo', meta)]
VOL = dict(agtr=100, egtr=78, piano=80, strings=88, bass=108, brass=86, lead=84, choir=70, timp=90, drums=112)
for k, ev in EV.items():
    c = CH[k]
    pre = b'\x00' + bytes([0xB0 | c, 7, VOL[k]]) + b'\x00' + bytes([0xB0 | c, 91, 50])
    pan = dict(agtr=40, egtr=88, piano=64, strings=64, lead=70, brass=58).get(k, 64)
    pre += b'\x00' + bytes([0xB0 | c, 10, pan])
    if k != 'drums': pre += b'\x00' + bytes([0xC0 | c, PROG[k]])
    chunks.append(track(k, ev, pre))
with open(f'{OUT}/instrumental.mid', 'wb') as f:
    f.write(b'MThd' + struct.pack('>IHHH', 6, 1, len(chunks), TPB) + b''.join(chunks))

# ---------------- 歌のノート列 ----------------
KEY_ROOT = {'D': 2, 'E': 4}
def diatonic_down3(m, key):
    scale = sorted({(KEY_ROOT[key] + i) % 12 for i in (0, 2, 4, 5, 7, 9, 11)})
    c = m - 1
    found = 0
    while True:
        if c % 12 in scale:
            found += 1
            if found == 2: return c
        c -= 1

VOC, TIMING = [], []
for si, (name, chs, me, stname) in enumerate(SECTIONS):
    if not me: continue
    mor = section_morae(name)
    mi = 0; beat = SEC_START[si]
    key = 'E' if stname in ('final', 'ext') else 'D'
    vel = {'verse1': .78, 'verse2': .85, 'pre': .9, 'bridge': .85}.get(stname, 1.0)
    for bar in me:
        for tok in bar.split():
            nm, du = tok.split(':'); du = float(du)
            if nm == 'r':
                pass
            elif nm == '~':
                VOC[-1]['dur_b'] += du
            else:
                m = mor[mi]; mi += 1
                VOC.append(dict(beat=beat, dur_b=du, midi=note(nm), mora=m['mora'], sok=m['sokuon'],
                                sec=name, style=stname, key=key, vel=vel, line=m['line'], first=m['first'], disp=m['disp']))
            beat += du
    assert mi == len(mor), name

notes_lead, notes_dbl, notes_harm = [], [], []
for i, v in enumerate(VOC):
    on = b2s(v['beat']); off = b2s(v['beat'] + v['dur_b'])
    dur = off - on
    nxt = VOC[i + 1] if i + 1 < len(VOC) else None
    if nxt and nxt['sok']:
        dur = max(0.06, dur - 0.09)          # 「っ」:次の音の前に一瞬止める
    elif nxt and abs(b2s(nxt['beat']) - off) < 1e-6:
        dur = dur                             # レガート
    else:
        dur *= 0.94
    n = (on, dur, v['midi'], v['mora'], v['vel'])
    notes_lead.append(n)
    if v['style'] in ('chorus1', 'chorus2', 'final', 'ext'):
        notes_dbl.append(n)
    if v['style'] in ('chorus2', 'final', 'ext'):
        notes_harm.append((on, dur, diatonic_down3(v['midi'], v['key']), v['mora'], v['vel'] * .8))
    if v['first']:
        TIMING.append(dict(t=on, sec=v['sec'], text=v['disp'], style=v['style']))
for k in range(len(TIMING)):
    TIMING[k]['end'] = TIMING[k + 1]['t'] if k + 1 < len(TIMING) else TIMING[k]['t'] + 6
    if k + 1 < len(TIMING) and TIMING[k]['end'] - TIMING[k]['t'] > 7:
        TIMING[k]['end'] = TIMING[k]['t'] + 6

TOTAL_SEC = b2s(TOTAL_BEATS) + 5
json.dump(dict(total=TOTAL_SEC, lines=TIMING,
               sections=[dict(name=n, t=b2s(SEC_START[i]), style=s) for i, (n, c, m, s) in enumerate(SECTIONS)],
               beats=[b2s(b) for b in range(0, TOTAL_BEATS + 1)]),
          open(f'{OUT}/timing.json', 'w'), ensure_ascii=False, indent=1)

# ---------------- 音源化・歌声・ミックス ----------------
FS = sing.FS
subprocess.run(['fluidsynth', '-ni', '-g', '0.35', '-r', str(FS), '-F', f'{OUT}/inst.wav',
                '/usr/share/sounds/sf2/FluidR3_GM.sf2', f'{OUT}/instrumental.mid'], check=True, capture_output=True)
inst, _ = sf.read(f'{OUT}/inst.wav')

print('singing lead...'); lead = sing.render(notes_lead, TOTAL_SEC, seed=1)
print('singing double...'); dbl = sing.render(notes_dbl, TOTAL_SEC, seed=2, detune_cents=-9, shift_ms=18)
print('singing harmony...'); harm = sing.render(notes_harm, TOTAL_SEC, seed=3, detune_cents=6, shift_ms=-10)

def hp(x, f): return sosfilt(butter(2, f, 'hp', fs=FS, output='sos'), x)
def lp(x, f): return sosfilt(butter(2, f, 'lp', fs=FS, output='sos'), x)
def comp(x, thr=0.25, ratio=3.0):
    env = np.sqrt(np.convolve(x ** 2, np.ones(480) / 480, mode='same')) + 1e-9
    g = np.where(env > thr, (thr + (env - thr) / ratio) / env, 1.0)
    g = np.convolve(g, np.ones(960) / 960, mode='same')
    return x * g
def norm(x): return x / (np.abs(x).max() + 1e-9)

rng = np.random.default_rng(0)
L = int(2.2 * FS)
tt = np.arange(L) / FS
ir_l = rng.normal(size=L) * np.exp(-tt * 3.2); ir_r = rng.normal(size=L) * np.exp(-tt * 3.2)
ir_l = lp(ir_l, 6000); ir_r = lp(ir_r, 6000)
pre_d = int(0.03 * FS)
ir_l = np.concatenate([np.zeros(pre_d), ir_l]); ir_r = np.concatenate([np.zeros(pre_d), ir_r])
ir_l /= np.sqrt((ir_l ** 2).sum()); ir_r /= np.sqrt((ir_r ** 2).sum())

def prep(x):
    x = hp(norm(x), 110)
    # 2〜4kHz を少し持ち上げて言葉をはっきり
    x = x + 0.35 * hp(lp(x, 4500), 2000)
    return comp(norm(x))

lead_p, dbl_p, harm_p = prep(lead), prep(dbl), prep(harm)
n = max(len(inst), len(lead_p))
def fit(x):
    y = np.zeros(n); y[:min(n, len(x))] = x[:n]; return y
lead_p, dbl_p, harm_p = fit(lead_p), fit(dbl_p), fit(harm_p)
if inst.ndim == 1: inst = np.stack([inst, inst], 1)
I = np.zeros((n, 2)); I[:len(inst)] = inst[:n]
voc_l = lead_p * 1.0 + dbl_p * 0.32 * 1.0 + harm_p * 0.30 * 0.8
voc_r = lead_p * 1.0 + dbl_p * 0.32 * 0.6 + harm_p * 0.30 * 1.0
dry = np.stack([voc_l, voc_r], 1)
wet = np.stack([fftconvolve(voc_l, ir_l)[:n], fftconvolve(voc_r, ir_r)[:n]], 1)
VOX = dry + 0.22 * wet / (np.abs(wet).max() + 1e-9) * np.abs(dry).max()
inst_lvl = np.sqrt(np.mean(I ** 2)); vox_lvl = np.sqrt(np.mean(VOX ** 2))
mix = I + VOX * (inst_lvl / vox_lvl) * 1.05
mix = mix / np.abs(mix).max() * 0.95
sf.write(f'{OUT}/mix.wav', mix, FS)
sf.write(f'{OUT}/vocal_only.wav', norm(VOX) * 0.9, FS)
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f'{OUT}/mix.wav', '-af',
                'acompressor=threshold=0.25:ratio=2.5:attack=10:release=200,loudnorm=I=-14:TP=-1.2:LRA=9',
                '-ar', '48000', '-b:a', '256k', f'{OUT}/song.mp3'], check=True)
print(f'done: {NBARS} bars, {TOTAL_SEC - 5:.1f} sec')

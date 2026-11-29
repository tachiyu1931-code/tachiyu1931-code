"""バラード「遥かなる頂」 v2 — アコースティックギター(カポ3)伴奏版。
依存ライブラリなし。 python3 compose.py で ballad.mid と GUITAR.md を出力。"""
import re, random, struct

random.seed(7)
TPB = 480
PC = {'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}
QUAL = {'':[0,4,7],'m':[0,3,7],'maj7':[0,4,7,11],'m7':[0,3,7,10],'7':[0,4,7,10],
        'sus4':[0,5,7],'7sus4':[0,5,7,10],'m6':[0,3,7,9],'add9':[0,4,7,14],'sus2':[0,2,7]}
CH_RE = re.compile(r'^([A-G][b#]?)(maj7|m7|m6|7sus4|sus4|sus2|add9|m|7)?(?:/([A-G][b#]?))?$')
NAMES = ['C','Db','D','Eb','E','F','F#','G','Ab','A','Bb','B']

def pc(name):
    p = PC[name[0]]
    for a in name[1:]:
        p += -1 if a == 'b' else 1
    return p % 12

def note(s):
    m = re.match(r'^([A-G][b#]?)(-?\d)$', s)
    acc = m.group(1)[1:]
    return 12 * (int(m.group(2)) + 1) + PC[m.group(1)[0]] + (-1 if acc == 'b' else 1 if acc == '#' else 0)

def chord(sym):
    r, q, b = CH_RE.match(sym).groups()
    return pc(r), QUAL[q or ''], pc(b) if b else pc(r)

def parse_bar(s, kind):
    toks = s.split()
    if kind == 'chord' and all(':' not in t for t in toks):
        return [(t, 4 / len(toks)) for t in toks]
    out = []
    for t in toks:
        n, d = t.split(':')
        out.append((None if n == 'r' else (n if kind == 'chord' else note(n)), float(d)))
    return out

def up(bar, n):
    out = []
    for t in bar.split():
        nm, d = t.split(':')
        if nm == 'r':
            out.append(t); continue
        m = note(nm) + n
        out.append(f'{NAMES[m % 12]}{m // 12 - 1}:{d}')
    return ' '.join(out)

# ---------------- アコギ:カポ3 のフォーム ----------------
# 実音コード → (フォーム名, 6弦→1弦のフレット。x=ミュート、数字はカポからのフレット)
CAPO = 3
OPEN = [40, 45, 50, 55, 59, 64]
SHAPES = {
    'Eb': ('C', 'x32010'),      'Ebadd9': ('Cadd9', 'x32033'), 'Eb/G': ('C/E', '032010'),
    'Eb7/Db': ('C7/B♭', 'x12010'),
    'Bb': ('G', '320033'),      'Bb/D': ('G/B', 'x20033'),    'Bb/Ab': ('G/F', '1x0003'),
    'Bbsus4': ('Gsus4', '3x0013'), 'Bb7': ('G7', '320001'),
    'Cm': ('Am', 'x02210'),     'Cm/Bb': ('Am/G', '3x2210'),  'Cm7': ('Am7', 'x02010'),
    'Gm/Bb': ('Em/G', '3x2000'), 'Gm7': ('Em7', '022030'),
    'Abmaj7': ('Fmaj7', 'xx3210'), 'Ab/Eb': ('F/C', 'x33211'), 'Ab/Bb': ('F/G', '3x3211'),
    'Abm6': ('Fm6', 'xx0111'),
    'Fm7': ('Dm7', 'xx0211'),
    'C7': ('A7', 'x02020'),     'C7sus4': ('A7sus4', 'x02030'),
    'Gsus4': ('Esus4', '022200'), 'G7': ('E7', '020100'),
    'Dbmaj7': ('B♭maj7', 'x13231'),
    # ---- 大サビ(F)以降:同じカポ3のまま D のフォームになる ----
    'F': ('D', 'xx0232'),       'F7/Eb': ('D7/C', 'x30212'),  'Fsus2': ('Dsus2', 'xx0230'),
    'Fadd9': ('Dadd9', 'xx4230'),
    'Bbmaj7': ('Gmaj7', '320002'), 'Bb/F': ('G/D', 'xx0433'), 'Bbm6': ('Gm6', '3x233x'),
    'Bbm6/F': ('Gm6/D', 'xx0330'),
    'C': ('A', 'x02220'),       'C/Bb': ('A/G', '3x2220'),    'Csus4': ('Asus4', 'x02230'),
    'Am7': ('F#m7', '2x222x'),  'Dm7': ('Bm7', 'x20202'),     'D7': ('B7', 'x21202'),
}

def gtr(sym):
    frets = SHAPES[sym][1]
    return [(i, OPEN[i] + CAPO + int(f)) for i, f in enumerate(frets) if f != 'x']

for sym in SHAPES:  # フォームが実音コードの構成音だけで鳴っているか検証
    root, ivs, bass = chord(sym)
    allowed = {(root + iv) % 12 for iv in ivs} | {bass}
    got = {p % 12 for _, p in gtr(sym)}
    assert got <= allowed, (sym, [NAMES[x] for x in got - allowed])

# ---------------- 楽曲データ ----------------
# 調:E♭メジャー(英雄の調)→ 大サビで Fメジャーへ全音転調 / 4/4 / ♩=78
A_CH = ['Eb Bb/D', 'Cm7 Gm/Bb', 'Abmaj7 Eb/G', 'Fm7:2 Bbsus4:1 Bb:1',
        'Eb Bb/D', 'Cm7 Gm/Bb', 'Abmaj7 Fm7', 'Bbsus4:2 Bb:2']
A_ME = ['r:1 Bb3:.5 Eb4:.5 F4:1.5 D4:.5', 'Eb4:1 G4:1 G4:1.5 F4:.5',
        'C4:.5 Eb4:.5 Ab4:1 G4:1 Eb4:1', 'F4:1.5 Eb4:.5 Eb4:1 D4:1',
        'r:1 Bb3:.5 Eb4:.5 F4:.5 G4:.5 Ab4:.5 Bb4:.5', 'C5:1.5 Bb4:.5 G4:1 F4:1',
        'Eb4:.5 F4:.5 G4:.5 Ab4:.5 Ab4:1 C5:1', 'Bb4:3 r:1']
B_CH = ['Abmaj7', 'Bb/Ab', 'Gm7', 'C7', 'Fm7', 'Gm7', 'Abmaj7', 'Ab/Bb:2 Bb7:2']
B_ME = ['r:.5 C5:.5 C5:.5 Bb4:.5 C5:1 Eb5:1', 'D5:1.5 C5:.5 Bb4:2',
        'r:.5 Bb4:.5 Bb4:.5 Ab4:.5 Bb4:1 D5:1', 'C5:1.5 Bb4:.5 E4:1 G4:1',
        'Ab4:1 C5:1 F5:1.5 Eb5:.5', 'D5:1 Eb5:.5 F5:.5 G5:2',
        'Ab5:1.5 G5:.5 Eb5:1 C5:1', 'C5:1 Eb5:1 F5:2']
SABI_CH = ['Abmaj7:3 Bb:1', 'Gm7 Cm7', 'Fm7 Bb7', 'Eb Eb7/Db',
           'Abmaj7 Bb/Ab', 'Gm7 C7', 'Fm7 Abm6', 'Bbsus4:2 Bb7:2']
# v2 サビ:音域 B♭4〜C6(1オクターブ+2度)。8分の動きを増やし、3拍裏・4拍裏の「食い」で前へ押す
SABI_ME = ['Eb5:.5 F5:.5 G5:.5 Ab5:1 G5:.5 F5:.5 Bb5:.5',
           'Bb5:1 G5:.5 F5:.5 Eb5:.5 G5:.5 C6:1',
           'Ab5:1 G5:.5 F5:.5 D5:.5 F5:.5 Ab5:.5 G5:.5',
           'G5:1.5 Eb5:.5 Bb4:.5 Db5:.5 Eb5:.5 F5:.5',
           'G5:.5 Ab5:.5 C6:1 Bb5:.5 Ab5:.5 F5:.5 Bb5:.5',
           'Bb5:.5 C6:.5 Bb5:.5 G5:.5 E5:.5 G5:.5 Bb5:.5 C6:.5',
           'C6:1 Ab5:.5 F5:.5 Ab5:.5 F5:.5 Eb5:.5 Cb5:.5',
           'C5:.5 Eb5:1.5 D5:1.5 Bb4:.5']
INTRO_CH = SABI_CH[:3] + ['Bbsus4:2 Bb:2']
INTRO_ME = [up(b, -12) for b in SABI_ME[:3]] + ['Eb4:2 D4:2']
INTER_CH = ['Ebadd9', 'Ab/Eb', 'Eb', 'Bbsus4:2 Bb:2']
INTER_ME = ['Eb5:4', 'C5:1 Bb4:1 Ab4:2', 'G4:2 Bb4:2', 'Eb5:2 D5:2']
C_CH = ['Cm Cm/Bb', 'Abmaj7', 'Fm7', 'Gsus4:2 G7:2',
        'Abmaj7', 'Bb/Ab', 'Dbmaj7', 'C7sus4:2 C7:2']
C_ME = ['C5:2 D5:1 Eb5:1', 'C5:2 Bb4:1 Ab4:1', 'Ab4:1.5 C5:.5 F5:2', 'C5:2 B4:2',
        'C5:.5 Eb5:.5 G5:3', 'F5:1 D5:1 F5:1 Bb5:1', 'Ab5:2 F5:1 Ab5:1', 'G5:2 F5:1 E5:1']
OSABI_CH = ['Bbmaj7:3 C:1', 'Am7 Dm7', 'Gm7 C7', 'F F7/Eb',
            'Bbmaj7 C/Bb', 'Am7 D7', 'Gm7 Bbm6', 'Csus4:2 C7:2']
OSABI_ME = [up(b, 2) for b in SABI_ME]
TAG_CH = ['Gm7 Am7', 'Bbmaj7 C', 'Dbmaj7 Eb', 'Fadd9']
TAG_ME = ['G5:1 A5:1 Bb5:1 C6:1', 'A5:2 G5:1 C6:1', 'C6:2 Bb5:2', 'C6:4']
OUT_CH = ['F', 'Bb/F', 'F', 'Bbm6/F', 'Fsus2', 'Fadd9']
OUT_ME = ['C5:2 F5:2', 'D5:2 F5:2', 'C5:4', 'Db5:2 F5:2', 'C5:2 G5:2', 'F5:4']

S = []
def sec(name, chords, melody, lead='vocal', **style):
    S.append(dict(name=name, chords=[parse_bar(c, 'chord') for c in chords],
                  melody=[parse_bar(m, 'mel') for m in melody], lead=lead, style=style))

# gtr: (奏法, 音量)  arp=指弾きアルペジオ / strum=ストローク / power=アクセント付き強ストローク
sec('Intro', INTRO_CH, INTRO_ME, lead='piano', gtr=('arp', 50))
sec('Aメロ1', A_CH, A_ME, gtr=('arp', 54), mel=68)
sec('Bメロ1', B_CH, B_ME, gtr=('arp', 62), strings=48, bass=('whole', 55), mel=76)
sec('サビ1', SABI_CH, SABI_ME, gtr=('power', 82), strings=74, bass=('power', 84),
    drums='power1', mel=96, crash=True, accent=True)
sec('間奏', INTER_CH, INTER_ME, lead='piano', gtr=('arp', 64), strings=50, bass=('whole', 65))
sec('Aメロ2', A_CH, A_ME, gtr=('arp', 60), strings=36, bass=('whole', 62), drums='soft', mel=74)
sec('Bメロ2', B_CH, B_ME, gtr=('arp', 68), strings=62, bass=('half', 75),
    drums='light', mel=84, fill=True, strum_from=6)
SABI2_CH = SABI_CH  # 最後のB♭7は次のCm(偽終止)へ
sec('サビ2', SABI2_CH, SABI_ME, gtr=('power', 96), strings=92, bass=('power', 96),
    drums='power2', mel=106, crash=True, accent=True, stabs=84)
sec('Cメロ', C_CH, C_ME, gtr=('arp', 60), strings=64, bass=('whole', 66),
    drums='build', mel=86, strum_from=6)
sec('大サビ(F)', OSABI_CH, OSABI_ME, gtr=('power', 108), strings=110, bass=('power', 106),
    drums='power2', mel=118, brass=96, stabs=100, crash=True, timp=True, accent=True)
sec('エンディング', TAG_CH, TAG_ME, gtr=('power', 110), strings=114, bass=('power', 108),
    drums='power2', mel=120, brass=104, stabs=104, timp=True, final_crash=True, accent=True)
sec('アウトロ', OUT_CH, OUT_ME, lead='piano', gtr=('arp', 52), strings=40, bass=('whole', 45))

# 全コードを時間順に並べる(食い=次のコードを先取りするため)
SEG = []
_t = 0
for s in S:
    for bar in s['chords']:
        bt = _t
        for sym, d in bar:
            SEG.append((bt, d, sym)); bt += d
        _t += 4
def chord_at(time):
    cur = SEG[0][2]
    for st, d, sym in SEG:
        if st <= time + 1e-9: cur = sym
        else: break
    return cur

# ---------------- MIDI 生成 ----------------
TR = ['tempo','vocal','piano_lead','guitar','strings','bass','brass','drums']
tracks = {k: [] for k in TR}
CH = dict(vocal=0, piano_lead=1, guitar=2, strings=3, bass=4, brass=5, timp=6, drums=9)
PROG = dict(vocal=68, piano_lead=0, guitar=25, strings=48, bass=33, brass=61, timp=47)

def add(trk, ch, start, dur, p, v):
    v = max(1, min(127, int(v + random.randint(-4, 4))))
    s = int(round(start * TPB)); e = int(round((start + dur) * TPB)) - 8
    tracks[trk].append((s, 0x90 | ch, p, v)); tracks[trk].append((max(e, s + 1), 0x80 | ch, p, 0))

def voice(root, ivs, low):
    return sorted({low + ((root + iv - low) % 12) + (12 if iv >= 12 else 0) for iv in ivs})

def bass_note(b):
    return 36 + ((b - 36) % 12)

STR_GAP = 0.018  # ストローク時の弦と弦の時間差(拍)

def stroke(t, sym, kind, vel, dur):
    ns = gtr(sym)
    if kind == 'D':
        seq = ns
    elif kind == 'U':
        seq = list(reversed(ns[-4:])); vel -= 8
    else:  # 'X' ブラッシング(左手ミュートのカッティング)
        for k, (_, p) in enumerate(ns):
            add('guitar', 2, t + k * 0.01, 0.07, p, vel * 0.6)
        return
    for k, (_, p) in enumerate(seq):
        add('guitar', 2, t + k * STR_GAP, max(0.1, dur - k * STR_GAP), p, vel - k * 2)

# ストロークのパターン(8分×8)。'>'=アクセント
#   power1(サビ1): ↓ ・ ↓ ↑ ・ >↑ ↓ >↑(食い)
#   power2(サビ2・大サビ): >↓ ・ ×↑ ↓ >↑ × >↑(食い)  ×=ブラッシング
PAT = {
    'strum':  [('D', 0), (None, 0), ('D', 0), ('U', 0), (None, 0), ('U', 0), ('D', 0), ('U', 0)],
    'power1': [('D', 1), (None, 0), ('D', 0), ('U', 0), (None, 0), ('U', 1), ('D', 0), ('U', 1)],
    'power2': [('D', 1), (None, 0), ('X', 0), ('U', 0), ('D', 0), ('U', 1), ('X', 0), ('U', 1)],
}

def guitar_bar(t, bar, st, bi, nb, ring, global_last):
    style, gv = st['gtr']
    if st.get('strum_from') is not None and bi >= st['strum_from']:
        style = 'strum'; gv += 6
    if global_last or ring:
        stroke(t, bar[0][0], 'D', gv + 10, 4 + ring); return
    if style == 'arp':
        bt = t
        for sym, d in bar:
            ns = gtr(sym)
            bass, alt, tops = ns[0], ns[1], ns[-3:]
            order = [bass, tops[0], tops[1], tops[2], alt, tops[2], tops[1], tops[0]]
            for i in range(int(d * 2)):
                _, p = order[i % 8]
                v = gv + (8 if i == 0 else 0) - (4 if i % 2 else 0)
                add('guitar', 2, bt + i * .5, d - i * .5, p, v)
            bt += d
        return
    pat = PAT['power1' if style == 'power' and st.get('drums') == 'power1' else
              'power2' if style == 'power' else 'strum']
    changes = {round(st_ - t, 3) for st_, d, s in SEG if t <= st_ < t + 4}
    for i, (kind, acc) in enumerate(pat):
        pos = i * .5
        changed = pos in changes and pos > 0
        if kind is None and not changed:
            continue
        if changed and kind in (None, 'X', 'U'):
            kind, acc = 'D', 1          # コードが変わる拍はダウンで強く
        sym = chord_at(t + pos)
        if i == 7 and style == 'power':
            sym = chord_at(t + 4)       # 食い:4拍裏で次の小節のコードを先に鳴らす
        nxt = next((j for j in range(i + 1, 8) if pat[j][0] is not None), 8)
        stroke(t + pos, sym, kind, gv + (22 if acc else 0), (nxt - i) * .5 + (.5 if i == 7 else 0))

def bass_bar(t, bar, st, bi, nb, ring):
    bs, bv = st['bass']
    if bs == 'power' and not ring:
        hits = sorted({0, 1.5, 2.5, 3.5} | {round(s0 - t, 3) for s0, d, s in SEG if t <= s0 < t + 4})
        for k, h in enumerate(hits):
            nxt = hits[k + 1] if k + 1 < len(hits) else 4.5
            sym = chord_at(t + 4) if h == 3.5 else chord_at(t + h)
            acc = h in (0, 2.5, 3.5)
            add('bass', 4, t + h, nxt - h, bass_note(chord(sym)[2]), bv + (10 if acc else -8))
        return
    bt = t
    for sym, d in bar:
        bn = bass_note(chord(sym)[2]); L = d + ring
        if bs == 'whole' or d < 2 or ring:
            add('bass', 4, bt, L, bn, bv)
        else:
            add('bass', 4, bt, d - .5, bn, bv); add('bass', 4, bt + d - .5, .5, bn, bv - 15)
        bt += d

def drums(t, bi, nb, st):
    d = st.get('drums'); K, SN, SS, HH, RD, CR, T1, T2, T3 = 36, 38, 37, 42, 51, 49, 50, 47, 45
    if st.get('crash') and bi == 0: add('drums', 9, t, 2, CR, 108)
    if not d: return
    last = bi == nb - 1
    if d == 'soft':
        add('drums', 9, t, .5, K, 55); add('drums', 9, t + 2.5, .5, K, 45)
        for b in (1, 3): add('drums', 9, t + b, .5, SS, 50)
        return
    if d == 'build':
        if bi < 4: return
        add('drums', 9, t, .5, K, 60 + bi * 4)
        if bi < 7:
            for b in (1, 3): add('drums', 9, t + b, .5, SS, 55 + bi * 4)
            for i in range(8): add('drums', 9, t + i * .5, .25, RD, 45 + bi * 3)
        else:
            for i in range(16):
                add('drums', 9, t + i * .25, .25, [T1, T1, T2, T2, T3, T3, SN, SN][i // 2], 70 + i * 3)
        return
    if d == 'light':
        add('drums', 9, t, .5, K, 72); add('drums', 9, t + 2, .5, K, 64)
        for b in (1, 3): add('drums', 9, t + b, .5, SS, 72)
        for i in range(8): add('drums', 9, t + i * .5, .25, HH, 44 + (8 if i % 2 == 0 else 0))
        if last and st.get('fill'):
            for i in range(8, 16): add('drums', 9, t + i * .25, .25, SN if i < 12 else [T1, T2, T3, T3][i - 12], 60 + i * 4)
        return
    # power1 / power2:ギターのアクセント(1拍・3拍裏・4拍裏の食い)にキックを合わせる
    hard = d == 'power2'
    kv = 104 if hard else 90
    for h in (0, 2.5, 3.5):
        add('drums', 9, t + h, .5, K, kv if h != 2.5 else kv - 6)
    if hard: add('drums', 9, t + 1.5, .5, K, kv - 24)
    for b in (1, 3): add('drums', 9, t + b, .5, SN, 112 if hard else 96)
    for i in range(8):
        add('drums', 9, t + i * .5, .25, RD if hard else HH, (70 if hard else 58) + (10 if i in (0, 5, 7) else 0))
    if bi == 4: add('drums', 9, t, 2, CR, 104)
    if bi == 3 and not last:   # キメ:4小節目の4拍裏、クラッシュで後半へ押し込む
        add('drums', 9, t + 3.5, 2, CR, 118)
    if st.get('final_crash') and last:
        add('drums', 9, t, 8, CR, 124); add('drums', 9, t, 1, K, 124); add('drums', 9, t, 1, T3, 110)
        return
    if last:
        for i in range(8, 14): add('drums', 9, t + i * .25, .25, SN if i < 11 else [T1, T2, T3][i - 11], 70 + i * 4)
        add('drums', 9, t + 3.5, 2, CR, 122)   # 食いのクラッシュで次のセクションへ

t = 0.0; bar_no = 0
section_marks = []; tempo_events = [(0, 78)]
total_bars = sum(len(s['chords']) for s in S)
for s in S:
    st = s['style']; nb = len(s['chords'])
    section_marks.append((t, s['name']))
    for bi, bar in enumerate(s['chords']):
        global_last = bar_no == total_bars - 1
        ring = 8 if global_last else 0
        if bar_no >= total_bars - 4:
            tempo_events.append((t, [74, 70, 64, 56][bar_no - (total_bars - 4)]))
        guitar_bar(t, bar, st, bi, nb, ring, global_last)
        if 'bass' in st: bass_bar(t, bar, st, bi, nb, ring)
        bt = t
        for sym, d in bar:
            root, ivs, bass = chord(sym); L = d + ring
            if 'strings' in st:
                sv = voice(root, ivs, 60)
                for p in sv: add('strings', 3, bt, L, p, st['strings'])
                if st['strings'] > 80:
                    add('strings', 3, bt, L, sv[-1] + 12, st['strings'] - 10)
                    add('strings', 3, bt, L, bass_note(bass) + 12, st['strings'] - 15)
            if 'brass' in st:
                for p in voice(root, ivs[:3], 53): add('brass', 5, bt, L, p, st['brass'] - 20)
            if st.get('timp') and abs(bt - t) < 1e-9:
                add('brass', 6, bt, 1.5, bass_note(root) - 12 if bass_note(root) > 41 else bass_note(root), 104)
            bt += d
        if st.get('stabs') and not ring:   # ブラスの短いヒット:3拍裏と4拍裏(食い)
            for h in (2.5, 3.5):
                sym = chord_at(t + 4) if h == 3.5 else chord_at(t + h)
                r, ivs, _ = chord(sym)
                for p in voice(r, ivs[:3], 58): add('brass', 5, t + h, .35, p, st['stabs'])
        drums(t, bi, nb, st)
        mt = t; trk = 'vocal' if s['lead'] == 'vocal' else 'piano_lead'
        mv = st.get('mel', 70) if trk == 'vocal' else st['gtr'][1] + 14
        mbar = s['melody'][bi]
        assert abs(sum(d for _, d in mbar) - 4) < 1e-6, (s['name'], bi)
        top = max(p for p, _ in mbar if p is not None)
        for k, (p, d) in enumerate(mbar):
            if p is not None:
                L = d + (ring if k == len(mbar) - 1 else 0)
                off = mt - t
                v = mv
                if st.get('accent'):     # 食い・強拍・最高音にアクセント
                    v += (10 if off in (0, 2.5, 3.5) else -6) + (8 if p == top else 0)
                add(trk, CH[trk], mt, L * .95, p, v)
                if 'brass' in st and trk == 'vocal':
                    add('brass', 5, mt, L * .95, p - 12, st['brass'] - 6)
            mt += d
        t += 4; bar_no += 1

def vlq(n):
    b = [n & 0x7F]; n >>= 7
    while n: b.append(0x80 | (n & 0x7F)); n >>= 7
    return bytes(reversed(b))

def build(name, evs, meta=(), pre=b''):
    data = b'\x00\xff\x03' + vlq(len(name.encode())) + name.encode() + pre
    allev = sorted(list(meta) + evs, key=lambda e: (e[0], 0 if e[1] == 'meta' else (1 if (e[1] & 0xF0) == 0x80 else 2)))
    last = 0
    for e in allev:
        data += vlq(e[0] - last); last = e[0]
        data += e[2] if e[1] == 'meta' else bytes([e[1], e[2], e[3]])
    data += b'\x00\xff\x2f\x00'
    return b'MTrk' + struct.pack('>I', len(data)) + data

meta = [(0, 'meta', b'\xff\x58\x04\x04\x02\x18\x08'), (0, 'meta', b'\xff\x59\x02\xfd\x00')]
for tt, bpm in tempo_events:
    meta.append((int(tt * TPB), 'meta', b'\xff\x51\x03' + int(60_000_000 / bpm).to_bytes(3, 'big')))
for tt, nm in section_marks:
    b = nm.encode(); meta.append((int(tt * TPB), 'meta', b'\xff\x06' + vlq(len(b)) + b))
fkey = dict((n, tt) for tt, n in section_marks)['大サビ(F)']
meta.append((int(fkey * TPB), 'meta', b'\xff\x59\x02\xff\x00'))

chunks = [build('Tempo / Markers', [], meta)]
names = dict(vocal='Melody (Vocal guide / Oboe)', piano_lead='Piano Melody (Intro/Inter/Outro)',
             guitar='Acoustic Guitar (Capo 3)', strings='Strings', bass='Bass',
             brass='Brass + Timpani', drums='Drums')
for k in TR[1:]:
    chs = [CH[k]] if k != 'brass' else [5, 6]
    pre = b''
    for c in chs:
        if c != 9:
            pre += b'\x00' + bytes([0xC0 | c, PROG['timp'] if c == 6 else PROG[k]])
        pre += b'\x00' + bytes([0xB0 | c, 91, 60 if k != 'guitar' else 40])
    chunks.append(build(names[k], tracks[k], pre=pre))
with open('ballad.mid', 'wb') as f:
    f.write(b'MThd' + struct.pack('>IHHH', 6, 1, len(chunks), TPB) + b''.join(chunks))

# ---------------- ギター譜(GUITAR.md) ----------------
def fsym(sym):
    return sym.replace('b', '♭').replace('♭m', '♭m').replace('A♭', 'A♭')
def fmt(sym):
    return sym.replace('Bb', 'B♭').replace('Eb', 'E♭').replace('Ab', 'A♭').replace('Db', 'D♭').replace('Cb', 'C♭')
STROKE_TXT = {
    'arp': '指弾きアルペジオ(8分):ベース → 3弦 → 2弦 → 1弦 → 5/4弦 → 1弦 → 2弦 → 3弦',
    'power1': 'ストローク:`↓ ・ ↓ ↑ ・ >↑ ↓ >↑` ※最後の>↑は**次の小節のコードを8分早く鳴らす(食い)**',
    'power2': 'ストローク:`>↓ ・ ×↑ ↓ >↑ × >↑` ×=ブラッシング(左手を浮かせてミュートして叩く)/最後の>↑は食い',
}
out = ['# 遥かなる頂 — アコギ譜(カポ3)', '',
       '- **カポ3**。C のフォームで弾くと実音 E♭ に、D のフォームで弾くと実音 F になります(大サビで転調しても、カポはそのまま)',
       '- 下のコードは **カポ3で押さえるフォーム名**、各セクション下の小さい文字が実音です。( ) は1小節の中の拍数', '- `>` = アクセント、`|` = 小節線、1小節 = 4拍(♩=78)', '']
used = []
for s in S:
    st = s['style']; style = st['gtr'][0]
    key = 'power1' if style == 'power' and st.get('drums') == 'power1' else 'power2' if style == 'power' else 'arp'
    out.append(f"## {s['name']}")
    out.append(STROKE_TXT[key] + ('(7小節目から8分のストロークに切り替えて盛り上げる)' if st.get('strum_from') else ''))
    out.append('')
    rows = []
    for bar in s['chords']:
        cells = []
        for sym, d in bar:
            if sym not in used: used.append(sym)
            cells.append(f"{SHAPES[sym][0]}" + ('' if len(bar) == 1 else f"{'' if d == 4/len(bar) else f'({int(d)}拍)'}"))
        rows.append(' '.join(cells))
    for i in range(0, len(rows), 4):
        out.append('`| ' + ' | '.join(f'{r:<14}' for r in rows[i:i+4]) + ' |`  ')
    real = [' '.join(fmt(sym) for sym, _ in bar) for bar in s['chords']]
    out.append(f"<sub>実音: {' | '.join(real)}</sub>")
    out.append('')
out += ['## 使うフォーム(6弦 → 1弦、x=弾かない、0=開放、数字=カポからのフレット)', '',
        '| フォーム | フレット | 実音 |', '|---|---|---|']
seen = set()
for sym in used:
    nm, fr = SHAPES[sym]
    if nm in seen: continue
    seen.add(nm)
    out.append(f'| {nm} | `{" ".join(fr)}` | {fmt(sym)} |')
out += ['', '### 弾くときのコツ',
        '- **Aメロ**:親指でベース、人差し指・中指・薬指で3〜1弦。音を伸ばし続けて、しっとり。',
        '- **Bメロ**:同じアルペジオを少し強めに。2番は最後の2小節からストロークにして、サビへ勢いをつける。',
        '- **サビ**:1拍目のダウンと3拍裏・4拍裏のアップを強く。4拍裏で次のコードへ8分早く移る「食い」が力強さの中心です。',
        '- **サビ2・大サビ**:2拍目と4拍目にブラッシング(×)を入れ、打楽器のように刻む。4小節目の4拍裏はバンド全体でキメ(クラッシュ)。',
        '- **大サビ**:カポはそのまま。D のフォームに変わるだけで全音上がります。',
        '- **最後**:Dadd9 をダウンで1回ジャーンと鳴らし、消えるまで伸ばす。']
open('GUITAR.md', 'w').write('\n'.join(out) + '\n')

sec_total = 0; evs = sorted(tempo_events)
for i, (tt, bpm) in enumerate(evs):
    nxt = evs[i + 1][0] if i + 1 < len(evs) else t + 4
    sec_total += (nxt - tt) * 60 / bpm
print(f'{total_bars} bars, length ≈ {int(sec_total // 60)}:{int(sec_total % 60):02d}')

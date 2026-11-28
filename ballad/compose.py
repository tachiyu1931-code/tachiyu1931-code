"""バラード「遥かなる頂」 — 楽譜データ(コード・メロディ)から MIDI を生成する。
依存ライブラリなし。 python3 compose.py で ballad.mid を出力。"""
import re, random, struct

random.seed(7)
TPB = 480
PC = {'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}
QUAL = {'':[0,4,7],'m':[0,3,7],'maj7':[0,4,7,11],'m7':[0,3,7,10],'7':[0,4,7,10],
        'sus4':[0,5,7],'7sus4':[0,5,7,10],'m6':[0,3,7,9],'add9':[0,4,7,14],'sus2':[0,2,7]}
CH_RE = re.compile(r'^([A-G][b#]?)(maj7|m7|m6|7sus4|sus4|sus2|add9|m|7)?(?:/([A-G][b#]?))?$')

def pc(name):
    p = PC[name[0]]
    for a in name[1:]:
        p += -1 if a == 'b' else 1
    return p % 12

def note(s):
    m = re.match(r'^([A-G][b#]?)(-?\d)$', s)
    return 12 * (int(m.group(2)) + 1) + (PC[m.group(1)[0]] + (-1 if 'b' in m.group(1) else 1 if '#' in m.group(1) else 0))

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

# ---------------- 楽曲データ ----------------
# 調:E♭メジャー(英雄の調)→ 大サビで Fメジャーへ全音転調 / 4/4 / ♩=78
S = []
def sec(name, chords, melody=None, lead='vocal', **style):
    S.append(dict(name=name, chords=[parse_bar(c, 'chord') for c in chords],
                  melody=[parse_bar(m, 'mel') for m in melody] if melody else None,
                  lead=lead, style=style))

INTRO_CH = ['Abmaj7:3 Bb:1', 'Gm7 Cm7', 'Fm7 Bb7', 'Bbsus4:2 Bb:2']
INTRO_ME = ['C4:.5 Eb4:.5 G4:2 F4:1', 'Bb4:1.5 Ab4:.5 G4:1 Eb4:1',
            'F4:1 Ab4:1 Ab4:1 G4:.5 F4:.5', 'Eb4:2 D4:2']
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
SABI_ME = ['C5:.5 Eb5:.5 G5:2 F5:1', 'Bb5:1.5 Ab5:.5 G5:1 Eb5:1',
           'F5:1 Ab5:1 Ab5:1 G5:.5 F5:.5', 'G5:2 r:.5 Eb5:.5 F5:.5 G5:.5',
           'Ab5:1.5 G5:.5 F5:1 Bb5:1', 'G5:1.5 F5:.5 E5:1 G5:1',
           'Ab5:1.5 G5:.5 F5:1 Eb5:1', 'Eb5:2 D5:2']
INTER_CH = ['Ebadd9', 'Ab/Eb', 'Eb', 'Bbsus4:2 Bb:2']
INTER_ME = ['Eb5:4', 'C5:1 Bb4:1 Ab4:2', 'G4:2 Bb4:2', 'Eb5:2 D5:2']
C_CH = ['Cm Cm/Bb', 'Abmaj7', 'Fm7', 'Gsus4:2 G7:2',
        'Abmaj7', 'Bb/Ab', 'Dbmaj7', 'C7sus4:2 C7:2']
C_ME = ['C5:2 D5:1 Eb5:1', 'C5:2 Bb4:1 Ab4:1', 'Ab4:1.5 C5:.5 F5:2', 'C5:2 B4:2',
        'C5:.5 Eb5:.5 G5:3', 'F5:1 D5:1 F5:1 Bb5:1', 'Ab5:2 F5:1 Ab5:1', 'G5:2 F5:1 E5:1']
OSABI_CH = ['Bbmaj7:3 C:1', 'Am7 Dm7', 'Gm7 C7', 'F F7/Eb',
            'Bbmaj7 C/Bb', 'Am7 D7', 'Gm7 Bbm6', 'Csus4:2 C7:2']
def up(bar, n):
    out = []
    for t in bar.split():
        nm, d = t.split(':')
        if nm == 'r':
            out.append(t); continue
        m = note(nm) + n
        names = ['C','Db','D','Eb','E','F','F#','G','Ab','A','Bb','B']
        out.append(f'{names[m % 12]}{m // 12 - 1}:{d}')
    return ' '.join(out)
OSABI_ME = [up(b, 2) for b in SABI_ME]
TAG_CH = ['Gm7 Am7', 'Bbmaj7 C', 'Dbmaj7 Eb', 'Fadd9']
TAG_ME = ['G5:1 A5:1 Bb5:1 C6:1', 'A5:2 G5:1 C6:1', 'C6:2 Bb5:2', 'C6:4']
OUT_CH = ['F', 'Bb/F', 'F', 'Bbm6/F', 'Fsus2', 'Fadd9']
OUT_ME = ['C5:2 F5:2', 'D5:2 F5:2', 'C5:4', 'Db5:2 F5:2', 'C5:2 G5:2', 'F5:4']

sec('Intro', INTRO_CH, INTRO_ME, lead='piano', piano=('arp', 42))
sec('Aメロ1', A_CH, A_ME, piano=('arp', 48), mel=68)
sec('Bメロ1', B_CH, B_ME, piano=('arp', 56), strings=48, bass=('whole', 55), mel=76)
sec('サビ1', SABI_CH, SABI_ME, piano=('block', 74), strings=72, bass=('half', 80),
    drums='light', mel=92, crash=True)
sec('間奏', INTER_CH, INTER_ME, lead='piano', piano=('arp', 62), strings=50, bass=('whole', 65))
sec('Aメロ2', A_CH, A_ME, piano=('arp', 56), strings=36, bass=('whole', 62), drums='soft', mel=74)
sec('Bメロ2', B_CH, B_ME, piano=('arp', 66), strings=62, bass=('half', 75),
    drums='light', mel=84, fill=True)
SABI2_CH = SABI_CH[:7] + ['Bbsus4:2 Bb7:2']   # 終止は次のCm(偽終止)へ
sec('サビ2', SABI2_CH, SABI_ME, piano=('block', 88), strings=90, bass=('drive', 92),
    drums='full', mel=104, crash=True)
sec('Cメロ', C_CH, C_ME, piano=('arp', 58), strings=64, bass=('whole', 66),
    drums='build', mel=86)
sec('大サビ(F)', OSABI_CH, OSABI_ME, piano=('block', 100), strings=108, bass=('drive', 104),
    drums='full', mel=118, brass=96, crash=True, timp=True)
sec('エンディング', TAG_CH, TAG_ME, piano=('block', 104), strings=112, bass=('drive', 106),
    drums='full', mel=120, brass=104, timp=True, final_crash=True)
sec('アウトロ', OUT_CH, OUT_ME, lead='piano', piano=('arp', 46), strings=40, bass=('whole', 45))

# ---------------- MIDI 生成 ----------------
tracks = {k: [] for k in ['tempo','vocal','piano_lead','piano','strings','bass','brass','drums']}
CH = dict(vocal=0, piano_lead=1, piano=2, strings=3, bass=4, brass=5, timp=6, drums=9)
PROG = dict(vocal=68, piano_lead=0, piano=0, strings=48, bass=33, brass=61, timp=47)

def add(trk, ch, start, dur, p, v):
    v = max(1, min(127, int(v + random.randint(-4, 4))))
    s = int(start * TPB); e = int((start + dur) * TPB) - 10
    tracks[trk].append((s, 0x90 | ch, p, v)); tracks[trk].append((max(e, s + 1), 0x80 | ch, p, 0))

def voice(root, ivs, low):
    out = []
    for iv in ivs:
        p = low + ((root + iv - low) % 12) + (12 if iv >= 12 else 0)
        out.append(p)
    return sorted(set(out))

def bass_note(b):
    return 36 + ((b - 36) % 12)

def drums(t, bar_idx, nbars, st):
    d = st.get('drums'); K, SN, SS, HH, RD, CR, T1, T2, T3 = 36, 38, 37, 42, 51, 49, 50, 47, 45
    if st.get('crash') and bar_idx == 0: add('drums', 9, t, 2, CR, 100)
    if not d: return
    last = bar_idx == nbars - 1
    if d == 'soft':
        add('drums', 9, t, .5, K, 55); add('drums', 9, t + 2.5, .5, K, 45)
        for b in (1, 3): add('drums', 9, t + b, .5, SS, 50)
        return
    if d == 'build':
        if bar_idx < 4: return
        add('drums', 9, t, .5, K, 60 + bar_idx * 4)
        if bar_idx < 7:
            for b in (1, 3): add('drums', 9, t + b, .5, SS, 55 + bar_idx * 4)
            for i in range(8): add('drums', 9, t + i * .5, .25, RD, 45 + bar_idx * 3)
        else:  # ラスト1小節:タムロールで大サビへ
            for i in range(16):
                add('drums', 9, t + i * .25, .25, [T1, T1, T2, T2, T3, T3, SN, SN][i // 2], 70 + i * 3)
        return
    vel = 72 if d == 'light' else 96
    add('drums', 9, t, .5, K, vel); add('drums', 9, t + 2, .5, K, vel - 8)
    if d == 'full': add('drums', 9, t + 2.5, .5, K, vel - 20)
    for b in (1, 3): add('drums', 9, t + b, .5, SN if d == 'full' else SS, vel)
    for i in range(8): add('drums', 9, t + i * .5, .25, HH if d == 'light' else RD, vel - 30 + (8 if i % 2 == 0 else 0))
    if d == 'full' and bar_idx == 3: add('drums', 9, t, 2, CR, 90)
    if last and (st.get('fill') or d == 'full') and not st.get('final_crash'):
        for i in range(8, 16): add('drums', 9, t + i * .25, .25, SN if i < 12 else [T1, T2, T3, T3][i - 12], 60 + i * 4)
    if st.get('final_crash') and last:
        add('drums', 9, t, 8, CR, 120); add('drums', 9, t, 1, K, 120)

t = 0.0
bar_no = 0
section_marks = []
tempo_events = [(0, 78)]
total_bars = sum(len(s['chords']) for s in S)
for s in S:
    st = s['style']; nb = len(s['chords'])
    section_marks.append((t, s['name']))
    for bi, bar in enumerate(s['chords']):
        global_last = bar_no == total_bars - 1
        ring = 8 if global_last else 0
        # 末尾4小節 リタルダンド
        if bar_no >= total_bars - 4:
            tempo_events.append((t, [74, 70, 64, 56][bar_no - (total_bars - 4)]))
        bt = t
        for sym, d in bar:
            root, ivs, bass = chord(sym)
            L = d + ring
            pstyle, pv = st['piano']
            add('piano', 2, bt, L, bass_note(bass), pv)
            if pstyle == 'arp':
                vc = voice(root, ivs, 55) + [voice(root, [0], 67)[0]]
                pat = [0, 1, 2, 3, 2, 1, 2, 3]
                for i in range(int(d * 2)):
                    p = vc[min(pat[i % 8], len(vc) - 1)]
                    add('piano', 2, bt + i * .5, L - i * .5, p, pv - 8 + (6 if i % 2 == 0 else 0))
            else:
                add('piano', 2, bt, L, bass_note(bass) - 12 if bass_note(bass) > 40 else bass_note(bass) + 12, pv - 10)
                vc = voice(root, ivs, 58)
                for i in range(int(d)):
                    for p in vc: add('piano', 2, bt + i, 1 if not ring else L - i, p, pv - (0 if i % 2 == 0 else 14))
            if 'strings' in st:
                sv = voice(root, ivs, 60)
                for p in sv: add('strings', 3, bt, L, p, st['strings'])
                if st['strings'] > 80:
                    add('strings', 3, bt, L, sv[-1] + 12, st['strings'] - 10)
                    add('strings', 3, bt, L, bass_note(bass) + 12, st['strings'] - 15)
            if 'bass' in st:
                bs, bv = st['bass']; bn = bass_note(bass)
                if bs == 'whole' or d < 2 or ring:
                    add('bass', 4, bt, L, bn, bv)
                elif bs == 'half':
                    add('bass', 4, bt, d - .5, bn, bv); add('bass', 4, bt + d - .5, .5, bn, bv - 15)
                else:  # drive: 8分で刻む
                    for i in range(int(d * 2)):
                        add('bass', 4, bt + i * .5, .5, bn + (12 if i == 3 else 0), bv - (0 if i % 2 == 0 else 12))
            if 'brass' in st:
                for p in voice(root, ivs[:3], 53): add('brass', 5, bt, L, p, st['brass'])
            if st.get('timp') and abs(bt - t) < 1e-9:
                add('brass', 6, bt, 1.5, bass_note(root) - 12 if bass_note(root) > 41 else bass_note(root), 100)
            bt += d
        drums(t, bi, nb, st)
        if s['melody']:
            mt = t; trk = 'vocal' if s['lead'] == 'vocal' else 'piano_lead'
            mv = st.get('mel', 70) if trk == 'vocal' else st['piano'][1] + 18
            mbar = s['melody'][bi]
            assert abs(sum(d for _, d in mbar) - 4) < 1e-6, (s['name'], bi)
            for k, (p, d) in enumerate(mbar):
                if p is not None:
                    L = d + (ring if k == len(mbar) - 1 else 0)
                    add(trk, CH['vocal' if trk == 'vocal' else 'piano_lead'], mt, L * .97, p, mv)
                    if 'brass' in st and trk == 'vocal':
                        add('brass', 5, mt, L * .97, p - 12, st['brass'] - 6)
                mt += d
        t += 4; bar_no += 1

def vlq(n):
    b = [n & 0x7F]; n >>= 7
    while n: b.append(0x80 | (n & 0x7F)); n >>= 7
    return bytes(reversed(b))

def build(name, evs, meta=(), pre=b''):
    data = b'\x00\xff\x03' + vlq(len(name.encode())) + name.encode() + pre
    allev = sorted(list(meta) + evs, key=lambda e: (e[0], 0 if e[1] in ('m', 'meta') else (1 if (e[1] & 0xF0) == 0x80 else 2)))
    last = 0
    for e in allev:
        data += vlq(e[0] - last); last = e[0]
        if e[1] == 'meta':
            data += e[2]
        else:
            data += bytes([e[1], e[2], e[3]])
    data += b'\x00\xff\x2f\x00'
    return b'MTrk' + struct.pack('>I', len(data)) + data

meta_tempo = []
for tt, bpm in tempo_events:
    us = int(60_000_000 / bpm)
    meta_tempo.append((int(tt * TPB), 'meta', b'\xff\x51\x03' + us.to_bytes(3, 'big')))
meta_tempo.append((0, 'meta', b'\xff\x58\x04\x04\x02\x18\x08'))
meta_tempo.append((0, 'meta', b'\xff\x59\x02\xfd\x00'))  # E♭ major
for tt, nm in section_marks:
    b = nm.encode(); meta_tempo.append((int(tt * TPB), 'meta', b'\xff\x06' + vlq(len(b)) + b))
fkey = int(section_marks[[n for _, n in section_marks].index('大サビ(F)')][0] * TPB)
meta_tempo.append((fkey, 'meta', b'\xff\x59\x02\xff\x00'))  # F major

chunks = [build('Tempo / Markers', [], meta_tempo)]
names = dict(vocal='Melody (Vocal guide / Oboe)', piano_lead='Piano Melody', piano='Piano',
             strings='Strings', bass='Bass', brass='Brass + Timpani', drums='Drums')
for k in ['vocal', 'piano_lead', 'piano', 'strings', 'bass', 'brass', 'drums']:
    pre = []
    for c in ([CH[k]] if k != 'brass' else [5, 6]):
        if c != 9:
            prog = PROG['timp'] if c == 6 else PROG[k]
            pre.append((0, 0xC0 | c, prog, 0))
    evs = tracks[k]
    pc_bytes = b''.join(b'\x00' + bytes([e[1], e[2]]) for e in pre)
    rv = b''.join(b'\x00' + bytes([0xB0 | c, 91, 70]) for c in ([CH[k]] if k != 'brass' else [5, 6]))
    chunks.append(build(names[k], evs, pre=pc_bytes + rv))

with open('ballad.mid', 'wb') as f:
    f.write(b'MThd' + struct.pack('>IHHH', 6, 1, len(chunks), TPB) + b''.join(chunks))

# 演奏時間
sec_total = 0; evs = sorted(tempo_events)
for i, (tt, bpm) in enumerate(evs):
    nxt = evs[i + 1][0] if i + 1 < len(evs) else t + 4
    sec_total += (nxt - tt) * 60 / bpm
print(f'{total_bars} bars, length ≈ {int(sec_total // 60)}:{int(sec_total % 60):02d}')
for tt, nm in section_marks: print(f'  bar {int(tt // 4) + 1:3d}: {nm}')

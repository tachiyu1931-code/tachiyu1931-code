"""新曲の楽譜データ:コード・メロディ・構成。
キー:D メジャー → 最後のサビで E メジャー(全音上)/ 4/4 / ♩=140 / 男声
"""

TEMPO = 140

# --- メロディの書き方:'音名オクターブ:拍'  r=休符  ~=前の音を伸ばす(タイ)
INTRO_CH = ['D', 'A/C#', 'Bm7', 'G A', 'D/F#', 'G', 'Em7', 'Asus4 A']
VERSE_CH = ['D', 'A/C#', 'Bm7', 'G', 'D/F#', 'G', 'Em7', 'Asus4 A'] * 2
VERSE_ME = [
    'r:1 A2:.5 D3:.5 D3:.5 E3:.5 F#3:.5 E3:.5', 'E3:1 D3:.5 C#3:.5 r:2',
    'r:.5 B2:.5 D3:.5 F#3:.5 F#3:.5 E3:.5 D3:.5 E3:.5', 'D3:1.5 B2:.5 r:2',
    'r:1 A2:.5 D3:.5 D3:.5 E3:.5 F#3:.5 A3:.5', 'B3:1 A3:.5 G3:.5 r:1 G3:.5 F#3:.5',
    'E3:.5 F#3:.5 G3:.5 E3:.5 D3:1 B2:1', 'D3:1 C#3:1 r:2',
    'r:1 A2:.5 D3:.5 D3:.5 E3:.5 F#3:.5 A3:.5', 'A3:1 G3:.5 E3:.5 r:2',
    'r:.5 B2:.5 D3:.5 F#3:.5 B3:.5 A3:.5 F#3:.5 E3:.5', 'D3:1.5 E3:.5 r:2',
    'r:.5 F#3:.5 F#3:.5 G3:.5 A3:1 F#3:1', 'G3:.5 A3:.5 B3:1 A3:.5 G3:.5 r:1',
    'E3:.5 G3:.5 B3:.5 A3:.5 G3:.5 F#3:.5 E3:1', 'A3:1.5 E3:.5 r:2',
]
PRE_CH = ['G', 'A', 'F#m7', 'Bm7', 'Em7', 'F#m7', 'G A', 'Bb C']
PRE_ME = [
    'r:.5 B3:.5 B3:.5 A3:.5 B3:.5 D4:.5 B3:1', 'A3:1.5 C#4:.5 E4:1 r:1',
    'r:.5 A3:.5 A3:.5 C#4:.5 E4:.5 C#4:.5 A3:1', 'B3:1 A3:.5 F#3:.5 r:2',
    'r:.5 G3:.5 G3:.5 A3:.5 B3:.5 D4:.5 E4:1', 'E4:.5 F#4:.5 E4:.5 C#4:.5 A3:1 r:1',
    'B3:.5 D4:.5 D4:.5 D4:.5 C#4:.5 E4:.5 E4:.5 E4:.5', 'F4:1 F4:1 G4:1 E4:.5 r:.5',
]
CHORUS_CH = ['D', 'A/C#', 'Bm7', 'G A', 'D/F#', 'G', 'Em7', 'Asus4 A',
             'D', 'A/C#', 'Bm7', 'D7/F#', 'G', 'Gm6', 'D/A Bm7', 'Em7/A A7']
CHORUS_ME = [
    'A3:.5 D4:.5 F#4:1 E4:.5 D4:.5 E4:.5 F#4:.5', 'E4:1.5 C#4:.5 A3:1 r:.5 A3:.5',
    'B3:.5 D4:.5 F#4:1 E4:.5 D4:.5 E4:.5 F#4:.5', 'G4:1 F#4:.5 E4:.5 E4:.5 D4:.5 C#4:.5 D4:.5',
    'D4:1.5 A3:.5 D4:.5 E4:.5 F#4:.5 G4:.5', 'G4:1.5 F#4:.5 E4:.5 D4:.5 B3:.5 D4:.5',
    'E4:.5 F#4:.5 G4:.5 F#4:.5 E4:1 D4:.5 E4:.5', 'E4:1.5 D4:.5 C#4:1 A3:.5 A3:.5',
    'D4:.5 E4:.5 F#4:1 E4:.5 D4:.5 E4:.5 F#4:.5', 'G4:1 F#4:.5 E4:.5 C#4:1 r:.5 A3:.5',
    'B3:.5 D4:.5 F#4:1 G4:.5 F#4:.5 E4:.5 D4:.5', 'F#4:1 E4:.5 D4:.5 C4:1 B3:.5 D4:.5',
    'G4:1.5 D4:.5 G4:1 F#4:.5 E4:.5', 'G4:.5 E4:.5 D4:.5 Bb3:.5 D4:1 E4:.5 F#4:.5',
    'F#4:1 E4:.5 D4:.5 D4:.5 E4:.5 F#4:1', 'G4:1 F#4:.5 E4:.5 E4:1.5 D4:.5',
]
INTER_CH = ['D', 'A/C#', 'Bm7', 'G A'] * 2
BRIDGE_CH = ['Bm', 'G', 'D', 'A/C#', 'Bm', 'G', 'Em7', 'F#7',
             'G', 'A', 'F#m7', 'Bm7', 'G', 'A', 'C', 'D']
BRIDGE_ME = [
    'r:1 F#3:.5 B3:.5 B3:1 A3:.5 B3:.5', 'D4:1.5 B3:.5 G3:1 r:1',
    'r:1 F#3:.5 A3:.5 A3:1 G3:.5 A3:.5', 'C#4:1.5 A3:.5 E3:1 r:1',
    'r:.5 B3:.5 B3:.5 C#4:.5 D4:1 C#4:.5 B3:.5', 'D4:.5 E4:.5 D4:1 B3:1 r:1',
    'r:.5 E3:.5 G3:.5 B3:.5 D4:1 E4:1', 'E4:1 C#4:1 A#3:1 r:1',
    'r:.5 B3:.5 D4:.5 E4:.5 D4:.5 B3:.5 D4:1', 'C#4:.5 E4:.5 E4:1 C#4:.5 A3:.5 r:1',
    'r:.5 A3:.5 C#4:.5 E4:.5 F#4:1 E4:1', 'D4:1 C#4:.5 B3:.5 A3:1 r:1',
    'r:.5 B3:.5 D4:.5 G4:.5 F#4:.5 E4:.5 D4:1', 'E4:.5 F#4:.5 E4:.5 C#4:.5 A3:1 E4:1',
    'G4:2 E4:1 G4:1', 'F#4:1 A4:3',
]
EXT_CH = ['A', 'B', 'G#m7 C#m7', 'F#m7 B', 'C', 'D', 'E', 'E']
EXT_ME = [
    'A4:1.5 G#4:.5 F#4:.5 E4:.5 C#4:.5 E4:.5', 'F#4:1.5 D#4:.5 B3:1 r:.5 B3:.5',
    'B3:.5 D#4:.5 F#4:1 G#4:.5 E4:.5 C#4:.5 E4:.5', 'F#4:1 E4:.5 C#4:.5 D#4:1 F#4:1',
    'G4:2 E4:1 G4:1', 'A4:1 F#4:1 A4:2', 'B3:.5 E4:.5 F#4:.5 A4:.5 G#4:2', '~:3 r:1',
]
OUTRO_CH = ['E', 'B/D#', 'C#m7', 'A', 'E/G#', 'Am6', 'Esus4', 'E']

# 移調
NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
PCS = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}

def _pc(n):
    p = PCS[n[0]]
    for a in n[1:]:
        p += 1 if a == '#' else -1
    return p % 12

def tr_chord(sym, n):
    import re
    def rep(m):
        return NAMES[(_pc(m.group(0)) + n) % 12]
    return ' '.join(re.sub(r'[A-G][#b]?', rep, t) for t in sym.split())

def tr_mel(bar, n):
    import re
    out = []
    for t in bar.split():
        nm, d = t.split(':')
        if nm in ('r', '~'):
            out.append(t); continue
        m = re.match(r'([A-G][#b]?)(-?\d)', nm)
        midi = 12 * (int(m.group(2)) + 1) + _pc(m.group(1)) + n
        out.append(f'{NAMES[midi % 12]}{midi // 12 - 1}:{d}')
    return ' '.join(out)

FINAL_CH = [tr_chord(c, 2) for c in CHORUS_CH]
FINAL_ME = [tr_mel(b, 2) for b in CHORUS_ME]

# 構成:(名前, コード, メロディ or None, 編成スタイル)
SECTIONS = [
    ('Intro',       INTRO_CH,  None,              'intro'),
    ('Aメロ1',      VERSE_CH,  VERSE_ME,          'verse1'),
    ('Bメロ1',      PRE_CH,    PRE_ME,            'pre'),
    ('サビ1',       CHORUS_CH, CHORUS_ME,         'chorus1'),
    ('間奏',        INTER_CH,  None,              'inter'),
    ('Aメロ2',      VERSE_CH[:8], VERSE_ME[:8],   'verse2'),
    ('Bメロ2',      PRE_CH,    PRE_ME,            'pre'),
    ('サビ2',       CHORUS_CH[:15] + ['Em7/A A7'], CHORUS_ME, 'chorus2'),
    ('Cメロ',       BRIDGE_CH, BRIDGE_ME,         'bridge'),
    ('ラストサビ(E)', FINAL_CH, FINAL_ME,          'final'),
    ('エンディング', EXT_CH,    EXT_ME,            'ext'),
    ('アウトロ',    OUTRO_CH,  None,              'outro'),
]

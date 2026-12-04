"""Apply the v2 changes to the user's document.xml, in place. Run from the unpack dir."""
import re
import sys

P = 'x/word/document.xml'
x = open(P, encoding='utf8').read()
orig = x
log = []


def once(old, new, what):
    global x
    n = x.count(old)
    assert n == 1, f'{what}: expected 1 match, found {n}'
    x = x.replace(old, new)
    log.append(what)


# A. the bar under the title: black
once('<w:bottom w:val="single" w:sz="12" w:space="6" w:color="1F4E79"/>',
     '<w:bottom w:val="single" w:sz="12" w:space="6" w:color="000000"/>', 'title bar -> black')

# B/C. tables 1 and 2: text out of Heading 2, same borders, padding and spacing as the others
BORDERS = ('<w:tcBorders><w:top w:val="single" w:sz="4" w:space="0" w:color="A6A6A6"/>'
           '<w:left w:val="single" w:sz="4" w:space="0" w:color="A6A6A6"/>'
           '<w:bottom w:val="single" w:sz="4" w:space="0" w:color="A6A6A6"/>'
           '<w:right w:val="single" w:sz="4" w:space="0" w:color="A6A6A6"/></w:tcBorders>')
MARGINS = ('<w:tcMar><w:top w:w="70" w:type="dxa"/><w:left w:w="110" w:type="dxa"/>'
           '<w:bottom w:w="70" w:type="dxa"/><w:right w:w="110" w:type="dxa"/></w:tcMar>')
SPACING = '<w:spacing w:after="40" w:line="264" w:lineRule="auto"/>'


def fix_run(r):
    """A run that was inside a Heading 2 paragraph: keep its look, explicitly."""
    m = re.match(r'<w:r( [^>]*)?>', r)
    head = m.group(0)
    rest = r[m.end():]
    if rest.startswith('<w:rPr>'):
        end = rest.index('</w:rPr>')
        rpr, after = rest[7:end], rest[end + 8:]
    else:
        rpr, after = '', rest
    if '<w:b ' not in rpr and '<w:b/>' not in rpr:      # bold came from the style
        rpr = '<w:b/><w:bCs/>' + rpr
    if '<w:sz ' not in rpr:                              # 12 pt came from the style; tables are 10 pt
        rpr += '<w:sz w:val="20"/><w:szCs w:val="20"/>'
    return head + '<w:rPr>' + rpr + '</w:rPr>' + after


def fix_cell(tc):
    tcpr = re.search(r'<w:tcPr>.*?</w:tcPr>', tc, re.S).group(0)
    new = tcpr
    if '<w:tcBorders>' not in new:
        new = re.sub(r'(<w:tcW [^>]*/>)', r'\1' + BORDERS, new, count=1)
    if '<w:tcMar>' not in new:
        new = new.replace('</w:tcPr>', MARGINS + '</w:tcPr>') if '<w:vAlign' not in new else new.replace('<w:vAlign', MARGINS + '<w:vAlign', 1)
    tc = tc.replace(tcpr, new, 1)

    def fix_para(pm):
        p = pm.group(0)
        if '<w:pStyle w:val="Heading2"/>' not in p:
            return p
        p = p.replace('<w:pStyle w:val="Heading2"/>', '', 1)
        if '<w:spacing ' not in p:
            p = re.sub(r'<w:pPr>', '<w:pPr>' + SPACING, p, count=1) if '<w:pPr>' in p else p
        return re.sub(r'<w:r(?: [^>]*)?>.*?</w:r>', lambda rm: fix_run(rm.group(0)), p, flags=re.S)

    return re.sub(r'<w:p[ >].*?</w:p>', fix_para, tc, flags=re.S)


tbls = list(re.finditer(r'<w:tbl>.*?</w:tbl>', x, re.S))
n_h2 = 0
for m in reversed(tbls[:2]):
    tb = m.group(0)
    n_h2 += tb.count('<w:pStyle w:val="Heading2"/>')
    tb2 = re.sub(r'<w:tc>.*?</w:tc>', lambda c: fix_cell(c.group(0)), tb, flags=re.S)
    x = x[:m.start()] + tb2 + x[m.end():]
assert not any('Heading2' in t for t in re.findall(r'<w:tbl>.*?</w:tbl>', x, re.S)), 'Heading2 left in a table'
log.append(f'tables 1-2: {n_h2} table paragraphs taken out of Heading 2; grey borders, padding, 10 pt')

# D. "4. Operating flowchart" in black like the other main headings
i = x.index('>4. Operating flowchart<')
p0 = max(x.rfind('<w:p>', 0, i), x.rfind('<w:p ', 0, i)); p1 = x.index('</w:p>', i) + 6
para = x[p0:p1]
assert 'Heading1' in para and 'w:color' not in para
BLACK = '<w:color w:val="000000" w:themeColor="text1"/>'
para2 = para.replace('</w:pPr>', '<w:rPr>' + BLACK + '</w:rPr></w:pPr>', 1)
para2 = re.sub(r'(<w:r(?: [^>]*)?>)(?!<w:rPr>)', r'\1<w:rPr>' + BLACK + '</w:rPr>', para2)
x = x[:p0] + para2 + x[p1:]
log.append('heading 4 -> black')

# E. the one body paragraph set in 12 pt -> 11 pt like the rest
i = x.index('Once this part of the procedure is finished')
p0 = max(x.rfind('<w:p>', 0, i), x.rfind('<w:p ', 0, i)); p1 = x.index('</w:p>', i) + 6
para = x[p0:p1]
para2 = re.sub(r'<w:sz w:val="24"/><w:szCs w:val="24"/>', '', para)
assert para2 != para
x = x[:p0] + para2 + x[p1:]
log.append('closing start-up paragraph 12 pt -> 11 pt')

# F. start-up checklist: buttons without highlighting (no shading, no border), still bold
n_ck = 0
def plain_chips(pm):
    global n_ck
    p = pm.group(0)
    if '☐' not in p:
        return p
    n_ck += len(re.findall(r'<w:shd [^>]*/>', p))
    return re.sub(r'<w:bdr [^>]*/>|<w:shd [^>]*/>', '', p)
x = re.sub(r'<w:p[ >].*?</w:p>', plain_chips, x, flags=re.S)
assert n_ck >= 3
log.append(f'start-up checklist: highlighting removed from {n_ck} button runs')

# G. references to situations that no longer exist, and the removed appendix
def t_once(old, new, what):
    global x
    hits = [m for m in re.finditer(r'(<w:t(?: [^>]*)?>)([^<]*)(</w:t>)', x) if old in m.group(2)]
    assert len(hits) == 1, f'{what}: {len(hits)} text runs contain {old!r}'
    m = hits[0]
    x = x[:m.start()] + m.group(1) + m.group(2).replace(old, new) + m.group(3) + x[m.end():]
    log.append(what)

t_once('If it does not, see U1 (Unusual situations).', 'If it does not, see Unusual situations.', 'rule 1: no number (old U1 dropped)')
t_once('Enabled/Disabled an Doors', 'Enabled/Disabled and Doors', 'rule 1 typo: "an" -> "and"')
t_once(' (Appendix A)', '', '5.2: "(Appendix A)" removed (appendix no longer in the document)')
t_once(' (U9)', '', '5.4: "(U9)" removed')
t_once(' (U12)', '', 'section 3 toggles row: "(U12)" removed')
for old, new, what in (('S1, U2', 'S1', 'section 3 Attraction row: U2 -> S1 only'),
                       ('S2, U4', 'S2, L0', 'section 3 Automatic Doors row: U4 -> L0')):
    t_once(old, new, what)

# G2. section 3: the third section row in capitals, like "TV ROOM:" and "ELEVATOR:"
t_once('>Ride Control<'.strip('><'), 'RIDE CONTROL', 'section 3: "Ride Control" section row -> "RIDE CONTROL"') if False else None
hits = [m for m in re.finditer(r'(<w:t(?: [^>]*)?>)(Ride Control)(</w:t>)', x)]
assert len(hits) == 1, len(hits)
m = hits[0]; x = x[:m.start()] + m.group(1) + 'RIDE CONTROL' + m.group(3) + x[m.end():]
log.append('section 3: "Ride Control" section row -> "RIDE CONTROL"')

# H. Unusual situations: the five seen in the simulator; no Basis column
i = x.index('says how each response is known')
p0 = max(x.rfind('<w:p>', 0, i), x.rfind('<w:p ', 0, i)); p1 = x.index('</w:p>', i) + 6
x = x[:p0] + x[p1:]
log.append('section 6: "Basis says..." paragraph removed')

CELL = ('<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa"/>' + BORDERS + '{shd}' + MARGINS + '</w:tcPr>'
        '<w:p><w:pPr>' + SPACING + '</w:pPr>{runs}</w:p></w:tc>')
TXT = '<w:r><w:rPr>{b}<w:sz w:val="20"/><w:szCs w:val="20"/></w:rPr><w:t xml:space="preserve">{t}</w:t></w:r>'
CHIP = ('<w:r><w:rPr><w:b/><w:bCs/><w:color w:val="111111"/><w:sz w:val="18"/><w:szCs w:val="18"/>'
        '<w:bdr w:val="single" w:sz="4" w:space="0" w:color="444444"/><w:shd w:val="clear" w:color="auto" w:fill="{f}"/>'
        '</w:rPr><w:t xml:space="preserve"> {t} </w:t></w:r>')
FILL = {'o': 'FE9100', 'g': '10DE15', 'w': 'FFFFFF'}


def runs(s, bold=False):
    out = []
    for part in re.split(r'(\{[a-z]+:[^}]+\}|\*\*[^*]+\*\*)', s):
        if not part:
            continue
        m = re.match(r'^\{([a-z]+):([^}]+)\}$', part)
        if m:
            out.append(CHIP.format(f=FILL[m.group(1)], t=m.group(2).replace(' ', '\u00a0')))  # a button never breaks across lines
        elif part.startswith('**'):
            out.append(TXT.format(b='<w:b/><w:bCs/>', t=part[2:-2]))
        else:
            out.append(TXT.format(b='<w:b/><w:bCs/>' if bold else '', t=part))
    return ''.join(out)


W3 = (720, 4320, 5040)
HEAD_SHD = '<w:shd w:val="clear" w:color="auto" w:fill="A5C9EB"/>'


def row(cells, header=False):
    tr = '<w:tr><w:trPr><w:cantSplit/>' + ('<w:tblHeader/>' if header else '') + '</w:trPr>'
    for k, (w, c) in enumerate(zip(W3, cells)):
        rr = runs(c, bold=(k == 0)) if not header else \
            '<w:r><w:rPr><w:b/><w:bCs/><w:color w:val="000000"/><w:sz w:val="20"/><w:szCs w:val="20"/></w:rPr><w:t>' + c + '</w:t></w:r>'
        tr += CELL.format(w=w, shd=HEAD_SHD if header else '', runs=rr)
    return tr + '</w:tr>'


SITUATIONS = [
    ('U1', 'You press {w:Load TV Room} or {o:Unload TV Room} and nothing happens, although the room is ready (for a load, its Loaded reads 0; if not, see U5).',
     'Open or close the door by hand: that room’s **Entrance** for a load, its **Exit** for an unload. Then press Load TV Room or Unload TV Room again.'),
    ('U2', 'A TV room’s Loaded reads **22**. This happens now and then; it is a bug in the game.',
     'Treat the room as full. Make sure to press {o:Start Preshow}.'),
    ('U3', 'More than one {g:Dispatch Elevator} is green.',
     'First check that each of those elevators’ Loaded reads **21**. Then dispatch the lowest-numbered one (L1).'),
    ('U4', 'Both {o:Unload TV Room} buttons are orange.',
     'Unload TV Room 1 first. Unload TV Room 2 once TV Room 1 no longer reads Unload Active.'),
    ('U5', 'You press {w:Load TV Room} and nothing happens, and that room’s Loaded is above 0.',
     'The room is not empty yet. Wait for its Loaded to read 0, then press again.'),
]
tbls = list(re.finditer(r'<w:tbl>.*?</w:tbl>', x, re.S))
ut = [m for m in tbls if '<w:t>Basis</w:t>' in m.group(0)]
assert len(ut) == 1
m = ut[0]
tb = m.group(0)
tblpr = re.search(r'<w:tblPr>.*?</w:tblPr>', tb, re.S).group(0)
grid = '<w:tblGrid>' + ''.join(f'<w:gridCol w:w="{w}"/>' for w in W3) + '</w:tblGrid>'
new_tb = '<w:tbl>' + tblpr + grid + row(['#', 'Situation', 'What to do'], header=True) + ''.join(row(list(s)) for s in SITUATIONS) + '</w:tbl>'
x = x[:m.start()] + new_tb + x[m.end():]
log.append('section 6: table rebuilt with U1-U5, no Basis column')

# what visible text changed, outside the intended edits
txt = lambda s: re.findall(r'<w:t(?: [^>]*)?>([^<]*)</w:t>', s)
a, b = txt(orig), txt(x)
open(P, 'w', encoding='utf8').write(x)
print('\n'.join('  - ' + l for l in log))
print(f'text runs: {len(a)} -> {len(b)}')

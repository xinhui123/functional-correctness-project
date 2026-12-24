"""Produce the PDF and editable LaTeX from results.csv. Requires reportlab."""
import csv
from pathlib import Path
from statistics import median

from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

HERE = Path(__file__).resolve().parent
DEST = HERE / 'output/pdf'
DEST.mkdir(parents=True, exist_ok=True)


def read(path):
    with path.open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def fmt(s):
    return f'{float(s):,.2f}' if s else '-'


records = read(HERE / 'results.csv')
ba = records[:9]
bf = records[9:]
trigger = [r for r in bf if r['event'] != 'score only']
distance = [r for r in bf if r['event'] == 'score only']
assert len(trigger) == 19 and len(distance) == 11
assert sum(bool(s['best_discovery']) for s in trigger) == 18
assert sum(int(s['eligible_or_native']) > int(s['free_build_wins'] or '0') for s in trigger) == 14
assert sum(int(s['sol_with_win']) > 0 for s in trigger) == 9
assert sum(int(s['eligible_or_native']) for s in ba) == 375
assert sum(int(s['n']) for s in trigger) == 873
assert sum(int(s['eligible_or_native']) for s in trigger) == 99
assert sum(int(s['n']) for s in distance) == 275
confirm = read(HERE.parent / 'rsi_20261223/confirmations.csv')
stability = read(HERE.parent / 'overnight_20261222/confirmations.csv')
field_conf = {t['setting']: t for t in read(HERE.parent / 'overnight_20261222/field_confirmations.csv')}
for key, midpoint in [('lift_medium', 14857.43), ('lift_hard', 14527.62)]:
    selection = [r for r in confirm if r['setting'] == key and r['discovery'] == 'False']
    assert len(selection) == 5 and all(r['eligible'] == 'True' for r in selection)
    assert median(float(r['max_height']) for r in selection) == midpoint
assert sum(int(r['attempts']) for r in stability if r['setting'].startswith('support')) == 41
assert sum(int(r['full_holds'] or 0) for r in stability) == 1

def fraction(r):
    return r['eligible_or_native'] + '/' + r['n']


def unit(r):
    return {'native_win': 'Binary', 'max_root_height': 'Root height',
            'max_payload_height': 'Load height', 'payload_endpoint_displacement': 'Payload',
            'root_endpoint_displacement': 'Travel', 'terminal_boulder_trigger_separation': 'Gap (min)'}[r['metric']]


def win_str(r, value):
    return ('Win' if value else 'None') if r['metric'] == 'native_win' else fmt(value)


def repeats(r):
    if not int(r['n_repeats']):
        return '-'
    return r['eligible_or_native_repeats'] + '/' + r['n_repeats']


h1 = ['Setting', 'Indicator', 'Eligible', 'Search best', 'With repeats', 'Sol best', 'Paper mean']
t1 = [[r['level'], ('Thrust ratio', 'Height (m)', 'Height (m)', 'Load', 'Load', 'Load',
                   'Travel (m)', 'Travel (m)', 'Travel (m)')[i], fraction(r), fmt(r['best_discovery']),
       fmt(r['best_including_repeats']), fmt(r['sol_peak']), f"{float(r['paper_v7_best_mean']):.1f}"]
      for i, r in enumerate(ba)]
h2 = ['Setting', 'Measure', 'Wins', 'Search win', 'With repeats', 'Retests', 'Sol won']
t2 = [[r['level'] + ('*' if r['level'] in ('Catapult L9', 'Catapult L10', 'Catapult L11') else '') +
       ('+' if r['free_build_wins'] == '1' else ''), unit(r), fraction(r),
       win_str(r, r['best_discovery']), win_str(r, r['best_including_repeats']),
       repeats(r), 'Yes' if int(r['sol_with_win']) else 'No'] for r in trigger]
h3 = ['Setting', 'Measure', 'Trials', 'Best (m)', 'Retest median', 'Sol best (m)']
t3 = [[r['level'], 'Travel' if i < 4 else 'Fitted range', r['n'], fmt(r['best_discovery']),
       fmt(field_conf.get(r['setting'], {}).get('median')), fmt(r['sol_peak'])] for i, r in enumerate(distance)]
h4 = ['Setting', 'Failed peak', 'Winning best', 'What the indicator measured']
t4 = [[r['level'], fmt(r['best_failed_or_flagged']), fmt(r['best_including_repeats']),
       'Payload displacement (m)' if r['level'].startswith('Delivery') else 'Maximum root height (m)']
      for r in trigger if r['level'] in ('Delivery L9', 'Jump L1', 'Fly L1', 'Fly L2')]
h5 = ['Setting', 'Peak (m)', 'Route reached (m)', 'Stopped (m)', 'Stop retests']
t5 = [[r['level'], fmt(r['best_discovery']), fmt(r['route_peak']), fmt(r['stopped_peak']), '3/3'] for r in ba[6:]]
assert [r['stops'] for r in stability if r['group'].startswith('n9/stop')] == ['3'] * 3

latex = [r'% Use with \usepackage{booktabs,graphicx} in the preamble. Tables span both columns.',
         r'% Each table is independent. All performance figures use local Windows Besiege 1.90-25333.']


def tex(title, name, head, data, alignment, note):
    latex.extend([r'\begin{table*}[t]', r'\centering\small', r'\caption{' + title + '}',
                  r'\label{tab:' + name + '}', r'\resizebox{\linewidth}{!}{%',
                  r'\begin{tabular}{@{}' + alignment + r'@{}}', r'\toprule',
                  ' & '.join(head) + r' \\', r'\midrule'])
    for row in data:
        latex.append(' & '.join(row) + r' \\')
    latex.extend([r'\bottomrule', r'\end{tabular}}', r'\par\smallskip',
                  r'\begin{minipage}{\linewidth}\footnotesize ' + note + r'\end{minipage}', r'\end{table*}', ''])


tex('BuildArena results across nine settings.', 'buildarena', h1, t1, 'llrrrrr',
    'Eligible counts are unflagged passes over discovery trials. The fifth column includes retests. '
    'Sol best uses local GPT-6.1 Sol replays. Paper mean is the highest model mean in each row of '
    'BuildArena (arXiv 2510.16559v7, Table 2, 64 samples). Search budgets differ. '
    'A load of 1,500 is the scoring cap. Only 1/41 bridge retests qualified and stayed above the threshold for 17 seconds.')
tex('BuildArena transport outcomes under stricter route checks.', 'transport-routes', h5, t5, 'lrrrr',
    'Columns give maximum displacement among eligible designs, route completers and designs ending within 2 m of their required final position. '
    'Level 3 requires a return. Retests refer to separate braking designs.')
tex('BesiegeField settings with native win or progress events.', 'field-events', h2, t2, 'llrrrrr',
    'The wins column counts native wins per setting. Search win and With repeats report the best winning measure in metres, excluding and including repeats. '
    'Smaller gaps are better. Gearing is binary. Retests refer to previously selected designs. '
    '* Ring sequence unconfirmed. + Win only under Free Build. Sol won indicates any archived GPT-6.1 Sol win. '
    'The 18/19 result is cumulative coverage with unequal budgets, including three ring warnings. '
    'The earlier grouping reached 14/19 before the explicitly Free Build cohort.')
tex('BesiegeField settings with continuous scores only.', 'field-score', h3, t3, 'llrrrr',
    'Distances in metres. Retest median is computed over three fresh trials per selected machine where available. '
    'The fitted range on Catapult L1 includes a rebound. Sol scores come from archived GPT-6.1 Sol runs. '
    'The two searches used different budgets and protocols.')
tex('Large measurements on unsuccessful BesiegeField runs.', 'field-failures', h4, t4, 'lrrl',
    'Failed peak uses discovery trials. Winning best includes retests. A trajectory can travel beyond a target while missing its trigger.')
(HERE / 'tables.tex').write_text('\n'.join(latex), encoding='utf-8')

for face, name, backup in [('Body', 'segoeui', 'Helvetica'), ('Bold', 'segoeuib', 'Helvetica-Bold'),
                           ('Title', 'georgiab', 'Times-Bold')]:
    path = Path('C:/Windows/Fonts') / (name + '.ttf')
    if path.is_file():
        pdfmetrics.registerFont(TTFont(face, str(path)))
    else:
        pdfmetrics.registerFont(pdfmetrics.Font(face, backup, 'WinAnsiEncoding'))
w, h = 612, 792
x, end = 40, 572
width = end - x
navy, ink, muted = '#132d42', '#1c3443', '#425d70'
accent, faint, line, white = '#006c65', '#eef6f5', '#d3dfe2', '#ffffff'
c = canvas.Canvas(str(DEST / 'benchmark-results.pdf'), pagesize=(w, h), invariant=1)
c.setTitle('Machine search results | BuildArena and BesiegeField')
c.setAuthor('Machine search study')


def draw(at, y, value, size=10, style='Body', color=ink, right=False):
    c.setFillColor(HexColor(color))
    c.setFont(style, size)
    (c.drawRightString if right else c.drawString)(at, h-y, value)


def rule(y, color=line, thick=.6):
    c.setLineWidth(thick)
    c.setStrokeColor(HexColor(color))
    c.line(x, h-y, end, h-y)


def para(y, text, size=10, lead=14, color=muted):
    words = text.split()
    cur = ''
    for word in words:
        trial = (cur + ' ' + word).strip()
        if pdfmetrics.stringWidth(trial, 'Body', size) > width-1:
            draw(x, y, cur, size, 'Body', color)
            y += lead
            cur = word
        else:
            cur = trial
    draw(x, y, cur, size, 'Body', color)
    return y


def page(number, section, title, intro):
    draw(x, 33, 'MACHINE SEARCH     /     ' + section, 9, 'Bold', accent)
    draw(end, 33, '24 DEC 2026', 9, 'Bold', muted, True)
    rule(44, accent, 1.2)
    draw(x, 77, title, 22, 'Title', navy)
    assert para(100, intro, 10.5, 14.5) < 131
    rule(751)
    draw(x, 768, 'Windows Besiege 1.90-25333     /     Exploratory results on familiar settings', 8.5, 'Body', muted)
    draw(end, 768, f'{number:02d}   /   03', 9, 'Bold', accent, True)


def table(start, head, data, widths, alignment, strong, breaks=(), rh=20, size=9.5):
    assert sum(widths) == width and len(widths) == len(head)
    for j, row in enumerate([head] + data):
        assert len(row) == len(widths)
        y = start + j * rh
        fill = navy if not j else (faint if j % 2 == 1 else white)
        c.setFillColor(HexColor(fill))
        c.rect(x, h-y-rh, width, rh, fill=1, stroke=0)
        if j-1 in breaks:
            rule(y, '#9fb5ba')
        xx = x
        for i, (a, val) in enumerate(zip(widths, row)):
            style = 'Bold' if not j or i == strong else 'Body'
            color = white if not j else accent if i == strong else ink
            right = alignment[i] == 'r'
            sz = min(8.65, size) if not j else size
            while pdfmetrics.stringWidth(val, style, sz) > a - 10:
                sz -= .1
            assert sz > 7.4, (sz, val)
            draw(xx+a-6 if right else xx+6, y+rh/2+sz*.35, val, sz, style, color, right)
            xx += a
    last = start + (len(data)+1)*rh
    rule(last)
    return last


def sub(y, note):
    draw(x, y, note, 12, 'Bold', navy)


def source(y, text, url):
    draw(x, y, text, 8.6, 'Bold', accent)
    c.linkURL(url, (x, h-y-3, x+pdfmetrics.stringWidth(text, 'Bold', 8.6), h-y+10), relative=0)


page(1, 'BUILDARENA', 'BuildArena  /  Nine settings',
     'Every setting produced an unflagged pass. The selected Lift machines reached median heights of 14,857.43 m on L2 and 14,527.62 m on L3 in five additional trials each. All ten flights passed.')
y = table(133, h1, t1, [93, 74, 61, 79, 76, 69, 80], 'llrrrrr', 4, (3, 6), 21)
y = para(y+17, 'The 597 discovery trials yielded 375 unflagged passes. Search best excludes retests. The next column adds 106 retests. Sol best uses archived GPT-6.1 Sol designs rerun locally. No Transport L2 input qualified.', 9.5, 13)
y = para(y+19, 'Paper mean is the highest model average per setting over 64 samples. Local peaks use different budgets, templates and a different game build. These comparisons describe the best designs found.', 9.5, 13)
sub(y+31, 'Transport  /  Where the vehicle ended')
y = table(y+42, h5, t5, [91, 81, 138, 110, 112], 'lrrrr', 3, (), 19)
y = para(y+17, 'Each column reports the highest displacement under its own condition. None of the three peak designs completed its route. Stopped requires completing the route and finishing within 2 m of the target, or of the starting point after returning on L3. Separately selected braking designs passed all nine retests.', 9.5, 13)
sub(y+29, 'Support  /  Peak load and full-duration stability')
y = para(y+49, 'All three spans reached the load cap of 1,500. Only one of 41 bridge retests passed without a flag and held the load above 4 m throughout the 17-second trial. That L3 bridge had a minimum height of 4.56 m.', 9.5, 13)
y = para(y+20, 'Lift and Transport ran in Barren Expanse. Support used the supplied Level Editor levels. The high-flight measurements tracked four blocks per machine. The remaining blocks were unobserved.', 9.5, 13)
assert y < 721, y
source(737, 'Reference    BuildArena, Table 2, arXiv 2510.16559v7', 'https://arxiv.org/html/2510.16559v7')
c.showPage()

page(2, 'BESIEGEFIELD', 'BesiegeField  /  Event outcomes',
     'The game recorded a win on 18 of 19 settings with an event. Four levels first registered wins in the Free Build cohort. Three ring sequences remain uncertain. Gearing L0 is the only setting without an eligible event.')
y = table(133, h2, t2, [102, 80, 53, 81, 85, 65, 66], 'llrrrrr', 4, (1, 5, 11, 12, 13, 15, 17), 19.8, 9.4)
y = para(y+18, 'Wins shows native wins per setting (99 in 873 discovery trials overall). Search win gives the best winning measurement. The next column includes retests. Values are metres except binary Gearing. A smaller gap is better. Sol won indicates at least one win in the archived GPT-6.1 Sol runs, which covered 9 of 19 settings.', 9.5, 13)
y = para(y+20, 'Retests used previously selected machines. They can differ from the later best design. A dash means no retest. The 18/19 figure counts settings reached at least once. Trial counts vary by task and several searches stopped at the first win.', 9.5, 13)
sub(y+27, 'Scope of the result')
y = para(y+47, '+  Free Build disabled the Level Editor bounding box. Before adding that cohort, 14/19 settings had wins. Gearing L0 triggered a win only in an excluded placement diagnostic that failed the overlap check.', 9.5, 13)
y = para(y+19, '*  The game returned a win, but the trajectory logs could not establish all required ring crossings. Giving these three outcomes no credit leaves 15/19 settings. Some uncertainty remains even with repeated wins.', 9.5, 13)
assert y < 744, y
c.showPage()

page(3, 'BESIEGEFIELD', 'BesiegeField  /  Continuous scores',
     'Eleven settings use distance alone. Results below cover 275 discovery trials. The local peak exceeded the archived Sol peak on nine settings. Repeating selected machines revealed substantial run-to-run variation.')
y = table(133, h3, t3, [101, 93, 58, 81, 105, 94], 'llrrrr', 3, (4,), 20)
y = para(y+17, 'Travel is endpoint displacement. Fitted range uses the boulder trajectory. Catapult L1 included a rebound. The retest column gives the median of three new trials where available. Sol used a different budget.', 9.5, 13)
sub(y+30, 'Why the largest number can come from a failure')
y = table(y+42, h4, t4, [105, 104, 103, 220], 'lrrl', 2, (), 19)
y = para(y+17, 'These four settings have native events. A vehicle may miss a bend, or a flying machine may pass the target at the wrong horizontal position. Failed peaks use discovery trials. Winning scores also include retests.', 9.5, 13)
sub(y+28, 'Comparison with the original paper')
y = para(y+48, 'The original BesiegeField paper reports agent maxima of 41.66 m on Car and 21.95 m on Catapult. The closest local settings are Movement L1 and Catapult L1. Scene, scoring and budget differences limit comparisons.', 9.5, 13)
y = para(y+19, 'The tables pool search, tuning and engineering work on familiar tasks. They cannot isolate the effect of recursive improvement. Both tested promotion rules retained the original updater.', 9.5, 13)
assert y < 722, y
source(737, 'Reference    Agentic Design of Compositional Machines, Table 1, arXiv 2510.14980v1',
       'https://arxiv.org/html/2510.14980v1')
c.showPage()
c.save()
print('Ready', DEST)

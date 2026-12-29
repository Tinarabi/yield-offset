"""Draw the charts of the report and the calm figures of the article (aNN) from the saved results.

Run from the repository root: python report/figures.py

Values that no saved table holds are computed again with the study's own program. Those tables are marked
"made for this report" in data/DATA.md. Nothing here changes a saved result.
"""
import csv
import json
import random
import sys
from pathlib import Path

import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle

sys.dont_write_bytecode = True
sys.path[:0] = [str(Path(__file__).resolve().parents[1])]
from plotstyle import FAINT, INK, MARK, MODEL, RUN, SOFT, figure, table
import hand
import plotstyle
from hand import GREY, PALE, calm, note
import acquire
import edge
from hidden import build, stress
from offset import study
from test_start import short_branch

NODES = build(acquire.FIXTURE)
BEND = acquire.FIXTURE[0][1]
END = acquire.END
STEP = END/100
X0 = .000056          # first sample of the record that lost its beginning, as in test_acquire
BLUE_PALE = '#cfe2fa'


def rows(name):
    with Path(name).open() as stream:
        return list(csv.DictReader(stream))


def save(fig, name):
    """In the report charts a white patch lies under every label, so that no grid line runs through words."""
    if not name.startswith('a'):
        for ax in fig.axes:
            for text in ax.texts:
                if text.get_color() != 'white':
                    text.set_bbox(dict(fc='white', ec='none', pad=1))
        hand.save(fig, name)
    else:
        plotstyle.save(fig, name)      # no handwriting in the article


def law(x):
    return stress(NODES, x)


def record(first, zeroed, n=101):
    """Samples of the simulated material as the testing machine would store them."""
    step = END/(n-1)          # in the order of the study's own arithmetic, which decides records at the limit
    xs = [first+i*step for i in range(n) if first+i*step <= END+1e-15]
    x0, y0 = (xs[0], law(xs[0])) if zeroed else (0., 0.)
    return [(x-x0, law(x)-y0) for x in xs]


def judged(points):
    r = study([(i, x, y) for i, (x, y) in enumerate(points, 2)])
    return r, (r['cells'][r['proposal']] if r['proposal'] is not None else None)


# ---------------------------------------------------------------- the material

def law_and_samples():
    x = np.r_[np.linspace(0, .0004, 200), np.linspace(.0004, END, 400)]
    x = np.unique(np.r_[x, [n for n, _ in NODES]])
    y = [law(v) for v in x]
    pts = record(0., False)
    out = [dict(kind='law', strain_pct=100*float(v), stress_MPa=float(s)) for v, s in zip(x, y)]
    out += [dict(kind='sample', strain_pct=100*a, stress_MPa=b) for a, b in pts]
    table('03-law', out)
    fig, (a, b) = figure(9.4, 4.2, cols=2, width_ratios=(1.15, 1))
    for ax in (a, b):
        ax.plot(100*x, y, color=SOFT, lw=1.6)
        ax.plot([100*p for p, _ in pts], [q for _, q in pts], 'o', color=RUN, ms=4 if ax is a else 7)
        ax.set(xlabel='Strain (%)')
    a.set(xlim=(-.02, .82), ylim=(0, 150), ylabel='Stress (MPa)', title='The whole record, 101 samples')
    a.add_patch(Rectangle((-.012, 0), .06, 17, fill=False, ec=MARK, lw=1.6))
    a.text(.56, 139, '1.5 GPa', color=SOFT, fontsize=12)
    a.text(.155, 55, '40 GPa', color=SOFT, fontsize=12)
    note(a, 'the zoom on the right', (.34, .09), (.052, 8), MARK, bend=.15)
    b.set(xlim=(-.0012, .0345), ylim=(0, 25), title='The first 0.03% of strain')
    b.plot([.005], [10], 's', color=MARK, ms=7)
    b.text(.0016, 20.5, '200 GPa\nup to 0.005%', color=SOFT, fontsize=12)
    b.text(.0245, 13.5, '40 GPa', color=SOFT, fontsize=12)
    note(b, 'the bend: the steep piece ends\nbefore the second sample', (.6, .12), (.0054, 9.6), MARK, bend=-.2)
    save(fig, '03-law')

    fig, ax = calm(7.2, 3.6)
    ax.plot(100*x, y, color=GREY, lw=1.3)
    ax.plot([100*p for p, _ in pts], [q for _, q in pts], 'o', color=RUN, ms=5)
    ax.set(xlim=(-.0012, .0345), ylim=(-1, 24), xlabel='Strain (%)', ylabel='Stress (MPa)')
    ax.plot([.005], [10], 'o', color=INK, ms=4)
    ax.annotate('the bend, 0.005% strain', (.0052, 9.9), (.0105, 5), color=INK, fontsize=10.5, arrowprops=dict(arrowstyle='-', color=GREY, lw=.7))
    ax.annotate('200 GPa', (.0032, 6.4), (.0001, 13), color=INK, fontsize=10.5, arrowprops=dict(arrowstyle='-', color=GREY, lw=.7))
    ax.text(.0226, 14.6, '40 GPa', color=INK, fontsize=10.5)
    ax.text(.0165, 20, 'samples 0.008% apart', color=RUN, fontsize=10.5)
    save(fig, 'a03-law')


# ---------------------------------------------------------------- the same material twice

def two_records():
    window = .00034
    out, cases = [], (('zero set before loading', 0., False), ('zero set at the first sample', X0, True))
    got = []
    for label, first, zeroed in cases:
        pts = record(first, zeroed)
        r, c = judged(pts)
        got.append((label, pts, r, c))
        out += [dict(record=label, strain_pct=100*a, stress_MPa=b, segment_GPa=c['E_MPa']/1000, segment_at_zero_MPa=c['b_MPa'], decision=r['status'])
                for a, b in pts if a <= window]
    table('04-two-records', out)
    for calm_look in (False, True):
        name = 'a04-two-records' if calm_look else '04-two-records'
        fig, axes = (calm(7.2, 3.5, cols=2, sharey=True) if calm_look else figure(9.4, 4.3, cols=2, sharey=True))
        for ax, (label, pts, r, c) in zip(axes, got):
            seen = [(a, b) for a, b in pts if a <= window]
            xs = np.array([0, window])
            ax.plot(100*xs, c['b_MPa']+c['E_MPa']*xs, color=MODEL, lw=1.6, ls='-')
            ax.plot([100*a for a, _ in seen], [b for _, b in seen], 'o', color=RUN, ms=7)
            ax.set(xlim=(-.0022, 100*window), ylim=(-1, 24), xlabel='Recorded strain (%)')
        axes[0].set_ylabel('Recorded stress (MPa)')
        a, b = axes
        a.plot([0], [got[0][3]['b_MPa']], 's', color=MARK, ms=7, zorder=5)
        if calm_look:
            a.set_title('Zero set before loading', fontsize=11, fontweight='normal', loc='left', pad=12)
            b.set_title('Zero set at the first sample', fontsize=11, fontweight='normal', loc='left', pad=12)
            a.text(.0036, 3.0, 'the line misses zero\nby 8 MPa: conditional', color=INK, fontsize=10.5)
            b.text(.0135, 1.2, 'the line meets zero:\naccepted at 40 GPa', color=MODEL, fontsize=10.5)
        else:
            a.set_title('Zero set before loading: conditional', fontsize=12)
            b.set_title('Zero set after the bend: accepted', fontsize=12)
            note(a, 'the 40 GPa line starts\n8 MPa above zero', (.67, .26), (.0006, 8.1), MARK, bend=.3)
            note(a, 'first sample: zero stress', (.36, .058), (.0007, 0), RUN, bend=0)
            note(b, 'all points shown on one\nstraight line from zero', (.34, .82), (.016, .016*400), INK, bend=.2)
            note(b, 'the material starts\nat 200 GPa. Nothing\nhere says so.', (.74, .14), color=MODEL)
        save(fig, name)


# ---------------------------------------------------------------- the offset reading

def offset_reading():
    cases = []
    for label, first, zeroed in (('zero set before loading', 0., False), ('zero set at the first sample, after the bend', X0, True)):
        pts = record(first, zeroed)
        r, c = judged(pts)
        cases.append((label, pts, c))
    truth = 200000*(.00255-.002)
    assert abs(truth-law(.00255)) < 1e-9
    cut = cases[1][2]
    out = []
    for label, pts, c in cases:
        out += [dict(kind='record', name=label, strain_pct=100*a, stress_MPa=b) for a, b in pts if a <= .0075]
    out += [dict(kind='reading', name='material, 200 GPa offset line', strain_pct=.255, stress_MPa=truth),
            dict(kind='reading', name='cut record, 40 GPa offset line', strain_pct=100*cut['strain'], stress_MPa=cut['yield_MPa'])]
    table('06-offset', out)
    fig, (a, b) = figure(9.4, 4.4, cols=2, sharey=True)
    for ax, (label, pts, c), slope, reading, at in zip((a, b), cases, (200000, 40000), (truth, cut['yield_MPa']), (.255, 100*cut['strain'])):
        ax.plot([100*x for x, _ in pts], [y for _, y in pts], 'o-', color=RUN, ms=2.5, lw=1)
        top = 150
        ax.plot([.2, 100*(.002+top/slope)], [0, top], color=MODEL, lw=1.8)
        ax.plot([at], [reading], 'o', ms=11, mfc='none', mec=MARK, mew=2.2)
        ax.set(xlim=(0, .7), ylim=(0, 150), xlabel='Recorded strain (%)')
    a.set(ylabel='Recorded stress (MPa)', title='Whole record, offset line at 200 GPa')
    b.set_title('Cut record, offset line at 40 GPa')
    note(a, f'{truth:.0f} MPa:\nthe material', (.73, .42), (.262, truth-3), MARK, bend=.2)
    note(b, f'{cut["yield_MPa"]:.0f} MPa,\nin its own zero', (.34, .93), (100*cut['strain']-.01, cut['yield_MPa']+3), MARK, bend=-.25)
    note(a, 'offset line,\nshifted by 0.2%', (.66, .14), (.215, 26), MODEL, bend=-.2)
    note(b, 'the program offers\nthis slope as the modulus', (.72, .22), (.43, 93), MODEL, bend=.2)
    save(fig, '06-offset')


# ---------------------------------------------------------------- the 320 moved records

def moved():
    saved = rows('acquire/phases.csv')
    lines = [(n, z) for n in acquire.SAMPLES for z in (0, 1)]
    kinds = dict(accepted=(MODEL, MODEL), conditional=(BLUE_PALE, RUN), ambiguous=(FAINT, '#9aa5b6'))
    out = [dict(samples=int(r['samples']), zero='reset' if r['zeroed'] == '1' else 'kept', first_sample_in_steps=float(r['phase']),
                first_sample_strain_pct=100*float(r['first_sample']), first_branch_in_record=r['first_branch_seen'], decision=r['status']) for r in saved]
    table('08-moved', out)
    for calm_look in (False, True):
        fig, ax = (calm(7.2, 4.0) if calm_look else figure(9.4, 5.0))
        ax.grid(False)
        fig.get_layout_engine().set(w_pad=.12)
        ys = [0, 1, 2.45, 3.45, 4.9, 5.9, 7.35, 8.35]
        for y, (n, z) in zip(ys, lines):
            these = [r for r in saved if int(r['samples']) == n and int(r['zeroed']) == z]
            for r in these:
                face, edgec = kinds[r['status']]
                ax.add_patch(Rectangle((float(r['phase'])+.002, y-.4), .021, .8, fc=face, ec=edgec, lw=.8))
            yes = sum(r['status'] == 'accepted' for r in these)
            ax.text(1.015, y, f'{yes} of 40', va='center', fontsize=10.5, color=MODEL if yes else SOFT)
        ax.set(xlim=(0, 1.11), ylim=(9.0, -1.55))
        ax.set_yticks(ys, [f'{n} grid, zero {"reset" if z else "kept"}' for n, z in lines])
        ax.set_xticks([0, .25, .5, .75, 1], ['0', '¼', '½', '¾', '1'])
        ax.set_xlabel('Where the first sample falls, in sampling steps after the start of loading')
        for side in ('left', 'top', 'right'):
            ax.spines[side].set_visible(False)
        ax.tick_params(axis='y', length=0)
        ax.plot([.625, .625], [-.6, 1.55], color=MARK, lw=1.8)
        ax.text(1.015, -.95, 'accepted', fontsize=10.5, color=MODEL)
        handles = [Patch(fc=MODEL, ec=MODEL, label='accepted at 40 GPa'), Patch(fc=BLUE_PALE, ec=RUN, label='conditional'),
                   Patch(fc=FAINT, ec='#9aa5b6', label='no modulus named'), Line2D([], [], color=MARK, lw=1.8, label='the bend, 101 grid')]
        fig.legend(handles=handles, loc='outside lower center', ncol=4, fontsize=9.5, handlelength=1.2, columnspacing=1.3)
        if not calm_look:
            ax.set_title('305 of 320 held back. The 15 accepted lost the branch and were reset', fontsize=12)
            ax.text(.3, -1.05, 'first branch still in the record', color=MARK, ha='center', va='center', fontsize=12, fontproperties=hand.lettering(13))
            ax.text(.8, -1.05, 'first branch gone', color=MARK, ha='center', va='center', fontproperties=hand.lettering(13))
        else:
            ax.text(.31, -.95, 'first branch in the record', color=INK, ha='center', fontsize=10.5)
            ax.text(.81, -.95, 'first branch gone', color=INK, ha='center', fontsize=10.5)
        save(fig, 'a08-moved' if calm_look else '08-moved')


# ---------------------------------------------------------------- two materials, one record (article diagram)

def twins():
    """A precise diagram: a steep material reset after its bend, and an honest one of the later slope."""
    a = [(0., 0.), (BEND, law(BEND)), (.00022, law(.00022))]
    steep = record(X0, True)[:3]
    b = build([(40000., .003-X0), (1500., END)])
    honest = [(x, stress(b, x)) for x, _ in steep]
    assert all(abs(p-q) < 1e-9 for (_, p), (_, q) in zip(steep, honest))
    out = [dict(panel='material A', strain_pct=100*x, stress_MPa=y) for x, y in a]
    out += [dict(panel='material B', strain_pct=100*x, stress_MPa=stress(b, x)) for x in (0., .00022)]
    out += [dict(panel='the file, from either', strain_pct=100*x, stress_MPa=y) for x, y in steep]
    table('09-twins', out)
    fig, axes = calm(7.2, 2.6, cols=3, sharey=True)
    titles = ('Material A', 'Material B', 'The file, from either')
    for ax, title in zip(axes, titles):
        ax.set(xlim=(-.0012, .0232), ylim=(-.8, 20), xlabel='Strain (%)')
        ax.set_title(title, fontsize=11, fontweight='normal', loc='left', pad=10)
        ax.set_xticks([0, .01, .02], ['0', '0.01', '0.02'])
    axes[0].set_ylabel('Stress (MPa)')
    axes[0].plot([100*x for x, _ in a], [y for _, y in a], color=INK, lw=1.3)
    axes[0].vlines(100*X0, -.8, 15.5, color=MODEL, lw=1, ls=':')
    axes[0].text(.0068, 3.2, 'zero is set here', color=MODEL, fontsize=9.5)
    axes[0].text(.0007, 17.6, '200 GPa, then 40', color=INK, fontsize=9.5)
    axes[1].plot([0, .022], [0, stress(b, .00022)], color=INK, lw=1.3)
    axes[1].text(.0007, 17.6, '40 GPa from zero', color=INK, fontsize=9.5)
    axes[2].plot([0, .022], [0, 40000*.00022], color=MODEL, lw=1)
    axes[2].plot([100*x for x, _ in steep], [y for _, y in steep], 'o', color=RUN, ms=6)
    axes[2].text(.0007, 17.6, 'identical samples', color=RUN, fontsize=9.5)
    save(fig, 'a09-twins')


# ---------------------------------------------------------------- what the check can still see

def margin():
    out = []

    def add(kind, first):
        r, c = judged(record(first, True))
        s = r['start']
        second = record(first, True)[1]
        above = second[1]-40000*second[0]
        out.append(dict(kind=kind, first_sample_strain_pct=100*first, steep_strain_left_pct=max(0., 100*(BEND-first)),
                        second_sample_above_40GPa_line_MPa=above, allowed_MPa=.05*c['E_MPa']*second[0], decision=r['status']))
    for k in range(40):
        add('design', STEP*k/40)
    for r in rows('acquire/left_over.csv'):
        if float(r['rounding_MPa']) == 0:
            add('later control', float(r['first_strain']))
            assert out[-1]['decision'] == r['status']
    table('10-margin', out)
    for calm_look in (False, True):
        fig, (a, b) = (calm(7.2, 3.5, cols=2) if calm_look else figure(9.4, 4.4, cols=2))
        for ax in (a, b):
            ax.axhline(.16, color=MARK, lw=1.4, ls='--')
            x = np.array([0, BEND, END/100])
            ax.plot(100*x, np.maximum(0, 160000*(BEND-x)), color=GREY if calm_look else SOFT, lw=1)
            ax.set(xlabel='First sample, strain (%)')
        for kind, ax, size in (('design', a, 6), ('later control', b, 3.6)):
            for dec, face in (('conditional', BLUE_PALE), ('accepted', MODEL)):
                p = [r for r in out if r['kind'] == kind and r['decision'] == dec]
                ax.plot([r['first_sample_strain_pct'] for r in p], [r['second_sample_above_40GPa_line_MPa'] for r in p], 'o', ms=size,
                        mfc=face, mec=RUN if dec == 'conditional' else MODEL, mew=.9)
        a.set(xlim=(-.0003, .0083), ylim=(-.5, 8.8), ylabel='Second sample above the 40 GPa line (MPa)' if not calm_look else 'Excess of the second sample (MPa)')
        b.set(xlim=(.00449, .005015), ylim=(-.06, .85))
        b.set_xticks([.0045, .0047, .0049], ['0.0045', '0.0047', '0.0049'])
        a.set_title('The 40 positions of the design', fontsize=11 if calm_look else 12, fontweight='normal' if calm_look else None)
        b.set_title('100 more just before the bend', fontsize=11 if calm_look else 12, fontweight='normal' if calm_look else None)
        if calm_look:
            a.text(.0083, .75, 'allowance 0.16 MPa', color=MARK, fontsize=9.5, ha='right')
            b.text(.00451, .1, 'allowance 0.16 MPa', color=MARK, fontsize=9.5)
            b.text(.004885, .04, 'accepted', color=MODEL, fontsize=10, ha='right')
            a.text(.0056, 2.0, 'past the bend:\nno excess, accepted', color=MODEL, fontsize=10)
        else:
            note(a, 'from the bend no excess\nis left: 15 positions,\nall accepted', (.72, .72), (.0064, .2), MODEL, bend=-.15)
            note(a, 'dashed: allowance\n0.16 MPa', (.27, .2), color=MARK)
            note(b, 'allowance 0.16 MPa', (.25, .1), (.00455, .155), MARK, bend=.2)
            note(b, 'the last 0.0001% of the\nsteep piece hides under it', (.69, .83), (.004963, .085), MODEL, bend=-.25)
            fig.legend(handles=[Line2D([], [], marker='o', ls='', mfc=BLUE_PALE, mec=RUN, label='conditional'),
                                Line2D([], [], marker='o', ls='', color=MODEL, label='accepted at 40 GPa'),
                                Line2D([], [], color=SOFT, label='160 GPa × steep strain left')], loc='outside lower center', ncol=3, fontsize=10)
        save(fig, 'a10-margin' if calm_look else '10-margin')


# ---------------------------------------------------------------- rounded readings before the bend

def rounded():
    saved = rows('acquire/left_over.csv')
    out = [dict(rounding_MPa=float(r['rounding_MPa']), first_sample_strain_pct=100*float(r['first_strain']), decision=r['status'],
                accepted_wrong=int(r['status'] == 'accepted' and r['wrong'] == '1')) for r in saved]
    table('11-rounded', out)
    fig, ax = figure(9.4, 4.4)
    ax.grid(False)
    units = (0., .1, .5, 1., 2.)
    for y, u in enumerate(units):
        these = [r for r in out if r['rounding_MPa'] == u]
        width = .000004 if u == 0 else .0000465
        for r in these:
            x = r['first_sample_strain_pct']
            ax.add_patch(Rectangle((x, y-.33), width, .66, fc=MODEL if r['accepted_wrong'] else BLUE_PALE,
                                   ec=MODEL if r['accepted_wrong'] else RUN, lw=0 if u == 0 else .7))
        bad = sum(r['accepted_wrong'] for r in these)
        ax.text(.00506, y, f'{bad} of {len(these)}', va='center', color=MODEL if bad else SOFT, fontsize=11)
    ax.set(xlim=(.00245, .00528), ylim=(4.6, -1.0), xlabel='First sample, strain (%). The bend is at 0.005%')
    ax.set_yticks(range(5), ['not rounded', '0.1 MPa', '0.5 MPa', '1 MPa', '2 MPa'])
    ax.tick_params(axis='y', length=0)
    for side in ('left', 'top', 'right'):
        ax.spines[side].set_visible(False)
    ax.axvline(.005, color=MARK, lw=1.6)
    ax.set_ylabel('Stress rounded to')
    ax.text(.00506, -.65, 'accepted\nwrong', fontsize=10, color=MODEL, va='center')
    ax.set_title('Rounded readings pass the wrong slope before the bend too', fontsize=12)
    note(ax, 'here only the last tenth\nwas tried: 100 records', (.33, .86), (.00449, 0), INK, bend=.2)
    ax.legend(handles=[Patch(fc=MODEL, label='accepted at 40 GPa'), Patch(fc=BLUE_PALE, ec=RUN, label='conditional')], loc='lower center', bbox_to_anchor=(.44, -.3), ncol=2, fontsize=10)
    save(fig, '11-rounded')


# ---------------------------------------------------------------- the price on random records

NAMES = {'complete, fine load': 'Good records, stress rounded finely', 'complete, coarse load': 'Good records, stress rounded coarsely',
         'complete, coarse strain': 'Good records, strain rounded coarsely', 'hidden, fine load': 'Steeper start, stress rounded finely',
         'hidden, coarse load': 'Steeper start, stress rounded coarsely', 'hidden, coarse strain': 'Steeper start, strain rounded coarsely'}


def families():
    saved = rows('acquire/summary.csv')
    out = [dict(family=r['family'], records=int(r['records']), accepted=int(r['accepted']), accepted_wrong=int(r['accepted_wrong']),
                conditional=int(r['conditional']), no_modulus=int(r['declined'])) for r in saved]
    table('13-families', out)
    for calm_look in (False, True):
        fig, ax = (calm(7.2, 3.6) if calm_look else figure(9.4, 4.7))
        ax.grid(False)
        ys = [0, 1, 2, 4.0, 5.0, 6.0]
        for y, r in zip(ys, out):
            left = 0
            for key, face in (('accepted', RUN), ('conditional', BLUE_PALE), ('no_modulus', FAINT)):
                w = r[key]
                ax.barh(y, w, left=left, height=.7, color=face, edgecolor='white', linewidth=1)
                if w >= 14:
                    ax.text(left+w/2, y, str(w), ha='center', va='center', fontsize=10.5, color='white' if key == 'accepted' else INK)
                left += w
        fig.get_layout_engine().set(w_pad=.12)
        ax.set(xlim=(0, 200), ylim=(6.6, -.7), xlabel='Records out of 200 in each row')
        ax.set_yticks(ys, [NAMES[r['family']] for r in out])
        ax.tick_params(axis='y', length=0)
        for side in ('left', 'top', 'right'):
            ax.spines[side].set_visible(False)
        fig.legend(handles=[Patch(fc=RUN, label='accepted'), Patch(fc=BLUE_PALE, label='conditional'), Patch(fc=FAINT, label='no modulus named')],
                   loc='outside lower center', ncol=3, fontsize=10)
        if not calm_look:
            ax.add_patch(Rectangle((-1, 1-.44), 93.8, .88, fill=False, ec=MARK, lw=2.4, clip_on=False, zorder=6))
            ax.set_title('Caution has a price: coarse readings cost half the good records', fontsize=12)
            note(ax, 'boxed: 92 of 200', (.17, .49), (46, 1.5), MARK, bend=.2)
            note(ax, 'no steeper start was accepted in 600 records', (.67, .49), color=INK)
        save(fig, 'a13-families' if calm_look else '13-families')


def ratio():
    saved = rows('acquire/rounding.csv')
    labels = ['0 to\n0.2', '0.2 to\n0.4', '0.4 to\n0.8', '0.8 to\n1.2', '1.2 to\n2', 'over\n2']
    out = [{k: (float(v) if k in ('low', 'high') else int(v)) for k, v in r.items()} for r in saved]
    table('14-ratio', out)
    fig, ax = figure(9.4, 4.5)
    ax.grid(False)
    for i, g in enumerate(out):
        bottom = 0
        for key, face in (('accepted', RUN), ('conditional', BLUE_PALE), ('declined', FAINT)):
            h = 100*g[key]/g['records']
            ax.bar(i, h, bottom=bottom, width=.72, color=face, edgecolor='white', linewidth=1)
            bottom += h
        ax.text(i, 102.5, f'n = {g["records"]}', ha='center', fontsize=10, color=SOFT)
    ax.set_xticks(range(6), labels)
    ax.set(ylim=(0, 142), xlim=(-.55, 5.55), ylabel='Share of good records (%)', xlabel='Stress rounding step ÷ stress gained from one sample to the next')
    ax.set_yticks([0, 25, 50, 75, 100])
    fig.legend(handles=[Patch(fc=RUN, label='accepted'), Patch(fc=BLUE_PALE, label='conditional'), Patch(fc=FAINT, label='no modulus named')],
               loc='outside lower center', ncol=3, fontsize=10)
    ax.set_title('What matters is the rounding step against the rise per sample', fontsize=12)
    ax.axvline(2.5, color=MARK, lw=1.4, ls='--', ymax=.78)
    note(ax, 'below 0.8: the program\naccepted 265 of 284', (.25, .9), color=INK)
    note(ax, 'above 2: it\naccepted none of 47', (.82, .9), color=MODEL)
    save(fig, '14-ratio')


def speed():
    saved = rows('acquire/speed.csv')
    out = []
    for n, k in ((100, 100), (200, 200), (400, 400), (800, 800), (800, 200)):
        these = [r for r in saved if (int(r['recorded_steps']), int(r['used_steps'])) == (n, k)]
        out.append(dict(recorded_steps=n, used_steps=k, records=len(these), accepted=sum(r['status'] == 'accepted' for r in these),
                        accepted_wrong=sum(r['status'] == 'accepted' and r['wrong'] == '1' for r in these)))
    table('15-speed', out)
    fig, ax = figure(9.4, 4.2)
    xs = [0, 1, 2, 3, 4.5]
    for x, r in zip(xs, out):
        ax.bar(x, r['accepted'], width=.66, color=RUN if r['used_steps'] == r['recorded_steps'] else 'white', edgecolor=RUN, linewidth=1.6,
               hatch=None if r['used_steps'] == r['recorded_steps'] else '///')
        ax.text(x, r['accepted']+1.5, f'{r["accepted"]} of 60', ha='center', va='bottom', fontsize=11)
    ax.set_xticks(xs, ['100 steps', '200 steps', '400 steps', '800 steps', '800 recorded,\nevery 4th used'])
    ax.set(ylim=(0, 74), ylabel='Good records accepted', title='Sampling faster lowers what the program accepts at 3 MPa rounding')
    ax.grid(axis='x', visible=False)
    ax.set_title(ax.get_title(loc='left'), fontsize=12)
    note(ax, '1 of 60:\neach step gains less stress\nthan one rounding unit', (.53, .72), (3, 9), MODEL, bend=.15)
    note(ax, 'thinned, the same\nrecords pass again', (.88, .91), (4.5, 52), MARK, bend=.25)
    save(fig, '15-speed')


GROUPS = [('under 1 step', 'Steep piece under 1 step'), ('straddle', 'Bend next to a sample'), ('1 to 5 steps', 'Steep piece 1 to 5 steps'),
          ('5 to 12 steps', 'Steep piece 5 to 12 steps'), ('mild', 'Only 1.05 to 1.4 times as steep'),
          ('under 1 step, noise', 'Under 1 step, with noise'), ('1 to 5 steps, noise', '1 to 5 steps, with noise'),
          ('late start', 'Late start, first zero kept'), ('under load', 'Zero set under load'), ('rezeroed', 'Start cut off, then reset')]


def earlier():
    t = {r['stratum']: r for r in json.loads(Path('start/summary.json').read_text())['strata']}
    out = [dict(group=g, records=t[g]['curves'], wrong_accepted_without_check=t[g]['before_wrong'], wrong_accepted_with_check=t[g]['accepted_wrong']) for g, _ in GROUPS]
    table('16-earlier', out)
    fig, ax = figure(9.4, 5.4)
    ys = [0, 1, 2, 3, 4, 5.4, 6.4, 7.8, 8.8, 9.8]
    for y, r in zip(ys, out):
        a, b = r['wrong_accepted_without_check'], r['wrong_accepted_with_check']
        ax.plot([b, a], [y, y], color=FAINT, lw=4, solid_capstyle='round')
        ax.plot([a], [y], 'o', ms=10, mfc='white', mec=SOFT, mew=1.8)
        ax.plot([b], [y], 'o', ms=7, color=MODEL)
        ax.text(214, y, f'{a} → {b}', va='center', fontsize=11, color=MODEL if b else INK)
    ax.set_yticks(ys, [n for _, n in GROUPS])
    ax.tick_params(axis='y', length=0)
    ax.set(xlim=(-6, 250), ylim=(10.5, -1.3), xlabel='Wrong moduli accepted, out of 200 simulated records per row')
    ax.set_xticks([0, 50, 100, 150, 200])
    ax.grid(axis='y', visible=False)
    ax.spines['left'].set_visible(False)
    ax.set_title('The start check removes most wrong answers, but not after a reset', fontsize=12)
    ax.legend(handles=[Line2D([], [], marker='o', ls='', ms=10, mfc='white', mec=SOFT, mew=1.8, label='earlier rule'),
                       Line2D([], [], marker='o', ls='', color=MODEL, label='with the start check')], loc='upper center', bbox_to_anchor=(.45, 1.01), ncol=2, fontsize=10)
    note(ax, 'no change at all:\nthe record holds no trace', (.55, .11), (188, 9.8), MODEL, bend=.15)
    save(fig, '16-earlier')


# ---------------------------------------------------------------- a first branch far shorter than a step

def short():
    out = []
    for i in range(150):
        data, E1 = short_branch(i)
        r = random.Random(f'770001/tiny: knee .005-.1 step/{i}')
        def spread(a, b):     # the draws of short_branch in test_start.py, repeated to recover the knee
            return a*(b/a)**r.random()
        h, E, k, phase, m = spread(2e-5, 1e-4), spread(5e3, 120e3), spread(2, 8), r.random(), spread(.005, .1)
        assert E*k == E1 and data[0][1] == phase*h
        got = study(data)
        c = got['cells'][got['proposal']]
        out.append(dict(curve=i, knee_in_steps=m, stiffness_ratio=k, decision=got['status'], modulus_error_pct=100*abs(c['E_MPa']/E1-1)))
    table('17-short', out)
    fig, ax = figure(9.4, 4.5)
    for dec, face, edgec, label in (('conditional', BLUE_PALE, RUN, 'conditional'), ('accepted', MODEL, MODEL, 'accepted with that slope, no warning')):
        p = [r for r in out if r['decision'] == dec]
        ax.plot([r['knee_in_steps'] for r in p], [r['modulus_error_pct'] for r in p], 'o', ms=6, mfc=face, mec=edgec, mew=1, label=f'{label}: {len(p)}')
    ax.set(xscale='log', xlim=(.0045, .11), ylim=(40, 100), xlabel='Length of the steep first piece, in sampling steps', ylabel='Error of the modulus (%)')
    ax.set_xticks([.005, .01, .02, .05, .1], ['0.005', '0.01', '0.02', '0.05', '0.1'])
    ax.minorticks_off()
    ax.set_title('A first piece far shorter than one step mostly passes unseen', fontsize=12)
    fig.legend(*ax.get_legend_handles_labels(), loc='outside lower center', ncol=2, fontsize=10)
    save(fig, '17-short')


# ---------------------------------------------------------------- recorded specimens

def specimens():
    saved = json.loads(Path('measured/start.json').read_text())
    ratios = ('0.6', '0.7', '0.8')
    out = [dict(specimen=r['id'], ratio=q, earlier_rule=r['decisions'][q]['before'], with_start_check=r['decisions'][q]['after'],
                first_stress_MPa=r['first_MPa']) for q in ratios for r in saved['results']]
    table('18-specimens', out)
    look = dict(accepted=(RUN, RUN), conditional=('white', MARK), ambiguous=(FAINT, '#9aa5b6'), insufficient=('white', '#9aa5b6'))
    fig, ax = figure(9.4, 4.6)
    ax.grid(False)
    ids = [r['id'] for r in saved['results']]
    for j, q in enumerate(ratios):
        for k, when in enumerate(('before', 'after')):
            y = j*2.5+k*.9
            for i, r in enumerate(saved['results']):
                s = r['decisions'][q][when]
                face, edgec = look[s]
                ax.add_patch(Rectangle((i+.08, y-.36), .84, .72, fc=face, ec=edgec, lw=2.2 if s == 'conditional' else 1,
                                       hatch='xx' if s == 'insufficient' else None))
            n = saved['counts'][q][when].get('accepted', 0)
            ax.text(17.3, y, f'{n}', va='center', fontsize=11, color=RUN)
    ax.set(xlim=(0, 18.4), ylim=(7.1, -1.2))
    ax.set_xticks(np.arange(17)+.5, ids, rotation=90, fontsize=9.5)
    ax.set_yticks([j*2.5+k*.9 for j in range(3) for k in (0, 1)], [f'ratio {q}, {w}' for q in ratios for w in ('before', 'after')])
    ax.tick_params(length=0)
    for side in ax.spines.values():
        side.set_visible(False)
    ax.text(17.45, -.75, 'accepted', ha='center', fontsize=10, color=RUN)
    ax.set_title('On 17 recorded steel curves the check holds some back', fontsize=12)
    fig.legend(handles=[Patch(fc=RUN, label='accepted'), Patch(fc='white', ec=MARK, lw=2.2, label='conditional'), Patch(fc=FAINT, ec='#9aa5b6', label='ambiguous'),
                        Patch(fc='white', ec='#9aa5b6', hatch='xx', label='too few samples')], loc='outside lower center', ncol=4, fontsize=10)
    save(fig, '18-specimens')


if __name__ == '__main__':
    law_and_samples()
    two_records()
    offset_reading()
    moved()
    twins()
    margin()
    rounded()
    families()
    ratio()
    speed()
    earlier()
    short()
    specimens()

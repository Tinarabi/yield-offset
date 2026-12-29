"""One look for every figure of this report. Blue: simulated or recorded. Orange: model. Green: the thing pointed at. Grey: context."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager

RUN, MODEL, MARK, SOFT, INK, FAINT = '#1f6fd1', '#c9500f', '#0a8065', '#6b778c', '#141c2b', '#dfe5ed'
HERE = Path(__file__).resolve().parent
family = [f for f in ('IBM Plex Sans', 'DejaVu Sans') if any(f == x.name for x in font_manager.fontManager.ttflist)]
plt.rcParams.update({
    'font.family': family, 'font.size': 11, 'axes.titlesize': 13, 'axes.titleweight': 'semibold' if len(family) > 1 else 'bold',
    'axes.titlelocation': 'left', 'axes.titlepad': 12, 'axes.edgecolor': '#9aa5b6', 'axes.labelcolor': INK, 'text.color': INK,
    'xtick.color': '#526076', 'ytick.color': '#526076', 'axes.spines.top': False, 'axes.spines.right': False, 'axes.grid': True,
    'grid.color': FAINT, 'grid.linewidth': .8, 'axes.axisbelow': True, 'lines.linewidth': 2, 'lines.markersize': 7, 'legend.frameon': False,
    'figure.facecolor': 'white', 'savefig.facecolor': 'white', 'svg.fonttype': 'path', 'svg.hashsalt': 'report', 'figure.constrained_layout.use': True})


def figure(width=7.2, height=4.2, rows=1, cols=1, **options):
    return plt.subplots(rows, cols, figsize=(width, height), **options)


def table(name, rows):
    """Save the exact values that a figure draws. rows is a list of dicts with the same keys."""
    path = HERE/'data'/f'{name}.csv'
    path.parent.mkdir(exist_ok=True)
    with path.open('w', newline='') as stream:
        out = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        out.writeheader()
        out.writerows(rows)


def save(fig, name):
    path = HERE/'figures'
    path.mkdir(exist_ok=True)
    fig.savefig(path/f'{name}.svg', metadata={'Date': None, 'Creator': None})
    fig.savefig(path/f'{name}.png', dpi=200, metadata={'Software': None})
    plt.close(fig)
    print(name)

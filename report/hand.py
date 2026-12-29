"""Handwritten notes for the report figures and calm axes for the article figures. Data are never drawn by hand: only words, arrows and rings."""
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager
from matplotlib.lines import Line2D
import plotstyle
from plotstyle import INK, MARK, MODEL, RUN, SOFT, figure

FONT = str(Path(__file__).resolve().parent/'fonts/hand.ttf')
font_manager.fontManager.addfont(FONT)
WAITING = {}


def lettering(size):
    return font_manager.FontProperties(fname=FONT, size=size)


def note(ax, words, at, to=None, color=INK, size=13, bend=.2, ha='center', va='center', gap=.06, start=None):
    """Words at a place given as a fraction of the axes, and an arrow to a point given in data values. start moves the tail, also a fraction."""
    text = ax.text(*at, words, transform=ax.transAxes, fontproperties=lettering(size), color=color, ha=ha, va=va, zorder=9, linespacing=1.15)
    text.set_in_layout(False)
    if to is not None:
        WAITING.setdefault(ax.figure, []).append(('arrow', ax, text, to, color, bend, gap, start))


def ring(ax, center, width, height, color=MARK):
    """A hand-drawn ring around a point in data values. Width and height are in inches."""
    WAITING.setdefault(ax.figure, []).append(('ring', ax, center, width, height, color))


def wobble(points, rng, size=.008):
    """Bend a smooth path a little, as a hand does."""
    n = len(points)
    s = np.linspace(0, 1, n)
    shake = sum(rng.normal(0, size, 2)[None]*np.sin(np.pi*(k*s[:, None]+rng.random(2)[None])) for k in (1, 2, 3))
    return points+shake*np.minimum(1, 6*np.minimum(s, 1-s))[:, None]


def stroke(fig, points, color, width=1.7):
    fig.add_artist(Line2D(*points.T, transform=fig.dpi_scale_trans, color=color, lw=width, solid_capstyle='round', solid_joinstyle='round', zorder=9))


def ink(fig):
    """Draw the waiting arrows and rings once the layout stands still."""
    fig.canvas.draw()
    fig.set_layout_engine('none')
    inch = fig.dpi_scale_trans.inverted()
    rng = np.random.default_rng(7)
    for kind, ax, *rest in WAITING.pop(fig, []):
        if kind == 'ring':
            center, width, height, color = rest
            c = inch.transform(ax.transData.transform(center))
            for turn in (0, .5):
                a = np.linspace(turn, turn+2*np.pi*1.04, 90)
                r = 1+.045*np.sin(a+rng.random()*6)+.02*np.sin(2*a+rng.random()*6)
                stroke(fig, c+np.c_[width/2*r*np.cos(a), height/2*r*np.sin(a)], color, 1.4)
            continue
        text, to, color, bend, gap, start = rest
        end = inch.transform(ax.transData.transform(to))
        box = text.get_window_extent(fig.canvas.get_renderer())
        (x0, y0), (x1, y1) = inch.transform(box.get_points())
        if start is not None:
            tail = inch.transform(ax.transAxes.transform(start))
        else:
            tail = np.array([np.clip(end[0], x0, x1), np.clip(end[1], y0, y1)])
            if x0 < end[0] < x1:
                tail[0] = .5*(tail[0]+(x0+x1)/2)
            tail += .06*(end-tail)/max(np.linalg.norm(end-tail), 1e-9)
        way = end-tail
        length = np.linalg.norm(way)
        end = end-way/length*gap
        middle = (tail+end)/2+bend*length*np.array([-way[1], way[0]])/length
        s = np.linspace(0, 1, 40)[:, None]
        path = wobble((1-s)**2*tail+2*s*(1-s)*middle+s**2*end, rng, .012)
        stroke(fig, path, color)
        angle = np.arctan2(*(path[-1]-path[-7])[::-1])
        for side in (.45, -.5):
            stroke(fig, np.array([path[-1], path[-1]-.13*np.array([np.cos(angle+side), np.sin(angle+side)])]), color)


def save(fig, name):
    """Titles in handwriting, then notes, then the files."""
    for ax in fig.axes:
        title = ax.title if ax.title.get_text() else ax._left_title
        title.set_fontproperties(lettering(title.get_fontsize()*1.22))
    ink(fig)
    plotstyle.save(fig, name)


# The article: ink, grey and one accent. No grid, no boxes, labels at the lines.
GREY, PALE = '#8b95a5', '#d5dae2'


def calm(width=7.2, height=3.9, rows=1, cols=1, **options):
    fig, axes = figure(width, height, rows, cols, **options)
    for ax in np.atleast_1d(axes).ravel():
        ax.grid(False)
        ax.tick_params(length=3, width=.6, labelsize=9.5, color=GREY)
        for side in ('left', 'bottom'):
            ax.spines[side].set(linewidth=.6, color=GREY)
            ax.spines[side].set_position(('outward', 6))
    return fig, axes


def heading(ax, words):
    ax.set_title(words, fontsize=11, fontweight='normal', color=INK, pad=14)


def sheet(width=7.2, height=3.2):
    """An empty page for a precise diagram, measured in tenths of an inch."""
    fig = plt.figure(figsize=(width, height), layout='none')
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set(xlim=(0, 10*width), ylim=(0, 10*height))
    ax.axis('off')
    return fig, ax


def zigzag(ax, x, y, length, upright=False, color=INK, lw=1, turns=5, height=.9):
    """A resistor that starts at x, y."""
    s = np.r_[0, np.repeat((np.arange(2*turns)+.5)/(2*turns), 1), 1]*length
    h = np.r_[0, height*(-1)**np.arange(2*turns), 0]
    ax.plot(x+(h if upright else s), y+(s if upright else h), color=color, lw=lw, solid_joinstyle='miter')


def words(ax, x, y, text, size=9.5, color=INK, ha='center', va='center', **more):
    ax.text(x, y, text, fontsize=size, color=color, ha=ha, va=va, linespacing=1.35, **more)


def pointer(ax, start, end, color=INK, lw=.9):
    ax.annotate('', end, start, arrowprops=dict(arrowstyle='-|>,head_length=.45,head_width=.16', lw=lw, color=color, shrinkA=0, shrinkB=0))

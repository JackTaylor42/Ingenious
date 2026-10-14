#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Exhibit E-DB generator: minimal iPhone mockups (390 x 844 pt) as SVG, one file per screen state.

Source of truth: docs/Exhibit E-DA.md, version 11. Includes confirmed privacy,
all-entry enrichment and finalized study data states. Run: python3 gen_screens.py
It writes every SVG to docs/ux/screens/svg/ and the index docs/Exhibit E-DB.md.
No third-party packages are needed (text widths come from an embedded SF Pro width table).

The code is organised as
  1. metrics, colours, drawing primitives and symbols
  2. chrome (status bar, navigation bars, tab bar, sheets, keyboards, alerts)
  3. content blocks (rows, bands, cards, buttons) and a small flow layout
  4. one function per screen, then the list of emitted states
"""
import math
import os
import re
import json
from urllib.parse import quote
from xml.sax.saxutils import escape

W, H = 390, 844
HERE = os.path.dirname(os.path.abspath(__file__))
SVG_DIR = os.path.join(HERE, 'svg')
INDEX_MD = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'Exhibit E-DB.md')

# ------------------------------------------------------------------ text metrics
# Advance widths (per 1000 em) of SF Pro: r = regular, s = semibold, b = bold, L = bold large title.
CH = ' !"#$%&\'()*+,-./0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_`abcdefghijklmnopqrstuvwxyz{|}~→·…’‘“”–—×•✓©'
_MET = {
 'r': [281, 311, 478, 630, 630, 925, 711, 297, 382, 382, 472, 630, 297, 472, 297, 305, 630, 464, 604, 627, 644, 618, 637, 569, 639, 637, 297, 297, 630, 630, 630, 513, 918, 674, 657, 716, 727, 596, 572, 747, 742, 268, 538, 659, 568, 874, 742, 771, 635, 771, 653, 637, 634, 737, 674, 968, 679, 655, 662, 382, 305, 382, 630, 584, 500, 552, 614, 560, 614, 571, 362, 609, 588, 247, 247, 543, 253, 870, 584, 591, 610, 609, 381, 523, 363, 584, 542, 774, 524, 543, 539, 382, 259, 382, 630, 906, 297, 805, 297, 297, 459, 459, 584, 874, 630, 472, 866, 894],
 's': [266, 341, 539, 658, 658, 999, 733, 331, 413, 413, 480, 658, 331, 480, 331, 325, 666, 496, 630, 655, 672, 648, 668, 593, 675, 668, 331, 331, 658, 658, 658, 542, 924, 713, 681, 733, 740, 613, 589, 756, 770, 301, 580, 692, 586, 896, 759, 781, 661, 781, 681, 663, 651, 752, 706, 996, 712, 690, 671, 413, 325, 413, 658, 613, 500, 577, 639, 578, 639, 591, 393, 633, 618, 274, 273, 582, 281, 912, 613, 610, 635, 635, 417, 552, 396, 613, 569, 823, 562, 579, 557, 413, 286, 413, 658, 931, 331, 904, 331, 331, 522, 522, 613, 896, 658, 480, 896, 897],
 'b': [258, 356, 569, 671, 671, 1036, 745, 348, 429, 429, 484, 671, 348, 484, 348, 334, 685, 512, 643, 669, 687, 664, 684, 604, 694, 684, 348, 348, 671, 671, 671, 557, 927, 732, 693, 741, 748, 622, 598, 760, 783, 318, 601, 709, 595, 907, 768, 787, 674, 787, 694, 675, 660, 760, 721, 1009, 730, 708, 676, 429, 334, 429, 671, 627, 500, 590, 651, 587, 651, 601, 408, 646, 632, 287, 287, 602, 295, 932, 627, 620, 647, 647, 435, 566, 413, 627, 583, 847, 581, 597, 566, 429, 299, 429, 671, 943, 348, 954, 348, 348, 553, 553, 627, 907, 671, 484, 911, 899],
 'L': [198, 316, 456, 639, 647, 890, 702, 270, 382, 382, 449, 647, 241, 441, 241, 303, 656, 480, 603, 630, 647, 625, 652, 572, 649, 652, 241, 241, 647, 647, 647, 534, 888, 692, 640, 712, 700, 573, 548, 727, 730, 265, 558, 653, 543, 861, 714, 752, 618, 752, 640, 631, 602, 708, 678, 965, 686, 665, 631, 382, 303, 382, 647, 576, 500, 547, 597, 545, 596, 555, 356, 593, 584, 241, 240, 538, 242, 863, 576, 573, 593, 593, 364, 515, 355, 576, 528, 790, 528, 539, 505, 382, 242, 382, 647, 943, 241, 681, 241, 241, 426, 426, 576, 861, 647, 441, 911, 854],
}
MET = {k: dict(zip(CH, v)) for k, v in _MET.items()}


def tw(s, size, weight=400):
    s = s.replace('\u00a0', ' ')
    key = 'r'
    if weight >= 700:
        key = 'L' if size >= 28 else 'b'
    elif weight >= 600:
        key = 's'
    t = MET[key]
    return sum(t.get(ch, 600) for ch in s) * size / 1000.0


def wrap(s, size, weight, maxw):
    out = []
    for para in s.split('\n'):
        cur = ''
        for wd in para.split(' '):
            t = wd if not cur else cur + ' ' + wd
            if cur and tw(t, size, weight) > maxw:
                out.append(cur)
                cur = wd
            else:
                cur = t
        out.append(cur)
    return out


def fit(s, size, weight, maxw):
    if tw(s, size, weight) <= maxw:
        return s
    while s and tw(s + '…', size, weight) > maxw:
        s = s[:-1]
    return s.rstrip() + '…'


def f(n):
    s = ('%.2f' % n).rstrip('0').rstrip('.')
    return '0' if s in ('-0', '') else s


# Text size factor for the large-text screens (set only inside `large_text()`).
SCALE = 1.0


class large_text:
    def __enter__(self):
        global SCALE
        SCALE = 1.5

    def __exit__(self, *a):
        global SCALE
        SCALE = 1.0


# ------------------------------------------------------------------ colours
INK = '#000000'
SEC = '#6c6c70'        # secondary label (gray)
SEP = '#d1d1d6'        # separators
BAND = '#f2f2f7'       # system secondary background: bands, cards, grouped background
WHITE = '#ffffff'
BLUE = '#007aff'
GREEN = '#34c759'      # system switch colour when on
RED = '#d70015'
REDFILL = '#fdecea'
ORANGE = '#ff9500'
ORANGEFILL = '#fff1db'
TAGFILL = '#e5e5ea'
CHEV = '#a2a2a8'
DIM = '#b9b9be'
FONT = "'SF Pro Text', -apple-system, BlinkMacSystemFont, 'Helvetica Neue', Helvetica, Arial, sans-serif"

NAV_TOP = 47
INLINE_BOTTOM = 91
LARGE_BOTTOM = 143
TAB_TOP = 761
KEYBOARD_TOP = 553
SWITCH_W, SWITCH_H = 72, 44


# ------------------------------------------------------------------ canvas
class Canvas:
    def __init__(self, name):
        self.name = name
        self.parts = []
        self.issues = []
        self.ids = {}

    def uid(self, label):
        base = re.sub(r'[^A-Za-z0-9]+', '-', label).strip('-').lower() or 'item'
        n = self.ids.get(base, 0)
        self.ids[base] = n + 1
        return base if n == 0 else '%s-%d' % (base, n)

    def g(self, label, transform=None, opacity=None, clip=None):
        s = '<g id="%s"' % self.uid(label)
        if transform:
            s += ' transform="%s"' % transform
        if opacity is not None:
            s += ' opacity="%s"' % f(opacity)
        if clip:
            s += ' clip-path="url(#%s)"' % clip
        self.parts.append(s + '>')

    def end(self):
        self.parts.append('</g>')

    def clip_rect(self, cid, x, y, w, h):
        self.parts.append('<defs><clipPath id="%s"><rect x="%s" y="%s" width="%s" height="%s"/></clipPath></defs>'
                          % (cid, f(x), f(y), f(w), f(h)))

    def rect(self, x, y, w, h, fill='none', rx=0, stroke=None, sw=1, opacity=None, label=None):
        s = '<rect x="%s" y="%s" width="%s" height="%s"' % (f(x), f(y), f(w), f(h))
        if rx:
            s += ' rx="%s"' % f(rx)
        s += ' fill="%s"' % fill
        if stroke:
            s += ' stroke="%s" stroke-width="%s"' % (stroke, f(sw))
        if opacity is not None:
            s += ' opacity="%s"' % f(opacity)
        if label:
            s = s.replace('<rect ', '<rect id="%s" ' % self.uid(label), 1)
        self.parts.append(s + '/>')

    def path(self, d, fill='none', stroke=None, sw=1, cap=None, opacity=None, label=None):
        s = '<path d="%s" fill="%s"' % (d, fill)
        if stroke:
            s += ' stroke="%s" stroke-width="%s"' % (stroke, f(sw))
            if cap:
                s += ' stroke-linecap="round" stroke-linejoin="round"'
        if opacity is not None:
            s += ' opacity="%s"' % f(opacity)
        if label:
            s = s.replace('<path ', '<path id="%s" ' % self.uid(label), 1)
        self.parts.append(s + '/>')

    def line(self, x1, y1, x2, y2, stroke=SEP, sw=1):
        self.parts.append('<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="%s" stroke-width="%s"/>'
                          % (f(x1), f(y1), f(x2), f(y2), stroke, f(sw)))

    def circle(self, cx, cy, r, fill='none', stroke=None, sw=1, opacity=None):
        s = '<circle cx="%s" cy="%s" r="%s" fill="%s"' % (f(cx), f(cy), f(r), fill)
        if stroke:
            s += ' stroke="%s" stroke-width="%s"' % (stroke, f(sw))
        if opacity is not None:
            s += ' opacity="%s"' % f(opacity)
        self.parts.append(s + '/>')

    def text(self, x, y, s, size=17, weight=400, fill=INK, anchor='start'):
        w = tw(s, size, weight)
        lo, hi = {'start': (x, x + w), 'end': (x - w, x), 'middle': (x - w / 2, x + w / 2)}[anchor]
        if lo < 6 or hi > W - 6:
            self.issues.append('text outside width [%d,%d]: %s' % (lo, hi, s))
        a = '' if anchor == 'start' else ' text-anchor="%s"' % anchor
        self.parts.append('<text x="%s" y="%s" font-family="%s" font-size="%s" font-weight="%s" fill="%s"%s>%s</text>'
                          % (f(x), f(y), FONT, f(size), weight, fill, a, escape(s)))
        return w

    def svg(self):
        return ('<?xml version="1.0" encoding="UTF-8"?>\n'
                '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">\n%s\n</svg>\n'
                % (W, H, W, H, '\n'.join(self.parts)))


def rrect(x, y, w, h, tl=0, tr=0, br=0, bl=0):
    d = 'M%s %s H%s' % (f(x + tl), f(y), f(x + w - tr))
    if tr:
        d += ' a%s %s 0 0 1 %s %s' % (f(tr), f(tr), f(tr), f(tr))
    d += ' V%s' % f(y + h - br)
    if br:
        d += ' a%s %s 0 0 1 %s %s' % (f(br), f(br), f(-br), f(br))
    d += ' H%s' % f(x + bl)
    if bl:
        d += ' a%s %s 0 0 1 %s %s' % (f(bl), f(bl), f(-bl), f(-bl))
    d += ' V%s' % f(y + tl)
    if tl:
        d += ' a%s %s 0 0 1 %s %s' % (f(tl), f(tl), f(tl), f(-tl))
    return d + ' Z'


# ------------------------------------------------------------------ symbols
def sym(c, kind, cx, cy, size=16, color=SEC, fill_bg=WHITE, weight=1.0):
    """Small line stand-ins for SF Symbols. weight scales every stroke (use < 1 for big symbols)."""
    big = kind.startswith('tab-')
    k = size / (24.0 if big else 16.0)
    P = []
    st = 'fill="none" stroke="%s" stroke-linecap="round" stroke-linejoin="round"' % color
    if kind == 'circle':
        P.append('<circle r="6.6" %s stroke-width="1.5"/>' % st)
    elif kind == 'half':
        P.append('<circle r="6.6" %s stroke-width="1.5"/>' % st)
        P.append('<path d="M0 -6.6 A6.6 6.6 0 0 0 0 6.6 Z" fill="%s"/>' % color)
    elif kind == 'check-fill':
        P.append('<circle r="7.2" fill="%s"/>' % color)
        P.append('<path d="M-3.6 0.2 L-1.1 2.9 L3.8 -2.7" fill="none" stroke="#fff" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>')
    elif kind == 'check':
        P.append('<circle r="6.6" %s stroke-width="1.5"/>' % st)
        P.append('<path d="M-3.4 0.2 L-1 2.8 L3.6 -2.6" %s stroke-width="1.7"/>' % st)
    elif kind == 'dash':
        P.append('<circle r="6.6" %s stroke-width="1.5"/>' % st)
        P.append('<path d="M-3.4 0 H3.4" %s stroke-width="1.7"/>' % st)
    elif kind == 'clock':
        P.append('<circle r="6.6" %s stroke-width="1.5"/>' % st)
        P.append('<path d="M0 -3.6 V0.2 L3 1.9" %s stroke-width="1.5"/>' % st)
    elif kind == 'sync':
        P.append('<path d="M-5.8 -1.2 A6 6 0 0 1 3.9 -4.6" %s stroke-width="1.5"/>' % st)
        P.append('<path d="M5.3 -6.1 L5.8 -3 L2.6 -3" %s stroke-width="1.5"/>' % st)
        P.append('<path d="M5.8 1.2 A6 6 0 0 1 -3.9 4.6" %s stroke-width="1.5"/>' % st)
        P.append('<path d="M-5.3 6.1 L-5.8 3 L-2.6 3" %s stroke-width="1.5"/>' % st)
    elif kind == 'warn':
        P.append('<path d="M0 -6.6 L7.2 5.8 H-7.2 Z" %s stroke-width="1.5"/>' % st)
        P.append('<path d="M0 -2.2 V1.4" %s stroke-width="1.6"/>' % st)
        P.append('<circle cy="3.6" r="0.95" fill="%s"/>' % color)
    elif kind == 'warn-fill':
        P.append('<path d="M0 -7.2 L7.8 6.2 H-7.8 Z" fill="%s" stroke="%s" stroke-width="1.6" stroke-linejoin="round"/>' % (color, color))
        P.append('<path d="M0 -2.4 V1.6" stroke="#fff" stroke-width="1.7" stroke-linecap="round"/>')
        P.append('<circle cy="3.8" r="1" fill="#fff"/>')
    elif kind == 'key':
        P.append('<circle cx="-3.4" cy="-3.6" r="2.3" %s stroke-width="1.4"/>' % st)
        P.append('<path d="M-7.4 3.4 C-7.4 0.4 -0.6 0.4 -0.6 3.4" %s stroke-width="1.4"/>' % st)
        P.append('<circle cx="3.4" cy="-3.2" r="2.1" %s stroke-width="1.4"/>' % st)
        P.append('<circle cx="4.2" cy="5.4" r="1.7" %s stroke-width="1.3"/>' % st)
        P.append('<path d="M5.9 5.4 H8" %s stroke-width="1.3"/>' % st)
    elif kind == 'chev-r':
        P.append('<path d="M-2.2 -5 L2.6 0 L-2.2 5" %s stroke-width="2"/>' % st)
    elif kind == 'chev-d':
        P.append('<path d="M-5 -2.2 L0 2.6 L5 -2.2" %s stroke-width="2"/>' % st)
    elif kind == 'chev-u':
        P.append('<path d="M-5 2.2 L0 -2.6 L5 2.2" %s stroke-width="2"/>' % st)
    elif kind == 'chev-l':
        P.append('<path d="M2.8 -6.2 L-2.4 0 L2.8 6.2" %s stroke-width="2.4"/>' % st)
    elif kind == 'plus':
        P.append('<path d="M-7 0 H7 M0 -7 V7" %s stroke-width="2"/>' % st)
    elif kind == 'tick':
        P.append('<path d="M-6.5 0.5 L-2.2 5 L6.5 -5" %s stroke-width="2.3"/>' % st)
    elif kind == 'qmark':
        P.append('<circle r="7" %s stroke-width="1.5"/>' % st)
        P.append('<path d="M-2.4 -2.2 C-2.4 -4.8 2.6 -4.8 2.6 -2.2 C2.6 -0.5 0 -0.5 0 1.6" %s stroke-width="1.5"/>' % st)
        P.append('<circle cy="3.9" r="0.8" fill="%s"/>' % color)
    elif kind == 'dot':
        P.append('<circle r="2.4" fill="%s"/>' % color)
    elif kind == 'spin':
        for i in range(12):
            a = math.radians(i * 30)
            op = max(0.18, 1 - i * 0.075)
            P.append('<path d="M%s %s L%s %s" stroke="%s" stroke-width="1.9" stroke-linecap="round" opacity="%s"/>'
                     % (f(math.sin(a) * 4.0), f(-math.cos(a) * 4.0), f(math.sin(a) * 7.2), f(-math.cos(a) * 7.2), color, f(op)))
    elif kind == 'tab-calendar':
        P.append('<rect x="-9.5" y="-8" width="19" height="17.5" rx="3.2" %s stroke-width="1.8"/>' % st)
        P.append('<path d="M-9.5 -2.6 H9.5 M-4.6 -11 V-6 M4.6 -11 V-6" %s stroke-width="1.8"/>' % st)
    elif kind == 'tab-checklist':
        P.append('<path d="M-10 -6.5 L-8.4 -4.9 L-5.4 -8.2 M-10 0.2 L-8.4 1.8 L-5.4 -1.5 M-10 6.9 L-8.4 8.5 L-5.4 5.2" %s stroke-width="1.7"/>' % st)
        P.append('<path d="M-1 -6 H10 M-1 0.7 H10 M-1 7.4 H10" %s stroke-width="1.8"/>' % st)
    elif kind == 'tab-ask':
        P.append('<rect x="-11" y="-9.5" width="15.5" height="11.5" rx="5" %s stroke-width="1.7"/>' % st)
        P.append('<rect x="-4" y="-2.5" width="15.5" height="11.5" rx="5" fill="%s" stroke="%s" stroke-width="1.7"/>' % (fill_bg, color))
    elif kind == 'tab-org':
        P.append('<rect x="-8.5" y="-10" width="11" height="20" rx="1.6" %s stroke-width="1.7"/>' % st)
        P.append('<rect x="2.5" y="-3" width="7" height="13" rx="1.4" %s stroke-width="1.7"/>' % st)
        P.append('<path d="M-5.5 -5.5 H-0.5 M-5.5 -1 H-0.5 M-5.5 3.5 H-0.5" %s stroke-width="1.5"/>' % st)
    if weight != 1.0:
        P = [re.sub(r'stroke-width="([\d.]+)"', lambda m: 'stroke-width="%s"' % f(float(m.group(1)) * weight), p) for p in P]
    c.parts.append('<g id="%s" transform="translate(%s %s) scale(%s)">' % (c.uid('symbol-' + kind), f(cx), f(cy), f(k)))
    c.parts.extend(P)
    c.parts.append('</g>')


def switch(c, x, y, on=False, locked=False):
    """Enlarged switch 72 x 44 at top-left x,y. Green when on (system colour)."""
    c.g('switch-on' if on else 'switch-off')
    c.rect(x, y, SWITCH_W, SWITCH_H, GREEN if on else '#e5e5ea', SWITCH_H / 2)
    kx = x + SWITCH_W - SWITCH_H / 2 if on else x + SWITCH_H / 2
    c.circle(kx, y + SWITCH_H / 2, SWITCH_H / 2 - 3, WHITE, '#d9d9de', 0.5)
    c.end()


# ------------------------------------------------------------------ chrome
def status_bar(c, color=INK):
    c.g('status-bar')
    c.text(58, 31, '9:41', 16, 600, color, 'middle')
    for i, h in enumerate((4, 6, 8, 10.5)):
        c.rect(292 + i * 5, 31 - h, 3, h, color, 0.8)
    cx, cy = 324, 31
    for r in (4, 7.2, 10.4):
        d = r * 0.7071
        c.path('M%s %s A%s %s 0 0 1 %s %s' % (f(cx - d), f(cy - d), f(r), f(r), f(cx + d), f(cy - d)), 'none', color, 1.7, cap=True)
    c.circle(cx, cy - 0.2, 1.4, color)
    c.rect(342, 19.5, 24, 12, 'none', 3.6, color, 1, 0.45)
    c.rect(344, 21.5, 18, 8, color, 2)
    c.rect(367, 23.5, 1.6, 4, color, 0.8, 0.5)
    c.end()


def home_indicator(c, color=INK):
    c.rect(128, 834, 134, 5, color, 2.5, label='home-indicator')


def tab_bar(c, sel, badges):
    c.g('tab-bar')
    c.rect(0, TAB_TOP, W, H - TAB_TOP, '#f9f9f9')
    c.line(0, TAB_TOP, W, TAB_TOP, '#c6c6c8')
    items = [('Meetings', 'tab-calendar'), ('Tasks', 'tab-checklist'), ('Ask', 'tab-ask'), ('Organization', 'tab-org')]
    for i, (name, ic) in enumerate(items):
        cx = 48.75 + i * 97.5
        col = BLUE if i == sel else SEC
        c.g('tab-' + name)
        sym(c, ic, cx, 782, 26, col, fill_bg='#f9f9f9')
        label_x = min(cx, W - 6 - tw(name, 10 * SCALE, 500) / 2)
        c.text(label_x, 806, name, 10 * SCALE, 500, col, 'middle')
        b = badges.get(i)
        if b:
            txt, tone = b
            fillc = RED if tone == 'red' else '#48484a'
            bw = (18 if len(txt) < 2 else 24) * SCALE
            c.rect(cx + 6, 764, bw, 18 * SCALE, fillc, 9 * SCALE)
            c.text(cx + 6 + bw / 2, 764 + 13.2 * SCALE, txt, 12 * SCALE, 700, WHITE, 'middle')
        c.end()
    c.end()
    home_indicator(c)


def bar_text_button(c, side, label, y, enabled=True, weight=400):
    col = BLUE if enabled else SEC       # a disabled button keeps secondary-label text
    sz = 17 * SCALE
    if side == 'left':
        c.text(16, y, label, sz, weight, col, 'start')
        return 16 + tw(label, sz, weight)
    c.text(W - 16, y, label, sz, weight, col, 'end')
    return W - 16 - tw(label, sz, weight)


def nav_bar(c, title, kind='inline', back=None, left=None, right=None, right_enabled=True,
            collapsed=False, y0=NAV_TOP, hair=False, right_weight=600):
    """kind 'large' draws a large title unless collapsed (then it is drawn like inline)."""
    yb = y0 + 28 * SCALE    # text baseline of bar items
    sz = 17 * SCALE
    left_end = 16
    right_start = W - 16
    if back:
        sym(c, 'chev-l', 22, y0 + 22 * SCALE, 18, BLUE)
        lbl = back if tw(back, sz) <= 112 else 'Back'
        if title and 195 - (34 + tw(lbl, sz)) < tw(title, sz, 600) / 2.0 + 10:
            lbl = 'Back'                  # keep the inline title complete and centered
        c.text(34, yb, lbl, sz, 400, BLUE)
        left_end = 34 + tw(lbl, sz)
    elif left:
        left_end = bar_text_button(c, 'left', left, yb)
    if right == '+':
        sym(c, 'plus', W - 28, y0 + 22 * SCALE, 20, BLUE)
        right_start = W - 44
    elif right:
        right_start = bar_text_button(c, 'right', right, yb, right_enabled, right_weight)
    if kind == 'large' and not collapsed:
        c.text(16, NAV_TOP + 83 * SCALE, title, 34 * SCALE, 700, INK)
    else:
        half = min(195 - left_end, right_start - 195) - 4
        if title:
            t = fit(title, sz, 600, max(60, 2 * half))
            c.text(195, yb, t, sz, 600, INK, 'middle')
        if hair or collapsed:
            bottom = y0 + (INLINE_BOTTOM - NAV_TOP) * SCALE
            c.line(0, bottom, W, bottom, '#c6c6c8', 0.7)


def sheet_nav_h(title, left=None, right=None):
    maxw = W - 2 * (16 + max(tw(left or '', 17), tw(right or '', 17, 600)) + 14)
    lines = wrap(title, 17, 600, maxw) if title else ['']
    return 56 + (len(lines) - 1) * 20


def sheet_nav(c, top, title, left=None, right=None, right_enabled=True, right_weight=600, spinner=False):
    """Navigation bar inside a sheet. Returns y where content starts."""
    c.rect(W / 2 - 18, top + 6, 36, 5, '#c7c7cc', 2.5, label='grabber')
    maxw = W - 2 * (16 + max(tw(left or '', 17), tw(right or '', 17, 600)) + 14)
    lines = wrap(title, 17, 600, maxw) if title else ['']
    nlines = len(lines)
    bar_h = 56 + (nlines - 1) * 20
    cy = top + 12 + (bar_h - 12) / 2
    for i, ln in enumerate(lines):
        c.text(195, cy + 6 - (nlines - 1) * 10 + i * 20, ln, 17, 600, INK, 'middle')
    if left:
        c.text(16, cy + 6, left, 17, 400, BLUE)
    if spinner:
        sym(c, 'spin', W - 28, cy, 22, SEC)
    elif right:
        c.text(W - 16, cy + 6, right, 17, right_weight, BLUE if right_enabled else SEC, 'end')
    c.line(0, top + bar_h, W, top + bar_h, '#c6c6c8', 0.7)
    return top + bar_h


# ------------------------------------------------------------------ segments (inline pieces of a line)
# Sizes are scaled once here, when a segment is created, so large-text screens grow rows and wrap text.
def T(s, size=17, weight=400, color=INK):
    return ('t', s, size * SCALE, weight, color)


def S(kind, color=SEC, size=15):
    return ('s', kind, color, size * SCALE)


def G(label, symbol=None):
    return ('g', label, symbol, 13 * SCALE)


def P(w):
    return ('p', w)


def SW(on=False):
    return ('w', on)


def V(n):
    return ('v', n)


def seg_w(sg):
    k = sg[0]
    if k == 't':
        return tw(sg[1], sg[2], sg[3])
    if k == 's':
        return sg[3] + 5
    if k == 'g':
        return tw(sg[1], sg[3], 400) + 16 + ((sg[3] + 4) if sg[2] else 0)
    if k == 'p':
        return sg[1]
    if k == 'w':
        return SWITCH_W
    return 0   # 'v' vertical spacer has no width


def seg_h(sg):
    k = sg[0]
    if k == 't':
        return int(round(sg[2] * 1.3))
    if k == 's':
        return sg[3]
    if k == 'g':
        return int(round(sg[3] * 1.55))
    if k == 'w':
        return SWITCH_H
    if k == 'v':
        return sg[1]
    return 0


def draw_segs(c, x, y, h, segs):
    cx = x
    cy = y + h / 2.0
    for sg in segs:
        k = sg[0]
        w = seg_w(sg)
        if k == 't':
            c.text(cx, cy + sg[2] * 0.35, sg[1], sg[2], sg[3], sg[4])
        elif k == 's':
            sym(c, sg[1], cx + sg[3] / 2.0, cy, sg[3], sg[2])
        elif k == 'g':
            th = seg_h(sg)
            c.g('tag-' + sg[1])
            c.rect(cx, cy - th / 2.0, w, th, TAGFILL, 6)
            tx = cx + 8
            if sg[2]:
                sym(c, sg[2], tx + sg[3] / 2.0, cy, sg[3] + 1, INK)
                tx += sg[3] + 4
            c.text(tx, cy + sg[3] * 0.35, sg[1], sg[3], 400, INK)
            c.end()
        elif k == 'w':
            switch(c, cx, cy - SWITCH_H / 2, sg[1])
        cx += w


# ------------------------------------------------------------------ blocks and rows
class Blk:
    def __init__(self, h, fn, kind='row'):
        self.h = h
        self.fn = fn
        self.kind = kind


def gap(h=12, color=None):
    def fn(c, y):
        if color:
            c.rect(0, y, W, h, color)
    return Blk(h, fn, 'gap')


def row(lines, trailing=None, chev=None, min_h=60, pad=12, sep=True, fill=None, card=None, lgap=2,
        chev_y=None, label='row', lead=None):
    """A list row. chev is None, 'right' (pushes), 'down' (collapsed, expands in place) or 'up' (open).
    lead is (symbol, colour) drawn before the text. card is the position in an inset grouped list."""
    assert min_h >= 60, 'rows are at least 60 pt'
    hs = [max([seg_h(s) for s in segs] or [0]) for segs in lines]
    content_h = sum(hs) + lgap * max(0, len(hs) - 1)
    h = max(min_h, content_h + 2 * pad)
    base = 32 if card else 16
    x0 = base + (36 if lead else 0)
    xr = 374 if card else W - 16

    def fn(c, y):
        c.g(label)
        if card:
            r = 10
            tl = r if card in ('first', 'only') else 0
            bl = r if card in ('last', 'only') else 0
            c.path(rrect(16, y, 358, h, tl, tl, bl, bl), WHITE)
        elif fill:
            c.rect(0, y, W, h, fill)
        top = y + (h - content_h) / 2.0
        if lead and lead[0] != 'none':
            sym(c, lead[0], base + 10, top + hs[0] / 2.0, 20, lead[1])
        for segs, lh in zip(lines, hs):
            draw_segs(c, x0, top, lh, segs)
            top += lh + lgap
        right = xr
        if chev:
            cy = y + (chev_y if chev_y is not None else h / 2.0)
            kind = {'right': 'chev-r', 'down': 'chev-d', 'up': 'chev-u'}[chev]
            sym(c, kind, xr - 4 if not card else xr - 12, cy, 14, CHEV)
            right = xr - (24 if not card else 30)
        if trailing:
            wsum = sum(seg_w(s) for s in trailing)
            draw_segs(c, right - wsum, y, h, trailing)
        if sep:
            c.line(x0 if not lead else base, y + h, 374 if card else W, y + h)
        c.end()
    return Blk(h, fn)


def wrap_segs(text, size=17, weight=400, color=INK, maxw=334):
    return [[T(l, size, weight, color)] for l in wrap(text, size * SCALE, weight, maxw)]


def wrap_parts(text, size=17, weight=600, color=INK, maxw=300):
    """Wrap a line made of parts joined by ' · ' so that a line never ends or starts with the separator."""
    parts = text.split(' · ')
    lines, cur = [], ''
    for p in parts:
        t = p if not cur else cur + ' · ' + p
        if cur and tw(t, size * SCALE, weight) > maxw:
            lines.append(cur)
            cur = p
        else:
            cur = t
    lines.append(cur)
    out = []
    for ln in lines:
        out += wrap(ln, size * SCALE, weight, maxw)
    return [[T(l, size, weight, color)] for l in out]


def title_lines(text, maxw, size=17, weight=600, color=INK, tags=()):
    ls = wrap(text, size * SCALE, weight, maxw)
    lines = [[T(l, size, weight, color)] for l in ls]
    if tags:
        tagw = sum(8 + seg_w(t) for t in tags)
        if tw(ls[-1], size * SCALE, weight) + tagw <= maxw:
            for t in tags:
                lines[-1] += [P(8), t]
        else:
            seq = []
            for i, t in enumerate(tags):
                seq += ([P(8)] if i else []) + [t]
            lines.append(seq)
    return lines


def band(text=None, h=None):
    sz = 13 * SCALE
    h = h or (int(round(sz * 2.8)) if text else 20)

    def fn(c, y):
        c.rect(0, y, W, h, BAND)
        if text:
            c.text(16, y + h - 9, text, sz, 600, SEC)
    return Blk(h, fn, 'band' if text else 'gap')


def band_note(text, size=13, x=16, top=10, bottom=14, color=SEC):
    sz = size * SCALE
    ls = wrap(text, sz, 400, W - x - 8)
    lh = int(round(sz * 1.3))
    h = top + len(ls) * lh + bottom

    def fn(c, y):
        c.rect(0, y, W, h, BAND)
        for i, ln in enumerate(ls):
            c.text(x, y + top + i * lh + sz, ln, sz, 400, color)
    return Blk(h, fn, 'band')


def footer(text, color=SEC, size=13, x=32, top=6, bottom=8, maxw=326):
    """Text under a grouped card (hints, errors, footnotes); drawn on the grouped background."""
    sz = size * SCALE
    ls = wrap(text, sz, 400, maxw)
    lh = int(round(sz * 1.32))
    h = top + len(ls) * lh + bottom

    def fn(c, y):
        for i, ln in enumerate(ls):
            c.text(x, y + top + i * lh + sz * 0.95, ln, sz, 400, color)
    return Blk(h, fn, 'footer')


def para(text, size=15, weight=400, color=INK, top=12, bottom=12, x=16, maxw=358, align='start', lh=None):
    sz = size * SCALE
    ls = wrap(text, sz, weight, maxw)
    lh = lh or int(round(sz * 1.33))
    h = top + len(ls) * lh + bottom

    def fn(c, y):
        for i, ln in enumerate(ls):
            ax = x if align == 'start' else W / 2
            c.text(ax, y + top + i * lh + sz * 0.95, ln, sz, weight, color, align)
    return Blk(h, fn, 'para')


def heading(title, subs=(), size=24, top=14, bottom=12, tags=()):
    sz = size * SCALE
    ls = wrap(title, sz, 700, 358)
    lh = int(round(sz * 1.28))
    tag_seg = list(tags)
    inline_tag = bool(tag_seg) and tw(ls[-1], sz, 700) + 10 + sum(seg_w(t) for t in tag_seg) <= 358
    extra_tag_line = bool(tag_seg) and not inline_tag
    sub_h = [max(seg_h(s) for s in segs) for segs in subs]
    h = top + len(ls) * lh + (28 if extra_tag_line else 0) + 4 + sum(sub_h) + 2 * len(sub_h) + bottom

    def fn(c, y):
        c.g('heading')
        for i, ln in enumerate(ls):
            c.text(16, y + top + i * lh + sz * 0.9, ln, sz, 700, INK)
        yy = y + top + len(ls) * lh
        if inline_tag:
            lastw = tw(ls[-1], sz, 700)
            draw_segs(c, 16 + lastw + 10, y + top + (len(ls) - 1) * lh, lh, tag_seg)
        elif extra_tag_line:
            draw_segs(c, 16, yy, 28, tag_seg)
            yy += 28
        yy += 4
        for segs, hh in zip(subs, sub_h):
            draw_segs(c, 16, yy, hh, segs)
            yy += hh + 2
        c.end()
    return Blk(h, fn, 'heading')


def card_blk(lines, top=8, bottom=8, pad=16, lgap=4, fill=BAND):
    hs = [max([seg_h(s) for s in segs] or [0]) for segs in lines]
    inner = sum(hs) + lgap * max(0, len(hs) - 1)
    h = top + inner + 2 * pad + bottom

    def fn(c, y):
        c.g('card')
        c.rect(16, y + top, 358, inner + 2 * pad, fill, 12)
        yy = y + top + pad
        for segs, lh in zip(lines, hs):
            draw_segs(c, 32, yy, lh, segs)
            yy += lh + lgap
        c.end()
    return Blk(h, fn, 'card')


def button(label, style='primary', h=50, top=8, bottom=8, spin=False, w=358, x=16):
    def fn(c, y):
        c.g('button-' + label)
        yy = y + top
        if style == 'primary':
            c.rect(x, yy, w, h, BLUE, 12)
            col = WHITE
        elif style == 'disabled':           # secondary-label text with a thin outline
            c.rect(x + 0.5, yy + 0.5, w - 1, h - 1, WHITE, 12, SEC, 1)
            col = SEC
        else:                                # gray tint with a blue label
            c.rect(x, yy, w, h, '#e5e5ea', 12)
            col = BLUE
        if spin:
            sym(c, 'spin', x + w / 2, yy + h / 2, 22, WHITE if style == 'primary' else SEC)
        else:
            c.text(x + w / 2, yy + h / 2 + 6, label, 17, 600, col, 'middle')
        c.end()
    return Blk(top + h + bottom, fn, 'button')


def draw_segmented(c, x, y, w, h, labels, sel, size=15, locked=False):
    c.g('segmented-' + labels[0], opacity=0.5 if locked else None)
    c.rect(x, y, w, h, '#e3e3e8', 10)
    seg = w / len(labels)
    for i, lab in enumerate(labels):
        if i == sel:
            c.rect(x + 2 + i * seg, y + 2, seg - 4, h - 4, WHITE, 8, '#d4d4d9', 0.5)
        c.text(x + seg * i + seg / 2, y + h / 2 + size * 0.36, lab, size, 600 if i == sel else 400, INK, 'middle')
    c.end()


def segmented(labels, sel, top=8, bottom=8, x=16, w=358, h=None, label=None):
    h = h or (44 if SCALE == 1.0 else 56)
    size = 15 * SCALE

    def fn(c, y):
        draw_segmented(c, x, y + top, w, h, labels, sel, size)
    return Blk(top + h + bottom, fn, 'segmented')


def form_row(label, value='', placeholder='', pos='only', locked=False):
    """One row of an inset grouped form: label on the left, text field on the right."""
    def fn(c, y):
        c.g('form-row-' + label)
        r = 10
        tl = r if pos in ('first', 'only') else 0
        bl = r if pos in ('last', 'only') else 0
        c.path(rrect(16, y, 358, 60, tl, tl, bl, bl), WHITE)
        c.text(32, y + 36, label, 17, 400, INK)
        if value:
            c.text(358, y + 36, value, 17, 400, SEC if locked else INK, 'end')
        elif placeholder:
            c.text(358, y + 36, placeholder, 17, 400, SEC, 'end')
        if pos in ('first', 'mid'):
            c.line(32, y + 60, 374, y + 60)
        c.end()
    return Blk(60, fn, 'form')


def form_visibility_row(sel, pos='last', locked=False):
    """'Who can see it' with its segmented control (label above the control so both stay legible)."""
    h = 98

    def fn(c, y):
        c.g('form-row-who-can-see-it')
        r = 10
        bl = r if pos in ('last', 'only') else 0
        tl = r if pos in ('first', 'only') else 0
        c.path(rrect(16, y, 358, h, tl, tl, bl, bl), WHITE)
        c.text(32, y + 30, 'Who can see it', 17, 400, INK)
        draw_segmented(c, 32, y + 42, 326, 44, ['Everyone', 'Executives only'], sel, 15, locked)
        c.end()
    return Blk(h, fn, 'form')


def label_blk(text, top=10, bottom=0):
    def fn(c, y):
        c.text(16, y + top + 13, text, 13, 600, SEC)
    return Blk(top + 18 + bottom, fn, 'label')


def redline(text, dismiss=True):
    ls = wrap(text, 15, 500, 358 - (80 if dismiss else 0))
    h = max(48, 16 + len(ls) * 20)

    def fn(c, y):
        c.g('red-line')
        c.rect(0, y, W, h, REDFILL)
        yy = y + (h - len(ls) * 20) / 2
        for i, ln in enumerate(ls):
            c.text(16, yy + i * 20 + 15, ln, 15, 500, RED)
        if dismiss:
            c.text(W - 16, y + h / 2 + 5.5, 'Dismiss', 15, 600, BLUE, 'end')
        c.end()
    return Blk(h, fn, 'redline')


def banner_row(text='Zoom needs reconnecting'):
    def fn(c, y):
        c.g('banner-row')
        c.rect(0, y, W, 60, ORANGEFILL)
        sym(c, 'warn-fill', 30, y + 30, 20, ORANGE)
        c.text(50, y + 36, text, 17, 600, INK)
        sym(c, 'chev-r', W - 22, y + 30, 14, CHEV)
        c.line(16, y + 60, W, y + 60)
        c.end()
    return Blk(60, fn)


def status_block(symbol, sentence, button_label=None, top=64, title=None):
    """The one pattern for empty, error and Not found: centered symbol, one sentence, one blue button."""
    ls = wrap(sentence, 17, 400, 290)
    h = top + 64 + 16 + ((30 if title else 0)) + len(ls) * 24 + ((20 + 44) if button_label else 0) + 24

    def fn(c, y):
        c.g('status-pattern')
        sym(c, symbol, W / 2, y + top + 32, 60, SEC, weight=0.5)
        yy = y + top + 64 + 16
        if title:
            c.text(W / 2, yy + 20, title, 22, 700, INK, 'middle')
            yy += 30
        for ln in ls:
            c.text(W / 2, yy + 17, ln, 17, 400, INK if not title else SEC, 'middle')
            yy += 24
        if button_label:
            bw = max(160, tw(button_label, 17, 600) + 48)
            c.rect(W / 2 - bw / 2, yy + 20, bw, 44, BLUE, 12, label='button')
            c.text(W / 2, yy + 20 + 28, button_label, 17, 600, WHITE, 'middle')
        c.end()
    return Blk(h, fn, 'status')


def loading_blk(top=170):
    def fn(c, y):
        c.g('loading-spinner')
        sym(c, 'spin', W / 2, y + top, 38, SEC)
        c.end()
    return Blk(top + 40, fn, 'loading')


def spinner_blk(text, top=24, bottom=24):
    def fn(c, y):
        c.g('spinner')
        sym(c, 'spin', W / 2, y + top + 11, 26, SEC)
        c.text(W / 2, y + top + 56, text, 17, 400, INK, 'middle')
        c.end()
    return Blk(top + 70 + bottom, fn)


def spinner_button_blk(top=8, bottom=8):
    """Waiting for Zoom: a spinner in place of the button."""
    def fn(c, y):
        c.g('spinner')
        sym(c, 'spin', W / 2, y + top + 25, 28, SEC)
        c.end()
    return Blk(top + 50 + bottom, fn)


# ------------------------------------------------------------------ status helpers
MS = {
    'waiting': ('Waiting for transcript', 'clock', SEC),
    'processing': ('Processing', 'sync', SEC),
    'ready': ('Ready', 'check', SEC),
    'problem': ('Problem', 'warn', RED),
}
TS = {
    'open': ('Open', 'circle'),
    'progress': ('In progress', 'half'),
    'done': ('Done', 'check-fill'),
}


def mstatus_segs(st, size=15):
    word, sy, col = MS[st]
    return [S(sy, col, size), T(word, size, 400, col)]


def tstatus_segs(st, size=15):
    word, sy = TS[st]
    return [S(sy, SEC, size), T(word, size, 400, SEC)]


# ------------------------------------------------------------------ data from E-DA section 5
USERS = {
    'alex': dict(name='Alex Kim', first='Alex', role='Leader'),
    'sam': dict(name='Sam Rivera', first='Sam', role='Executive'),
    'jordan': dict(name='Jordan Lee', first='Jordan', role='Member'),
    'priya': dict(name='Priya Nair', first='Priya', role='Member'),
}
MT = {
    'weekly': dict(title='Weekly exec meeting', date='Oct 14', time='6:00 PM', execonly=True, by='alex'),
    'general': dict(title='General meeting', date='Oct 7', time='6:00 PM', execonly=False, by='alex'),
    'fundraiser': dict(title='Fundraiser planning', date='Oct 15', time='6:00 PM', execonly=False, by='alex'),
    'alumni': dict(title='Alumni mixer', date='Oct 8', time='6:00 PM', execonly=False, by='alex'),
    'volunteer': dict(title='Volunteer social', date='Oct 9', time='6:00 PM', execonly=False, by='jordan'),
    'openhouse': dict(title='Open house planning', date='Oct 20', time='6:00 PM', execonly=False, by='jordan'),
    'planning': dict(title='Ingenious planning session', date='Oct 21', time='6:00 PM', execonly=False, by=None),
}
START = dict(weekly='ready', general='ready', fundraiser='processing', alumni='problem',
             volunteer='problem', openhouse='waiting', planning='waiting')
ORDER = ['planning', 'openhouse', 'fundraiser', 'weekly', 'volunteer', 'alumni', 'general']

SUMMARY = {
    'general': dict(topics=['Fall recruitment', 'Venue for the fundraiser', 'T-shirt order'],
                    decisions=['Hold the fundraiser on Oct 23', 'Order T-shirts after the budget is confirmed'],
                    people=['Alex Kim', 'Jordan Lee', 'Sam Rivera']),
    'weekly': dict(topics=['Budget', 'Sponsors'], decisions=['Approve the venue deposit'],
                   people=['Alex Kim', 'Priya Nair']),
    'fundraiser': dict(topics=['Sponsor pitch'], decisions=['Pitch to three sponsors'], people=['Priya Nair']),
    'alumni': dict(topics=['Alumni speaker'], decisions=['Invite one speaker'], people=['Sam Rivera']),
    'volunteer': dict(topics=['Volunteer sign-ups'], decisions=[], people=[]),
}
# tasks listed under a Ready meeting: (task key, tag text, changed line)
FROM = {
    'general': [('venue', 'New', None), ('tshirts', 'New', None), ('av', 'New', None), ('email', 'New', None)],
    'weekly': [('venue', 'Updated', 'Changed: state, overview'), ('sponsor', 'New', None)],
    'fundraiser': [('pitch', 'New', None)],
    'alumni': [('speaker', 'New', None)],
    'volunteer': [('volunteers', 'New', None)],
}
TK = {
    'venue': dict(name='Book the venue', st='progress', people=['alex'], due='Oct 23', execonly=False,
                  overview='Alex is booking the venue; the deposit was approved on Oct 14.',
                  todos=['Pay the deposit', 'Confirm the date with the venue'],
                  origins=[('weekly', 'Oct 14'), ('general', 'Oct 7')]),
    'tshirts': dict(name='Order T-shirts', st='open', people=['jordan'], due='Oct 30', execonly=False,
                    overview='Jordan will order the club T-shirts once the budget is confirmed.',
                    todos=['Get the final headcount', 'Place the order'], origins=[('general', 'Oct 7')]),
    'av': dict(name='Confirm the AV rental', st='open', people=['sam'], due='Oct 15', execonly=False,
               overview='Sam is confirming the AV equipment for the fundraiser.',
               todos=['Call the rental company'], origins=[('general', 'Oct 7')]),
    'email': dict(name='Send the follow-up email', st='done', people=['sam'], due='Oct 9', execonly=False,
                  overview='Sam sent the follow-up email to all members.', todos=[], origins=[('general', 'Oct 7')]),
    'sponsor': dict(name='Review sponsor contracts', st='open', people=['alex'], due='Nov 4', execonly=True,
                    overview='Alex is reviewing the three sponsor contracts before signing.',
                    todos=['Read each contract', 'Flag changes to the executives'], origins=[('weekly', 'Oct 14')]),
    'pitch': dict(name='Prepare the sponsor pitch', st='open', people=['sam'], due='Oct 28', execonly=False,
                  overview='Sam is preparing the pitch deck for sponsors.', todos=['Draft the slides'],
                  origins=[('fundraiser', 'Oct 15')]),
    'speaker': dict(name='Book the alumni speaker', st='open', people=['sam'], due='Nov 1', execonly=False,
                    overview='Sam is lining up a speaker for the alumni mixer.', todos=['Email the speaker'],
                    origins=[('alumni', 'Oct 8')]),
    'volunteers': dict(name='Recruit volunteers', st='open', people=['jordan'], due='Oct 25', execonly=False,
                       overview='Jordan is collecting volunteer sign-ups for the social.',
                       todos=['Share the sign-up form'], origins=[('volunteer', 'Oct 9')]),
}
MONTH = {'Oct': 10, 'Nov': 11}


def dkey(d):
    m, dd = d.split()
    return (MONTH[m], int(dd))


TODAY = (10, 16)


def overdue(tk):
    t = TK[tk]
    return t['st'] != 'done' and t['due'] and dkey(t['due']) < TODAY


def first_names(people):
    return ', '.join(sorted(USERS[p]['first'] for p in people))


def full_names(people):
    return [USERS[p]['name'] for p in sorted(people, key=lambda p: USERS[p]['first'])]


# ------------------------------------------------------------------ shared page helpers
def tabs(sel, mt=None, tk=None):
    b = {}
    if mt:
        b[0] = (str(mt), 'red')
    if tk:
        b[1] = (str(tk), 'gray')
    return dict(sel=sel, badges=b)


def error_page(nav, sel, mt=None, tk=None, blocks_before=()):
    blocks = list(blocks_before) + [status_block('warn', "Couldn't load this.", 'Try again')]
    return dict(nav=nav, tab=tabs(sel, mt, tk), blocks=blocks)


def loading_page(nav, sel, blocks_before=()):
    return dict(nav=nav, tab=tabs(sel), blocks=list(blocks_before) + [loading_blk()])


# ------------------------------------------------------------------ SCR-01
def p_welcome(jordan_role='Member'):
    users = [('Alex Kim', 'Executive and leader'), ('Sam Rivera', 'Executive'), ('Jordan Lee', jordan_role)]
    blocks = [gap(8)]
    for i, (n, r) in enumerate(users):
        pos = 'first' if i == 0 else ('last' if i == len(users) - 1 else 'mid')
        blocks.append(row([[T(n, 17, 600, BLUE)], [T(r, 15, 400, SEC)]], card=pos, sep=(i < len(users) - 1),
                          label='row-' + n))
    blocks.append(band_note('Ingenious Meetings · Demo organization: Demo Student Club', x=16, top=8))
    return dict(nav=dict(kind='large', title='Choose a demo user'), tab=None, bg=BAND, blocks=blocks)


# ------------------------------------------------------------------ SCR-02
def meeting_row(key, status, exec_view):
    m = MT[key]
    l1 = title_lines(m['title'], 334, 17, 600, INK)
    l2 = mstatus_segs(status)
    l3 = [T('%s, %s' % (m['date'], m['time']), 13, 400, SEC)]
    if exec_view and m['execonly']:
        l3 += [P(8), G('Executives only', 'key')]
    return row(l1 + [l2, l3], chev='right', label='row-' + m['title'])


def p_meetings(exec_view, status=None, banner=False, mt=None, tk=None, registered=False):
    st = dict(START)
    st.update(status or {})
    keys = [k for k in ORDER if (k != 'planning' or registered)]
    if not exec_view:
        keys = [k for k in keys if k != 'weekly']
    blocks = []
    if banner:
        blocks.append(banner_row())
    for k in keys:
        blocks.append(meeting_row(k, st[k], exec_view))
    return dict(nav=dict(kind='large', title='Meetings', right='+'), tab=tabs(0, mt, tk), blocks=blocks)


NAV_MEETINGS = dict(kind='large', title='Meetings', right='+')


def refresh_blk(h=64):
    """Pull to refresh: the list is pulled down a little and the system spinner shows above the first row."""
    def fn(c, y):
        c.g('pull-to-refresh')
        sym(c, 'spin', W / 2, y + h / 2, 26, SEC)
        c.end()
    return Blk(h, fn, 'gap')


def p_meetings_refreshing(exec_view=True, mt=None):
    pg = p_meetings(exec_view, mt=mt)
    pg['blocks'] = [refresh_blk()] + pg['blocks']
    pg['no_scrolled'] = True
    return pg


def p_meetings_empty():
    return dict(nav=NAV_MEETINGS, tab=tabs(0), blocks=[status_block(
        'tab-calendar', 'No meetings yet. Register your first Zoom meeting.', 'Register a meeting')])


def p_meetings_error():
    return error_page(NAV_MEETINGS, 0)


def p_meetings_loading():
    return loading_page(NAV_MEETINGS, 0)


# ------------------------------------------------------------------ SCR-03
KEYBOARD_NUMBER, KEYBOARD_TEXT = 'number', 'text'


def p_register(role, number='', title='', error=None, red=None, connect_row=False, discard=False,
               keyboard=None, vis_sel=0, registering=False):
    digits = len(re.sub(r'\D', '', number))
    enabled = 9 <= digits <= 11
    locked = registering
    blocks = [gap(18)]
    blocks.append(form_row('Zoom meeting number', number, '9 to 11 digits', 'only', locked))
    if error:
        blocks.append(footer(error, RED, 15))
    else:                                                      # the hint is hidden while an error shows
        blocks.append(footer('A scheduled meeting you host, not your personal number.', SEC, 13))
    if connect_row:
        blocks.append(row([[T('Connect Zoom', 17, 600, BLUE)]], chev='right', card='only', sep=False,
                          label='action-row-connect-zoom'))
    blocks.append(gap(14))
    if role == 'executive':
        blocks.append(form_row('Title', title, "Use Zoom's title", 'first', locked))
        blocks.append(form_visibility_row(vis_sel, 'last', locked))
    else:
        blocks.append(form_row('Title', title, "Use Zoom's title", 'only', locked))
        blocks.append(footer('Visible to everyone in Demo Student Club.', INK, 15, top=10))
    blocks.append(footer("One registration covers every repeat of a recurring meeting. Only the meeting's host can register it.",
                         SEC, 13, top=8))
    pg = dict(sheet=True, bg=BAND, blocks=blocks, tab=None,
              nav=dict(kind='sheet', title='Register a meeting', left='Cancel', right='Register',
                       right_enabled=enabled, spinner=registering))
    if red:
        pg['redline'] = (red, True)
    ov = []
    if keyboard == KEYBOARD_NUMBER:
        ov.append(overlay_numpad)
    elif keyboard == KEYBOARD_TEXT:
        ov.append(overlay_qwerty)
    if discard:
        ov.append(overlay_discard)
    if ov:
        pg['overlay'] = lambda c, ov=ov: [o(c) for o in ov]
    return pg


# ------------------------------------------------------------------ SCR-04
def task_row_in_meeting(tk, tag, changed):
    t = TK[tk]
    lines = title_lines(t['name'], 334, 17, 600, INK, [G(tag)])
    lines.append(tstatus_segs(t['st']))
    lines.append([T(first_names(t['people']), 13, 400, SEC)])
    if changed:
        lines.append([T(changed, 13, 400, SEC)])
    return row(lines, chev='right', label='row-' + t['name'])


def summary_rows(key):
    s = SUMMARY[key]
    out = []
    for lab, items in (('Topics', s['topics']), ('Decisions', s['decisions']), ('People mentioned', s['people'])):
        if not items:                       # lists with no entries are not drawn
            continue
        lines = [[T(lab, 13, 600, SEC)]]
        for it in items:
            lines += wrap_segs(it, 17, 400, INK, 358)
        out.append(row(lines, label='row-' + lab))
    return out


def problem_card(reason):
    lines = [[T("This meeting couldn't be processed.", 17, 600, INK)]]
    lines += wrap_segs(reason, 15, 400, INK, 326)
    return card_blk(lines)


REASON_NOZOOM = 'Zoom has no transcript for this meeting. Cloud recording and audio transcript must be on.'
REASON_LOST_OTHER = 'Zoom access was lost. Jordan Lee needs to reconnect Zoom.'
REASON_LOST_REG = 'Zoom access was lost. Reconnect Zoom to try again.'

NAV_MEETING = dict(kind='inline', title='Meeting', back='Meetings')


def p_meeting(key, status, exec_view, case=None, back='Meetings', sel=0, mt=None, tk=None, red=None,
              visible_tasks=None, vis_value=None, process_spin=False):
    m = MT[key]
    date_line = [T('%s, %s' % (m['date'], m['time']), 13, 400, SEC)]
    if exec_view and m['execonly']:
        date_line += [P(8), G('Executives only', 'key')]
    blocks = [heading(m['title'], [mstatus_segs(status), date_line])]
    if status == 'ready':
        blocks.append(band('Tasks from this meeting'))
        tasks = FROM.get(key, [])
        if not exec_view:
            tasks = [t for t in tasks if not TK[t[0]]['execonly']]
        if visible_tasks is not None:
            tasks = [t for t in tasks if t[0] in visible_tasks]
        if tasks:
            for tkey, tag, ch in tasks:
                blocks.append(task_row_in_meeting(tkey, tag, ch))
        else:
            blocks.append(para('No tasks to show for this meeting.', 17, 400, INK, top=16, bottom=16))
        blocks.append(band('Summary'))
        blocks += summary_rows(key)
    elif status == 'waiting':
        blocks.append(card_blk(wrap_segs(
            'No transcript yet. It appears here after the meeting has ended and Zoom has finished processing the recording. '
            'This needs cloud recording with an audio transcript turned on in Zoom.', 15, 400, INK, 326), top=4))
    elif status == 'processing':
        blocks.append(spinner_blk('Reading the transcript.'))
    elif status == 'problem':
        if case == 'lost-registrant':
            blocks.append(problem_card(REASON_LOST_REG))
            blocks.append(gap(8))
            blocks.append(row([[T('Reconnect Zoom', 17, 600, BLUE)]], chev='right', label='action-row-reconnect-zoom'))
        elif case == 'lost-executive':
            blocks.append(problem_card('Jordan Lee needs to take action.'))
            blocks.append(button('Process again', 'disabled', bottom=2))
            blocks.append(para('Waiting for Jordan Lee to take action.', 13, 400, SEC, top=4, bottom=10))
        elif case == 'lost-member':
            blocks.append(problem_card('Jordan Lee needs to take action.'))
        elif case == 'nozoom-member':
            blocks.append(problem_card(''))
        elif case == 'nozoom-executive':
            blocks.append(problem_card(''))
            blocks.append(button('Process again', spin=process_spin))
        else:  # nozoom registrant or executive
            blocks.append(problem_card(REASON_NOZOOM))
            blocks.append(button('Process again', spin=process_spin))
    blocks.append(band(None, 20))
    blocks.append(row([[T('Processing details', 17, 600, INK)]], chev='right', label='row-processing-details'))
    if exec_view:
        blocks.append(band('Executive controls'))
        val = vis_value or ('Executives only' if m['execonly'] else 'Everyone')
        blocks.append(row([[T('Who can see this', 17, 600, BLUE)]], trailing=[T(val, 17, 400, SEC)],
                          label='action-row-who-can-see-this'))
    pg = dict(nav=dict(kind='inline', title='Meeting', back=back), tab=tabs(sel, mt, tk), blocks=blocks)
    if red:
        pg['redline'] = (red, True)
    return pg


def p_meeting_error(back='Meetings'):
    return error_page(dict(kind='inline', title='Meeting', back=back), 0)


def p_meeting_loading(back='Meetings'):
    return loading_page(dict(kind='inline', title='Meeting', back=back), 0)


# ------------------------------------------------------------------ SCR-05
def kv_row(label, value, reason=None, status='ok'):
    """Every row starts with its status symbol: check = good, red triangle = failed, clock = waiting."""
    kind, col = {'ok': ('check', SEC), 'fail': ('warn', RED), 'wait': ('clock', SEC), 'busy': ('sync', SEC),
                 'neutral': ('dash', SEC), 'plain': ('none', SEC)}[status]
    lines = [[T(label, 17, 600, INK)]]
    lines += wrap_segs(value, 15, 400, RED if status == 'fail' else INK, 322)
    if reason:
        lines += wrap_segs(reason, 13, 400, SEC, 322)
    return row(lines, lead=(kind, col), label='row-' + label)


def p_details(key, variant, case=None, restricted=False, diagnostics=True):
    m = MT[key]
    by = USERS[m['by']]['name']
    blocks = [heading(m['title'], [[T('%s, %s' % (m['date'], m['time']), 13, 400, SEC)]], size=22)]
    if variant == 'ready':
        blocks += [kv_row('Transcript', 'Stored'), kv_row('Summary', 'Done')]
        if key == 'general' and restricted:       # a member, after the tasks became Executives only (rule 13)
            blocks.append(kv_row('Tasks found', '0 created, 0 changed', None, 'neutral'))
            blocks.append(kv_row('Items left out', "2 things said in this meeting couldn't be turned into tasks and are left out. Nothing needs to be done."))
        elif key == 'general':
            blocks.append(kv_row('Tasks found', '4 created, 0 changed'))
            blocks.append(kv_row('Items left out', "2 things said in this meeting couldn't be turned into tasks and are left out. Nothing needs to be done."))
            if diagnostics:
                blocks.append(kv_row('Not applied', "Order T-shirts: 'Chris' was also named, but the name didn't match anyone in the club, so that person was not assigned.", None, 'neutral'))
        else:
            blocks.append(kv_row('Tasks found', '1 created, 1 changed'))
    elif variant == 'waiting':
        blocks += [kv_row('Transcript', 'Not received yet', 'No transcript yet.', 'wait'),
                   kv_row('Summary', 'Not started', None, 'wait'),
                   kv_row('Tasks found', '0 created, 0 changed', None, 'neutral')]
    elif variant == 'processing':
        blocks += [kv_row('Transcript', 'Stored'), kv_row('Summary', 'In progress', None, 'busy'),
                   kv_row('Tasks found', '0 created, 0 changed', None, 'neutral')]
    elif variant == 'problem':
        reason = {'nozoom': REASON_NOZOOM, 'lost-registrant': REASON_LOST_REG, 'lost-other': REASON_LOST_OTHER}[case] if diagnostics else None
        blocks += [kv_row('Transcript', 'Could not be retrieved', reason, 'fail'),
                   kv_row('Summary', 'Not started', None, 'wait'),
                   kv_row('Tasks found', '0 created, 0 changed', None, 'neutral')]
    blocks.append(kv_row('Registered by', by, None, 'plain'))      # no symbol; text aligned with the other rows
    return blocks


def p_details_page(key, variant, case=None, action=None, red=None, back='Meeting', sel=0, mt=None, restricted=False, diagnostics=True):
    blocks = p_details(key, variant, case, restricted, diagnostics)
    if action == 'process':
        blocks.append(button('Process again', top=16))
    elif action == 'process-spin':
        blocks.append(button('Process again', top=16, spin=True))
    elif action == 'reconnect':
        blocks.append(gap(12))
        blocks.append(row([[T('Reconnect Zoom', 17, 600, BLUE)]], chev='right', label='action-row-reconnect-zoom'))
    elif action == 'disabled':
        blocks.append(button('Process again', 'disabled', top=16, bottom=2))
        blocks.append(para('Waiting for Jordan Lee to take action.', 13, 400, SEC, top=4, bottom=10))
    if case == 'lost-other' and not diagnostics and action is None:
        blocks.append(para('Jordan Lee needs to take action.', 13, 400, SEC, top=4, bottom=10))
    pg = dict(nav=dict(kind='inline', title='Processing details', back=back), tab=tabs(sel, mt), blocks=blocks)
    if red:
        pg['redline'] = (red, True)
    return pg


# ------------------------------------------------------------------ SCR-06
def task_row(tk, for_you=False, exec_view=False):
    t = TK[tk]
    l1 = title_lines(t['name'], 334, 17, 600, INK, [G('For you')] if for_you else [])
    word, sy = TS[t['st']]
    l2 = [S(sy, SEC, 15), T(word, 15, 400, SEC), P(5)]
    if t['due']:
        if overdue(tk):
            l2 += [T('· Overdue %s' % t['due'], 15, 400, RED)]
        else:
            l2 += [T('· Due %s' % t['due'], 15, 400, SEC)]
    l3 = [T(first_names(t['people']), 13, 400, SEC)]
    if exec_view and t['execonly']:
        l3 += [P(8), G('Executives only', 'key')]
    return row(l1 + [l2, l3], chev='right', label='row-' + t['name'])


NAV_TASKS = dict(kind='large', title='Tasks')


def p_tasks(exec_view, seg='all', who='alex', tasks=None, done_open=False, for_you=(), mt=None, tk=None,
            empty=None):
    """tasks: list of task keys visible to the person."""
    blocks = [segmented(['All tasks', 'My tasks'], 0 if seg == 'all' else 1, label='all-or-my-tasks')]
    if empty == 'all-none':
        blocks.append(status_block('tab-checklist', 'No tasks yet. Tasks appear after a meeting is processed.'))
        return dict(nav=NAV_TASKS, tab=tabs(1, mt, tk), blocks=blocks)
    if empty == 'my-none':
        blocks.append(status_block('tab-checklist', 'Nothing is assigned to you.'))
        return dict(nav=NAV_TASKS, tab=tabs(1, mt, tk), blocks=blocks)
    if empty == 'error':
        blocks.append(status_block('warn', "Couldn't load this.", 'Try again'))
        return dict(nav=NAV_TASKS, tab=tabs(1, mt, tk), blocks=blocks)
    if empty == 'loading':
        blocks.append(loading_blk(top=150))
        return dict(nav=NAV_TASKS, tab=tabs(1, mt, tk), blocks=blocks)
    keys = list(tasks)
    if seg == 'my':
        keys = [k for k in keys if who in TK[k]['people']]
    open_keys = sorted([k for k in keys if TK[k]['st'] != 'done'], key=lambda k: (TK[k]['due'] is None, dkey(TK[k]['due'])))
    done_keys = sorted([k for k in keys if TK[k]['st'] == 'done'], key=lambda k: dkey(TK[k]['due']), reverse=True)
    blocks.append(row([[T('Open and in progress', 17, 600, INK)]], chev='up', label='group-open-and-in-progress'))
    if open_keys:
        for k in open_keys:
            blocks.append(task_row(k, k in for_you, exec_view))
    else:
        txt = 'Nothing open.' if seg == 'all' else 'Nothing open is assigned to you.'
        blocks.append(row([[T(txt, 17, 400, SEC)]], label='row-nothing-open'))
    if done_keys:                    # a Done group with a count of 0 has no chevron and does nothing
        blocks.append(row([[T('Done', 17, 600, INK)]], trailing=[T(str(len(done_keys)), 17, 400, SEC)],
                          chev='up' if done_open else 'down', label='group-done'))
    else:
        blocks.append(row([[T('Done', 17, 600, INK)]], trailing=[T('0', 17, 400, SEC)], label='group-done-empty'))
    if done_open:
        for k in done_keys:
            blocks.append(task_row(k, k in for_you, exec_view))
    return dict(nav=NAV_TASKS, tab=tabs(1, mt, tk), blocks=blocks)


# ------------------------------------------------------------------ SCR-07
def origin_rows(tk, exec_view):
    out = []
    for mkey, date in TK[tk]['origins']:
        visible = exec_view or not MT[mkey]['execonly']
        if visible:
            out.append(row(title_lines('%s · %s' % (MT[mkey]['title'], date), 330, 17, 600, INK), chev='right',
                           label='row-origin-' + MT[mkey]['title']))
        else:   # rule 13: primary label colour, no chevron
            out.append(row([[T('Update on %s' % date, 17, 400, INK)]], label='row-origin-update'))
    return out


def n_entries(tk):
    return len(TK[tk]['origins'])


def p_task(tk, exec_view, back='Tasks', sel=1, people=None, entries=None, vis_value=None, mt=None, tkb=None):
    t = TK[tk]
    people = t['people'] if people is None else people
    entries = n_entries(tk) if entries is None else entries
    tag = [G('Executives only', 'key')] if exec_view and t['execonly'] else []
    blocks = [heading(t['name'], tags=tag)]
    word, sy = TS[t['st']]
    blocks.append(row([[T('State', 13, 600, SEC)], [S(sy, SEC, 17), T(word, 17, 400, SEC)]] +
                      wrap_segs('State and due date come from meetings.', 13, 400, SEC, 358), label='row-state'))
    if t['due']:
        if overdue(tk):
            due = [T('Overdue %s' % t['due'], 17, 400, RED)]
        else:
            due = [T(t['due'], 17, 400, INK)]
    else:
        due = [T('No due date', 17, 400, INK)]
    blocks.append(row([[T('Due date', 13, 600, SEC)], due], label='row-due-date'))
    if people:
        pl = [[T(n, 17, 400, INK)] for n in full_names(people)]
    else:
        pl = [[T('No one is assigned yet.', 17, 400, SEC)]]
    blocks.append(row([[T('People', 13, 600, SEC)]] + pl, trailing=([T('Assign', 17, 600, BLUE)] if exec_view else None),
                      label='row-people'))
    ov = wrap_segs(t['overview'], 17, 400, INK, 358)
    blocks.append(row([[T('Overview', 13, 600, SEC)]] + ov, label='row-overview'))
    if t['todos']:
        td = []
        ind = seg_w(S('dot', INK, 9))
        for x in t['todos']:
            ls = wrap(x, 17 * SCALE, 400, 340 - ind)
            td.append([S('dot', INK, 9), T(ls[0], 17, 400, INK)])
            td += [[P(ind), T(l, 17, 400, INK)] for l in ls[1:]]
    else:
        td = [[T('No to-dos', 17, 400, SEC)]]
    blocks.append(row([[T('To-dos', 13, 600, SEC)]] + td, label='row-to-dos'))
    blocks.append(band(None, 16))
    blocks.append(row([[T('History · %d %s' % (entries, 'entry' if entries == 1 else 'entries'), 17, 600, INK)]],
                      chev='right', label='row-history'))
    org = origin_rows(tk, exec_view)
    if org:
        blocks.append(band('Where this came from'))
        blocks += org
    if exec_view:
        blocks.append(band('Executive controls'))
        val = vis_value or ('Executives only' if t['execonly'] else 'Everyone')
        blocks.append(row([[T('Who can see this', 17, 600, BLUE)]], trailing=[T(val, 17, 400, SEC)],
                          label='action-row-who-can-see-this'))
    return dict(nav=dict(kind='inline', title='Task', back=back), tab=tabs(sel, mt, tkb), blocks=blocks)


def p_task_error(back='Tasks'):
    return error_page(dict(kind='inline', title='Task', back=back), 1)


def p_task_loading(back='Tasks'):
    return loading_page(dict(kind='inline', title='Task', back=back), 1)


# ------------------------------------------------------------------ SCR-08
def hist_entry(change, source, current=False, expanded=False, detail=None):
    tags = [G('Current')] if current else []
    l1 = wrap_parts(change, 17, 600, INK, 296)
    src_color = INK if source.startswith('Update on') else SEC      # rule 13: primary label color
    l2 = [T(source, 13, 400, src_color)] + ([P(8)] + tags if tags else [])
    lines = l1 + [l2]
    head_h = sum(max(seg_h(s) for s in segs) for segs in lines) + 2 * (len(lines) - 1)
    if expanded and detail:
        lines.append([V(4)])
        for lab, vals in detail:
            lines.append([V(6)])
            lines.append([T(lab, 13, 600, SEC)])
            for v in vals:
                lines += wrap_segs(v, 15, 400, INK, 330)
    pad = 12
    return row(lines, chev='up' if expanded else 'down', chev_y=pad + head_h / 2.0, label='row-history-entry')


def p_history(tk, entries, back='Task', sel=1):
    t = TK[tk]
    blocks = [heading(t['name'], size=22)]
    blocks += entries
    return dict(nav=dict(kind='inline', title='History', back=back), tab=tabs(sel), blocks=blocks)


def created_entry(tk, source):
    t = TK[tk]
    word = TS[t['st']][0]
    people = ', '.join(USERS[p]['first'] for p in t['people'])
    return hist_entry('Created: %s · Due: %s · People: %s' % (word, t['due'], people), source, True)


DETAIL_VENUE_NOW = [('State', ['In progress']), ('Overview', ['Alex is booking the venue; the deposit was approved on Oct 14.']),
                    ('Due date', ['Oct 23']), ('To-dos', ['Pay the deposit', 'Confirm the date with the venue']),
                    ('People', ['Alex Kim'])]
DETAIL_VENUE_FIRST = [('State', ['Open']), ('Overview', ['Alex agreed to look into booking the venue for the fundraiser on Oct 23.']),
                      ('Due date', ['Oct 23']), ('To-dos', ['Pay the deposit', 'Confirm the date with the venue']),
                      ('People', ['Alex Kim'])]


# ------------------------------------------------------------------ SCR-09 and SCR-10 (sheets)
def p_visibility(name, kind, saved, chosen, switch_on=False, lines=(), red=None, discard=False, saving=False):
    changed = (chosen != saved) or switch_on
    blocks = [para(name, 22, 700, INK, top=16, bottom=8)]
    blocks.append(segmented(['Everyone', 'Executives only'], 0 if chosen == 'everyone' else 1, label='who-can-see'))
    if kind == 'meeting':
        def fn(c, y):
            c.g('switch-row')
            ls = wrap('Also apply to tasks created from this meeting', 17, 400, W - 32 - SWITCH_W - 12)
            for i, ln in enumerate(ls):
                c.text(16, y + 30 + i * 22 - (len(ls) - 1) * 11 + 3, ln, 17, 400, INK)
            switch(c, W - 16 - SWITCH_W, y + (60 - SWITCH_H) / 2, switch_on)
            c.line(16, y + 60, W, y + 60)
            c.end()
        blocks.append(Blk(60, fn))
    blocks.append(gap(6))
    for ln in lines:
        blocks.append(para(ln, 15, 400, INK, top=6, bottom=6))
    pg = dict(sheet=True, nav=dict(kind='sheet', title='Who can see this?', left='Cancel', right='Save',
                                   right_enabled=changed, spinner=saving), tab=None, blocks=blocks)
    if red:
        pg['redline'] = (red, True)
    if discard:
        pg['overlay'] = overlay_discard
    return pg


ROLE_LABEL = {'alex': 'Leader', 'sam': 'Executive', 'jordan': 'Member', 'priya': 'Member'}


def p_assign(task_name, assigned, ticked=(), execonly=False, red=None, discard=False, saving=False):
    """assigned: people saved on the task. ticked: extra people ticked but not yet saved (they stay in Others)."""
    order = sorted(USERS, key=lambda p: USERS[p]['name'])
    blocks = [para(task_name, 22, 700, INK, top=16, bottom=6)]

    if len(order) > 8:
        blocks.append(row([[T('Search people', 17, 400, SEC)]], label='search-people'))

    def person_row(p, checked, disabled=False):
        h = 72 if disabled else 60

        def fn(c, y):
            c.g('row-' + USERS[p]['name'])
            ty = y + (h - (42 if disabled else 22)) / 2
            c.text(16, ty + 17, USERS[p]['name'], 17, 600, SEC if disabled else INK)
            if disabled:
                c.text(16, ty + 36, "Can't hold an executives-only task", 13, 400, SEC)
            c.text(W - 52, y + h / 2 + 6, ROLE_LABEL[p], 17, 400, SEC, 'end')
            if checked:
                sym(c, 'tick', W - 30, y + h / 2, 18, BLUE)
            c.line(16, y + h, W, y + h)
            c.end()
        return Blk(h, fn)

    assigned_keys = [p for p in order if p in assigned]
    other_keys = [p for p in order if p not in assigned]
    blocks.append(band('Assigned'))
    for p in assigned_keys:
        blocks.append(person_row(p, True))
    if not assigned_keys:
        blocks.append(row([[T('No one is assigned yet.', 17, 400, SEC)]], label='row-none-assigned'))
    blocks.append(band('Others'))
    for p in other_keys:
        dis = execonly and ROLE_LABEL[p] == 'Member'
        blocks.append(person_row(p, p in ticked, dis))
    pg = dict(sheet=True, nav=dict(kind='sheet', title='Assign people', left='Cancel', right='Save',
                                   right_enabled=bool(ticked), spinner=saving), tab=None, blocks=blocks)
    if red:
        pg['redline'] = (red, True)
    if discard:
        pg['overlay'] = overlay_discard
    return pg


# ------------------------------------------------------------------ SCR-11 Ask
def ask_card(question, kind, answer=None, sources=(), right_now=()):
    """kind: working | answered | none | error. sources: (task name, date, start of passage)."""
    k = SCALE
    inner_w = 326
    qsz, fsz = 17 * k, 13 * k
    lh, flh = int(round(22 * k)), int(round(17 * k))
    bh = 44 if k == 1.0 else 56
    qls = wrap(question, qsz, 600, inner_w)
    wls = wrap('Looking through your meetings and tasks…', 15 * k, 400, inner_w - 28)
    h = 8 + 16 + len(qls) * lh + 8
    if kind == 'working':
        h += max(int(round(24 * k)), len(wls) * int(round(20 * k)))
    elif kind == 'error':
        h += lh + 8 + bh
    else:
        als = wrap(answer, qsz, 400, inner_w)
        h += len(als) * lh
        if right_now:
            h += 6
            for rn in right_now:
                h += len(wrap(rn, fsz, 400, inner_w)) * flh + 2
        if sources:
            h += 14 + flh + 4
            for nm, d, st in sources:
                h += 12 + len(wrap('%s · %s' % (nm, d), qsz, 600, 290)) * lh + len(wrap(st, fsz, 400, 290)) * flh + 12
    h += 16 + 8

    def fn(c, y):
        c.g('answer-card')
        top = y + 8
        c.rect(16, top, 358, h - 16, BAND, 14)
        yy = top + 16
        for ln in qls:
            c.text(32, yy + lh * 0.78, ln, qsz, 600, INK)
            yy += lh
        yy += 8
        if kind == 'working':
            sym(c, 'spin', 42, yy + 10 * k, 18 * k, SEC)
            for i, ln in enumerate(wls):
                c.text(60, yy + 15 * k + i * int(round(20 * k)), ln, 15 * k, 400, SEC)
        elif kind == 'error':
            c.text(32, yy + lh * 0.78, "Couldn't get an answer.", qsz, 400, INK)
            yy += lh + 8
            c.rect(32.5, yy + 0.5, inner_w - 1, bh - 1, WHITE, 10, BLUE, 1, label='try-again-button')
            c.text(32 + inner_w / 2, yy + bh / 2 + 6, 'Try again', 17, 600, BLUE, 'middle')
        else:
            for ln in wrap(answer, qsz, 400, inner_w):
                c.text(32, yy + lh * 0.78, ln, qsz, 400, INK)
                yy += lh
            if right_now:
                yy += 6
                for rn in right_now:
                    for ln in wrap(rn, fsz, 400, inner_w):
                        c.text(32, yy + flh * 0.78, ln, fsz, 400, SEC)
                        yy += flh
                    yy += 2
            if sources:
                yy += 14
                c.text(32, yy + flh * 0.78, 'Sources', fsz, 600, SEC)
                yy += flh + 4
                for nm, d, st in sources:
                    tl = wrap('%s · %s' % (nm, d), qsz, 600, 290)
                    pl = wrap(st, fsz, 400, 290)
                    rh = 12 + len(tl) * lh + len(pl) * flh + 12
                    c.line(32, yy, 358, yy, SEP)
                    for i, ln in enumerate(tl):
                        c.text(32, yy + 12 + lh * 0.78 + i * lh, ln, qsz, 600, INK)
                    for i, ln in enumerate(pl):
                        c.text(32, yy + 12 + len(tl) * lh + flh * 0.78 + i * flh, ln, fsz, 400, SEC)
                    sym(c, 'chev-r', 352, yy + rh / 2, 14, CHEV)
                    yy += rh
        c.end()
    return Blk(h, fn, 'card')


def ask_bottom(field_text='', placeholder='Ask about meetings and tasks', ask_enabled=False, examples=False,
               stretch=False, caret=False):
    note = None if stretch else "Follow-up questions aren't remembered yet, so ask each question in full."
    fsz = 13 * SCALE
    nls = wrap(note, fsz, 400, 358) if note else []
    nlh = int(round(fsz * 1.3))
    sz = 17 * SCALE
    lh = int(round(22 * SCALE))
    bw, bh = 64 * SCALE, 44 * SCALE
    fw = 358 - 8 - bw
    field_lines = wrap(field_text or placeholder, sz, 400, fw - 32)
    fh = max(48, len(field_lines) * lh + 16, bh + 4)
    intro = "Ask what was decided or who is doing what. Answers come from your meetings and tasks."
    ils = wrap(intro, 15, 400, 300)
    ex_h = (8 + len(ils) * 20 + 14 + 32 + 2 * 60 + 18) if examples else 0
    h = ex_h + 8 + fh + 6 + len(nls) * nlh + 8

    def fn(c, y):
        c.g('input-bar')
        yy = y
        if examples:
            yy += 8
            for ln in ils:
                c.text(W / 2, yy + 15, ln, 15, 400, SEC, 'middle')
                yy += 20
            yy += 14
            c.text(16, yy + 20, 'Try asking', 13, 600, SEC)
            yy += 32
            for q in ('Who is booking the venue?', 'What is the budget for the fundraiser?'):
                c.g('example-row')
                c.text(16, yy + 36, q, 17, 600, BLUE)
                c.line(16, yy + 60, W, yy + 60)
                c.end()
                yy += 60
            yy += 18
        c.line(0, yy, W, yy, '#c6c6c8', 0.7)
        yy += 8
        c.rect(16, yy, fw, fh, WHITE, 24 * SCALE, '#c6c6c8', 1, label='text-field')
        ty = yy + fh / 2 - (len(field_lines) - 1) * lh / 2 + 6 * SCALE
        for i, ln in enumerate(field_lines):
            c.text(32, ty + i * lh, ln, sz, 400, INK if field_text else SEC)
        if caret and field_text:
            c.rect(34 + tw(field_lines[-1], sz), ty + (len(field_lines) - 1) * lh - 16 * SCALE, 1.5, 20 * SCALE, BLUE)
        bx, by = 16 + fw + 8, yy + (fh - bh) / 2
        if ask_enabled:      # 64 x 44 pill, scaled with its label
            c.rect(bx, by, bw, bh, BLUE, bh / 2, label='ask-button')
            c.text(bx + bw / 2, by + bh / 2 + 6 * SCALE, 'Ask', sz, 600, WHITE, 'middle')
        else:
            c.rect(bx + 0.5, by + 0.5, bw - 1, bh - 1, BAND, bh / 2, '#c6c6c8', 1, label='ask-button-disabled')
            c.text(bx + bw / 2, by + bh / 2 + 6 * SCALE, 'Ask', sz, 600, SEC, 'middle')
        yy += fh + 6
        for ln in nls:
            c.text(16, yy + nlh * 0.78, ln, fsz, 400, SEC)
            yy += nlh
        c.end()
    return Blk(h, fn)


def p_ask(cards=(), examples=False, field_text='', ask_enabled=False, stretch=False, placeholder=None,
          keyboard=False, prefer_end=False):
    nav = dict(kind='large', title='Ask')
    if stretch:
        nav.update(left='Conversations', right='Start over')
    pl = placeholder or ('Ask a follow-up' if stretch else 'Ask about meetings and tasks')
    pg = dict(nav=nav, tab=tabs(2), blocks=list(cards), prefer_end=prefer_end,
              bottom_bar=ask_bottom(field_text, pl, ask_enabled, examples, stretch, caret=keyboard))
    if keyboard:
        pg['keyboard_top'] = True
        pg['overlay'] = overlay_qwerty
    return pg


VENUE = ('Who is booking the venue?',
         'Alex Kim is booking the venue. The deposit was approved on Oct 14 and the target date is Oct 23.',
         [('Book the venue', 'Oct 14', 'Alex will book the venue now that…'),
          ('Book the venue', 'Oct 7', 'Alex agreed to look into booking…')])
SHIRT = ('Who is ordering the T-shirts?', 'Jordan Lee is ordering the T-shirts, due Oct 30.',
         [('Order T-shirts', 'Oct 7', 'Jordan will order T-shirts once…')])
SPONSOR = ('Who is reviewing the sponsor contracts?', 'Alex Kim is reviewing the sponsor contracts, due Nov 4.',
           [('Review sponsor contracts', 'Oct 14', 'Alex will review the sponsor contracts…')])
DECIDE = ('What was decided about it?',
          'The group decided to hold the fundraiser on Oct 23 and to order T-shirts after the budget is confirmed.',
          [('Book the venue', 'Oct 7', 'Alex agreed to look into booking…')])
NOINFO = "The available records don't contain enough information to answer that."
BUDGET_Q = 'What is the budget for the fundraiser?'
NB = '\u00a0'
RIGHT_VENUE = 'Right now: Book the venue is In progress, due' + NB + 'Oct' + NB + '23, Alex'
RIGHT_SHIRTS = 'Right now: Order T-shirts is Open, due' + NB + 'Oct' + NB + '30, Jordan'
RIGHT_SPONSOR = 'Right now: Review sponsor contracts is Open, due' + NB + 'Nov' + NB + '4, Alex'
RIGHT_AV = 'Right now: Confirm the AV rental is Open, due' + NB + 'Oct' + NB + '15, Sam'
RIGHT_EMAIL = 'Right now: Send the follow-up email is Done, due' + NB + 'Oct' + NB + '9, Sam'


# ------------------------------------------------------------------ SCR-12
def long_passage_card(passage):
    """Six lines of the passage, then a full-height Show more row (44 pt) inside the card."""
    ls = wrap(passage, 17, 400, 326)
    shown = ls[:6]
    shown[-1] = shown[-1].rstrip(' .,') + '…'
    pad, lh = 16, 22
    inner = pad + len(shown) * lh + 6 + 44
    h = 4 + inner + 8

    def fn(c, y):
        c.g('card')
        c.rect(16, y + 4, 358, inner, BAND, 12)
        yy = y + 4 + pad
        for ln in shown:
            c.text(32, yy + 17, ln, 17, 400, INK)
            yy += lh
        yy += 6
        c.line(32, yy, 358, yy, SEP)
        c.text(32, yy + 28, 'Show more', 17, 600, BLUE)
        c.end()
    return Blk(h, fn, 'card')


def p_source(tk, date, passage, exec_view, origin_key, back='Ask', long_passage=False):
    t = TK[tk]
    blocks = [heading(t['name'], [[T('Recorded %s' % date, 15, 400, SEC)]])]
    if long_passage:
        blocks.append(long_passage_card(passage))
    else:
        blocks.append(card_blk(wrap_segs(passage, 17, 400, INK, 326), top=4))
    blocks.append(button('Open task', top=4))
    blocks.append(band('Where this came from'))
    m = MT[origin_key]
    if exec_view or not m['execonly']:
        blocks.append(row([[T('%s · %s' % (m['title'], date), 17, 600, INK)]], chev='right', label='row-origin'))
    else:      # rule 13: regular weight, primary label color, no chevron
        blocks.append(row([[T('Update on %s' % date, 17, 400, INK)]], label='row-origin-update'))
    return dict(nav=dict(kind='inline', title='Source', back=back), tab=tabs(2), blocks=blocks)


def p_source_state(state, back='Ask'):
    nav = dict(kind='inline', title='Source', back=back)
    return loading_page(nav, 2) if state == 'loading' else error_page(nav, 2)


# ------------------------------------------------------------------ SCR-13
NAV_ORG = dict(kind='large', title='Demo Student Club')


def p_org(role='alex', zoom='Connected', banner=False, registered=False, leave=None, state=None,
          mt=None, tk=None):
    me = USERS[role]
    signed = 'Signed in as %s · %s' % (me['name'], me['role'])
    if state == 'error':
        return dict(nav=NAV_ORG, tab=tabs(3), blocks=[status_block('warn', "Couldn't load this.", 'Try again')])
    if state == 'loading':
        return dict(nav=NAV_ORG, tab=tabs(3), blocks=[loading_blk()])
    blocks = []
    if registered:             # plain, non-tappable text: no symbol, no divider
        blocks.append(para('Registered. It is in your Meetings list.', 15, 400, SEC, top=10, bottom=0))
    blocks.append(para(signed, 15, 400, SEC, top=8, bottom=8))
    if banner:
        blocks.append(banner_row())
    blocks.append(row([[T('People', 17, 600, INK)]], trailing=[T('4', 17, 400, SEC)], chev='right', label='row-people'))
    needs = zoom in ('Needs reconnecting', 'Not connected')
    trailing = ([S('warn-fill', ORANGE, 17), P(2)] if needs else []) + [T(zoom, 17, 400, SEC)]
    blocks.append(row([[T('Zoom connection', 17, 600, INK)]], trailing=trailing, chev='right', label='row-zoom-connection'))
    blocks.append(row([[T('Register a meeting', 17, 600, BLUE)]], label='action-row-register-a-meeting'))
    if leave:
        blocks.append(band(None, 20))
        if leave == 'member':
            blocks.append(row([[T('Leave Demo Student Club', 17, 600, RED)]], label='action-row-leave'))
        else:
            blocks.append(row([[T('Leave Demo Student Club', 17, 600, SEC)],
                               [T('Transfer leadership first, in People', 13, 400, SEC)]], label='row-leave-disabled'))
    blocks.append(band('Demo only'))
    blocks.append(row([[T('Switch user', 17, 600, BLUE)]], label='action-row-switch-user'))
    blocks.append(row([[T('Zoom link state', 17, 600, INK)]], trailing=[T(zoom, 17, 400, SEC)], chev='right',
                      label='row-zoom-link-state'))
    blocks.append(row([[T('Next question fails', 17, 600, INK)]], trailing=[SW(False)], label='row-next-question-fails'))
    blocks.append(row([[T('Next Process again fails', 17, 600, INK)]], trailing=[SW(False)], label='row-next-process-again-fails'))
    blocks.append(row([[T('Reset demo data', 17, 600, BLUE)]], label='action-row-reset-demo-data', sep=False))
    return dict(nav=NAV_ORG, tab=tabs(3, mt, tk), blocks=blocks)


def p_zoom_state_list(current='Connected'):
    blocks = [band(None, 16)]
    for s in ('Connected', 'Needs reconnecting', 'Not connected'):
        blocks.append(row([[T(s, 17, 600, INK)]], trailing=([S('tick', BLUE, 18)] if s == current else None),
                          label='row-' + s))
    return dict(nav=dict(kind='inline', title='Zoom link state', back='Organization'), tab=tabs(3), blocks=blocks)


# ------------------------------------------------------------------ SCR-14
def p_people(viewer, manage, state=None, roles=None):
    nav = dict(kind='inline', title='People', back='Organization')
    if state == 'error':
        return error_page(nav, 3)
    roles = roles or dict(alex='Leader', sam='Executive', jordan='Member', priya='Member')
    blocks = []
    for sect, title in (('Leader', 'Leader'), ('Executive', 'Executives'), ('Member', 'Members')):
        members = sorted([p for p in roles if roles[p] == sect], key=lambda p: USERS[p]['name'])
        if not members:
            continue
        blocks.append(band(title))
        for p in members:
            nm = USERS[p]['name']
            segs = [T(nm, 17, 600, INK)]
            if p == viewer:
                segs += [P(6), T('(You)', 17, 400, SEC)]
            blocks.append(row([segs], trailing=([T('Manage', 17, 600, BLUE)] if p in manage else None),
                              label='row-' + nm))
    return dict(nav=nav, tab=tabs(3), blocks=blocks)


# ------------------------------------------------------------------ SCR-15
def p_person(name, first, role, new_role=None, red=None, stretch=False, discard=False, exec_view=False, saving=False):
    if exec_view:   # non-leader executive viewing an ordinary member (Stretch); the name is in the bar only
        blocks = [row([[T('Role', 17, 400, INK)]], trailing=[T('Member', 17, 400, SEC)], label='row-role'),
                  band(None, 16),
                  row([[T('Remove from organization', 17, 600, RED)]], label='action-row-remove-from-organization')]
        return dict(sheet=True, nav=dict(kind='sheet', title=name, right='Done'), tab=None, blocks=blocks)
    cur = new_role or role
    blocks = [label_blk('Role', top=14),
              segmented(['Member', 'Executive'], 0 if cur == 'Member' else 1, top=6, label='role')]
    if new_role and new_role != role:
        if new_role == 'Executive':
            line = '%s will see executives-only meetings and tasks and can change who sees what.' % name
        else:
            line = '%s will lose access to executives-only meetings and tasks and will be removed from executives-only tasks.' % name
        blocks.append(para(line, 15, 400, INK, top=6, bottom=8))
    if stretch:
        blocks.append(band(None, 20))
        blocks.append(row([[T('Transfer leadership', 17, 600, RED)]], label='action-row-transfer-leadership'))
        if role == 'Member':
            blocks.append(row([[T('Remove from organization', 17, 600, RED)]], label='action-row-remove-from-organization'))
        else:       # an executive must first be set to Member and saved
            blocks.append(row([[T('Remove from organization', 17, 600, SEC)],
                               [T('Set the role to Member and save first.', 13, 400, SEC)]],
                              label='row-remove-from-organization-disabled'))
    pg = dict(sheet=True, nav=dict(kind='sheet', title=name, left='Cancel', right='Save',
                                   right_enabled=bool(new_role and new_role != role), spinner=saving), tab=None, blocks=blocks)
    if red:
        pg['redline'] = (red, True)
    if discard:
        pg['overlay'] = overlay_discard
    return pg


# ------------------------------------------------------------------ SCR-16
def p_zoom(status, name='Alex Kim', waiting_note=False, red=None, back='Meetings', sel=0, in_sheet=False, mt=None,
           waiting=False):
    word = {'connected': 'Connected as %s' % name, 'needs': 'Needs reconnecting', 'not': 'Not connected'}[status]
    blocks = [para(word, 22, 700, INK, top=18, bottom=4)]
    if waiting_note:
        blocks.append(para('Meetings that were waiting on this will be tried again.', 15, 400, INK, top=2, bottom=6))
    blocks.append(para("Meetings are received through your Zoom account. If it isn't connected, new transcripts won't arrive.",
                       15, 400, INK, top=8, bottom=8))
    if waiting:
        blocks.append(spinner_button_blk())
    elif status == 'not':
        blocks.append(button('Connect Zoom'))
    elif status == 'needs':
        blocks.append(button('Reconnect Zoom'))
    else:
        blocks.append(gap(8))
        blocks.append(row([[T('Reconnect Zoom', 17, 600, BLUE)]], label='action-row-reconnect-zoom'))
    blocks.append(band_note('Each meeting uses the Zoom link of the person who registered it. This is your link.', top=10))
    if in_sheet:
        pg = dict(sheet=True, nav=dict(kind='sheet_inline', title='Zoom connection', back='Back'), tab=None, blocks=blocks)
    else:
        pg = dict(nav=dict(kind='inline', title='Zoom connection', back=back), tab=tabs(sel, mt), blocks=blocks)
    if red:
        pg['redline'] = (red, True)
    return pg


# ------------------------------------------------------------------ SCR-17 .. SCR-20
def p_notfound(back='Meetings', sel=0):
    return dict(nav=dict(kind='inline', title='', back=back), tab=tabs(sel),
                blocks=[status_block('qmark', "This item isn't available.", title='Not found', top=120)])


def p_gate(red=None, waiting=False):
    blocks = [para('Ingenious Meetings reads your Zoom meeting transcripts. Connect your Zoom account to continue.',
                   17, 400, INK, top=24, bottom=16)]
    blocks.append(spinner_button_blk(top=4) if waiting else button('Connect Zoom', top=4))
    blocks.append(row([[T('Back to demo users', 17, 600, BLUE)]], label='action-row-back-to-demo-users'))
    pg = dict(nav=dict(kind='inline', title='Connect Zoom'), tab=None, blocks=blocks)
    if red:
        pg['redline'] = (red, True)
    return pg


def p_conversations(rows=(), swipe=None, state=None):
    blocks = []
    if state == 'loading':
        blocks.append(loading_blk(top=150))
    elif state == 'error':
        blocks.append(status_block('warn', "Couldn't load this.", 'Try again'))
    elif not rows:
        blocks.append(status_block('tab-ask', 'No saved conversations.'))
    for i, (q, d) in enumerate(rows):
        lines = wrap_segs(q, 17, 600, INK, 270 if swipe == i else 326) + [[T(d, 13, 400, SEC)]]
        if swipe == i:
            base = row(lines, label='row-' + q)

            def fn(c, y, base=base, lines=lines):
                c.g('row-swiped')
                c.rect(0, y, W, base.h, WHITE)
                c.rect(W - 88, y, 88, base.h, RED, label='delete-button')
                c.text(W - 44, y + base.h / 2 + 6, 'Delete', 17, 600, WHITE, 'middle')
                top = y + 12
                for segs in lines:
                    hh = max(seg_h(s) for s in segs)
                    draw_segs(c, 16, top, hh, segs)
                    top += hh + 2
                c.line(16, y + base.h, W - 88, y + base.h)
                c.end()
            blocks.append(Blk(base.h, fn))
        else:
            blocks.append(row(lines, label='row-' + q))
    return dict(sheet=True, nav=dict(kind='sheet', title='Conversations', right='Done'), tab=None, blocks=blocks)


def p_zoom_signin(over_register=False):
    blocks = [para('Ingenious Meetings wants to read your meeting transcripts.', 17, 400, INK, top=28, bottom=20),
              button('Allow', top=0, bottom=12),
              button('Cancel', 'secondary', top=0)]
    return dict(sheet=True, under_sheet=over_register, nav=dict(kind='sheet', title='Zoom'), tab=None, blocks=blocks)


# ------------------------------------------------------------------ overlays
def overlay_alert(c, title, message, buttons):
    c.rect(0, 0, W, H, '#000', 0, opacity=0.4, label='scrim')
    k = SCALE
    wd = 270 if k == 1 else 358
    tl = wrap(title, 17 * k, 600, wd - 36)
    ml = wrap(message, 13 * k, 400, wd - 36) if message else []
    button_h = 46 * k
    h = 18 + len(tl) * 22 * k + (6 + len(ml) * 17 * k if ml else 0) + 18 + button_h
    x = (W - wd) / 2
    y = (H - h) / 2 - 30
    c.g('alert')
    c.rect(x, y, wd, h, '#f4f4f6', 14)
    yy = y + 18
    for ln in tl:
        c.text(W / 2, yy + 17 * k, ln, 17 * k, 600, INK, 'middle')
        yy += 22 * k
    if ml:
        yy += 6
        for ln in ml:
            c.text(W / 2, yy + 13 * k, ln, 13 * k, 400, INK, 'middle')
            yy += 17 * k
    by = y + h - button_h
    c.line(x, by, x + wd, by, '#c6c6c8', 0.7)
    n = len(buttons)
    for i, (lab, col, wt) in enumerate(buttons):
        cx = x + wd / n * (i + 0.5)
        c.text(cx, by + button_h / 2 + 6 * k, lab, 17 * k, wt, col, 'middle')
        if i:
            c.line(x + wd / n * i, by, x + wd / n * i, y + h, '#c6c6c8', 0.7)
    c.end()


def overlay_discard(c):
    c.rect(0, 0, W, H, '#000', 0, opacity=0.4, label='scrim')
    c.g('action-sheet')
    c.rect(8, 676, 374, 57, '#f4f4f6', 14)
    c.text(W / 2, 711, 'Discard Changes', 20, 400, RED, 'middle')
    c.rect(8, 741, 374, 57, '#ffffff', 14)
    c.text(W / 2, 776, 'Keep Editing', 20, 600, BLUE, 'middle')
    c.end()


def overlay_numpad(c):
    top = KEYBOARD_TOP
    c.g('number-pad')
    c.rect(0, top - 44, W, 44, '#e9eaee', label='keyboard-accessory-bar')
    c.line(0, top - 44, W, top - 44, '#c6c6c8', 0.7)
    c.text(W - 16, top - 44 + 28, 'Done', 17, 600, BLUE, 'end')
    c.rect(0, top, W, H - top, '#d3d6dc')
    kw, kh = 120, 52
    labels = ['1', '2', '3', '4', '5', '6', '7', '8', '9', '', '0', '⌫']
    for i, lab in enumerate(labels):
        r, col = divmod(i, 3)
        x = 6 + col * (kw + 6)
        y = top + 10 + r * (kh + 8)
        if lab == '':
            continue
        if lab == '⌫':
            c.rect(x, y, kw, kh, '#abb0ba', 6)
            c.path('M%s %s L%s %s H%s V%s H%s Z' % (f(x + 46), f(y + 26), f(x + 58), f(y + 16), f(x + 76), f(y + 36), f(x + 58)),
                   'none', INK, 1.6, cap=True)
            c.path('M%s %s L%s %s M%s %s L%s %s' % (f(x + 62), f(y + 22), f(x + 70), f(y + 30), f(x + 70), f(y + 22), f(x + 62), f(y + 30)),
                   'none', INK, 1.6, cap=True)
        else:
            c.rect(x, y, kw, kh, WHITE, 6)
            c.text(x + kw / 2, y + 35, lab, 26, 400, INK, 'middle')
    c.end()
    home_indicator(c)


def overlay_qwerty(c):
    top = KEYBOARD_TOP
    c.g('keyboard')
    c.rect(0, top, W, H - top, '#d3d6dc')
    slot = 39.0
    kh = 44
    y1, y2, y3, y4 = top + 12, top + 12 + 56, top + 12 + 112, top + 12 + 168

    def key(x, y, w, lab, fill=WHITE, size=22):
        c.rect(x, y, w, kh, fill, 6)
        c.text(x + w / 2, y + kh / 2 + size * 0.34, lab, size, 400, INK, 'middle')
    for i, ch in enumerate('qwertyuiop'):
        key(3 + i * slot, y1, 33, ch)
    for i, ch in enumerate('asdfghjkl'):
        key(3 + slot / 2 + i * slot, y2, 33, ch)
    key(3, y3, 44, '⇧', '#abb0ba', 18)
    for i, ch in enumerate('zxcvbnm'):
        key(57 + i * slot, y3, 33, ch)
    key(336, y3, 51, '⌫', '#abb0ba', 18)
    key(3, y4, 48, '123', '#abb0ba', 16)
    key(57, y4, 200, 'space', WHITE, 16)
    key(263, y4, 124, 'return', '#abb0ba', 16)
    c.end()
    home_indicator(c)


# ------------------------------------------------------------------ page renderer
def layout_all(blocks, top):
    """Top view: every block is drawn from the top; the viewport clips what runs past the bottom."""
    y = top
    placed = []
    for b in blocks:
        placed.append((b, y))
        y += b.h
    end = top
    for b, yy in placed:
        if b.kind != 'gap':
            end = yy + b.h
    return placed, end


def layout_end(blocks, bottom, floor=0):
    """Bottom aligned: blocks are placed upward until the top of the canvas, so content runs under the bar."""
    y = bottom
    placed = []
    for b in reversed(blocks):
        y -= b.h
        placed.append((b, y))
        if y <= floor:
            break
    placed.reverse()
    return placed


def render(p, name, scrolled=False):
    c = Canvas(name)
    sheet = p.get('sheet', False)
    bg = p.get('bg', WHITE)
    nav = p.get('nav') or dict(kind='none')
    blocks = p['blocks']
    # ---- geometry
    if sheet:
        top_y = 72 if p.get('under_sheet') else 54
        if nav['kind'] == 'sheet':
            ctop = top_y + sheet_nav_h(nav.get('title', ''), nav.get('left'), nav.get('right'))
        else:
            ctop = top_y + 8 + 44
        nav_top, nav_bottom = top_y, ctop
        bottom = 826
    else:
        ctop = NAV_TOP + ((INLINE_BOTTOM if (scrolled or nav['kind'] != 'large') else LARGE_BOTTOM) - NAV_TOP) * SCALE
        nav_top, nav_bottom = 0, NAV_TOP + (INLINE_BOTTOM - NAV_TOP) * SCALE
        if p.get('keyboard_top'):
            bottom = KEYBOARD_TOP
        else:
            bottom = TAB_TOP if p.get('tab') else 826
    rl = redline(*p['redline']) if p.get('redline') else None
    content_top = ctop + (rl.h if rl else 0)
    bb = p.get('bottom_bar')
    bb_y = bottom - bb.h if bb else None
    view_bottom = bb_y if bb else bottom
    # ---- backgrounds
    if sheet:
        c.rect(0, 0, W, H, DIM, label='background')
        status_bar(c)
        if p.get('under_sheet'):
            c.path(rrect(10, 54, W - 20, 40, 12, 12, 0, 0), '#f2f2f7', label='sheet-below')
        c.path(rrect(0, top_y, W, H - top_y, 12, 12, 0, 0), bg, label='sheet')
    else:
        c.rect(0, 0, W, H, bg, label='background')
    # ---- content
    if scrolled:
        floor = top_y if sheet else 0
        placed = layout_end(blocks, view_bottom, floor)
        clip_top = floor
        end_y = view_bottom
    else:
        placed, end_y = layout_all(blocks, content_top)
        clip_top = content_top
    c.clip_rect('content-clip', 0, clip_top, W, view_bottom - clip_top)
    c.g('content', clip='content-clip')
    for blk, y in placed:
        blk.fn(c, y)
    c.end()
    overflow = (not scrolled) and end_y > view_bottom + 0.5
    # ---- chrome (drawn over the content; in scrolled files the bar is an opaque 92 percent fill)
    if scrolled:
        c.rect(0, nav_top, W, nav_bottom - nav_top, bg, opacity=0.92, label='navigation-bar-fill')
    if sheet:
        if nav['kind'] == 'sheet':
            sheet_nav(c, top_y, nav.get('title', ''), nav.get('left'), nav.get('right'),
                      nav.get('right_enabled', True), spinner=nav.get('spinner', False))
        else:   # pushed inside a sheet: inline bar
            c.rect(W / 2 - 18, top_y + 6, 36, 5, '#c7c7cc', 2.5, label='grabber')
            nav_bar(c, nav['title'], 'inline', back=nav.get('back'), y0=top_y + 8)
            c.line(0, ctop, W, ctop, '#c6c6c8', 0.7)
        if scrolled:
            c.line(0, ctop, W, ctop, '#c6c6c8', 0.7)
    else:
        status_bar(c)
        if nav['kind'] == 'large':
            nav_bar(c, nav['title'], 'large', left=nav.get('left'), right=nav.get('right'), collapsed=scrolled)
        elif nav['kind'] == 'inline':
            nav_bar(c, nav['title'], 'inline', back=nav.get('back'), left=nav.get('left'), right=nav.get('right'),
                    hair=scrolled)
    if rl:
        rl.fn(c, ctop)
    if bb:
        bb.fn(c, bb_y)
    if overflow or scrolled:
        total = sum(b.h for b in blocks)
        span = view_bottom - content_top
        frac = max(0.12, min(1.0, span / float(max(total, 1))))
        th = (span - 8) * frac
        ty = content_top + 4 if not scrolled else view_bottom - 4 - th
        if frac < 1.0:
            c.rect(W - 5, ty, 3, th, '#000', 1.5, opacity=0.35, label='scroll-indicator')
    if p.get('tab'):
        tab_bar(c, p['tab']['sel'], p['tab']['badges'])
    elif not sheet:
        home_indicator(c)
    if sheet and not p.get('overlay'):
        home_indicator(c)
    if p.get('overlay'):
        p['overlay'](c)
    return c, overflow


# ------------------------------------------------------------------ emission and registry
REG = []
PROBLEMS = []


def save(c, base):
    os.makedirs(SVG_DIR, exist_ok=True)
    path = os.path.join(SVG_DIR, base + '.svg')
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write(c.svg())
    for i in c.issues:
        PROBLEMS.append('%s: %s' % (base, i))


def emit(base, page, scr, state, sec, note=''):
    c, overflow = render(page, base, False)
    if overflow and page.get('prefer_end'):          # a thread: the newest answer is the one that must be visible
        c, _ = render(page, base, True)
        save(c, base)
        REG.append(dict(file=base + '.svg', scr=scr, state=state + ' (older cards scrolled under the title)',
                        sec=sec, note=note))
        return
    save(c, base)
    REG.append(dict(file=base + '.svg', scr=scr, state=state, sec=sec, note=note))
    if overflow and not page.get('no_scrolled'):
        c2, _ = render(page, base + '-scrolled', True)
        save(c2, base + '-scrolled')
        REG.append(dict(file=base + '-scrolled.svg', scr=scr, state=state + ', scrolled to the end of the screen',
                        sec=sec, note=note))


def alert_over(page, title, message, buttons):
    page = dict(page)
    page['overlay'] = lambda c: overlay_alert(c, title, message, buttons)
    return page


# ------------------------------------------------------------------ the states
def build_all():
    ALL = ['venue', 'tshirts', 'av', 'email', 'sponsor']
    MEMBER_TASKS = ['venue', 'tshirts', 'av', 'email']
    P14 = 'Alex will book the venue now that the deposit has been approved. Target date is Oct 23.'
    P7 = 'Alex agreed to look into booking the venue for the fundraiser on Oct 23.'
    LONG = ('Alex will book the venue now that the deposit has been approved. Target date is Oct 23. The group agreed that '
            'Alex pays the deposit this week and confirms the date with the venue by Friday. Sam will check the AV '
            'equipment with the rental company before the fundraiser, and Jordan will collect the final headcount so '
            'the T-shirt order can go out once the budget is confirmed. Everyone will report back at the next general meeting.')

    MEETING_LINES_ON = ['Members will no longer see this meeting at all.',
                        'These 4 tasks will also become Executives only: Book the venue, Order T-shirts, Confirm the AV rental, '
                        'Send the follow-up email. Members removed from them: Jordan Lee.']

    # SCR-01
    emit('SCR-01-welcome', p_welcome(), 'SCR-01', 'Welcome, starting roles', '8 SCR-01; 5.1')
    emit('SCR-01-welcome-jordan-executive', p_welcome('Executive'), 'SCR-01',
         'Welcome after the leader made Jordan Lee an executive (current roles shown)', '8 SCR-01; 5.1')

    # SCR-02
    emit('SCR-02-list-executive', p_meetings(True, mt=2), 'SCR-02',
         'Executive (Alex or Sam), starting data, Meetings badge 2, no banner', '8 SCR-02; 3 rules 14, 16; 5.2, 5.3')
    emit('SCR-02-list-executive-banner', p_meetings(True, banner=True, mt=2), 'SCR-02',
         'Executive, with the "Zoom needs reconnecting" banner row', '8 SCR-02; 7 Flow 1')
    emit('SCR-02-list-executive-fundraiser-ready',
         p_meetings(True, status=dict(fundraiser='ready'), mt=2), 'SCR-02',
         'Executive, after Fundraiser planning became Ready (badge still 2)', '5.3 Meeting status; 8 SCR-02')
    emit('SCR-02-list-executive-just-registered', p_meetings(True, registered=True, mt=2), 'SCR-02',
         'Executive, after registering 987 654 321: Waiting for transcript, at its date position',
         '7 Flow 2; 8 SCR-02; 5.3 Registering')
    emit('SCR-02-list-member', p_meetings(False, mt=1), 'SCR-02',
         'Member (Jordan), starting data, Meetings badge 1, no executives-only meeting, no banner', '8 SCR-02; 3 rule 13; 5.3 Badges')
    emit('SCR-02-list-member-banner', p_meetings(False, banner=True, mt=1), 'SCR-02',
         'Member, with the banner row', '8 SCR-02; 7 Flow 1')
    emit('SCR-02-list-member-no-badge', p_meetings(False, status=dict(volunteer='ready'), mt=None, tk=1), 'SCR-02',
         'Member (Jordan) after Volunteer social became Ready: no Meetings badge; Tasks badge 1', '3 rule 16; 5.3')
    emit('SCR-02-list-empty', p_meetings_empty(), 'SCR-02', 'Empty: no meetings yet (symbol, sentence, blue button)',
         '8 SCR-02 States; 3 rule 8')
    emit('SCR-02-list-error', p_meetings_error(), 'SCR-02', 'Error: "Couldn\'t load this." with Try again', '3 rule 8')
    emit('SCR-02-list-loading', p_meetings_loading(), 'SCR-02', 'Loading: centered spinner', '3 rule 8')
    emit('SCR-02-list-executive-refreshing', p_meetings_refreshing(True, mt=2), 'SCR-02',
         'Executive, pull to refresh: the list pulled down a little with the system spinner above the first row', '3 rule 9')

    # SCR-03
    emit('SCR-03-register-executive-empty', p_register('executive'), 'SCR-03',
         'Executive, empty form (gray placeholder "9 to 11 digits", Register disabled), Who can see it control shown', '8 SCR-03')
    emit('SCR-03-register-member-empty', p_register('member'), 'SCR-03',
         'Member, empty form (Register disabled), plain visibility line, no control', '8 SCR-03')
    emit('SCR-03-register-executive-typing', p_register('executive', number='987 654 3', keyboard=KEYBOARD_NUMBER), 'SCR-03',
         'Executive, typing the number: number pad open with the Done bar above it, Register still disabled (7 digits)', '8 SCR-03')
    emit('SCR-03-register-executive-title-keyboard',
         p_register('executive', number='987 654 321', title='Ingenious planning', keyboard=KEYBOARD_TEXT), 'SCR-03',
         'Executive, typing the title: text keyboard open, Register enabled', '8 SCR-03')
    emit('SCR-03-register-executive-filled',
         p_register('executive', number='987 654 321', title='Ingenious planning session'), 'SCR-03',
         'Executive, number and title filled (Register enabled)', '8 SCR-03; 5.3 Registering')
    emit('SCR-03-register-executive-executives-only',
         p_register('executive', number='987 654 321', vis_sel=1), 'SCR-03',
         'Executive, Executives only chosen (no extra line)', '8 SCR-03')
    emit('SCR-03-register-member-filled', p_register('member', number='987 654 321'), 'SCR-03',
         'Member, number filled, title left empty (Register enabled)', '8 SCR-03')
    emit('SCR-03-register-executive-registering',
         p_register('executive', number='987 654 321', title='Ingenious planning session', registering=True), 'SCR-03',
         'Executive, registering: spinner in place of Register, fields locked', '8 SCR-03 States')
    emit('SCR-03-register-executive-after-zoom-connected',
         p_register('executive', number='987 654 321', title='Ingenious planning session', vis_sel=1), 'SCR-03',
         'Executive, back on the form after connecting Zoom inside the sheet: typed values and choice kept, error gone',
         '8 SCR-03 States; 8 SCR-16 States')
    emit('SCR-03-register-error-unknown',
         p_register('executive', number='111 111 111', error="Zoom doesn't know this meeting for your account."), 'SCR-03',
         'Executive, error under the number field (hint hidden): unknown to Zoom', '8 SCR-03 States')
    emit('SCR-03-register-error-not-host',
         p_register('member', number='222 222 222', error='You are not the host of this meeting.'), 'SCR-03',
         'Member, error under the number field: not the host', '8 SCR-03 States')
    emit('SCR-03-register-error-personal-number',
         p_register('executive', number='444 444 444',
                    error="This is your personal meeting number, which Zoom reuses for every meeting. Use a scheduled meeting's number."),
         'SCR-03', 'Executive, error under the number field: personal meeting number', '8 SCR-03 States')
    emit('SCR-03-register-error-already-registered',
         p_register('member', number='333 333 333', error='This meeting is already registered.'), 'SCR-03',
         'Member, error under the number field: already registered', '8 SCR-03 States')
    emit('SCR-03-register-error-zoom-not-connected',
         p_register('executive', number='987 654 321', error="Zoom isn't connected.", connect_row=True), 'SCR-03',
         'Executive, error under the number field: Zoom isn\'t connected, with the Connect Zoom row (blue, chevron)',
         '8 SCR-03 States; 3 rule 3; 5.1 Zoom link state')
    emit('SCR-03-register-error-connection',
         p_register('member', number='987 654 321', red="Couldn't register. Check your connection."), 'SCR-03',
         'Member, failure not about the number: red line under the navigation bar', '3 rule 10; 8 SCR-03 States')
    emit('SCR-03-register-discard',
         p_register('executive', number='987 654 321', title='Ingenious planning session', discard=True), 'SCR-03',
         'Executive, unsaved changes: Cancel pressed, action sheet Discard Changes / Keep Editing', '3 rule 11')

    # SCR-04
    emit('SCR-04-detail-ready-general-executive', p_meeting('general', 'ready', True), 'SCR-04',
         'Ready, General meeting, executive: four tasks tagged New, summary, Processing details, Executive controls',
         '8 SCR-04 Ready; 5.2')
    emit('SCR-04-detail-ready-general-member', p_meeting('general', 'ready', False), 'SCR-04',
         'Ready, General meeting, member: no Executive controls', '8 SCR-04 Roles; 3 rule 12')
    emit('SCR-04-detail-ready-general-member-no-tasks', p_meeting('general', 'ready', False, visible_tasks=[]), 'SCR-04',
         'Ready, General meeting, member, after its tasks became Executives only: "No tasks to show for this meeting."',
         '8 SCR-04 Ready; 3 rule 13')
    emit('SCR-04-detail-ready-weekly-executive', p_meeting('weekly', 'ready', True), 'SCR-04',
         'Ready, Weekly exec meeting (Executives only tag after the date), executive: Updated task with "Changed" line, New task',
         '8 SCR-04 Layout, Ready; 5.2')
    emit('SCR-04-detail-ready-fundraiser-executive', p_meeting('fundraiser', 'ready', True), 'SCR-04',
         'Ready, Fundraiser planning after it finished processing, executive', '5.3 Meeting status; 8 SCR-04')
    emit('SCR-04-detail-ready-alumni-executive', p_meeting('alumni', 'ready', True), 'SCR-04',
         'Ready, Alumni mixer after Process again succeeded, executive', '5.3 Meeting status; 8 SCR-04')
    emit('SCR-04-detail-ready-volunteer-member', p_meeting('volunteer', 'ready', False), 'SCR-04',
         'Ready, Volunteer social after Zoom was reconnected, member (Jordan); empty Decisions and People lists are not drawn',
         '5.3 Meeting status; 8 SCR-04 Ready')
    emit('SCR-04-detail-waiting-executive', p_meeting('openhouse', 'waiting', True), 'SCR-04',
         'Waiting for transcript, Open house planning, executive', '8 SCR-04 Waiting')
    emit('SCR-04-detail-waiting-member', p_meeting('openhouse', 'waiting', False), 'SCR-04',
         'Waiting for transcript, member (no Executive controls)', '8 SCR-04 Waiting')
    emit('SCR-04-detail-waiting-just-registered', p_meeting('planning', 'waiting', True), 'SCR-04',
         'Waiting for transcript, the meeting just registered (Ingenious planning session), executive', '7 Flow 2; 8 SCR-04')
    emit('SCR-04-detail-processing-executive', p_meeting('fundraiser', 'processing', True), 'SCR-04',
         'Processing, Fundraiser planning, executive', '8 SCR-04 Processing')
    emit('SCR-04-detail-processing-member', p_meeting('fundraiser', 'processing', False), 'SCR-04',
         'Processing, member', '8 SCR-04 Processing')
    emit('SCR-04-detail-processing-alumni-executive', p_meeting('alumni', 'processing', True), 'SCR-04',
         'Processing, Alumni mixer after Process again, executive', '5.3 Meeting status; 8 SCR-04 Actions')
    emit('SCR-04-detail-processing-volunteer-member', p_meeting('volunteer', 'processing', False), 'SCR-04',
         'Processing, Volunteer social after Zoom was reconnected, member (Jordan)', '5.3 Meeting status; 8 SCR-04')
    emit('SCR-04-detail-problem-nozoom-registrant', p_meeting('alumni', 'problem', True, case='nozoom-registrant'), 'SCR-04',
         'Problem (no transcript), registrant (Alex): Process again', '3 rule 17; 7 Flow 4; 8 SCR-04 Problem')
    emit('SCR-04-detail-problem-nozoom-executive', p_meeting('alumni', 'problem', True, case='nozoom-executive'), 'SCR-04',
         'Problem (no transcript), executive who did not register it (Sam): Process again', '3 rule 17; 7 Flow 4',
         'Same permitted recovery action; processing error reasons are omitted for non-registrants.')
    emit('SCR-04-detail-problem-nozoom-member', p_meeting('alumni', 'problem', False, case='nozoom-member'), 'SCR-04',
         'Problem (no transcript), non-registrant member: generic status only, no diagnostic or action', '3 rule 17; 3 rule 12')
    emit('SCR-04-detail-problem-nozoom-processing-again',
         p_meeting('alumni', 'problem', True, case='nozoom-registrant', process_spin=True), 'SCR-04',
         'Problem (no transcript), executive: Process again tapped, spinner on the button', '8 SCR-04 Actions')
    emit('SCR-04-detail-problem-lostzoom-registrant', p_meeting('volunteer', 'problem', False, case='lost-registrant'), 'SCR-04',
         'Problem (Zoom access lost), registrant (Jordan, a member): Reconnect Zoom row (blue, chevron), no Process again', '3 rules 3, 17; 7 Flow 4')
    emit('SCR-04-detail-problem-lostzoom-executive', p_meeting('volunteer', 'problem', True, case='lost-executive'), 'SCR-04',
         'Problem (Zoom access lost), executive who did not register it: Process again disabled with reason',
         '3 rule 17; 3 rule 12')
    emit('SCR-04-detail-problem-lostzoom-member', p_meeting('volunteer', 'problem', False, case='lost-member'), 'SCR-04',
         'Problem (Zoom access lost), non-registrant member: generic status and registrant action guidance', '3 rule 17')
    emit('SCR-04-detail-problem-start-error',
         p_meeting('alumni', 'problem', True, case='nozoom-registrant', red="Couldn't start another try."), 'SCR-04',
         'Problem, executive: Process again could not be started, red line with Dismiss', '8 SCR-04 States')
    emit('SCR-04-detail-loading', p_meeting_loading(), 'SCR-04', 'Loading: centered spinner', '3 rule 8')
    emit('SCR-04-detail-error', p_meeting_error(), 'SCR-04', 'Error: "Couldn\'t load this." with Try again', '3 rule 8')
    # cross-stack navigation (rule 2): the tab stays selected, the Back label names the screen it came from
    emit('SCR-04-detail-ready-weekly-executive-from-task', p_meeting('weekly', 'ready', True, back='Task', sel=1), 'SCR-04',
         'Weekly exec meeting pushed from a task\'s "Where this came from": Tasks tab selected, Back label "Task"',
         '3 rule 2; 8 SCR-07 Actions')
    emit('SCR-04-detail-ready-weekly-executive-from-source', p_meeting('weekly', 'ready', True, back='Source', sel=2), 'SCR-04',
         'Weekly exec meeting pushed from a Source origin row: Ask tab selected, Back label "Source"',
         '3 rule 2; 8 SCR-12 Actions')
    with large_text():
        emit('SCR-04-detail-ready-general-executive-large-text', p_meeting('general', 'ready', True), 'SCR-04',
             'Ready, General meeting, executive, at an accessibility text size (about 1.5 times larger)',
             '3 rules 5, 15; 8 SCR-04 Ready')

    # SCR-05
    emit('SCR-05-details-ready-general', p_details_page('general', 'ready'), 'SCR-05',
         'Ready meeting (General meeting): every row starts with its symbol; 4 created 0 changed, items left out, not applied',
         '8 SCR-05; 5.2 Processing report')
    emit('SCR-05-details-ready-weekly-executive', p_details_page('weekly', 'ready'), 'SCR-05',
         'Ready meeting (Weekly exec meeting), executive: 1 created, 1 changed; no left-out rows', '8 SCR-05; 5.2')
    emit('SCR-05-details-waiting', p_details_page('openhouse', 'waiting'), 'SCR-05',
         'Waiting for transcript: clock symbols on the waiting rows', '8 SCR-05 Reasons')
    emit('SCR-05-details-processing', p_details_page('fundraiser', 'processing'), 'SCR-05',
         'Processing: transcript stored, summary in progress', '8 SCR-05')
    emit('SCR-05-details-problem-nozoom-registrant', p_details_page('alumni', 'problem', 'nozoom', action='process'), 'SCR-05',
         'Failed meeting (no transcript), registrant: red triangle on the failed row, neutral dash symbol on the zero-count row, Process again below the rows',
         '8 SCR-05; 3 rule 17')
    emit('SCR-05-details-problem-nozoom-executive', p_details_page('alumni', 'problem', 'nozoom', action='process', diagnostics=False), 'SCR-05',
         'Failed meeting (no transcript), executive who did not register it (Sam): Process again below the rows',
         '8 SCR-05; 3 rule 17', 'Same permitted recovery action; processing error reasons are omitted for non-registrants.')
    emit('SCR-05-details-problem-nozoom-member', p_details_page('alumni', 'problem', 'nozoom', action=None, diagnostics=False), 'SCR-05',
         'Failed meeting (no transcript), non-registrant member: generic status only, no diagnostic or action', '8 SCR-05 Roles; 3 rule 17')
    emit('SCR-05-details-problem-nozoom-processing-again',
         p_details_page('alumni', 'problem', 'nozoom', action='process-spin'), 'SCR-05',
         'Failed meeting, Process again tapped: spinner on the button', '8 SCR-05 States')
    emit('SCR-05-details-problem-lostzoom-registrant',
         p_details_page('volunteer', 'problem', 'lost-registrant', action='reconnect'), 'SCR-05',
         'Failed meeting (Zoom access lost), registrant (Jordan): single Reconnect Zoom row (blue, chevron) below the rows',
         '8 SCR-05; 3 rules 3, 17')
    emit('SCR-05-details-problem-lostzoom-executive',
         p_details_page('volunteer', 'problem', 'lost-other', action='disabled', diagnostics=False), 'SCR-05',
         'Failed meeting (Zoom access lost), executive who did not register it: Process again disabled with reason',
         '8 SCR-05; 3 rule 17')
    emit('SCR-05-details-problem-lostzoom-member',
         p_details_page('volunteer', 'problem', 'lost-other', action=None, diagnostics=False), 'SCR-05',
         'Failed meeting (Zoom access lost), non-registrant member: generic status and registrant action guidance', '8 SCR-05 Roles; 3 rule 17')
    emit('SCR-05-details-problem-start-error',
         p_details_page('alumni', 'problem', 'nozoom', action='process', red="Couldn't start another try."), 'SCR-05',
         'Failed meeting, Process again could not be started: red line with Dismiss', '8 SCR-05 States')
    emit('SCR-05-details-ready-general-member-restricted',
         p_details_page('general', 'ready', restricted=True, diagnostics=False), 'SCR-05',
         'Ready meeting (General meeting), member, after its tasks became Executives only: 0 created, 0 changed and no Not applied row',
         '8 SCR-05 Layout; 3 rule 13; 8 SCR-09 Layout',
         'Reachable by turning the switch on in SCR-09; the left-out row stays because it is not about a task.')
    emit('SCR-05-details-loading',
         loading_page(dict(kind='inline', title='Processing details', back='Meeting'), 0), 'SCR-05',
         'Loading: centered spinner', '3 rule 8')
    emit('SCR-05-details-error',
         error_page(dict(kind='inline', title='Processing details', back='Meeting'), 0), 'SCR-05',
         'Error: "Couldn\'t load this." with Try again', '3 rule 8')

    # SCR-06
    emit('SCR-06-tasks-all-executive', p_tasks(True, tasks=ALL), 'SCR-06',
         'All tasks, executive, Done collapsed (count 1, down chevron), overdue in red, Executives only tag',
         '8 SCR-06; 3 rules 3, 14')
    emit('SCR-06-tasks-all-executive-done-expanded', p_tasks(True, tasks=ALL, done_open=True), 'SCR-06',
         'All tasks, executive, Done expanded (chevron turned up)', '8 SCR-06')
    emit('SCR-06-tasks-my-executive', p_tasks(True, seg='my', who='alex', tasks=ALL), 'SCR-06',
         'My tasks, executive (Alex); Done count 0 has no chevron', '8 SCR-06')
    emit('SCR-06-tasks-all-member', p_tasks(False, tasks=MEMBER_TASKS), 'SCR-06',
         'All tasks, member (no executives-only task)', '8 SCR-06 Roles')
    emit('SCR-06-tasks-my-member', p_tasks(False, seg='my', who='jordan', tasks=MEMBER_TASKS), 'SCR-06',
         'My tasks, member (Jordan)', '8 SCR-06')
    emit('SCR-06-tasks-all-member-for-you',
         p_tasks(False, tasks=MEMBER_TASKS + ['volunteers'], for_you={'volunteers'}), 'SCR-06',
         'All tasks, member (Jordan) after Recruit volunteers appeared: row tagged For you (tab badge already cleared)',
         '3 rule 16; 5.3 Badges')
    emit('SCR-06-tasks-my-member-volunteers',
         p_tasks(False, seg='my', who='jordan', tasks=['volunteers'], for_you={'volunteers'}), 'SCR-06',
         'F4 fixture: Jordan My tasks selected; only Recruit volunteers assigned; Open, due Oct 25, For you; Done 0',
         '8 SCR-06; 5.3 Badges', note='Independent F4 fixture, not the baseline T-shirt assignment.')
    emit('SCR-06-tasks-all-executive-for-you',
         p_tasks(True, tasks=ALL + ['pitch'], for_you={'pitch'}, mt=2), 'SCR-06',
         'All tasks, executive (Sam) after Prepare the sponsor pitch appeared: row tagged For you', '3 rule 16; 5.3 Badges')
    emit('SCR-06-tasks-all-empty', p_tasks(True, tasks=[], empty='all-none'), 'SCR-06',
         'Empty: All tasks, none at all', '8 SCR-06 States')
    emit('SCR-06-tasks-all-none-open', p_tasks(True, tasks=['email']), 'SCR-06',
         'All tasks, none open: "Nothing open." and the Done group', '8 SCR-06 States')
    emit('SCR-06-tasks-my-empty', p_tasks(False, seg='my', who='jordan', tasks=[], empty='my-none'), 'SCR-06',
         'Empty: My tasks, none at all', '8 SCR-06 States')
    emit('SCR-06-tasks-my-none-open', p_tasks(True, seg='my', who='sam', tasks=['email']), 'SCR-06',
         'My tasks, none open: "Nothing open is assigned to you." and the Done group', '8 SCR-06 States')
    emit('SCR-06-tasks-loading', p_tasks(True, tasks=[], empty='loading'), 'SCR-06', 'Loading: centered spinner', '3 rule 8')
    emit('SCR-06-tasks-error', p_tasks(True, tasks=[], empty='error'), 'SCR-06',
         'Error: "Couldn\'t load this." with Try again', '3 rule 8')
    with large_text():
        emit('SCR-06-tasks-all-executive-large-text', p_tasks(True, tasks=ALL), 'SCR-06',
             'All tasks, executive, at an accessibility text size (about 1.5 times larger): rows grow and wrap',
             '3 rules 5, 15; 8 SCR-06')

    # SCR-07
    emit('SCR-07-task-venue-executive', p_task('venue', True), 'SCR-07',
         'Book the venue (In progress), executive: Assign, both origins tappable, History · 2 entries, Executive controls',
         '8 SCR-07; 5.2')
    emit('SCR-07-task-venue-member', p_task('venue', False), 'SCR-07',
         'Book the venue, member: no Assign, no Executive controls; hidden origin reads "Update on Oct 14" in the primary color',
         '8 SCR-07 Roles; 3 rule 13')
    emit('SCR-07-task-sponsor-executive', p_task('sponsor', True), 'SCR-07',
         'Review sponsor contracts (Executives only tag after the name), executive, History · 1 entry', '8 SCR-07; 5.2')
    emit('SCR-07-task-av-overdue-executive', p_task('av', True), 'SCR-07',
         'Confirm the AV rental (Open, overdue Oct 15 in red), executive, History · 1 entry', '8 SCR-07; 3 rule 14')
    emit('SCR-07-task-email-done-member', p_task('email', False), 'SCR-07',
         'Send the follow-up email (Done, no to-dos), member, History · 1 entry', '8 SCR-07; 5.2')
    emit('SCR-07-task-tshirts-no-people-executive', p_task('tshirts', True, people=[], entries=2), 'SCR-07',
         'Order T-shirts after everyone was unassigned: "No one is assigned yet.", executive', '8 SCR-07; 8 SCR-10')
    emit('SCR-07-task-venue-after-assign-executive', p_task('venue', True, people=['alex', 'jordan'], entries=3), 'SCR-07',
         'Book the venue after Jordan Lee was assigned: two people, History · 3 entries, executive', '8 SCR-07; 8 SCR-08')
    emit('SCR-07-task-pitch-executive', p_task('pitch', True), 'SCR-07',
         'Prepare the sponsor pitch (scripted, from Fundraiser planning), executive (Sam)', '5.3 Meeting status; 8 SCR-07')
    emit('SCR-07-task-speaker-executive', p_task('speaker', True), 'SCR-07',
         'Book the alumni speaker (scripted, from Alumni mixer), executive (Sam)', '5.3 Meeting status; 8 SCR-07')
    emit('SCR-07-task-volunteers-member', p_task('volunteers', False), 'SCR-07',
         'Recruit volunteers (scripted, from Volunteer social), member (Jordan)', '5.3 Meeting status; 8 SCR-07')
    emit('SCR-07-task-venue-executive-from-meeting', p_task('venue', True, back='Meeting', sel=0), 'SCR-07',
         'Book the venue pushed from a meeting: Meetings tab selected, Back label "Meeting"', '3 rule 2; 8 SCR-04 Actions')
    emit('SCR-07-task-venue-executive-from-source', p_task('venue', True, back='Source', sel=2), 'SCR-07',
         'Book the venue pushed from a Source with Open task: Ask tab selected, Back label "Source"',
         '3 rule 2; 8 SCR-12 Actions')
    with large_text():
        emit('SCR-07-task-venue-executive-large-text', p_task('venue', True), 'SCR-07',
             'Book the venue, executive, at an accessibility text size (about 1.5 times larger)',
             '3 rules 5, 15; 8 SCR-07')
    emit('SCR-07-task-loading', p_task_loading(), 'SCR-07', 'Loading: centered spinner', '3 rule 8')
    emit('SCR-07-task-error', p_task_error(), 'SCR-07', 'Error: "Couldn\'t load this." with Try again', '3 rule 8')

    # SCR-08
    venue_entries = lambda exec_view, exp0=False: [
        hist_entry('State: Open → In progress · Overview updated',
                   'Weekly exec meeting · Oct 14' if exec_view else 'Update on Oct 14', True, exp0, DETAIL_VENUE_NOW),
        hist_entry('Created: Open · Due: Oct 23 · People: Alex', 'General meeting · Oct 7', False, False, DETAIL_VENUE_FIRST)]
    emit('SCR-08-history-executive', p_history('venue', venue_entries(True)), 'SCR-08',
         'Book the venue, executive: two entries collapsed (down chevrons), top entry tagged Current', '8 SCR-08; 5.2')
    emit('SCR-08-history-executive-expanded', p_history('venue', venue_entries(True, True)), 'SCR-08',
         'Book the venue, executive: top entry expanded in place (chevron turned up)', '8 SCR-08 Actions')
    emit('SCR-08-history-member', p_history('venue', venue_entries(False)), 'SCR-08',
         'Book the venue, member: hidden source reads "Update on Oct 14"', '8 SCR-08 Roles; 3 rule 13')
    emit('SCR-08-history-after-assignment',
         p_history('venue', [hist_entry('People: Alex → Alex, Jordan', 'Changed by Alex Kim · Oct 16', True),
                             hist_entry('State: Open → In progress · Overview updated', 'Weekly exec meeting · Oct 14'),
                             hist_entry('Created: Open · Due: Oct 23 · People: Alex', 'General meeting · Oct 7')]), 'SCR-08',
         'Book the venue, executive, after an assignment change: new top entry "Changed by Alex Kim · Oct 16"',
         '8 SCR-08 Layout')
    emit('SCR-08-history-single-entry-tshirts',
         p_history('tshirts', [hist_entry('Created: Open · Due: Oct 30 · People: Jordan', 'General meeting · Oct 7', True)]),
         'SCR-08', 'Order T-shirts, member: a task with one entry shows just its Created row', '8 SCR-08 States')
    emit('SCR-08-history-single-entry-av', p_history('av', [created_entry('av', 'General meeting · Oct 7')]), 'SCR-08',
         'Confirm the AV rental, executive: one entry', '8 SCR-08 States')
    emit('SCR-08-history-single-entry-email', p_history('email', [created_entry('email', 'General meeting · Oct 7')]),
         'SCR-08', 'Send the follow-up email, member: one entry (created as Done)', '8 SCR-08 States')
    emit('SCR-08-history-single-entry-sponsor',
         p_history('sponsor', [created_entry('sponsor', 'Weekly exec meeting · Oct 14')]), 'SCR-08',
         'Review sponsor contracts, executive: one entry', '8 SCR-08 States')
    emit('SCR-08-history-single-entry-pitch',
         p_history('pitch', [created_entry('pitch', 'Fundraiser planning · Oct 15')]), 'SCR-08',
         'Prepare the sponsor pitch, executive (Sam): one entry', '5.3 Meeting status; 8 SCR-08')
    emit('SCR-08-history-single-entry-speaker',
         p_history('speaker', [created_entry('speaker', 'Alumni mixer · Oct 8')]), 'SCR-08',
         'Book the alumni speaker, executive (Sam): one entry', '5.3 Meeting status; 8 SCR-08')
    emit('SCR-08-history-single-entry-volunteers',
         p_history('volunteers', [created_entry('volunteers', 'Volunteer social · Oct 9')]), 'SCR-08',
         'Recruit volunteers, member (Jordan): one entry', '5.3 Meeting status; 8 SCR-08')
    emit('SCR-08-history-tshirts-after-unassign',
         p_history('tshirts', [hist_entry('People: Jordan → No one', 'Changed by Alex Kim · Oct 16', True),
                               hist_entry('Created: Open · Due: Oct 30 · People: Jordan', 'General meeting · Oct 7')]),
         'SCR-08', 'Order T-shirts, executive, after Jordan Lee was unassigned or removed: two entries, newest is the assignment change',
         '8 SCR-08 Layout; 8 SCR-07 Layout',
         'E-DA SCR-08 gives the "People: old → new" format; the new value reads "No one".')
    emit('SCR-08-history-loading', loading_page(dict(kind='inline', title='History', back='Task'), 1), 'SCR-08',
         'Loading: centered spinner', '3 rule 8')
    emit('SCR-08-history-error', error_page(dict(kind='inline', title='History', back='Task'), 1), 'SCR-08',
         'Error: "Couldn\'t load this." with Try again', '3 rule 8')

    # SCR-09
    T_ORDER = 'Order T-shirts'
    removal = ['These members will be removed from this task: Jordan Lee.', "The removal is recorded in the task's history."]
    emit('SCR-09-visibility-task-unchanged', p_visibility(T_ORDER, 'task', 'everyone', 'everyone'), 'SCR-09',
         'Task (Order T-shirts), saved as Everyone, nothing changed (Save disabled, no lines)', '8 SCR-09')
    emit('SCR-09-visibility-task-to-executives', p_visibility(T_ORDER, 'task', 'everyone', 'executives', lines=removal),
         'SCR-09', 'Task changed to Executives only, one member removed: consequence lines, Save enabled', '8 SCR-09 Layout')
    emit('SCR-09-visibility-task-to-executives-no-removal',
         p_visibility('Book the venue', 'task', 'everyone', 'executives', lines=['No one will be removed.']), 'SCR-09',
         'Task (Book the venue) changed to Executives only, no member on it: "No one will be removed."', '8 SCR-09 Layout',
         'The line about recording the removal in history is left out when no one is removed, because changing visibility alone records nothing (SCR-08).')
    emit('SCR-09-visibility-task-to-everyone',
         p_visibility('Review sponsor contracts', 'task', 'executives', 'everyone',
                      lines=['Everyone in Demo Student Club will be able to read this task. People who were removed earlier are not put back.']),
         'SCR-09', 'Task saved as Executives only, changed to Everyone', '8 SCR-09 Layout')
    emit('SCR-09-visibility-task-saving', p_visibility(T_ORDER, 'task', 'everyone', 'executives', lines=removal, saving=True),
         'SCR-09', 'Task, saving: spinner in place of Save', '8 SCR-09 States')
    emit('SCR-09-visibility-task-error',
         p_visibility(T_ORDER, 'task', 'everyone', 'executives', lines=removal, red='Nothing was changed.'), 'SCR-09',
         'Task, save failed: red line "Nothing was changed." with Dismiss, sheet stays open', '8 SCR-09 States; 3 rule 10')
    emit('SCR-09-visibility-task-discard',
         p_visibility(T_ORDER, 'task', 'everyone', 'executives', lines=removal, discard=True), 'SCR-09',
         'Task, unsaved choice: Cancel pressed, action sheet Discard Changes / Keep Editing', '3 rule 11')
    emit('SCR-09-visibility-meeting-unchanged', p_visibility('General meeting', 'meeting', 'everyone', 'everyone'), 'SCR-09',
         'Meeting (General meeting), saved as Everyone, switch off, nothing changed (no lines)', '8 SCR-09')
    emit('SCR-09-visibility-meeting-general-to-executives-switch-off',
         p_visibility('General meeting', 'meeting', 'everyone', 'executives',
                      lines=['Members will no longer see this meeting at all.',
                             'Tasks from this meeting keep who can see them.']), 'SCR-09',
         'General meeting saved as Everyone, changed to Executives only, switch off', '8 SCR-09 Layout')
    emit('SCR-09-visibility-meeting-general-to-executives-switch-on',
         p_visibility('General meeting', 'meeting', 'everyone', 'executives', switch_on=True,
                      lines=['Members will no longer see this meeting at all.',
                             'These 4 tasks will also become Executives only: Book the venue, Order T-shirts, Confirm the AV rental, '
                             'Send the follow-up email. Members removed from them: Jordan Lee.']), 'SCR-09',
         'General meeting changed to Executives only, switch on (green): the four tasks and the member removed',
         '8 SCR-09 Layout')
    emit('SCR-09-visibility-meeting-weekly-to-everyone-switch-off',
         p_visibility('Weekly exec meeting', 'meeting', 'executives', 'everyone',
                      lines=['Everyone in Demo Student Club will be able to read this meeting.',
                             'Tasks from this meeting keep who can see them.']), 'SCR-09',
         'Weekly exec meeting saved as Executives only, changed to Everyone, switch off', '8 SCR-09 Layout')
    emit('SCR-09-visibility-meeting-weekly-to-everyone-switch-on',
         p_visibility('Weekly exec meeting', 'meeting', 'executives', 'everyone', switch_on=True,
                      lines=['Everyone in Demo Student Club will be able to read this meeting.',
                             'This 1 task will also become Everyone: Review sponsor contracts.']), 'SCR-09',
         'Weekly exec meeting saved as Executives only, changed to Everyone, switch on: its one task', '8 SCR-09 Layout')
    emit('SCR-09-visibility-meeting-general-to-everyone-switch-on',
         p_visibility('General meeting', 'meeting', 'executives', 'everyone', switch_on=True,
                      lines=['Everyone in Demo Student Club will be able to read this meeting.',
                             'These 4 tasks will also become Everyone: Book the venue, Order T-shirts, Confirm the AV rental, '
                             'Send the follow-up email.']), 'SCR-09',
         'General meeting saved as Executives only, changed to Everyone, switch on: the four tasks', '8 SCR-09 Layout')

    emit('SCR-09-visibility-meeting-discard',
         p_visibility('General meeting', 'meeting', 'everyone', 'executives', switch_on=True, lines=MEETING_LINES_ON,
                      discard=True), 'SCR-09',
         'Meeting, unsaved choice: Cancel pressed, action sheet Discard Changes / Keep Editing', '3 rule 11')
    emit('SCR-09-visibility-meeting-saving',
         p_visibility('General meeting', 'meeting', 'everyone', 'executives', switch_on=True, lines=MEETING_LINES_ON,
                      saving=True), 'SCR-09', 'Meeting, saving: spinner in place of Save', '8 SCR-09 States')
    emit('SCR-09-visibility-meeting-error',
         p_visibility('General meeting', 'meeting', 'everyone', 'executives', switch_on=True, lines=MEETING_LINES_ON,
                      red='Nothing was changed.'), 'SCR-09',
         'Meeting, save failed: red line "Nothing was changed." with Dismiss, sheet stays open', '8 SCR-09 States; 3 rule 10')

    # SCR-10
    emit('SCR-10-assign-steady', p_assign('Book the venue', ['alex']), 'SCR-10',
         'Book the venue: Alex assigned (Assigned group), others listed; Save disabled', '8 SCR-10')
    emit('SCR-10-assign-editing', p_assign('Book the venue', ['alex'], ticked=['jordan']), 'SCR-10',
         'Editing: Jordan ticked but the row stays in Others until Save; Save enabled', '8 SCR-10 Layout')
    emit('SCR-10-assign-executives-only-task', p_assign('Review sponsor contracts', ['alex'], execonly=True), 'SCR-10',
         'Executives-only task: ordinary members disabled with "Can\'t hold an executives-only task"', '8 SCR-10 Layout; 3 rule 12')
    emit('SCR-10-assign-none-assigned', p_assign('Order T-shirts', []), 'SCR-10',
         'Nobody assigned yet (all people under Others)', '8 SCR-10')
    emit('SCR-10-assign-done-task', p_assign('Send the follow-up email', ['sam'], ticked=['jordan']), 'SCR-10',
         'A Done task can be assigned: every row enabled, Jordan ticked, Save enabled', '8 SCR-10 Layout',
         'E-DA only says a Done task can be assigned, so nothing is disabled.')
    emit('SCR-10-assign-saving', p_assign('Book the venue', ['alex'], ticked=['jordan'], saving=True), 'SCR-10',
         'Saving: spinner in place of Save', '8 SCR-10 States')
    emit('SCR-10-assign-error', p_assign('Book the venue', ['alex'], ticked=['jordan'], red="Couldn't save changes."), 'SCR-10',
         'Save failed: red line "Couldn\'t save changes." with Dismiss, sheet stays open', '8 SCR-10 States')
    emit('SCR-10-assign-discard', p_assign('Book the venue', ['alex'], ticked=['jordan'], discard=True), 'SCR-10',
         'Unsaved change: Cancel pressed, action sheet Discard Changes / Keep Editing', '3 rule 11')

    # SCR-11
    emit('SCR-11-ask-empty', p_ask(examples=True), 'SCR-11',
         'Empty: centered line, "Try asking" heading with two example rows, input bar', '8 SCR-11 Layout; 5.3 Ask')
    emit('SCR-11-ask-example-filled', p_ask(examples=True, field_text='Who is booking the venue?', ask_enabled=True), 'SCR-11',
         'An example tapped: the field is filled, Ask enabled, nothing sent yet', '8 SCR-11 Actions')
    emit('SCR-11-ask-keyboard', p_ask([ask_card(VENUE[0], 'answered', VENUE[1], VENUE[2])],
                                      field_text='Who is ordering the T-shirts?', ask_enabled=True, keyboard=True,
                                      prefer_end=True), 'SCR-11',
         'Keyboard open: input bar directly above the keyboard, tab bar behind it', '8 SCR-11 Layout')
    emit('SCR-11-ask-working', p_ask([ask_card(VENUE[0], 'working')]), 'SCR-11',
         'Working: question with "Looking through your meetings and tasks…", Ask disabled', '8 SCR-11 States')
    emit('SCR-11-ask-error', p_ask([ask_card(VENUE[0], 'error')]), 'SCR-11',
         'Error: "Couldn\'t get an answer." with Try again on the card', '8 SCR-11 States; 3 rule 8')
    emit('SCR-11-ask-answered-venue', p_ask([ask_card(VENUE[0], 'answered', VENUE[1], VENUE[2])]), 'SCR-11',
         'Answered with two sources ("Book the venue · Oct 14" and "· Oct 7", then the passage start)',
         '8 SCR-11 States; 5.3 Ask')
    with large_text():
        emit('SCR-11-ask-answered-venue-large-text', p_ask([ask_card(VENUE[0], 'answered', VENUE[1], VENUE[2])]), 'SCR-11',
             'Answered with two sources at an accessibility text size (about 1.5 times larger)', '3 rules 5, 15; 8 SCR-11')
    emit('SCR-11-ask-answered-shirt', p_ask([ask_card(SHIRT[0], 'answered', SHIRT[1], SHIRT[2])]), 'SCR-11',
         'Answered with one source (Order T-shirts)', '5.3 Ask')
    emit('SCR-11-ask-answered-sponsor-executive', p_ask([ask_card(SPONSOR[0], 'answered', SPONSOR[1], SPONSOR[2])]), 'SCR-11',
         'Answered for an executive: sponsor contracts, one source', '5.3 Ask; 8 SCR-11 Roles')
    emit('SCR-11-ask-answered-decided', p_ask([ask_card(DECIDE[0], 'answered', DECIDE[1], DECIDE[2])]), 'SCR-11',
         'Answered for a question containing "decid", one source (Book the venue · Oct 7)', '5.3 Ask')
    emit('SCR-11-ask-not-enough-information', p_ask([ask_card(BUDGET_Q, 'none', NOINFO)]), 'SCR-11',
         'Not enough information, no sources (example question about the budget)', '8 SCR-11 States')
    emit('SCR-11-ask-not-enough-information-sponsor-member', p_ask([ask_card(SPONSOR[0], 'none', NOINFO)]), 'SCR-11',
         'Not enough information for a member asking about sponsor contracts (no sign anything was left out)',
         '5.3 Ask; 8 SCR-11 Roles; 3 rule 13')
    emit('SCR-11-ask-thread', p_ask([ask_card(BUDGET_Q, 'none', NOINFO),
                                     ask_card(VENUE[0], 'answered', VENUE[1], VENUE[2])], prefer_end=True), 'SCR-11',
         'Thread of two questions, newest at the bottom', '8 SCR-11 Layout')
    emit('SCR-11-ask-stretch-answered',
         p_ask([ask_card(VENUE[0], 'answered', VENUE[1], VENUE[2], right_now=[RIGHT_VENUE])], stretch=True), 'SCR-11',
         'Stretch: Conversations and Start over, "Ask a follow-up", one Right now line, no gray follow-up note',
         '7 Flow 9; 8 SCR-11 (Stretch)', 'Stretch only.')
    emit('SCR-11-ask-stretch-thread',
         p_ask([ask_card(VENUE[0], 'answered', VENUE[1], VENUE[2], right_now=[RIGHT_VENUE]),
                ask_card(DECIDE[0], 'answered', DECIDE[1], DECIDE[2], right_now=[RIGHT_VENUE])], stretch=True,
               prefer_end=True), 'SCR-11',
         'Stretch: follow-up thread, "Ask a follow-up" field, Start over and Conversations, no baseline footnote',
         '7 Flow 9; 8 SCR-11 (Stretch)', 'Stretch only.')
    emit('SCR-11-ask-stretch-right-now-three',
         p_ask([ask_card('What are Alex and Jordan working on?', 'answered',
                         'Alex is booking the venue and reviewing the sponsor contracts. Jordan is ordering the T-shirts.',
                         [('Book the venue', 'Oct 14', 'Alex will book the venue now that…'),
                          ('Order T-shirts', 'Oct 7', 'Jordan will order T-shirts once…'),
                          ('Review sponsor contracts', 'Oct 14', 'Alex will review the sponsor contracts…')],
                         right_now=[RIGHT_VENUE, RIGHT_SHIRTS, RIGHT_SPONSOR])],
               stretch=True, prefer_end=True), 'SCR-11',
         'Stretch: an answer with three Right now lines (one per cited task, Footnote size)', '8 SCR-11 States (Stretch)',
         'Stretch only; the question and answer text are illustrative because the scripted answers cite one task.')

    # Show every distinct task used by the answer, including entries beyond three.
    all_sources = [('Book the venue', 'Oct 14', 'Alex will book the venue now that…'),
                   ('Order T-shirts', 'Oct 7', 'Jordan will order T-shirts once…'),
                   ('Confirm the AV rental', 'Oct 7', 'Sam will confirm the AV rental…'),
                   ('Review sponsor contracts', 'Oct 14', 'Alex will review the sponsor contracts…'),
                   ('Send the follow-up email', 'Oct 7', 'Sam sent the follow-up email…')]
    all_current = [RIGHT_VENUE, RIGHT_SHIRTS, RIGHT_AV, RIGHT_SPONSOR, RIGHT_EMAIL]
    for count, label in ((4, 'four'), (5, 'five')):
        answer = 'Venue booking is In progress. T-shirts, AV rental and sponsor contracts are Open.'
        if count == 5:
            answer += ' The follow-up email is Done.'
        emit('SCR-11-ask-stretch-right-now-' + label,
             p_ask([ask_card('What is the current status of these tasks?', 'answered', answer,
                             all_sources[:count], right_now=all_current[:count])], stretch=True),
             'SCR-11', 'Stretch: all %s current task entries displayed; no three-entry cap' % label,
             '8 SCR-11 States (Stretch)',
             'Illustrative search result; one current entry per distinct task, not a task-count default.')

    # SCR-12
    emit('SCR-12-source-venue-oct14-executive', p_source('venue', 'Oct 14', P14, True, 'weekly'), 'SCR-12',
         'Source Book the venue, recorded Oct 14, executive: origin row tappable', '8 SCR-12; 5.2 Passages')
    emit('SCR-12-source-venue-oct14-member', p_source('venue', 'Oct 14', P14, False, 'weekly'), 'SCR-12',
         'Source Book the venue, recorded Oct 14, member: origin reads "Update on Oct 14", primary color, no chevron',
         '8 SCR-12 Roles; 3 rule 13')
    emit('SCR-12-source-venue-oct7', p_source('venue', 'Oct 7', P7, False, 'general'), 'SCR-12',
         'Source Book the venue, recorded Oct 7: origin General meeting is visible to everyone', '8 SCR-12; 5.2')
    emit('SCR-12-source-tshirts-oct7',
         p_source('tshirts', 'Oct 7', 'Jordan will order T-shirts once the budget is confirmed.', False, 'general'), 'SCR-12',
         'Source Order T-shirts, recorded Oct 7', '5.2 Passages')
    emit('SCR-12-source-sponsor-oct14-executive',
         p_source('sponsor', 'Oct 14', 'Alex will review the sponsor contracts and report back by Nov 4.', True, 'weekly'),
         'SCR-12', 'Source Review sponsor contracts, recorded Oct 14, executive', '5.2 Passages')
    emit('SCR-12-source-loading', p_source_state('loading'), 'SCR-12', 'Loading: centered spinner', '3 rule 8')
    emit('SCR-12-source-error', p_source_state('error'), 'SCR-12', 'Error: "Couldn\'t load this." with Try again', '3 rule 8')
    emit('SCR-12-source-long-passage', p_source('venue', 'Oct 14', LONG, True, 'weekly', long_passage=True), 'SCR-12',
         'A longer passage: six lines, then Show more', '8 SCR-12 Layout',
         'The passage text is illustrative; the demo passages are short.')

    # SCR-13
    emit('SCR-13-org-leader', p_org('alex', mt=2), 'SCR-13',
         'Leader (Alex), Zoom connected, no banner; Demo only section with switches (off)', '8 SCR-13; 5.1')
    emit('SCR-13-org-leader-banner', p_org('alex', zoom='Needs reconnecting', banner=True, mt=2), 'SCR-13',
         'Leader with the banner and the Zoom connection row showing the orange warning symbol', '8 SCR-13; 3 rule 14')
    emit('SCR-13-org-executive', p_org('sam', mt=2), 'SCR-13', 'Executive, not the leader (Sam), no banner', '8 SCR-13')
    emit('SCR-13-org-member', p_org('jordan', mt=1), 'SCR-13', 'Member (Jordan), no banner (all rows shown)', '8 SCR-13 Roles')
    emit('SCR-13-org-member-banner', p_org('jordan', zoom='Needs reconnecting', banner=True, mt=1), 'SCR-13',
         'Member with the banner', '8 SCR-13; 7 Flow 1')
    emit('SCR-13-org-not-connected', p_org('alex', zoom='Not connected', mt=2), 'SCR-13',
         'Leader after Zoom link state was set to Not connected: row value Not connected with warning symbol, no banner',
         '5.1 Zoom link state; 8 SCR-13')
    emit('SCR-13-org-registered-line', p_org('alex', registered=True, mt=2), 'SCR-13',
         'Leader after registering a meeting from this tab: plain, non-tappable line "Registered. It is in your Meetings list." at the top (no symbol, no divider)',
         '3 rule 10; 7 Flow 2')
    emit('SCR-13-org-stretch-leave-member', p_org('jordan', leave='member', mt=1), 'SCR-13',
         'Stretch: member with the red Leave Demo Student Club row above Demo only', '7 Flow 8 (Stretch); 8 SCR-13',
         'Stretch only.')
    emit('SCR-13-org-stretch-leave-leader', p_org('alex', leave='leader', mt=2), 'SCR-13',
         'Stretch: leader with Leave in gray and "Transfer leadership first, in People"', '3 rule 12; 8 SCR-13 (Stretch)',
         'Stretch only.')
    emit('SCR-13-org-loading', p_org(state='loading'), 'SCR-13', 'Loading: centered spinner', '8 SCR-13 States')
    emit('SCR-13-org-error', p_org(state='error'), 'SCR-13', 'Error: "Couldn\'t load this." with Try again', '3 rule 8')
    emit('SCR-13-zoom-link-state-list', p_zoom_state_list(), 'SCR-13',
         'Demo only: the Zoom link state list (Connected / Needs reconnecting / Not connected), Connected selected',
         '5.1 Zoom link state', 'Demo control without its own screen id in E-DA; filed under SCR-13.')
    emit('SCR-13-reset-alert',
         alert_over(p_org('alex', mt=2), 'Restore the demo data?', '', [('Cancel', BLUE, 400), ('Restore', RED, 700)]), 'SCR-13',
         'Demo only: alert "Restore the demo data?" with Restore (red, bold) and Cancel (blue)', '5.1 Reset demo data; 8 SCR-13 Actions')

    # SCR-14
    emit('SCR-14-people-leader', p_people('alex', {'sam', 'jordan', 'priya'}), 'SCR-14',
         'Leader (Alex): Manage on every other person; own row shows (You)', '8 SCR-14 table')
    emit('SCR-14-people-executive', p_people('sam', set()), 'SCR-14',
         'Executive, not the leader (Sam): no Manage rows (baseline)', '8 SCR-14 table')
    emit('SCR-14-people-member', p_people('jordan', set()), 'SCR-14',
         'Member (Jordan): read-only list, no Manage', '8 SCR-14 Roles')
    emit('SCR-14-people-leader-jordan-executive',
         p_people('alex', {'sam', 'jordan', 'priya'}, roles=dict(alex='Leader', sam='Executive', jordan='Executive', priya='Member')),
         'SCR-14', 'Leader after saving Jordan Lee as Executive: Jordan now under Executives', '7 Flow 8; 8 SCR-15')
    emit('SCR-14-people-stretch-executive', p_people('sam', {'jordan', 'priya'}), 'SCR-14',
         'Stretch: executive (Sam) sees Manage on ordinary members', '8 SCR-14 table (Stretch)', 'Stretch only.')
    emit('SCR-14-people-stretch-after-transfer',
         p_people('alex', {'priya'}, roles=dict(alex='Executive', sam='Executive', jordan='Leader', priya='Member')),
         'SCR-14', 'Stretch: after leadership moved to Jordan Lee; former leader (viewer) under Executives',
         '8 SCR-15 States (Stretch)', 'Stretch only.')
    emit('SCR-14-people-stretch-after-remove',
         p_people('alex', {'sam', 'priya'}, roles=dict(alex='Leader', sam='Executive', priya='Member')), 'SCR-14',
         'Stretch: after Jordan Lee was removed from the organization (no longer listed)', '8 SCR-15 Actions (Stretch)',
         'Stretch only.')
    emit('SCR-14-people-loading', loading_page(dict(kind='inline', title='People', back='Organization'), 3), 'SCR-14',
         'Loading: centered spinner', '3 rule 8')
    emit('SCR-14-people-error', p_people('alex', set(), state='error'), 'SCR-14',
         'Error: "Couldn\'t load this." with Try again', '3 rule 8')

    # SCR-15
    emit('SCR-15-person-leader-unchanged', p_person('Jordan Lee', 'Jordan', 'Member'), 'SCR-15',
         'Leader viewing Jordan Lee (Member): Role control, Save disabled', '8 SCR-15')
    emit('SCR-15-person-leader-to-executive', p_person('Jordan Lee', 'Jordan', 'Member', 'Executive'), 'SCR-15',
         'Role changed to Executive: consequence line, Save enabled', '8 SCR-15; 3 rule 10')
    emit('SCR-15-person-leader-to-member', p_person('Sam Rivera', 'Sam', 'Executive', 'Member'), 'SCR-15',
         'Sam Rivera changed from Executive to Member: consequence line, Save enabled', '8 SCR-15; 3 rule 10')
    emit('SCR-15-person-saving', p_person('Jordan Lee', 'Jordan', 'Member', 'Executive', saving=True), 'SCR-15',
         'Saving: spinner in place of Save', '8 SCR-15 States')
    emit('SCR-15-person-error', p_person('Jordan Lee', 'Jordan', 'Member', 'Executive', red='Nothing was changed.'), 'SCR-15',
         'Save failed: red line "Nothing was changed." with Dismiss', '8 SCR-15 States')
    emit('SCR-15-person-discard', p_person('Jordan Lee', 'Jordan', 'Member', 'Executive', discard=True), 'SCR-15',
         'Unsaved role change: Cancel pressed, action sheet Discard Changes / Keep Editing', '3 rule 11')
    emit('SCR-15-person-stretch-member', p_person('Jordan Lee', 'Jordan', 'Member', stretch=True), 'SCR-15',
         'Stretch: leader viewing an ordinary member: red Transfer leadership and Remove from organization rows',
         '8 SCR-15 (Stretch)', 'Stretch only.')
    emit('SCR-15-person-stretch-executive', p_person('Sam Rivera', 'Sam', 'Executive', stretch=True), 'SCR-15',
         'Stretch: leader viewing an executive: red Transfer leadership row, Remove from organization disabled (gray) with "Set the role to Member and save first."', '8 SCR-15 (Stretch)', 'Stretch only.')
    emit('SCR-15-person-stretch-remove-only', p_person('Jordan Lee', 'Jordan', 'Member', exec_view=True), 'SCR-15',
         'Stretch: non-leader executive viewing an ordinary member: Done, role row, red Remove from organization',
         '8 SCR-15 (Stretch)', 'Stretch only.')
    emit('SCR-15-alert-transfer',
         alert_over(p_person('Jordan Lee', 'Jordan', 'Member', stretch=True), 'Transfer leadership to Jordan Lee?',
                    'Jordan becomes the leader and an executive, and you stay an executive. Only the new leader can hand it back.',
                    [('Cancel', BLUE, 400), ('Transfer', RED, 600)]), 'SCR-15',
         'Stretch: alert "Transfer leadership to Jordan Lee?" with Transfer (red) and Cancel', '8 SCR-15 Actions (Stretch)',
         'Stretch only.')
    emit('SCR-15-alert-remove',
         alert_over(p_person('Jordan Lee', 'Jordan', 'Member', stretch=True), 'Remove Jordan Lee?',
                    'Jordan loses access to Demo Student Club and is removed from its tasks.',
                    [('Cancel', BLUE, 400), ('Remove', RED, 600)]), 'SCR-15',
         'Stretch: alert "Remove Jordan Lee?" with Remove (red) and Cancel', '8 SCR-15 Actions (Stretch)', 'Stretch only.')

    # SCR-16
    emit('SCR-16-zoom-loading', loading_page(dict(kind='inline', title='Zoom connection', back='Meetings'), 0), 'SCR-16',
         'Loading: centered spinner', '3 rule 8')
    emit('SCR-16-zoom-error', error_page(dict(kind='inline', title='Zoom connection', back='Meetings'), 0), 'SCR-16',
         'Error: "Couldn\'t load this." with Try again', '3 rule 8')
    emit('SCR-16-zoom-connected', p_zoom('connected'), 'SCR-16',
         'Connected as Alex Kim, with Reconnect Zoom as a secondary action row (pushed from the Meetings tab)', '8 SCR-16')
    emit('SCR-16-zoom-needs-reconnecting', p_zoom('needs'), 'SCR-16',
         'Needs reconnecting, with the Reconnect Zoom button', '8 SCR-16; 7 Flow 1')
    emit('SCR-16-zoom-not-connected', p_zoom('not'), 'SCR-16', 'Not connected, with the Connect Zoom button', '8 SCR-16')
    emit('SCR-16-zoom-waiting', p_zoom('needs', waiting=True), 'SCR-16',
         'Waiting for Zoom: spinner in place of the button', '8 SCR-16 States')
    emit('SCR-16-zoom-reconnected-waiting-meetings', p_zoom('connected', name='Jordan Lee', waiting_note=True), 'SCR-16',
         'Success after reconnecting (Jordan): Connected as, plus "Meetings that were waiting on this will be tried again."',
         '8 SCR-16 States; 7 Flow 1')
    emit('SCR-16-zoom-cancelled', p_zoom('not', red='Zoom was not connected.'), 'SCR-16',
         'Cancelled while not connected: red line "Zoom was not connected." with Dismiss, status unchanged', '8 SCR-16 States')
    emit('SCR-16-zoom-cancelled-reconnect', p_zoom('needs', red='Zoom was not reconnected.'), 'SCR-16',
         'Cancelled while reconnecting: red line "Zoom was not reconnected." with Dismiss', '8 SCR-16 States')
    emit('SCR-16-zoom-failed', p_zoom('needs', red='Zoom did not confirm.'), 'SCR-16',
         'Failed: red line "Zoom did not confirm." with Dismiss, status unchanged', '8 SCR-16 States')
    emit('SCR-16-zoom-in-register-sheet', p_zoom('not', in_sheet=True), 'SCR-16',
         'Not connected, pushed inside the Register a meeting sheet (sheet navigation)', '3 rule 2; 8 SCR-03 States; 8 SCR-16')
    emit('SCR-16-zoom-from-organization', p_zoom('needs', back='Organization', sel=3), 'SCR-16',
         'Needs reconnecting, pushed from the Organization tab (Back label and selected tab differ)', '3 rule 2; 8 SCR-16')

    # SCR-17 .. SCR-20
    emit('SCR-17-not-found', p_notfound('Meetings', 0), 'SCR-17',
         'Not found, reached from the Meetings list (same screen for gone and for not allowed)', '8 SCR-17; 3 rule 13')
    emit('SCR-17-not-found-from-task', p_notfound('Task', 1), 'SCR-17',
         'Not found, reached from a task (only the Back label and tab differ)', '8 SCR-17; 3 rule 13')
    emit('SCR-17-not-found-from-source', p_notfound('Source', 2), 'SCR-17',
         'Not found, reached from a source (only the Back label and tab differ)', '8 SCR-17; 3 rule 13')
    emit('SCR-18-gate', p_gate(), 'SCR-18', 'Connect Zoom gate, default', '8 SCR-18; 7 Flow 1')
    emit('SCR-18-gate-waiting', p_gate(waiting=True), 'SCR-18', 'Connect Zoom gate, waiting for Zoom: spinner in place of the button',
         '8 SCR-18 States')
    emit('SCR-18-gate-cancelled', p_gate('Zoom was not connected.'), 'SCR-18',
         'Connect Zoom gate after Cancel: red line "Zoom was not connected." with Dismiss', '8 SCR-18 States')
    emit('SCR-19-conversations-list',
         p_conversations([('Who is booking the venue?', 'Oct 16'), (BUDGET_Q, 'Oct 16')]), 'SCR-19',
         'Stretch: saved conversations, newest first, Done at top right', '8 SCR-19 (Stretch)', 'Stretch only.')
    emit('SCR-19-conversations-swipe-delete',
         p_conversations([('Who is booking the venue?', 'Oct 16'), (BUDGET_Q, 'Oct 16')], swipe=0), 'SCR-19',
         'Stretch: the first row swiped to reveal Delete (red)', '8 SCR-19 (Stretch)', 'Stretch only.')
    emit('SCR-19-conversations-loading', p_conversations(state='loading'), 'SCR-19',
         'Stretch: loading, centered spinner', '3 rule 8', 'Stretch only.')
    emit('SCR-19-conversations-error', p_conversations(state='error'), 'SCR-19',
         'Stretch: error, "Couldn\'t load this." with Try again', '3 rule 8', 'Stretch only.')
    emit('SCR-19-conversations-empty', p_conversations([]), 'SCR-19', 'Stretch: empty, "No saved conversations."',
         '8 SCR-19 States (Stretch)', 'Stretch only.')
    emit('SCR-20-zoom-signin', p_zoom_signin(), 'SCR-20', 'Zoom sign-in stand-in sheet: Allow and Cancel', '8 SCR-20')
    emit('SCR-20-zoom-signin-over-register', p_zoom_signin(over_register=True), 'SCR-20',
         'Stand-in sheet opened over the Register a meeting sheet (lower sheet edge visible)', '8 SCR-20 Layout')


    build_study_fixtures()


def build_study_fixtures():
    """Standalone data states required by the finalized task library."""
    emit('SCR-05-details-ready-general-nonregistrant', p_details_page('general', 'ready', diagnostics=False),
         'SCR-05', 'Sam or Jordan: shared General report, 4 created, 2 left out, no diagnostic Not applied row', '8 SCR-05 Roles; E-TA V-29')
    saved = dict(MT['general']), dict(SUMMARY['general']), FROM['general']
    for date, decision in [('Oct 7', 'Hold an open house on October 20'), ('Oct 14', 'Recruit volunteers for the open house')]:
        MT['general'].update(title='Committee review', date=date)
        SUMMARY['general'] = dict(topics=['Open house'], decisions=[decision], people=['Alex Kim'])
        FROM['general'] = []
        emit('SCR-04-committee-review-' + date.replace(' ', '-').lower(), p_meeting('general', 'ready', True),
             'SCR-04', 'Recurring Committee review occurrence: ' + date, '8 SCR-02; E-TA T-109/110')
    MT['general'].update(title='Planning update', date='Oct 16')
    SUMMARY['general'] = dict(topics=['Fundraiser'], decisions=['Keep the existing fundraiser plan; no new work assigned'], people=[])
    for role, executive in [('executive', True), ('member', False)]:
        emit('SCR-04-planning-update-no-tasks-' + role, p_meeting('general', 'ready', executive),
             'SCR-04', 'Genuinely task-free Ready meeting, ' + role, '8 SCR-04; E-TA T-111')
    blocks = p_details('general', 'processing', diagnostics=False)
    blocks[1:] = [kv_row('Transcript', 'Stored'), kv_row('Summary', 'Done'), kv_row('Tasks found', '0 created, 0 changed', status='neutral'), kv_row('Registered by', 'Alex Kim', status='plain')]
    emit('SCR-05-planning-update-no-tasks', dict(nav=dict(kind='inline', title='Processing details', back='Meeting'), tab=tabs(0), blocks=blocks),
         'SCR-05', 'Genuine zero-output report: no omissions, no processing errors', '8 SCR-05; E-TA T-111')
    MT['general'], SUMMARY['general'], FROM['general'] = saved
    blocks = [heading('Meetings')]
    for date in ['Oct 14', 'Oct 7']:
        blocks.append(row([[T('Committee review', 17, 600, INK)], mstatus_segs('ready'), [T(date + ', 6:00 PM', 13, 400, SEC)]], chev='right', label='committee-' + date))
    emit('SCR-02-committee-review-occurrences', dict(nav=dict(kind='large', title='Meetings'), tab=tabs(0), blocks=blocks[1:]),
         'SCR-02', 'Two recurring occurrences, one series, distinct dated rows', '8 SCR-02; E-TA T-109/110')
    old = TK['venue']['due']
    old_origins = TK['venue']['origins']
    TK['venue']['due'] = 'Oct 25'
    MT['current'] = dict(title='General meeting', date='Oct 16', time='6:00 PM', execonly=False, by='alex')
    TK['venue']['origins'] = [('current', 'Oct 16'), *old_origins]
    emit('SCR-07-venue-current-oct25', p_task('venue', True), 'SCR-07', 'Stretch fixture: current due Oct 25; older source says Oct 23', 'E-TA V-26')
    emit('SCR-08-venue-current-oct25', p_history('venue', [hist_entry('Due: Oct 23 → Oct 25', 'General meeting · Oct 16', True), hist_entry('State: Open → In progress; Overview updated', 'Weekly exec meeting · Oct 14'), hist_entry('Created: Open · Due: Oct 23 · People: Alex', 'General meeting · Oct 7')]),
         'SCR-08', 'Stretch V-26: current Oct 25 deadline and dated change', 'E-TA V-26')
    TK['venue']['due'] = old
    TK['venue']['origins'] = old_origins
    del MT['current']
    emit('SCR-11-right-now-current-oct25', p_ask([ask_card('When is the venue due?', 'answered', 'The October 7 record gives October 23.', [('Book the venue', 'Oct 7', 'Alex agreed to look into booking…')], ['Right now: Book the venue is In progress, due Oct 25, Alex'])], stretch=True),
         'SCR-11', 'Stretch V-26: historical answer Oct 23 and current entry Oct 25', 'E-TA V-26')
    names = ['Casey Morgan', 'Drew Chen', 'Emery Patel', 'Harper Singh', 'Jules Martin', 'Jordan Patel']
    for i, name in enumerate(names):
        USERS['extra' + str(i)] = dict(name=name, first=name.split()[0], role='Member')
        ROLE_LABEL['extra' + str(i)] = 'Member'
    for suffix, selected in [('empty', ()), ('selected', ('jordan',))]:
        emit('SCR-10-assign-ten-people-' + suffix, p_assign('Book the venue', ['alex'], ticked=selected),
             'SCR-10', 'Ten-person assignment fixture, search available, Jordan Lee and Jordan Patel; ' + suffix, '8 SCR-10; E-TA V-23')
    for i in range(len(names)):
        del USERS['extra' + str(i)]
        del ROLE_LABEL['extra' + str(i)]
    for title in ['Club review', 'Fall planning']:
        emit('SCR-03-register-' + title.replace(' ', '-').lower(), p_register('executive', number='987 654 321', title=title),
             'SCR-03', 'Prepared registration title ' + title + ', Everyone selected', '8 SCR-03; E-TA T-010/084')
    with large_text():
        emit('SCR-03-register-error-large-text', p_register('executive', number='111 111 111', error="Zoom doesn't know this meeting for your account."),
             'SCR-03', 'Consistent 1.5× registration error form; system keyboard excluded', '3 rule 5; E-TA V-24')
        page = p_person('Jordan Lee', 'Jordan', 'Member', stretch=True)
        emit('SCR-15-transfer-alert-large-text', alert_over(page, 'Transfer leadership to Jordan Lee?', 'Jordan becomes the leader and an executive, and you stay an executive. Only the new leader can hand it back.', [('Cancel', BLUE, 400), ('Transfer', RED, 600)]),
             'SCR-15', 'Stretch: consistent 1.5× transfer alert', '3 rule 5; E-TA V-25')


INTRO = """# Exhibit E-DB: Screen Mockups for Usability Testing (index)

**Source:** E-DA version 11, including confirmed audience and all-entry display policies. **Files:** %(n)d SVG files in `docs/ux/screens/svg/`, one per screen state, iPhone portrait 390 by 844 points; PNG previews of every file are in `docs/ux/screens/png/`; everything is produced by `docs/ux/screens/gen_screens.py`.

**Policy update, October 13, 2026:** E-DA version 11 confirms task audience inheritance, Everyone as the registration default with audience chosen during registration, shared processing reports and registrant-only diagnostics. Non-registrant Problem/recovery/report images omit processing error reasons and diagnostic Not applied entries; permitted outcomes and recovery controls remain visible. Separate General-meeting report states show registrant and non-registrant access. The enrichment display decision is confirmed: show one Right now entry for every distinct task used by the answer. The three-, four- and five-task examples illustrate search outcomes, not defaults or display limits.

**Conventions.** Each file is a standalone, minimal, low-fidelity screen with no arrows, callouts or annotations. Tab roots use a large title; pushed screens use a short inline title that names the kind of screen ("Meeting", "Task", "Source", "History", "People", "Processing details", "Zoom connection") with the item's full name as the first line of content, and a short Back label naming the screen or tab it came from (it falls back to "Back" when the full label would crowd the centered title). Sheets show a grabber, Cancel at top left and the confirming action at top right (plain secondary-label text when disabled) over a dimmed strip of the screen behind; the Register form is an inset grouped form with the label at the left of each row. Blue is used only on tappable things, red only for problems, overdue and destructive actions (plus the Meetings tab badge, which counts Problem meetings), and orange only for the banner fill and the warning symbol. The Tasks tab badge is dark gray because E-DA allows red only for those three meanings; switches are green when on (system color). Empty, error and Not found states share one pattern: a centered symbol, one sentence and, where it helps, one blue button. Rows that push show a right chevron; rows that expand in place show a down chevron that turns up when open. Symbols are simple line stand-ins for the SF Symbols named in E-DA rule 14; in SCR-05, "Not applied" and the zero-count "Tasks found" row use a neutral gray circle with a dash as a stand-in, because E-DA names symbols only for good, failed and waiting rows, and "Registered by" has no symbol. Rows are at least 60 points tall and every app-owned tappable control is at least 44 by 44 points (toggle switches are drawn 72 by 44 points; segmented controls are drawn 44 points tall; the Ask button is a 64 by 44 pill at the default text size and grows with its label). The system keyboard retains its standard layout and is outside this sizing requirement; text wraps instead of truncating, and tag text is in the primary label color. A full-width pink line under the navigation bar is the failure line with its Dismiss button; a disabled button keeps secondary-label text with a thin outline. A screen that is longer than the phone is drawn in full and the viewport clips it at the tab bar; a thin scroll indicator sits at the right edge and a second file with the suffix `-scrolled` shows the same screen scrolled to its end, with content running up under a navigation bar that is a 92 percent white fill with a hairline. Ask threads are shown scrolled so the newest card is visible. The four core screen families (Tasks, a Ready meeting, a task and an answered question), plus registration/error forms and transfer alerts, are also drawn with all app text consistently enlarged to 1.5 times its default size, including navigation titles, tab labels, input text and button labels; the system status bar and keyboard retain their standard sizes. Rows and input fields grow and wrap to fit the enlarged text. Dates show month and day only, "today" is Oct 16, and meetings whose time E-DA does not give are shown at 6:00 PM, the General meeting's time. States marked Stretch are not part of the baseline build. Interactions are not described here; E-DA does that.
"""


def write_index():
    figma_path = os.path.join(os.path.dirname(HERE), 'figma.json')
    figma_meta = {}
    if os.path.isfile(figma_path):
        with open(figma_path, encoding='utf-8') as fh:
            figma_meta = json.load(fh)
    figma_frames = figma_meta.get('frames', {}) if figma_meta.get('status') == 'ready' else {}
    intro = INTRO % dict(n=len(REG))
    if figma_frames:
        figma_note = ('**Figma mockups:** [Editable design file](' + figma_meta['fileUrl'] +
                      ') · [Single-screen presentation](' + figma_meta['prototypeUrl'] +
                      '). All ' + str(figma_meta['frameCount']) + ' states are separate 390×844 frames with ' +
                      format(figma_meta['textLayers'], ',') + ' editable text layers and vector shapes; '
                      'no complete-screen raster images are used in Figma. Inter is the Figma font fallback because SF Pro '
                      'is unavailable to its renderer; the defined sizes, weights, 1.5× enlargement and system-keyboard '
                      'exclusion are preserved. The app specification still calls for the iOS system font. The design '
                      'and direct presentation links are viewable without sign-in, including by eecsreactive@umich.edu; '
                      'no individual email invitation was added. Use the presentation links below for participants, '
                      'never the multi-screen editor canvas.\n\n')
        intro = intro.replace('**Policy update', figma_note + '**Policy update', 1)
    lines = [intro, '| File | Screen | State or role | E-DA section |' + (' Figma presentation |' if figma_frames else '') + '\n',
             '| --- | --- | --- | --- |' + (' --- |' if figma_frames else '') + '\n']
    for r in sorted(REG, key=lambda r: r['file'][:-4]):
        st = r['state'].replace('|', '/')
        if r['note'] and r['note'] != 'Stretch only.':
            st += ' (' + r['note'].rstrip('.') + ')'
        line = '| `%s` | %s | %s | %s |' % (r['file'], r['scr'], st, '§' + r['sec'].replace('; ', '; §'))
        if figma_frames:
            node = figma_frames.get(r['file'])
            url = ('https://www.figma.com/proto/' + figma_meta['fileKey'] + '/Ingenious-Meetings?node-id=' +
                   node.replace(':', '-') + '&starting-point-node-id=' + quote(node, safe='') +
                   '&scaling=scale-down&hide-ui=1') if node else None
            line += ' [Present one screen](' + url + ') |' if url else ' Not yet synced to Figma |'
        lines.append(line + '\n')
    os.makedirs(os.path.dirname(INDEX_MD), exist_ok=True)
    with open(INDEX_MD, 'w', encoding='utf-8') as fh:
        fh.write(''.join(lines))


if __name__ == '__main__':
    os.makedirs(SVG_DIR, exist_ok=True)
    build_all()            # files are overwritten in place
    write_index()
    keep = set(r['file'] for r in REG)
    for old_file in os.listdir(SVG_DIR):          # drop SVGs left over from earlier versions of the generator
        if old_file.startswith('SCR-') and old_file.endswith('.svg') and old_file not in keep:
            os.remove(os.path.join(SVG_DIR, old_file))
    print('files:', len(REG))
    if PROBLEMS:
        print('PROBLEMS:')
        for p in PROBLEMS:
            print('  ', p)

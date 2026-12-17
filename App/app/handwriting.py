"""Core engine: turns text into an image of YOUR handwriting."""
import collections
import json
import os
import random

import cv2
import numpy as np

if __package__:
    from .selection import sel
else:
    from selection import sel

BASE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(BASE, "lib")

TARGET_XH = 24.0
INK = np.array([38, 36, 100], np.float32)          # navy (RGB)
PAGE_W, PAGE_H, PITCH = 1720, 2470, 56

_words_meta = json.load(open(os.path.join(LIB, "words.json")))
_glyph_meta = json.load(open(os.path.join(LIB, "glyphs.json")))
_cache = {}


def _strict(g):
    r, w, ch = g["h"] / g["pxh"], g["w"] / g["pxh"], g["ch"]
    if ch in "acenorsuvz": return 0.6 <= r <= 1.5 and w <= 1.7
    if ch in "mwx": return 0.6 <= r <= 1.5 and w <= 2.8
    if ch in "bdfhklt": return 1.3 <= r <= 3.0 and w <= 2.0
    if ch == "th": return 1.3 <= r <= 3.0 and w <= 2.8
    if ch in "gjpqy": return 1.3 <= r <= 3.2 and w <= 2.0
    if ch == "i": return 0.9 <= r <= 2.2 and w <= 1.2
    return True


_by = collections.defaultdict(list)
for g in _glyph_meta:
    if _strict(g): _by[g["ch"]].append(g)
GLYPHS = collections.defaultdict(list)
for letter, idx in sel.items():
    for i in idx:
        if i < len(_by[letter]): GLYPHS[letter].append(_by[letter][i])
GLYPHS["i"] = [g for g in GLYPHS["i"] if g["h"] / g["pxh"] <= 1.6]

WORDS = collections.defaultdict(list)
for w in _words_meta:
    if w["w"] < 900 and w["word"] not in ("your", "with", "this"):
        WORDS[w["word"]].append(w)


def _load(fn):
    if fn not in _cache:
        _cache[fn] = cv2.imread(os.path.join(LIB, fn), 0).astype(np.float32) / 255
    return _cache[fn]


def _piece(meta):
    a = _load(meta["file"])
    s = TARGET_XH / meta["pxh"] * random.uniform(0.97, 1.04)
    a = cv2.resize(a, None, fx=s, fy=s,
                   interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
    base = meta["base"] * s
    h, w = a.shape
    M = cv2.getRotationMatrix2D((w / 2, base), random.uniform(-1.5, 1.5), 1.0)
    a = cv2.warpAffine(a, M, (w, h), flags=cv2.INTER_LINEAR)
    cols = np.where(a.max(axis=0) > 0.15)[0]
    if len(cols) == 0: return None
    return a[:, cols[0]:cols[-1] + 1], base


def _word_image(word, last):
    # 1) reuse a real word from your pages if we have it
    if word in WORDS and random.random() < 0.9:
        opts = [m for m in WORDS[word] if m["file"] != last[0]] or WORDS[word]
        meta = random.choice(opts); last[0] = meta["file"]
        p = _piece(meta)
        if p: return p
    # 2) otherwise build it letter by letter
    toks, i = [], 0
    while i < len(word):
        if word[i:i + 2] == "th" and GLYPHS.get("th") and random.random() < 0.75:
            toks.append("th"); i += 2
        else:
            toks.append(word[i]); i += 1
    pieces = []
    for t in toks:
        if not GLYPHS.get(t): continue          # unsupported char: skipped
        p = _piece(random.choice(GLYPHS[t]))
        if p: pieces.append((t,) + p)
    if not pieces: return None
    asc = int(max(b for _, a, b in pieces)) + 14
    desc = int(max(a.shape[0] - b for _, a, b in pieces)) + 6
    gaps = [int(random.uniform(2, 8)) for _ in pieces]
    canvas = np.zeros((asc + desc, int(sum(a.shape[1] for _, a, _ in pieces) + sum(gaps)) + 6), np.float32)
    x = 3
    for (t, a, b), gp in zip(pieces, gaps):
        y = int(round(asc - b)); h, w = a.shape
        reg = canvas[y:y + h, x:x + w]
        reg[:] = np.maximum(reg, a[:reg.shape[0], :reg.shape[1]])
        if t == "i":                             # add the dot
            ys = np.where(a.max(axis=1) > 0.3)[0]
            top = y + (ys[0] if len(ys) else 0)
            dot = np.zeros_like(canvas)
            cv2.circle(dot, (x + int(w * .55), top - random.randint(6, 9)),
                       random.choice([2, 2, 3]), 1.0, -1, cv2.LINE_AA)
            canvas = np.maximum(canvas, dot * .95)
        x += w + gp
    return canvas, float(asc)


def render(text, seed=None, ruled=True):
    """Return an RGB uint8 image (numpy) of `text` in your handwriting."""
    random.seed(seed); np.random.seed(seed)
    page = np.full((PAGE_H, PAGE_W, 3), 252, np.float32)
    if ruled:
        for y in range(170, PAGE_H - 40, PITCH):
            cv2.line(page, (0, y), (PAGE_W, y), (190, 200, 215), 2)
        cv2.line(page, (150, 0), (150, PAGE_H), (230, 150, 170), 3)
        cv2.line(page, (160, 0), (160, PAGE_H), (235, 160, 180), 2)
        cv2.line(page, (0, 150), (PAGE_W, 150), (230, 150, 170), 2)
    left, right = 235, PAGE_W - 90
    x, y, last = left + random.randint(0, 20), 170 + PITCH - 9, [None]
    for line in text.lower().split("\n"):
        for word in line.split():
            p = _word_image(word, last)
            if p is None: continue
            a, base = p
            if x + a.shape[1] > right:
                y += PITCH; x = left + random.randint(-6, 10)
            ty, tx = int(round(y + random.uniform(-2, 2) - base)), int(round(x))
            h, w = a.shape
            if ty >= 0 and ty + h <= PAGE_H and tx + w <= PAGE_W:
                reg = page[ty:ty + h, tx:tx + w]; al = a[..., None]
                reg[:] = reg * (1 - al) + INK * al
            x += a.shape[1] + random.uniform(30, 52)
        y += PITCH; x = left + random.randint(0, 20)      # new paragraph = new line
        if y > PAGE_H - 100: break
    out = np.clip(page, 0, 255).astype(np.uint8)
    return out[:min(PAGE_H, y + PITCH)]

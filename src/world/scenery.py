"""
Scenery drawn into the parallax layers: wax palms, colonial ruins, richer
frailejones and thin streams. Everything is drawn ONCE, when a room's
background is built, into the layer Surfaces (src/world/background.py),
so it costs nothing per frame.

Colors: a prop is drawn in its layer's silhouette color, nudged a little
(darker, lighter, or toward ochre for tapia walls), so it keeps the same
atmospheric depth as the ridge it stands on.

Wax palm (palma de cera, Ceroxylon quindiuense), seen far below in the
cloud-forest valleys:
- the trunk is a tall, thin, slightly leaning quad, filled with the
  scanline algorithm; darker rings are short Bresenham segments;
- the crown is 8–12 fronds, each a cubic Bézier arching out and drooping
  at its tip.

Colonial ruins (the emptied village, ART_AUDIO_BIBLE §5): placed by Tiled
`ruin` points, kind = house, wall or balcony:
- tapia pisada walls: a scanline polygon whose top edge is broken into
  random steps, with tufts of moss (small scanline triangles) on top; door and window gaps are filled with deep shadow (not cut
  out, which would open a hole in the ridge behind);
- a fallen clay-tile roof: a slanted scanline polygon leaning on one wall,
  with tile rows as Bresenham lines and a missing chunk;
- a wooden balcony hanging loose: a tilted beam and Bresenham balusters.

Frailejones (nearest ridge, and small clusters on the next one): a trunk,
a dry skirt of old leaves (scanline polygon), a rosette of Bézier leaves
with silvery tips around a woolly heart (a midpoint-circle disc).

Streams: a thin, pale Bézier line from just under a peak down the slope.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

from math import cos, radians, sin

from src.raster.bezier import rasterize
from src.raster.circle import disc_spans
from src.raster.lines import bresenham
from src.raster.paint import fill_disc_spans, fill_spans, plot
from src.raster.scanline import polygon_spans

OCHRE = (150, 122, 92)            # tapia pisada (rammed earth)
TILE_RED = (132, 92, 74)          # weathered clay roof tiles
SILVER = (206, 212, 200)          # frailejón leaf hairs
MOSS = (70, 96, 70)               # moss taking the ruins back


def mix(a, b, t):
    """Color a moved a fraction t toward color b."""
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def shade(color, k):
    """Color scaled by k (k < 1 darker)."""
    return tuple(max(0, min(255, round(c * k))) for c in color)


def ground_at(points, x):
    """The ridge's y at layer x (points every few px, from background.ridge)."""
    step = points[1][0] - points[0][0]
    i = max(0, min(len(points) - 2, int(x // step)))
    (x0, y0), (x1, y1) = points[i], points[i + 1]
    t = (x - x0) / (x1 - x0) if x1 != x0 else 0
    return y0 + (y1 - y0) * t


# -- wax palm -------------------------------------------------------------------

def wax_palm(layer, x, base_y, height, color, rng):
    """A wax palm standing at (x, base_y), `height` px tall."""
    trunk = shade(color, 0.86)
    lean = rng.uniform(-0.06, 0.06) * height
    top = (x + lean, base_y - height)
    half = max(1.0, height / 40)
    fill_spans(layer, polygon_spans([(round(x - half), round(base_y)),
                                     (round(x + half + 0.5), round(base_y)),
                                     (round(top[0]) + 1, round(top[1])),
                                     (round(top[0]) - 1, round(top[1]))]), trunk)
    if half >= 1.5:                                      # rings only show on big trunks
        for ring in range(int(height * 0.25), int(height * 0.92), max(3, int(height / 9))):
            t = ring / height
            rx, ry = x + lean * t, base_y - ring
            plot(layer, bresenham(round(rx - half + 1), round(ry), round(rx + half - 1), round(ry)),
                 shade(color, 0.72))
    reach = max(5.0, height * 0.2)
    crown = shade(color, 0.8)
    count = rng.randint(8, 12)
    for i in range(count):
        a = radians(-180 + (i + rng.uniform(0.2, 0.8)) * 180 / count)
        length = reach * rng.uniform(0.75, 1.1)
        dx, dy = cos(a), sin(a)
        p1 = (top[0] + dx * length * 0.35, top[1] + dy * length * 0.35 - reach * 0.25)
        p2 = (top[0] + dx * length * 0.8, top[1] + dy * length * 0.5)
        p3 = (top[0] + dx * length, top[1] + dy * length * 0.3 + reach * 0.45)   # droops
        plot(layer, rasterize(top, p1, p2, p3), crown, 2 if height > 45 else 1)


def palm_grove(layer, points, color, rng, density, sizes):
    """Wax palms along a ridge: density = palms per 100 px, sizes = (min, max) px."""
    width = layer.get_width()
    x = rng.uniform(4, 30)
    while x < width - 4:
        cluster = rng.randint(1, 3)
        for _ in range(cluster):
            px = x + rng.uniform(-10, 10)
            wax_palm(layer, px, ground_at(points, px) + 2, rng.uniform(*sizes), color, rng)
        x += rng.uniform(0.5, 1.5) * 100 * cluster / max(0.05, density)


# -- colonial ruins -------------------------------------------------------------

def broken_top(x0, x1, y, rng, drop):
    """A wall's top edge from x0 to x1, broken into random steps (right to left)."""
    points, x = [], x1
    while x > x0:
        points.append((x, y + rng.choice((0, 0, 1, 2)) * drop))
        x -= rng.uniform(3, 8)
    points.append((x0, y + rng.choice((0, 1)) * drop))
    return points


def tapia_wall(layer, x0, x1, base_y, height, wall, rng, drop=3, moss=None):
    """A rammed-earth wall: base on the ground, a broken top, faint courses,
    and tufts of moss along the top."""
    top = base_y - height
    edge = broken_top(x0, x1, top, rng, drop)
    outline = [(x0, base_y), (x1, base_y)] + edge
    fill_spans(layer, polygon_spans([(round(px), round(py)) for px, py in outline]), wall)
    if moss is not None:
        for px, py in edge[::2]:
            w = rng.uniform(3, 7)
            fill_spans(layer, polygon_spans([(round(px - w), round(py + 2)), (round(px), round(py - 1)),
                                             (round(px + w), round(py + 2))]), moss)
    course = shade(wall, 0.9)                     # tapia is built in courses (cajones)
    for y in range(round(top + drop * 2 + 4), round(base_y) - 2, 6):
        plot(layer, bresenham(round(x0) + 1, y, round(x1) - 2, y), course)


def gap(layer, x, y, w, h, color):
    """A doorway or window: deep shadow, not a hole."""
    layer.fill(color, (round(x), round(y), max(1, round(w)), max(1, round(h))))


def ruin(layer, x, base_y, kind, color, rng, scale=1.0):
    """A ruin of the emptied village standing on the ground at (x, base_y)."""
    wall = shade(mix(color, OCHRE, 0.22), 0.97)
    shadow = shade(color, 0.6)
    tiles = shade(mix(color, TILE_RED, 0.3), 0.9)
    moss = shade(mix(color, MOSS, 0.4), 0.9)
    s = scale
    if kind == "wall":
        w, h = 34 * s, 16 * s
        tapia_wall(layer, x - w / 2, x + w / 2, base_y, h, wall, rng, moss=moss)
        gap(layer, x - 3 * s, base_y - h * 0.65, 6 * s, 5 * s, shadow)
        return
    w, h = 52 * s, 22 * s
    left, right = x - w / 2, x + w / 2
    if kind == "balcony":
        h = 30 * s
    tapia_wall(layer, left, right, base_y, h, wall, rng, moss=moss)
    gable = [(round(right - 16 * s), round(base_y - h)), (round(right), round(base_y - h)),
             (round(right - 8 * s), round(base_y - h - 10 * s))]
    fill_spans(layer, polygon_spans(gable), wall)            # the end wall still stands
    gap(layer, left + 10 * s, base_y - 13 * s, 7 * s, 13 * s, shadow)      # doorway
    gap(layer, right - 18 * s, base_y - h + 7 * s, 6 * s, 6 * s, shadow)   # window
    # The roof: fallen on the left, leaning from the gable to the ground.
    roof = [(right - 8 * s, base_y - h - 10 * s), (right - 4 * s, base_y - h - 6 * s),
            (left - 6 * s, base_y - 2 * s), (left - 10 * s, base_y - 6 * s)]
    fill_spans(layer, polygon_spans([(round(px), round(py)) for px, py in roof]), tiles)
    (ax, ay), (bx, by) = roof[0], roof[3]
    line = shade(tiles, 1.18)
    for k in range(1, 4):                                      # tile rows along the slope
        t = k / 4
        plot(layer, bresenham(round(ax + 3 * s * t), round(ay + 3 * s * t),
                              round(bx + 3 * s * t), round(by + 3 * s * t)), line)
    hole_x = left + w * 0.45                                    # a missing chunk of roof
    gap(layer, hole_x, ground_at([(left - 10 * s, base_y - 6 * s), (right, base_y - h - 10 * s)],
                                 hole_x) + 1, 8 * s, 3 * s, shadow)
    if kind == "balcony":
        beam_y = base_y - h * 0.55
        beam = [(round(left - 2 * s), round(beam_y)), (round(left + 22 * s), round(beam_y)),
                (round(left + 22 * s), round(beam_y + 2 * s)), (round(left - 2 * s), round(beam_y + 6 * s))]
        wood = shade(mix(color, (110, 86, 64), 0.3), 0.85)
        fill_spans(layer, polygon_spans(beam), wood)          # hangs loose at its far end
        for k in range(5):
            bx0 = left + k * 5 * s
            top = beam_y - 6 * s + k * 0.8 * s
            plot(layer, bresenham(round(bx0), round(top), round(bx0 + 1), round(beam_y + 4 * s - k)), wood)


# -- frailejones and streams ----------------------------------------------------

def frailejon(layer, x, base_y, height, color, rng):
    """A frailejón silhouette: trunk, dry skirt, Bézier rosette with silver tips."""
    dark = shade(color, 0.82)
    lean = rng.uniform(-1.5, 1.5)
    top = (x + lean, base_y - height)
    w = max(1, round(height / 12))
    fill_spans(layer, polygon_spans([(round(x - w), round(base_y)), (round(x + w), round(base_y)),
                                     (round(top[0] + w), round(top[1])),
                                     (round(top[0] - w), round(top[1]))]), dark)
    skirt_h = max(2, height * 0.35)
    skirt = [(top[0] - w - 2, top[1] + 1), (top[0] + w + 2, top[1] + 1),
             (top[0] + w + 1, top[1] + skirt_h), (top[0] - w - 1, top[1] + skirt_h)]
    fill_spans(layer, polygon_spans([(round(px), round(py)) for px, py in skirt]),
               mix(dark, OCHRE, 0.15))
    radius = max(3.0, height * 0.32)
    leaf = mix(color, SILVER, 0.25)
    tip = mix(color, SILVER, 0.45)
    for i in range(rng.randint(7, 10)):
        a = radians(-170 + i * 160 / 8 + rng.uniform(-8, 8))
        length = radius * rng.uniform(0.8, 1.1)
        end = (top[0] + cos(a) * length, top[1] + sin(a) * length * 0.8)
        mid = (top[0] + cos(a) * length * 0.5, top[1] + sin(a) * length * 0.5 - 1.5)
        droop = (end[0], end[1] + 1.5)
        plot(layer, rasterize(top, mid, end, droop), leaf)
        plot(layer, [(round(end[0]), round(end[1]))], tip)
    fill_disc_spans(layer, disc_spans(round(top[0]), round(top[1]) - 1, max(1, round(radius / 4))),
                    leaf)                                      # the rosette's woolly heart


def frailejon_row(layer, points, color, rng, sizes, gap_range, cluster=(1, 1)):
    """Frailejones along a ridge, in clusters of `cluster` plants."""
    i = rng.randint(2, 8)
    step = points[1][0] - points[0][0]
    while i < len(points) - 2:
        x = points[i][0]
        for _ in range(rng.randint(*cluster)):
            px = x + rng.uniform(-6, 6)
            frailejon(layer, px, ground_at(points, px) + 1, rng.uniform(*sizes), color, rng)
        i += max(1, round(rng.uniform(*gap_range) / step))


def streams(layer, points, color, rng, count):
    """Thin pale streams running down from under the highest peaks."""
    pale = mix(color, SILVER, 0.35)
    peaks = sorted(range(3, len(points) - 3), key=lambda i: points[i][1])
    chosen = []
    for i in peaks:
        if all(abs(i - j) > 25 for j in chosen):
            chosen.append(i)
        if len(chosen) == count:
            break
    bottom = layer.get_height()
    for i in chosen:
        x, y = points[i]
        y += 6
        length = (bottom - y) * rng.uniform(0.35, 0.55)
        side = rng.choice((-1, 1))
        p0 = (x, y)
        p1 = (x + side * 6, y + length * 0.3)
        p2 = (x - side * 4, y + length * 0.65)
        p3 = (x + side * 8, y + length)
        plot(layer, rasterize(p0, p1, p2, p3), pale)

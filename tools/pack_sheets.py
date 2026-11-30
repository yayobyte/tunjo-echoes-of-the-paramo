"""
Pack rendered frames into one sprite sheet + JSON the game reads.

    .venv/bin/python tools/pack_sheets.py --in art_src/renders/tunjo \\
        --out assets/sprites/tunjo --height 44

Input: the folder written by tools/render_sprites.py, with one sub-folder
of PNG frames per animation (idle/idle_0001.png ...) and meta.json (fps,
anchor). Frames from any other tool work too: without meta.json the
anchor is the bottom-center of the character, and --fps sets the speed.

Output, in --out (named after the folder unless --name is given):
    <name>.png    every frame, one row per animation
    <name>.json   format "tunjo-sheet/1": frame rectangles, durations,
                  loop flags, the anchor (feet) and a default hitbox
The game loads assets/sprites/<name>/<name>.json at start-up instead of the
code-drawn placeholder (src/core/animation.py); no code changes. The names
it looks for: tunjo, moss_beetle, fog_moth, lagoon_toad, stone_condor.

Steps:
1. Crop: the union of every frame's opaque area (alpha > 0) is found and
   all frames are cropped to it, so empty borders aren't stored and every
   frame keeps the same size and the same anchor.
2. Scale (--height): the frames are resized so the character, STANDING,
   is that many pixels tall in the game (the world view is 640x360; Tunjo's
   collision box is 40 px tall). The standing height is measured on the idle
   frames (or the first animation), so a jump's rise or raised arms don't
   shrink the character. Downscaling uses smoothscale (averaging), then alpha is cut
   at 50 % so edges stay crisp over the pixel-art world.
3. Color (--brightness, --warmth): optional, after scaling. Every RGB value
   is multiplied by --brightness (clipped at 255); --warmth then keeps red,
   lowers blue by that fraction and green by a third of it, pushing the
   color toward the game's gold. A dark texture renders as muddy brown at
   game size; e.g. --brightness 1.7 --warmth 0.4 brings a gold figure back
   to the palette. The transparent pixels are untouched.
   --resolution N makes the sheet N times larger than the game's pixels
   (Tunjo: 3, 132 px tall). The game then draws it on the full 1920x1080
   screen instead of the 640x360 world canvas, so the character keeps the
   detail of its render and smooth edges (alpha isn't cut). The JSON
   records "resolution"; --height stays in game pixels.
4. Pixel art (--colors, --outline): optional, for a crisp hand-pixeled look
   when the game scales its world up (x3 at 640x360).
   --colors N: one palette of N colors for the whole sheet, found by median
     cut (split the box of colors with the widest channel at its median
     until there are N boxes; each box's average is a palette color). Every
     opaque pixel then takes its nearest palette color, so the soft blends
     that averaging leaves become a few flat shading bands, the same in
     every frame.
   --outline RRGGBB: a 1-px outline around the silhouette (each transparent
     pixel touching an opaque one, up/down/left/right). Frames grow by 1 px
     on every side and the anchor moves with them, so the feet stay put.
5. Pack: frames in order, left to right, wrapping at 2048 px, with 1 px of
   padding between them (no empty row ends, so the sheet stays small in
   memory).
6. Durations: 1 / fps per frame, divided by the animation's --speed
   factor if it has one (e.g. --speed dead=1.5 plays a slow fall 1.5x
   faster, to fit the game's 1.2 s before the death fade). Loop flags: everything loops except the
   names in --once (by default: attacks, hurt, dead, land).
7. Hitbox: the opaque area of the idle frames, relative to the frame (the
   game uses its own collision boxes; this is reported for reference).

Runs with the game's Python (pygame-ce, no window needed).

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import argparse
import json
import sys
from pathlib import Path

import pygame

FORMAT = "tunjo-sheet/1"
ONCE = "attack,attack_side,attack_up,attack_down,hurt,dead,land"
PADDING = 1
MAX_WIDTH = 2048            # sheet width limit: frames wrap onto the next row


def fail(message):
    """Clear error, exit code 1."""
    sys.exit(f"[pack_sheets] ERROR: {message}")


def parse_args():
    """Command-line options."""
    parser = argparse.ArgumentParser(description="Pack sprite frames into a sheet + JSON.")
    parser.add_argument("--in", dest="src", required=True, help="folder of rendered frames")
    parser.add_argument("--out", required=True, help="output folder, e.g. assets/sprites/tunjo")
    parser.add_argument("--name", help="sheet name (default: the --out folder's name)")
    parser.add_argument("--height", type=int, help="character height in game pixels")
    parser.add_argument("--resolution", type=int, default=1,
                        help="sheet pixels per game pixel: 3 = high-resolution, drawn on the "
                             "1920x1080 screen (smooth edges, full detail)")
    parser.add_argument("--fps", type=float, help="frames per second (default: meta.json or 12)")
    parser.add_argument("--once", default=ONCE, help="animations that play once (comma-separated)")
    parser.add_argument("--facing", choices=("right", "left"), default="right",
                        help="which way the frames face (left: the game mirrors them)")
    parser.add_argument("--speed", default="",
                        help="per-animation playback speed, e.g. 'dead=1.5,heal=0.8'")
    parser.add_argument("--brightness", type=float, default=1.0,
                        help="multiply every color by this (e.g. 1.7 for a dark render)")
    parser.add_argument("--warmth", type=float, default=0.0,
                        help="0..1: lower blue (and some green) toward gold")
    parser.add_argument("--colors", type=int, default=0,
                        help="pixel art: limit the sheet to this many colors (e.g. 12)")
    parser.add_argument("--outline", default="",
                        help="pixel art: 1-px outline color as RRGGBB (e.g. 3a220c)")
    return parser.parse_args()


def load_frames(src):
    """{animation: [Surfaces]} from src/<animation>/*.png, and the meta dict."""
    meta_path = src / "meta.json"
    meta = json.loads(meta_path.read_text()) if meta_path.is_file() else {}
    names = list(meta.get("actions", {})) or sorted(p.name for p in src.iterdir() if p.is_dir())
    frames = {}
    for name in names:
        files = sorted((src / name).glob("*.png"))
        if not files:
            print(f"[pack_sheets] warning: {src / name} has no PNG frames; skipped")
            continue
        frames[name] = [pygame.image.load(str(f)) for f in files]
    if not frames:
        fail(f"no frames in {src} (expected sub-folders like idle/ with PNG files)")
    sizes = {s.get_size() for anim in frames.values() for s in anim}
    if len(sizes) > 1:
        fail(f"frames have different sizes {sorted(sizes)}: render them with one camera "
             f"(render_sprites.py does)")
    return frames, meta


def union_rect(surfaces):
    """Smallest rectangle containing every opaque pixel of every surface."""
    rects = [s.get_bounding_rect(min_alpha=1) for s in surfaces]
    rects = [r for r in rects if r.width and r.height]
    if not rects:
        fail("every frame is fully transparent (is the camera pointed at the character?)")
    return rects[0].unionall(rects[1:])


def crisp_alpha(surface):
    """Cut alpha at 50 %: soft edges from scaling become hard pixel edges."""
    w, h = surface.get_size()
    for y in range(h):
        for x in range(w):
            r, g, b, a = surface.get_at((x, y))
            if a and a != 255:
                surface.set_at((x, y), (r, g, b, 255 if a >= 128 else 0))
    return surface


def adjust_color(surface, brightness, warmth):
    """Brighten and warm the opaque pixels in place (see step 3)."""
    if brightness == 1.0 and warmth == 0.0:
        return surface
    green = brightness * (1 - warmth / 3)
    blue = brightness * (1 - warmth)
    w, h = surface.get_size()
    for y in range(h):
        for x in range(w):
            r, g, b, a = surface.get_at((x, y))
            if a:
                surface.set_at((x, y), (min(255, round(r * brightness)),
                                        min(255, round(g * green)),
                                        min(255, round(b * blue)), a))
    return surface


def median_cut(pixels, count):
    """A palette of up to `count` colors that represents `pixels` (RGB tuples,
    repeated as often as they occur, so common colors weigh more)."""
    boxes = [pixels]
    while len(boxes) < count:
        def spread(box):
            return max(max(c[i] for c in box) - min(c[i] for c in box) for i in range(3))
        splittable = [b for b in boxes if len(b) > 1 and spread(b) > 0]
        if not splittable:
            break
        box = max(splittable, key=spread)
        channel = max(range(3), key=lambda i: max(c[i] for c in box) - min(c[i] for c in box))
        box.sort(key=lambda c: c[channel])
        boxes.remove(box)
        boxes += [box[:len(box) // 2], box[len(box) // 2:]]
    return [tuple(round(sum(c[i] for c in b) / len(b)) for i in range(3)) for b in boxes]


def quantize(cells, count):
    """Snap every opaque pixel of every cell to one shared palette (in place)."""
    pixels = []
    for cell in cells:
        w, h = cell.get_size()
        pixels += [tuple(cell.get_at((x, y)))[:3] for y in range(h) for x in range(w)
                   if cell.get_at((x, y)).a]
    palette = median_cut(pixels, count)
    nearest = {}
    for cell in cells:
        w, h = cell.get_size()
        for y in range(h):
            for x in range(w):
                r, g, b, a = cell.get_at((x, y))
                if a:
                    key = (r, g, b)
                    if key not in nearest:
                        nearest[key] = min(palette, key=lambda p: (p[0] - r) ** 2 * 3
                                           + (p[1] - g) ** 2 * 4 + (p[2] - b) ** 2 * 2)
                    cell.set_at((x, y), (*nearest[key], a))
    return palette


def outlined(cell, color):
    """The cell grown by 1 px per side, with a 1-px outline around it."""
    w, h = cell.get_size()
    out = pygame.Surface((w + 2, h + 2), pygame.SRCALPHA)
    out.blit(cell, (1, 1))
    solid = {(x + 1, y + 1) for y in range(h) for x in range(w) if cell.get_at((x, y)).a}
    for y in range(h + 2):
        for x in range(w + 2):
            if (x, y) not in solid and ((x - 1, y) in solid or (x + 1, y) in solid
                                        or (x, y - 1) in solid or (x, y + 1) in solid):
                out.set_at((x, y), (*color, 255))
    return out


def parse_hex(value):
    """'3a220c' -> (58, 34, 12)."""
    try:
        value = value.lstrip("#")
        return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))
    except (ValueError, IndexError):
        fail(f"--outline '{value}' should be a color like 3a220c")


def main():
    """Crop, scale, pack and describe the frames."""
    args = parse_args()
    src, out = Path(args.src), Path(args.out)
    if not src.is_dir():
        fail(f"{src} is not a folder")
    name = args.name or out.name
    frames, meta = load_frames(src)
    everything = [s for anim in frames.values() for s in anim]
    crop = union_rect(everything)
    frame_w, frame_h = everything[0].get_size()
    ax, ay = meta.get("anchor", (crop.centerx, crop.bottom))
    ax, ay = ax - crop.x, ay - crop.y                    # into cropped coordinates

    standing = union_rect(frames.get("idle") or next(iter(frames.values())))
    scale = args.height / standing.height if args.height else 1.0
    scale *= args.resolution
    cell_w, cell_h = max(1, round(crop.width * scale)), max(1, round(crop.height * scale))
    ax, ay = ax * scale, ay * scale

    fps = args.fps or float(meta.get("fps", 12))
    once = {n.strip() for n in args.once.split(",") if n.strip()}
    speeds = {}
    for item in (i.strip() for i in args.speed.split(",") if i.strip()):
        anim, _, factor = item.partition("=")
        try:
            speeds[anim.strip()] = float(factor)
        except ValueError:
            fail(f"--speed '{item}' should look like name=1.5")
    cells = {}
    for anim_name, surfaces in frames.items():
        cells[anim_name] = []
        for surface in surfaces:
            cell = surface.subsurface(crop).copy()
            if scale != 1.0:
                cell = pygame.transform.smoothscale(cell, (cell_w, cell_h))
                if args.resolution == 1:        # pixel art: hard edges; high-res keeps soft ones
                    cell = crisp_alpha(cell)
            cells[anim_name].append(adjust_color(cell, args.brightness, args.warmth))
    if args.colors:
        palette = quantize([c for anim in cells.values() for c in anim], args.colors)
        print(f"[pack_sheets] palette: {len(palette)} colors")
    border = 0
    if args.outline:
        color = parse_hex(args.outline)
        cells = {n: [outlined(c, color) for c in anim] for n, anim in cells.items()}
        border = 1
        cell_w, cell_h = cell_w + 2, cell_h + 2
        ax, ay = ax + 1, ay + 1

    # Frames flow left to right and wrap at MAX_WIDTH, so short animations
    # leave no empty row ends (the JSON keeps each frame's rectangle).
    total = sum(len(anim) for anim in cells.values())
    columns = max(1, min(total, MAX_WIDTH // (cell_w + PADDING)))
    rows = -(-total // columns)
    sheet = pygame.Surface((columns * (cell_w + PADDING), rows * (cell_h + PADDING)),
                           pygame.SRCALPHA)
    animations = {}
    slot = 0
    for anim_name, anim_cells in cells.items():
        entries = []
        for cell in anim_cells:
            x, y = (slot % columns) * (cell_w + PADDING), (slot // columns) * (cell_h + PADDING)
            slot += 1
            sheet.blit(cell, (x, y))
            entries.append({"x": x, "y": y, "w": cell_w, "h": cell_h,
                            "duration": round(1 / (fps * speeds.get(anim_name, 1.0)), 4)})
        animations[anim_name] = {"loop": anim_name not in once, "frames": entries}

    idle = frames.get("idle") or next(iter(frames.values()))
    hit = union_rect([s.subsurface(crop) for s in idle])
    hitbox = [round(hit.x * scale) + border, round(hit.y * scale) + border,
              round(hit.width * scale), round(hit.height * scale)]

    out.mkdir(parents=True, exist_ok=True)
    pygame.image.save(sheet, str(out / f"{name}.png"))
    data = {"format": FORMAT, "image": f"{name}.png", "fps": fps,
            "facing": -1 if args.facing == "left" else 1,
            "resolution": args.resolution,
            "frame_size": [cell_w, cell_h], "anchor": [round(ax, 1), round(ay, 1)],
            "hitbox": hitbox, "animations": animations}
    (out / f"{name}.json").write_text(json.dumps(data, indent=2))
    print(f"[pack_sheets] {name}: {len(everything)} frames of {cell_w}x{cell_h} "
          f"(cropped from {frame_w}x{frame_h}, scale {scale:.3f}), "
          f"{len(frames)} animations: {', '.join(frames)}")
    print(f"[pack_sheets] wrote {out / (name + '.png')} and {out / (name + '.json')}; "
          f"anchor {data['anchor']}")


if __name__ == "__main__":
    main()

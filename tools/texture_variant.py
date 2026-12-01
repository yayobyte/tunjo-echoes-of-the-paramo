"""
Make a colour variant of a character for its sprite sheet: a copy of the
.blend whose base-colour texture is recoloured. A Blender script, run
without opening Blender's window.

    blender -b art_src/stone_condor.blend -P tools/texture_variant.py -- \\
        --mode gold --out art_src/renders/stone_condor_free.blend

Then render the copy with the same actions as the original under new game
names (e.g. --actions "perch_free=perch,fly_free=fly"): the same geometry
and the same actions give the same camera, so the frames join the
original's in one sheet.

Why: the Stone Condor has three looks with the same motion: phase 1, phase
2 (brighter cracks) and freed (gold). One model, rigged once, with its
texture recoloured, keeps the three identical in shape and costs no extra
Tripo work.

Modes, per texel (r, g, b in 0..1), L = 0.299 r + 0.587 g + 0.114 b:
- gold: the whole creature as polished gold, its light and shade kept:
      t = clamp(L / 0.55), colour = lerp(GOLD_DARK, GOLD_LIGHT, t)
  (GOLD_DARK and GOLD_LIGHT from the game's gold, src/core/config.py);
- cracks: only gold-coloured texels (r > 0.45, g > 0.3, b < 0.6 g,
  r - b > 0.2) are brightened toward a pale glowing gold, and so are their
  neighbours within --spread texels (a 3x3 dilation repeated), so thin
  cracks read at game size. It warns if under 0.5 % of the texture is gold:
  there are no cracks to brighten.
The pixel work uses numpy, which ships with Blender (a 4096x4096 texture is
16.7 million texels: a Python loop would take minutes). The game itself
doesn't use numpy.
The other images (normal, roughness) are left alone; the renderer uses only
the base colour. The texture is identified as the image feeding a
material's Base Color (Principled BSDF), else the largest image.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import argparse
import sys

try:
    import bpy
    import numpy as np            # bundled with Blender; this tool never runs in the game
except ImportError:
    sys.exit("texture_variant.py runs inside Blender:\n"
             "  blender -b creature.blend -P tools/texture_variant.py -- --mode gold --out copy.blend")

GOLD_DARK = (150 / 255, 104 / 255, 38 / 255)
GOLD_LIGHT = (255 / 255, 222 / 255, 140 / 255)
GLOW = (255 / 255, 236 / 255, 170 / 255)


def say(message):
    """Progress line."""
    print(f"[texture_variant] {message}", flush=True)


def parse_args():
    """Options after Blender's own '--'."""
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(prog="texture_variant.py")
    parser.add_argument("--mode", choices=("gold", "cracks"), required=True)
    parser.add_argument("--out", required=True, help="where to save the recoloured copy (.blend)")
    parser.add_argument("--spread", type=int, default=2, help="cracks: widen by this many texels")
    return parser.parse_args(argv)


def base_colour_image():
    """The image feeding a Principled BSDF's Base Color, else the largest one."""
    for material in bpy.data.materials:
        if not material.use_nodes:
            continue
        for node in material.node_tree.nodes:
            if node.type == "BSDF_PRINCIPLED":
                for link in node.inputs["Base Color"].links:
                    if link.from_node.type == "TEX_IMAGE" and link.from_node.image:
                        return link.from_node.image
    return max(bpy.data.images, key=lambda im: im.size[0] * im.size[1])


def main():
    """Recolour the base-colour texture, pack it and save the copy."""
    args = parse_args()
    image = base_colour_image()
    w, h = image.size
    px = np.empty(w * h * 4, dtype=np.float32)
    image.pixels.foreach_get(px)
    rgba = px.reshape(h, w, 4)
    r, g, b = rgba[..., 0], rgba[..., 1], rgba[..., 2]
    if args.mode == "gold":
        t = np.clip((0.299 * r + 0.587 * g + 0.114 * b) / 0.55, 0.0, 1.0)[..., None]
        rgba[..., :3] = np.array(GOLD_DARK) + (np.array(GOLD_LIGHT) - np.array(GOLD_DARK)) * t
    else:
        mask = (r > 0.45) & (g > 0.3) & (b < 0.6 * g) & (r - b > 0.2)
        share = 100 * mask.mean()
        if share < 0.5:
            say(f"WARNING: only {share:.2f} % of the texture is gold: no cracks to brighten")
        for _ in range(args.spread):                      # 3x3 dilation
            grown = mask.copy()
            grown[1:, :] |= mask[:-1, :]
            grown[:-1, :] |= mask[1:, :]
            grown[:, 1:] |= mask[:, :-1]
            grown[:, :-1] |= mask[:, 1:]
            mask = grown
        rgba[mask, :3] = rgba[mask, :3] * 0.3 + np.array(GLOW) * 0.7
    image.pixels.foreach_set(rgba.ravel())
    image.pack()
    bpy.ops.wm.save_as_mainfile(filepath=bpy.path.abspath(args.out), copy=True)
    say(f"{args.mode}: recoloured '{image.name}' ({w}x{h}), saved {args.out}")


if __name__ == "__main__":
    main()

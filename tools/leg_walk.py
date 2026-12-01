"""
Give a many-legged creature a procedural walk: a Blender script, run
without opening Blender's window.

    blender -b art_src/moss_beetle.blend -P tools/leg_walk.py -- \\
        --name walk_all_legs --frames 16 --swing 22 --lift 20 --save

Why: Tripo's auto-rig fitted its eight-legged template to the seven-legged
Moss Beetle, and its walk preset moved only four legs; both rear legs and
one middle leg stood still. The mesh was weighted correctly (each foot
belongs to one bone chain), so the skeleton is kept and only a new walk is
made, here.

What it does:
1. Finds the feet: the mesh's lowest vertices, in the rest pose, grouped
   into clusters (neighbouring 5 cm cells joined by a flood fill).
2. For each foot, the bone that weights most of its vertices, then up its
   parents to the chain root (the child of the armature's root bone): the
   leg's hip. A stone leg is rigid, so the whole leg turns at the hip.
3. Sorts the legs into two alternating groups, as insects walk (two
   tripods): on each side, legs are ranked front to back and alternate;
   the two sides start opposite; a leg on the middle line joins group A.
4. Keys a new action, every frame of one cycle, on every pose bone (rest
   pose for all but the hips). For a hip with outward direction o (from
   the body's centre to the foot, horizontal), with t = z x o:
       stance (60 % of the cycle): the foot slides from front to back on
           the ground, a yaw about z from +swing to -swing;
       swing (40 %): it returns to the front, lifted by a rotation about
           t, lift * sin(pi * s), s in [0, 1] across the swing.
   The yaw's sign makes "front" mean the creature's front (-Y, where a
   glTF import faces and where tools/render_sprites.py's camera puts
   screen right). A leg pointing straight forward (t has no Y part) only
   lifts. The world rotation R = Rz(yaw) Rt(lift) becomes the bone's
   local rotation M^-1 R M, with M the bone's rest orientation.
5. Saves the .blend (--save) and/or exports a GLB with the action
   (--export), and prints the legs it found.

The game samples 12 frames per second, so a 16-frame cycle at Blender's
24 fps renders as 8 frames, 0.67 s per step cycle.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import argparse
import sys
from math import pi, radians, sin

try:
    import bpy
    from mathutils import Quaternion, Vector
except ImportError:
    sys.exit("leg_walk.py runs inside Blender:\n"
             "  blender -b creature.blend -P tools/leg_walk.py -- --save")

STANCE = 0.6                     # fraction of the cycle a foot is on the ground


def say(message):
    """Progress line."""
    print(f"[leg_walk] {message}", flush=True)


def parse_args():
    """Options after Blender's own '--'."""
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(prog="leg_walk.py")
    parser.add_argument("--name", default="walk_all_legs", help="the new action's name")
    parser.add_argument("--frames", type=int, default=16, help="frames per step cycle (24 fps)")
    parser.add_argument("--swing", type=float, default=22.0, help="hip yaw each way, degrees")
    parser.add_argument("--lift", type=float, default=20.0, help="hip lift while stepping, degrees")
    parser.add_argument("--foot-band", type=float, default=0.08,
                        help="how far above the lowest vertex counts as a foot (Blender units)")
    parser.add_argument("--save", action="store_true", help="save the .blend in place")
    parser.add_argument("--export", default="", help="also export a GLB with the action")
    return parser.parse_args(argv)


def find_feet(mesh, band):
    """[(centre Vector, [vertex indices])] of the foot clusters, rest pose."""
    verts = [mesh.matrix_world @ v.co for v in mesh.data.vertices]
    floor = min(v.z for v in verts)
    cells = {}
    for i, v in enumerate(verts):
        if v.z < floor + band:
            cells.setdefault((round(v.x / 0.05), round(v.y / 0.05)), []).append(i)
    seen, feet = set(), []
    for start in cells:
        if start in seen:
            continue
        stack, members = [start], []
        seen.add(start)
        while stack:
            cell = stack.pop()
            members += cells[cell]
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    n = (cell[0] + dx, cell[1] + dy)
                    if n in cells and n not in seen:
                        seen.add(n)
                        stack.append(n)
        centre = sum((verts[i] for i in members), Vector()) / len(members)
        feet.append((centre, members))
    return feet


def hip_of(mesh, armature, members):
    """The chain-root bone that owns a foot's vertices."""
    names = {g.index: g.name for g in mesh.vertex_groups}
    votes = {}
    for i in members:
        groups = mesh.data.vertices[i].groups
        if groups:
            best = max(groups, key=lambda g: g.weight)
            votes[names[best.group]] = votes.get(names[best.group], 0) + 1
    bone = armature.data.bones[max(votes, key=votes.get)]
    while bone.parent is not None and bone.parent.parent is not None:
        bone = bone.parent
    return bone


def main():
    """Find the legs, key the walk, save or export."""
    args = parse_args()
    scene = bpy.context.scene
    armature = next(o for o in scene.objects if o.type == "ARMATURE")
    mesh = next(o for o in scene.objects if o.type == "MESH" and
                (o.parent == armature or any(m.type == "ARMATURE" for m in o.modifiers)))
    feet = find_feet(mesh, args.foot_band)
    centre = sum((c for c, _ in feet), Vector()) / len(feet)
    legs = []
    for foot, members in feet:
        hip = hip_of(mesh, armature, members)
        out = Vector((foot.x - centre.x, foot.y - centre.y, 0))
        legs.append({"hip": hip, "foot": foot, "out": out.normalized()})
    if len({leg["hip"].name for leg in legs}) != len(legs):
        say("two feet share one hip bone; check the rig")

    # Two alternating groups: rank front (-Y) to back on each side.
    for side, sign in (("left", 1), ("right", -1)):
        row = sorted((leg for leg in legs if leg["out"].x * sign > 0.3),
                     key=lambda leg: leg["foot"].y)
        for rank, leg in enumerate(row):
            leg["group"] = (rank + (0 if side == "left" else 1)) % 2
            leg["side"] = side
    for leg in legs:
        leg.setdefault("group", 0)
        leg.setdefault("side", "middle")

    old = bpy.data.actions.get(args.name)
    if old is not None:                                # rerun: replace, don't pile up copies
        bpy.data.actions.remove(old)
    action = bpy.data.actions.new(args.name)
    action.use_fake_user = True                        # kept on save even when not active
    armature.animation_data_create()
    armature.animation_data.action = action
    for pose_bone in armature.pose.bones:
        pose_bone.rotation_mode = "QUATERNION"
    by_hip = {leg["hip"].name: leg for leg in legs}
    swing, lift = radians(args.swing), radians(args.lift)
    for frame in range(args.frames + 1):
        cycle = frame / args.frames
        for pose_bone in armature.pose.bones:
            pose_bone.location = (0, 0, 0)
            pose_bone.scale = (1, 1, 1)
            pose_bone.rotation_quaternion = Quaternion()
            leg = by_hip.get(pose_bone.name)
            if leg is not None:
                phase = (cycle + 0.5 * leg["group"]) % 1.0
                if phase < STANCE:                      # foot on the ground, front to back
                    forward, up = 1 - 2 * phase / STANCE, 0.0
                else:                                   # stepping back to the front
                    s = (phase - STANCE) / (1 - STANCE)
                    forward, up = -1 + 2 * s, sin(pi * s)
                o = leg["out"]
                t = Vector((0, 0, 1)).cross(o)
                yaw = 0.0
                if abs(t.y) > 0.2:                      # the foot can move along Y
                    yaw = -forward * swing * (1 if t.y > 0 else -1)
                world = Quaternion((0, 0, 1), yaw) @ Quaternion(t, -up * lift)
                rest = (armature.matrix_world @ pose_bone.bone.matrix_local).to_quaternion()
                pose_bone.rotation_quaternion = rest.inverted() @ world @ rest
            pose_bone.keyframe_insert("rotation_quaternion", frame=frame)
            pose_bone.keyframe_insert("location", frame=frame)
    scene.frame_start, scene.frame_end = 0, args.frames

    for leg in sorted(legs, key=lambda leg: (leg["side"], leg["foot"].y)):
        say(f"{leg['side']:6s} foot at ({leg['foot'].x:+.2f}, {leg['foot'].y:+.2f})  "
            f"hip {leg['hip'].name}  group {'AB'[leg['group']]}")
    say(f"action '{action.name}': {args.frames} frames per cycle, {len(legs)} legs")
    if args.save:
        bpy.ops.wm.save_mainfile()
        say(f"saved {bpy.data.filepath}")
    if args.export:
        bpy.ops.export_scene.gltf(filepath=args.export, export_format="GLB",
                                  export_animations=True)
        say(f"exported {args.export}")


if __name__ == "__main__":
    main()

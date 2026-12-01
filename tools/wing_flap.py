"""
Give a winged creature its flight and rest poses: a hovering or heavy
flap, a dive pose and a perched (wings folded) pose. A Blender script, run
without opening Blender's window.

    blender -b art_src/fog_moth.blend -P tools/wing_flap.py -- --save
    blender -b art_src/stone_condor.blend -P tools/wing_flap.py -- \\
        --fly fly --dive "" --perch perch --fly-frames 24 --flap 28 \\
        --elbow 14 --pitch 12 --save

Why: Tripo's animation presets and AI moves target humanoid skeletons; for
the Fog Moth's and the Stone Condor's non-humanoid rigs they offered
nothing usable. The rigs themselves are fine (each wing has its own bone
chain), so the animations are keyed here, on those skeletons, as
tools/leg_walk.py does for the beetle.

The model stands upright and faces the camera (-Y), wings spread to the
sides (along X): the moth as the game shows it, the condor in a T-pose.

What it does:
1. Finds the wings: chains that start at a body bone and whose bones reach
   far out to the sides (beyond --reach of the widest bone's |x|). A chain
   root is a bone near the middle line, with its parent there too, that
   points mainly sideways (its x part is over half its length). Each wing
   is on the left (x < 0) or the right, and upper or lower by its root's
   height (the highest root on a side is its forewing). A wing's elbow is
   the bone on its main path (the child reaching farthest out, each time)
   whose head is nearest 45 % of the wing's reach. The head chain is the
   first bone named "head" (any case) below the root.
2. Keys the actions on every pose bone. Each frame gives the body (the
   root bone) a world transform about a pivot, then turns bones about
   their own (already moved) heads, parents first:
       new = T(head) R T(-head) @ current        (world space)
   so an elbow bends on top of its posed shoulder.
   - fly (--fly-frames per beat at 24 fps): each wing turns about the
     front-back axis (world Y) at its root, so its tip sweeps up and down,
         angle(t) = amp * sin(2 pi t - lag)
     the forewings by --flap, the hindwings a little smaller and later,
     mirrored so both sides rise together; the elbow (--elbow degrees)
     bends a little later still, so the outer wing trails the stroke; the
     body bobs opposite the stroke (--bob units) and leans forward by
     --pitch degrees about its middle;
   - dive (--dive-frames; "" to skip): the wings sweep back (about world
     Z, tips toward +Y) by --sweep degrees and down a little, easing in
     over the first 40 %, then held;
   - perch (--perch-frames; "" to skip, the default): the wings folded,
     swept back by --fold-back about Z, then down by --fold-down about X,
     so the tips lie back and down along the body; a slow breath (the body
     scaled 1.5 % about the floor's centre) and the head turning
     --head-turn degrees each way.
3. Saves the .blend (--save) and/or exports a GLB (--export). The actions
   are kept on save even when not active, and a rerun replaces them.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import argparse
import sys
from math import pi, radians, sin

try:
    import bpy
    from mathutils import Matrix, Quaternion, Vector
except ImportError:
    sys.exit("wing_flap.py runs inside Blender:\n"
             "  blender -b creature.blend -P tools/wing_flap.py -- --save")


def say(message):
    """Progress line."""
    print(f"[wing_flap] {message}", flush=True)


def parse_args():
    """Options after Blender's own '--'."""
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(prog="wing_flap.py")
    parser.add_argument("--fly", default="fly_wings", help="the flap action's name")
    parser.add_argument("--dive", default="dive_wings", help="the dive action's name ('' to skip)")
    parser.add_argument("--perch", default="", help="the folded-wings action's name ('' to skip)")
    parser.add_argument("--fly-frames", type=int, default=12, help="frames per wing beat (24 fps)")
    parser.add_argument("--dive-frames", type=int, default=12, help="frames of the dive action")
    parser.add_argument("--perch-frames", type=int, default=48, help="frames of one breath")
    parser.add_argument("--flap", type=float, default=32.0, help="forewing beat, degrees each way")
    parser.add_argument("--elbow", type=float, default=0.0, help="elbow bend while flapping, degrees")
    parser.add_argument("--pitch", type=float, default=0.0, help="body leaning forward in flight, degrees")
    parser.add_argument("--sweep", type=float, default=65.0, help="dive: wings swept back, degrees")
    parser.add_argument("--fold-back", type=float, default=80.0, help="perch: wings swept back, degrees")
    parser.add_argument("--fold-down", type=float, default=45.0, help="perch: wings lowered, degrees")
    parser.add_argument("--head-turn", type=float, default=8.0, help="perch: head turn, degrees")
    parser.add_argument("--bob", type=float, default=0.012, help="body bob while flapping (units)")
    parser.add_argument("--reach", type=float, default=0.55,
                        help="a wing's bones reach beyond this fraction of the widest |x|")
    parser.add_argument("--save", action="store_true", help="save the .blend in place")
    parser.add_argument("--export", default="", help="also export a GLB with the actions")
    return parser.parse_args(argv)


def subtree(bone):
    """The bone and all its descendants."""
    out = [bone]
    for child in bone.children:
        out += subtree(child)
    return out


def about(point, rotation=Quaternion(), scale=(1, 1, 1), offset=Vector()):
    """T(point + offset) R S T(-point), as a 4x4 matrix."""
    return (Matrix.Translation(point + offset) @ rotation.to_matrix().to_4x4()
            @ Matrix.Diagonal((*scale, 1.0)) @ Matrix.Translation(-point))


def find_wings(armature, reach_fraction):
    """[{'root', 'elbow', 'side', 'upper', 'z'}] of the wing chains."""
    mw = armature.matrix_world
    bones = armature.data.bones
    widest = max(abs((mw @ b.tail_local).x) for b in bones)
    reach_of = lambda bone: max(abs((mw @ b.tail_local).x) for b in subtree(bone))
    roots = []
    for bone in bones:
        if bone.parent is None:
            continue
        head, tail = mw @ bone.head_local, mw @ bone.tail_local
        along = tail - head
        outward = abs(tail.x) > abs(head.x) and abs(along.x) > 0.5 * along.length
        if reach_of(bone) > reach_fraction * widest and outward \
                and abs((mw @ bone.parent.head_local).x) < 0.25 * widest \
                and abs(head.x) < 0.3 * widest:
            roots.append(bone)
    roots = [r for r in roots if not any(r != o and r in subtree(o) for o in roots)]
    wings = []
    for root in roots:
        path, bone = [root], root
        while bone.children:
            bone = max(bone.children, key=reach_of)
            path.append(bone)
        reach = reach_of(root)
        elbow = min(path[1:] or path, key=lambda b: abs(abs((mw @ b.head_local).x) - 0.45 * reach))
        wings.append({"root": root, "elbow": elbow,
                      "side": -1 if (mw @ root.tail_local).x < 0 else 1,
                      "z": (mw @ root.head_local).z})
    for side in (-1, 1):
        row = sorted((w for w in wings if w["side"] == side), key=lambda w: -w["z"])
        for rank, wing in enumerate(row):
            wing["upper"] = rank == 0
    return wings


def main():
    """Find the wings, key the actions, save or export."""
    args = parse_args()
    scene = bpy.context.scene
    arm = next(o for o in scene.objects if o.type == "ARMATURE")
    mw, to_arm = arm.matrix_world, arm.matrix_world.inverted()
    wings = find_wings(arm, args.reach)
    if not wings:
        sys.exit("[wing_flap] ERROR: no wing chains found (try a lower --reach)")
    root = next(b for b in arm.data.bones if b.parent is None)
    head = next((b for b in subtree(root) if "head" in b.name.lower()), None)
    mesh = next(o for o in scene.objects if o.type == "MESH")
    verts = [mesh.matrix_world @ v.co for v in mesh.data.vertices]
    h = max(v.z for v in verts)
    cy = (min(v.y for v in verts) + max(v.y for v in verts)) / 2
    floor, middle = Vector((0, cy, 0)), Vector((0, cy, h / 2))
    Y, Z, X = (0, 1, 0), (0, 0, 1), (1, 0, 0)

    def pose(body, turns):
        """body: world matrix for the root; turns: [(bone name, world rotation)], parents first."""
        for pose_bone in arm.pose.bones:
            pose_bone.matrix_basis = Matrix.Identity(4)
        pb = arm.pose.bones[root.name]
        pb.matrix = to_arm @ body @ mw @ root.matrix_local
        bpy.context.view_layer.update()
        for name, rotation in turns:
            pb = arm.pose.bones[name]
            current = mw @ pb.matrix
            pb.matrix = to_arm @ about(current.translation, rotation) @ current
            bpy.context.view_layer.update()

    def key(name, frames, at):
        old = bpy.data.actions.get(name)
        if old is not None:                            # rerun: replace, don't pile up copies
            bpy.data.actions.remove(old)
        action = bpy.data.actions.new(name)
        action.use_fake_user = True                    # kept on save even when not active
        arm.animation_data_create()
        arm.animation_data.action = action
        for pose_bone in arm.pose.bones:
            pose_bone.rotation_mode = "QUATERNION"
        for frame in range(frames + 1):
            pose(*at(frame / frames))
            for pose_bone in arm.pose.bones:
                for path in ("location", "rotation_quaternion", "scale"):
                    pose_bone.keyframe_insert(path, frame=frame)

    def fly(t):
        turns = []
        for wing in wings:
            amp, lag = (radians(args.flap), 0.0) if wing["upper"] else (radians(args.flap) * 0.8, 0.12)
            # about +Y a left wing's tip (x < 0) rises with a positive angle;
            # mirrored on the right so both sides rise together
            turns.append((wing["root"].name, Quaternion(Y, amp * sin(2 * pi * (t - lag)) * -wing["side"])))
            if args.elbow:
                bend = radians(args.elbow) * sin(2 * pi * (t - lag - 0.15))
                turns.append((wing["elbow"].name, Quaternion(Y, bend * -wing["side"])))
        bob = Vector((0, 0, -args.bob * sin(2 * pi * t)))        # dips as the wings rise
        body = about(middle, Quaternion(X, radians(args.pitch)), offset=bob)
        return body, turns

    def dive(t):
        e = min(1.0, t / 0.4)
        e = e * e * (3 - 2 * e)
        turns = []
        for wing in wings:
            # about +Z a left tip moves to -Y (front) with a positive angle:
            # back (+Y) needs the opposite sign; mirrored on the right
            back = Quaternion(Z, radians(args.sweep) * e * wing["side"])
            down = Quaternion(Y, -radians(12) * e * -wing["side"])
            turns.append((wing["root"].name, back @ down))
        return Matrix.Identity(4), turns

    def perch(t):
        turns = []
        for wing in wings:
            back = Quaternion(Z, radians(args.fold_back) * wing["side"])
            down = Quaternion(X, -radians(args.fold_down))       # about X, -: a +Y tip goes down
            turns.append((wing["root"].name, down @ back))
        if head is not None:
            turns.append((head.name, Quaternion(Z, radians(args.head_turn) * sin(2 * pi * t))))
        b = 1 + 0.015 * sin(2 * pi * t)
        return about(floor, scale=(b, 1, b)), turns

    made = []
    for name, frames, at in ((args.fly, args.fly_frames, fly), (args.dive, args.dive_frames, dive),
                             (args.perch, args.perch_frames, perch)):
        if name:
            key(name, frames, at)
            made.append(f"'{name}' ({frames})")
    for wing in sorted(wings, key=lambda w: (w["side"], -w["z"])):
        say(f"{'left ' if wing['side'] < 0 else 'right'} {'upper' if wing['upper'] else 'lower'} "
            f"wing: {wing['root'].name} ({len(subtree(wing['root']))} bones, elbow {wing['elbow'].name})")
    say(f"head: {head.name if head else '-'}; actions {', '.join(made)}")
    if args.save:
        bpy.ops.wm.save_mainfile()
        say(f"saved {bpy.data.filepath}")
    if args.export:
        bpy.ops.export_scene.gltf(filepath=args.export, export_format="GLB",
                                  export_animations=True, export_animation_mode="ACTIONS")
        say(f"exported {args.export}")


if __name__ == "__main__":
    main()

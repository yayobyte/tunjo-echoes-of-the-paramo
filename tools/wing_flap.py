"""
Give a winged creature a hovering flap and a dive pose: a Blender script,
run without opening Blender's window.

    blender -b art_src/fog_moth.blend -P tools/wing_flap.py -- --save

Why: Tripo's animation presets and AI moves target humanoid skeletons; for
the Fog Moth's non-humanoid rig they offered nothing usable. The rig itself
is fine (each wing has its own bone chain), so the animations are keyed
here, on that skeleton, as tools/leg_walk.py does for the beetle.

The model stands upright and faces the camera (-Y), wings spread to the
sides (along X), as the game shows it: a moth seen from the front.

What it does:
1. Finds the wings: chains that start at a body bone and whose bones reach
   far out to the sides (beyond --reach of the widest bone's |x|). A chain
   root is a bone near the middle line, with its parent there too, that
   points mainly sideways (its x part is over half its length). Each wing is on the left (x < 0) or the right, and upper or
   lower by its root's height (the two highest roots are the forewings).
2. Keys two actions on every pose bone (rest pose for all but the wing
   roots and the root bone):
   - fly (--fly-frames per beat at 24 fps): each wing turns about the
     front-back axis (world Y) at its root, so its tip sweeps up and down
     in the picture,
         angle(t) = amp * sin(2 pi t - lag)
     with the forewings' amp (--flap) and the hindwings a little smaller
     and later (lag), the same sign on both sides mirrored so the two
     sides rise together; the body bobs opposite the stroke (root bone,
     --bob units);
   - dive (--dive-frames): the wings sweep back (about world Z, tips
     toward +Y, away from the camera) by --sweep degrees and down a little,
     easing in over the first 40 % of the action, then held.
   The world rotation R becomes the bone's local rotation M^-1 R M, with M
   the bone's rest orientation (the parents of the wing roots are not
   posed, so rest is their pose).
3. Saves the .blend (--save) and/or exports a GLB (--export).

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import argparse
import sys
from math import pi, radians, sin

try:
    import bpy
    from mathutils import Quaternion, Vector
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
    parser.add_argument("--dive", default="dive_wings", help="the dive action's name")
    parser.add_argument("--fly-frames", type=int, default=12, help="frames per wing beat (24 fps)")
    parser.add_argument("--dive-frames", type=int, default=12, help="frames of the dive action")
    parser.add_argument("--flap", type=float, default=32.0, help="forewing beat, degrees each way")
    parser.add_argument("--sweep", type=float, default=65.0, help="dive: wings swept back, degrees")
    parser.add_argument("--bob", type=float, default=0.012, help="body bob while flapping (units)")
    parser.add_argument("--reach", type=float, default=0.55,
                        help="a wing's bones reach beyond this fraction of the widest |x|")
    parser.add_argument("--save", action="store_true", help="save the .blend in place")
    parser.add_argument("--export", default="", help="also export a GLB with the actions")
    return parser.parse_args(argv)


def world(armature, point):
    """Armature-space point to world space."""
    return armature.matrix_world @ point


def subtree(bone):
    """The bone and all its descendants."""
    out = [bone]
    for child in bone.children:
        out += subtree(child)
    return out


def find_wings(armature, reach_fraction):
    """[{'root': Bone, 'side': -1/+1, 'upper': bool}] of the wing chains."""
    bones = armature.data.bones
    widest = max(abs(world(armature, b.tail_local).x) for b in bones)
    roots = []
    for bone in bones:
        if bone.parent is None:
            continue
        reach = max(abs(world(armature, b.tail_local).x) for b in subtree(bone))
        parent_x = abs(world(armature, bone.parent.head_local).x)
        head = world(armature, bone.head_local)
        tail = world(armature, bone.tail_local)
        along = tail - head
        outward = abs(tail.x) > abs(head.x) and abs(along.x) > 0.5 * along.length
        if reach > reach_fraction * widest and parent_x < 0.25 * widest and outward \
                and abs(head.x) < 0.3 * widest:
            roots.append(bone)
    # keep the outermost chain roots only (not a wing root's own children)
    roots = [r for r in roots if not any(r != o and r in subtree(o) for o in roots)]
    wings = [{"root": r, "side": -1 if world(armature, r.tail_local).x < 0 else 1,
              "z": world(armature, r.head_local).z} for r in roots]
    for side in (-1, 1):
        row = sorted((w for w in wings if w["side"] == side), key=lambda w: -w["z"])
        for rank, wing in enumerate(row):
            wing["upper"] = rank == 0
    return wings


def key_action(armature, name, frames, pose_at):
    """A new action keyed on every pose bone; pose_at(cycle) -> {bone: (quat, loc)}."""
    old = bpy.data.actions.get(name)
    if old is not None:                                # rerun: replace, don't pile up copies
        bpy.data.actions.remove(old)
    action = bpy.data.actions.new(name)
    action.use_fake_user = True                        # kept on save even when not active
    armature.animation_data_create()
    armature.animation_data.action = action
    for pose_bone in armature.pose.bones:
        pose_bone.rotation_mode = "QUATERNION"
    for frame in range(frames + 1):
        posed = pose_at(frame / frames)
        for pose_bone in armature.pose.bones:
            quat, loc = posed.get(pose_bone.name, (Quaternion(), Vector()))
            pose_bone.rotation_quaternion = quat
            pose_bone.location = loc
            pose_bone.scale = (1, 1, 1)
            pose_bone.keyframe_insert("rotation_quaternion", frame=frame)
            pose_bone.keyframe_insert("location", frame=frame)
    return action


def local(armature, bone, world_rotation):
    """World rotation about the bone's head -> its pose (local) rotation."""
    rest = (armature.matrix_world @ bone.matrix_local).to_quaternion()
    return rest.inverted() @ world_rotation @ rest


def main():
    """Find the wings, key fly and dive, save or export."""
    args = parse_args()
    scene = bpy.context.scene
    armature = next(o for o in scene.objects if o.type == "ARMATURE")
    wings = find_wings(armature, args.reach)
    if not wings:
        sys.exit("[wing_flap] ERROR: no wing chains found (try a lower --reach)")
    root = next(b for b in armature.data.bones if b.parent is None)
    flap, sweep = radians(args.flap), radians(args.sweep)

    def fly(cycle):
        posed = {}
        for wing in wings:
            amp, lag = (flap, 0.0) if wing["upper"] else (flap * 0.8, 0.12)
            angle = amp * sin(2 * pi * (cycle - lag))
            # about +Y a left wing's tip (x < 0) rises with a positive angle;
            # mirror it on the right so both sides rise together
            rotation = Quaternion((0, 1, 0), angle * -wing["side"])
            posed[wing["root"].name] = (local(armature, wing["root"], rotation), Vector())
        bob = -args.bob * sin(2 * pi * cycle)        # body dips as the wings rise
        rest = (armature.matrix_world @ root.matrix_local).to_quaternion()
        posed[root.name] = (Quaternion(), rest.inverted() @ Vector((0, 0, bob)))
        return posed

    def dive(cycle):
        ease = min(1.0, cycle / 0.4)
        ease = ease * ease * (3 - 2 * ease)          # smoothstep into the pose
        posed = {}
        for wing in wings:
            # about +Z a left tip (x < 0) moves to -Y (front) with a positive
            # angle: back (+Y) needs the opposite sign; mirrored on the right
            back = Quaternion((0, 0, 1), sweep * ease * wing["side"])
            down = Quaternion((0, 1, 0), -radians(12) * ease * -wing["side"])
            posed[wing["root"].name] = (local(armature, wing["root"], back @ down), Vector())
        return posed

    key_action(armature, args.fly, args.fly_frames, fly)
    key_action(armature, args.dive, args.dive_frames, dive)
    for wing in sorted(wings, key=lambda w: (w["side"], -w["z"])):
        say(f"{'left ' if wing['side'] < 0 else 'right'} {'upper' if wing['upper'] else 'lower'} "
            f"wing: {wing['root'].name} ({len(subtree(wing['root']))} bones)")
    say(f"actions '{args.fly}' ({args.fly_frames} frames per beat), '{args.dive}' ({args.dive_frames})")
    if args.save:
        bpy.ops.wm.save_mainfile()
        say(f"saved {bpy.data.filepath}")
    if args.export:
        bpy.ops.export_scene.gltf(filepath=args.export, export_format="GLB",
                                  export_animations=True, export_animation_mode="ACTIONS")
        say(f"exported {args.export}")


if __name__ == "__main__":
    main()

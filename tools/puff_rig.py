"""
Rig a sitting creature that only breathes and puffs up (the Lagoon Toad),
and key its two animations: a Blender script, run without opening
Blender's window.

    blender -b art_src/lagoon_toad.blend -P tools/puff_rig.py -- --save

Why: the toad never walks, so it needs no limb skeleton, only bones that
swell its body and throat and tilt its head. Tripo's animations target
humanoid skeletons (see the Fog Moth in docs/tripo-prompts.md), so the
model comes unrigged and everything is done here.

The model sits on the ground (its lowest point at z = 0 is the floor) and
faces -Y, as a glTF import from Tripo does. With the mesh's bounds
(front y0, back y1, height h, length L = y1 - y0), it adds:
- root: fixed, at the floor; holds the feet and the low legs, so they
  stay planted when the body swells;
- body (child of root): from the floor's centre straight up; scaling it
  swells the body upward and outward from the ground;
- head (child of body): from the neck toward the snout, tilted up for
  the puff;
- throat (child of body): a short bone inside the throat sac, under the
  chin, scaled to swell the sac.
Bone positions are fractions of the bounds (options below), checked on
the toad by rendering the puff.

Weights (computed here, not Blender's heat weighting, which can fail on
an AI mesh with loose parts), for a vertex at (y, z), each a smoothstep
s(a, b, v) from 0 at a to 1 at b:
    low    = 1 - s(0.06 h, 0.22 h, z)                          feet, low legs
    front  = how far the vertex is from the neck toward the snout,
             0 at the neck plane, 1 at the snout
    head   = s(0, 0.35, front) * s(0.40 h, 0.55 h, z)          above the jaw
    throat = exp(-d^2 / r^2), d from the throat centre (x counted at
             0.6, so the sac is wider than deep), r = --throat-r * L
    body   = the rest
each taken from what the lower ones leave, so they sum to 1 (low goes to
root).

Animations (24 fps, keyed on every frame; the actions are kept on save):
- sit (--sit-frames, a loop): breathing,
      body scale 1 + 0.025 sin(2 pi t), throat scale 1 + 0.12 sin(2 pi t)
- puff (--puff-frames, played once in the game over its 0.4 s warning):
      e = smoothstep(0, 0.75, t), then held:
      body scale (1 + 0.16 e) sideways and up, (1 + 0.08 e) lengthwise;
      throat scale 1 + 0.7 e; head pitched up 14 e degrees.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import argparse
import sys
from math import exp, pi, radians, sin

try:
    import bpy
    from mathutils import Quaternion, Vector
except ImportError:
    sys.exit("puff_rig.py runs inside Blender:\n"
             "  blender -b creature.blend -P tools/puff_rig.py -- --save")


def say(message):
    """Progress line."""
    print(f"[puff_rig] {message}", flush=True)


def parse_args():
    """Options after Blender's own '--'."""
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(prog="puff_rig.py")
    parser.add_argument("--sit-frames", type=int, default=48, help="one breath (24 fps)")
    parser.add_argument("--puff-frames", type=int, default=10, help="the puff (0.4 s at 24 fps)")
    parser.add_argument("--neck", default="0.30,0.62", help="head bone start: front fraction, height fraction")
    parser.add_argument("--throat", default="0.16,0.36", help="throat centre: front fraction, height fraction")
    parser.add_argument("--throat-r", type=float, default=0.14, help="throat radius, fraction of length")
    parser.add_argument("--save", action="store_true", help="save the .blend in place")
    parser.add_argument("--export", default="", help="also export a GLB with the actions")
    return parser.parse_args(argv)


def smooth(a, b, v):
    """Smoothstep from 0 at a to 1 at b."""
    t = min(1.0, max(0.0, (v - a) / (b - a)))
    return t * t * (3 - 2 * t)


def main():
    """Build the armature and weights, key sit and puff, save or export."""
    args = parse_args()
    scene = bpy.context.scene
    for ob in [o for o in scene.objects if o.type == "ARMATURE"]:
        bpy.data.objects.remove(ob)                       # rerun: start from the bare mesh
    mesh = next(o for o in scene.objects if o.type == "MESH")
    for modifier in [m for m in mesh.modifiers if m.type == "ARMATURE"]:
        mesh.modifiers.remove(modifier)
    mesh.vertex_groups.clear()
    world = [mesh.matrix_world @ v.co for v in mesh.data.vertices]
    y0, y1 = min(v.y for v in world), max(v.y for v in world)
    h = max(v.z for v in world)
    length = y1 - y0
    cy = (y0 + y1) / 2
    nf, nh = (float(v) for v in args.neck.split(","))
    tf, th = (float(v) for v in args.throat.split(","))
    neck = Vector((0, y0 + nf * length, nh * h))
    snout = Vector((0, y0, 0.78 * h))
    throat = Vector((0, y0 + tf * length, th * h))

    # -- armature -------------------------------------------------------------
    data = bpy.data.armatures.new("toad_rig")
    arm = bpy.data.objects.new("toad_rig", data)
    scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    root = data.edit_bones.new("root")
    root.head, root.tail = Vector((0, cy, 0)), Vector((0, cy + 0.1 * length, 0))
    body = data.edit_bones.new("body")
    body.head, body.tail = Vector((0, cy, 0)), Vector((0, cy, 0.7 * h))
    body.parent = root
    head = data.edit_bones.new("head")
    head.head, head.tail = neck, snout
    head.parent = body
    throat_bone = data.edit_bones.new("throat")
    throat_bone.head, throat_bone.tail = throat, throat + Vector((0, -0.08 * length, 0))
    throat_bone.parent = body
    bpy.ops.object.mode_set(mode="OBJECT")

    # -- weights --------------------------------------------------------------
    groups = {name: mesh.vertex_groups.new(name=name) for name in ("root", "body", "head", "throat")}
    radius = args.throat_r * length
    for i, v in enumerate(world):
        low = 1 - smooth(0.06 * h, 0.22 * h, v.z)
        front = (y0 + nf * length - v.y) / (nf * length)        # 0 at the neck, 1 at the snout
        head_w = smooth(0.0, 0.35, front) * smooth(0.40 * h, 0.55 * h, v.z)
        d2 = (v.y - throat.y) ** 2 + (v.z - throat.z) ** 2 + (0.6 * v.x) ** 2
        throat_w = exp(-d2 / (radius * radius)) * (1 - head_w)
        rest = max(0.0, 1 - low)
        head_w *= rest
        throat_w *= rest * (1 - head_w)
        body_w = max(0.0, rest - head_w - throat_w)
        for name, w in (("root", low), ("body", body_w), ("head", head_w), ("throat", throat_w)):
            if w > 0.001:
                groups[name].add([i], w, "REPLACE")
    modifier = mesh.modifiers.new("Armature", "ARMATURE")
    modifier.object = arm
    mesh.parent = arm
    mesh.matrix_parent_inverse = arm.matrix_world.inverted()

    # -- actions --------------------------------------------------------------
    for pose_bone in arm.pose.bones:
        pose_bone.rotation_mode = "QUATERNION"
    arm.animation_data_create()

    def key(name, frames, pose_at):
        old = bpy.data.actions.get(name)
        if old is not None:
            bpy.data.actions.remove(old)
        action = bpy.data.actions.new(name)
        action.use_fake_user = True
        arm.animation_data.action = action
        for frame in range(frames + 1):
            posed = pose_at(frame / frames)
            for pose_bone in arm.pose.bones:
                quat, scale = posed.get(pose_bone.name, (Quaternion(), (1, 1, 1)))
                pose_bone.rotation_quaternion = quat
                pose_bone.scale = scale
                pose_bone.keyframe_insert("rotation_quaternion", frame=frame)
                pose_bone.keyframe_insert("scale", frame=frame)

    def sit(t):
        breath = sin(2 * pi * t)
        b, s = 1 + 0.025 * breath, 1 + 0.12 * breath
        return {"body": (Quaternion(), (b, b, b)), "throat": (Quaternion(), (s, s, s))}

    def puff(t):
        e = smooth(0.0, 0.75, t)
        # bone axes: body's Y points up (its tail is above its head)
        wide, long = 1 + 0.16 * e, 1 + 0.08 * e
        s = 1 + 0.7 * e
        return {"body": (Quaternion(), (wide, wide, long)),
                "throat": (Quaternion(), (s, s, s)),
                "head": (Quaternion((1, 0, 0), radians(14) * e), (1, 1, 1))}

    key("sit", args.sit_frames, sit)
    key("puff", args.puff_frames, puff)
    scene.frame_start, scene.frame_end = 0, args.sit_frames
    counts = {name: sum(1 for v in mesh.data.vertices
                        if any(g.group == grp.index and g.weight > 0.5 for g in v.groups))
              for name, grp in groups.items()}
    say(f"bounds: front y {y0:+.2f}, back y {y1:+.2f}, height {h:.2f}")
    say(f"vertices mostly on each bone: {counts}")
    say(f"actions 'sit' ({args.sit_frames} frames), 'puff' ({args.puff_frames})")
    if args.save:
        bpy.ops.wm.save_mainfile()
        say(f"saved {bpy.data.filepath}")
    if args.export:
        bpy.ops.export_scene.gltf(filepath=args.export, export_format="GLB",
                                  export_animations=True, export_animation_mode="ACTIONS")
        say(f"exported {args.export}")


if __name__ == "__main__":
    main()

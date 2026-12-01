"""
Key a sitting creature's moves on a rig whose body is one bone (Tripo's
non-humanoid rig of the Lagoon Toad): breathing, a spit attack and a hop.
A Blender script, run without opening Blender's window.

    blender -b art_src/lagoon_toad.blend -P tools/toad_moves.py -- --save

Why: Tripo rigged the toad (a root bone carrying the body, a head chain,
leg chains) but its animation tools only made humanoid moves. So the
moves are keyed here. (tools/puff_rig.py, an earlier take that rigged the
unrigged model and swelled it, is kept as a fallback.)

The model sits on the floor (z = 0) and faces -Y. The parts, from the
rig (root = the bone without a parent):
- legs: the root's children whose chains reach the floor (a bone's head
  or tail below 10 % of the height);
- head: the root's children whose chains reach above 60 % of the height
  and aren't legs (the toad's are Head_0 and a spine chain ending at the
  brow);
- other root children (bones with no vertices) are left at rest.

Each frame sets a world transform W for the body (the root bone), about
a pivot P on the floor:
    W = T(P) R S T(-P)         (T translation, R rotation, S scale)
and the root's pose is W times its rest matrix. A leg is "planted" by a
factor p (1 on the ground, 0 in the air): its chain root gets
    W @ partial(W^-1, p) @ rest
so a planted leg stays where it was while the body moves above it, and a
leg in the air moves with the body. The head chains turn about their own
head (the neck) on top of W.

Moves (24 fps, keyed on every frame, the actions kept on save):
- sit (--sit-frames, a loop): the body scaled 1 + 2 % sin(2 pi t)
  upward and sideways about the floor's centre; the head nods 2 degrees;
- spit (--spit-frames, played once over the game's 0.4 s warning):
  rearing back over the first 65 % (the front up, about the hind feet,
  -12 degrees; the head up 10 more), then a snap over 20 % to leaning
  forward (+5 degrees, slid 3 % of the length forward, the head thrust
  down 16 degrees), then held: the glob leaves at the end;
- hop (--hop-frames): a crouch (down 3 % of the height), a hop of
  --hop-height of the height (a sine arc) with the legs off the ground,
  a heavy landing (down 4 %) and a settle; the head tips up in the air.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import argparse
import sys
from math import pi, radians, sin

try:
    import bpy
    from mathutils import Matrix, Quaternion, Vector
except ImportError:
    sys.exit("toad_moves.py runs inside Blender:\n"
             "  blender -b creature.blend -P tools/toad_moves.py -- --save")


def say(message):
    """Progress line."""
    print(f"[toad_moves] {message}", flush=True)


def parse_args():
    """Options after Blender's own '--'."""
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(prog="toad_moves.py")
    parser.add_argument("--sit-frames", type=int, default=48, help="one breath (24 fps)")
    parser.add_argument("--spit-frames", type=int, default=12, help="the spit (0.4 s = 10 frames, plus a hold)")
    parser.add_argument("--hop-frames", type=int, default=20, help="the hop")
    parser.add_argument("--hop-height", type=float, default=0.25, help="hop height, fraction of the height")
    parser.add_argument("--save", action="store_true", help="save the .blend in place")
    parser.add_argument("--export", default="", help="also export a GLB with the actions")
    return parser.parse_args(argv)


def smooth(a, b, v):
    """Smoothstep from 0 at a to 1 at b."""
    t = min(1.0, max(0.0, (v - a) / (b - a)))
    return t * t * (3 - 2 * t)


def subtree(bone):
    """The bone and all its descendants."""
    out = [bone]
    for child in bone.children:
        out += subtree(child)
    return out


def about(point, rotation=Quaternion(), scale=(1, 1, 1), offset=Vector()):
    """T(point + offset) R S T(-point), as a 4x4 matrix."""
    s = Matrix.Diagonal((*scale, 1.0))
    return (Matrix.Translation(point + offset) @ rotation.to_matrix().to_4x4() @ s
            @ Matrix.Translation(-point))


def partial(matrix, p):
    """The transform `matrix` applied only by the fraction p (0: identity)."""
    loc, rot, scale = matrix.decompose()
    return Matrix.LocRotScale(loc * p, Quaternion().slerp(rot, p),
                              Vector((1, 1, 1)).lerp(scale, p))


def main():
    """Find the parts, key sit, spit and hop, save or export."""
    args = parse_args()
    scene = bpy.context.scene
    arm = next(o for o in scene.objects if o.type == "ARMATURE")
    to_arm = arm.matrix_world.inverted()
    mesh = next(o for o in scene.objects if o.type == "MESH")
    verts = [mesh.matrix_world @ v.co for v in mesh.data.vertices]
    h = max(v.z for v in verts)
    y0, y1 = min(v.y for v in verts), max(v.y for v in verts)
    length = y1 - y0
    root = next(b for b in arm.data.bones if b.parent is None)

    def points(bone):
        return [arm.matrix_world @ p for b in subtree(bone) for p in (b.head_local, b.tail_local)]

    legs, heads = [], []
    for child in root.children:
        pts = points(child)
        if min(p.z for p in pts) < 0.1 * h:
            legs.append(child)
        elif max(p.z for p in pts) > 0.6 * h:
            heads.append(child)
    feet = [min(points(leg), key=lambda p: p.z) for leg in legs]
    hind = [f for f in feet if f.y > (y0 + y1) / 2] or feet
    pivot_hind = Vector((0, sum(f.y for f in hind) / len(hind), 0))
    centre = Vector((0, (y0 + y1) / 2, 0))
    neck = {b.name: arm.matrix_world @ b.head_local for b in heads}
    say(f"legs: {[b.name for b in legs]}")
    say(f"head chains: {[b.name for b in heads]}")

    for pose_bone in arm.pose.bones:
        pose_bone.rotation_mode = "QUATERNION"
    arm.animation_data_create()

    def pose(world_body, head_rotation, planted):
        """Set the root, head chains and legs for one frame (world space)."""
        for pose_bone in arm.pose.bones:
            pose_bone.matrix_basis = Matrix.Identity(4)
        body = to_arm @ world_body @ arm.matrix_world             # in armature space
        arm.pose.bones[root.name].matrix = body @ root.matrix_local
        bpy.context.view_layer.update()
        for bone in heads:
            turn = to_arm @ about(neck[bone.name], head_rotation) @ arm.matrix_world
            arm.pose.bones[bone.name].matrix = body @ turn @ bone.matrix_local
        for bone in legs:
            arm.pose.bones[bone.name].matrix = body @ partial(body.inverted(), planted) @ bone.matrix_local
        bpy.context.view_layer.update()

    def key(name, frames, at):
        old = bpy.data.actions.get(name)
        if old is not None:
            bpy.data.actions.remove(old)
        action = bpy.data.actions.new(name)
        action.use_fake_user = True
        arm.animation_data.action = action
        for frame in range(frames + 1):
            pose(*at(frame / frames))
            for pose_bone in arm.pose.bones:
                for path in ("location", "rotation_quaternion", "scale"):
                    pose_bone.keyframe_insert(path, frame=frame)

    pitch = lambda degrees: Quaternion((1, 0, 0), radians(degrees))   # + tips the front down

    def sit(t):
        b = 1 + 0.02 * sin(2 * pi * t)
        return about(centre, scale=(b, 1, b)), pitch(-2 * sin(2 * pi * t)), 1.0

    def spit(t):
        rear = smooth(0.0, 0.65, t)
        snap = smooth(0.65, 0.85, t)
        lean = -12 * rear * (1 - snap) + 5 * snap
        body = about(pivot_hind, pitch(lean), offset=Vector((0, -0.03 * length * snap, 0)))
        head = pitch(-10 * rear * (1 - snap) + 16 * snap)
        return body, head, 1.0

    def hop(t):
        crouch = smooth(0.0, 0.2, t) * (1 - smooth(0.2, 0.3, t))
        air = sin(pi * min(1.0, max(0.0, (t - 0.25) / 0.4)))           # 0.25 -> 0.65
        land = smooth(0.62, 0.7, t) * (1 - smooth(0.75, 1.0, t))
        z = -0.03 * h * crouch + args.hop_height * h * air - 0.04 * h * land
        body = about(centre, offset=Vector((0, 0, z)))
        planted = 1.0 - smooth(0.25, 0.32, t) * (1 - smooth(0.58, 0.65, t))
        return body, pitch(-8 * air), planted

    key("sit", args.sit_frames, sit)
    key("spit", args.spit_frames, spit)
    key("hop", args.hop_frames, hop)
    arm.animation_data.action = bpy.data.actions["sit"]
    say(f"actions 'sit' ({args.sit_frames}), 'spit' ({args.spit_frames}), 'hop' ({args.hop_frames})")
    if args.save:
        bpy.ops.wm.save_mainfile()
        say(f"saved {bpy.data.filepath}")
    if args.export:
        bpy.ops.export_scene.gltf(filepath=args.export, export_format="GLB",
                                  export_animations=True, export_animation_mode="ACTIONS")
        say(f"exported {args.export}")


if __name__ == "__main__":
    main()

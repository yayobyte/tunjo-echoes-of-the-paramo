"""
Render a rigged, animated character (e.g. a Tripo AI export) into sprite
frames: a Blender script, run without opening Blender's window.

    blender -b hero.blend -P tools/render_sprites.py -- \\
        --out art_src/renders/tunjo --size 256 --fps 12 --actions idle,run,jump

    blender -b hero.blend -P tools/render_sprites.py -- --list
        (prints the armature and the names of its actions, then stops)

Then pack the frames for the game with tools/pack_sheets.py. The README's
"Sprite pipeline" section walks through the whole thing for a Blender
beginner.

What it does, in order:
1. Finds the armature (the character's skeleton) and its meshes: those
   with an Armature modifier pointing at it, or parented to it. Any other
   visible object is hidden from the render.
2. Picks the actions to render. --actions takes game names; each one is
   matched to a Blender action by name, ignoring case and prefixes such as
   "Armature|" (so "run" finds "Armature|Run_Loop"). Give an exact action
   with game_name=Action Name, e.g. --actions "idle=Idle_02,run=Run".
   A frame range after "@" takes only part of an action, so one motion can
   give two game animations, e.g. a full jump:
       --actions "jump=Jump@15-23,fall=Jump@23-30"
   (the frames are Blender's, as --list shows the action's range).
   --in-place run,hurt (or "all") removes the sideways travel of those
   animations: on every frame the character is slid so its hips stay over
   its origin, where the feet anchor is (up and down movement is kept). Many
   Tripo and Mixamo presets run or stagger forward, which would make the
   shared camera zoom out and the character tiny.
3. Frames the character ONCE for all actions: it plays every action,
   measures the deformed meshes' bounds on each sampled frame, and fits an
   orthographic side camera around the union of those bounds. The same
   camera for every action means the character's size and the floor line
   never jump between animations.
4. Applies a toon look to every material: a diffuse shader turned into a
   brightness (Shader to RGB), cut into --bands flat bands by a constant
   color ramp, multiplied by the original base color and emitted. Plus an
   inverted-hull outline: a Solidify modifier with flipped normals and a
   black, backface-culled material, --outline thick (a fraction of the
   character's height).
5. Renders each sampled frame with EEVEE, transparent background, to
   <out>/<game name>/<game name>_0001.png ...
6. Writes <out>/meta.json: frame size, fps, the ANCHOR (the pixel under the
   character's feet, where the game puts its feet) and the frame counts.

The camera looks along +X: screen right is Blender's -Y, which is where a
glTF/GLB import (like Tripo's) faces. If the character faces the wrong
way, add --turn 180 (or 90 / -90 if you see its front or back).

The .blend file is never saved: every change exists only while rendering.
Blender 4.2 or newer (tested with 5.3).

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import argparse
import json
import sys
from math import radians
from pathlib import Path

try:
    import bpy
    from mathutils import Vector
except ImportError:
    sys.exit("render_sprites.py runs inside Blender:\n"
             "  blender -b file.blend -P tools/render_sprites.py -- --out <folder>")


def fail(message):
    """Print a clear error and stop Blender."""
    print(f"\n[render_sprites] ERROR: {message}\n", flush=True)
    sys.exit(1)


def say(message):
    """Progress line."""
    print(f"[render_sprites] {message}", flush=True)


def parse_args():
    """Options after Blender's own '--'."""
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(prog="render_sprites.py")
    parser.add_argument("--out", help="output folder for the frames and meta.json")
    parser.add_argument("--actions", default="",
                        help="comma-separated game names, or name=Blender action, optionally "
                             "with @start-end frames (default: all)")
    parser.add_argument("--size", type=int, default=256, help="frame size in pixels (square)")
    parser.add_argument("--fps", type=float, default=12, help="frames per second to sample")
    parser.add_argument("--bands", type=int, default=3, help="toon shading bands (2-4)")
    parser.add_argument("--outline", type=float, default=0.012,
                        help="outline thickness as a fraction of the character's height (0 = none)")
    parser.add_argument("--margin", type=float, default=0.06, help="empty border around the character")
    parser.add_argument("--turn", type=float, default=0.0,
                        help="degrees to turn the character before rendering (wrong facing)")
    parser.add_argument("--in-place", default="",
                        help="game names (comma-separated, or 'all') whose sideways travel "
                             "is removed")
    parser.add_argument("--no-toon", action="store_true", help="keep the original materials")
    parser.add_argument("--list", action="store_true", help="list the armature and actions, then stop")
    args = parser.parse_args(argv)
    if not args.list and not args.out:
        parser.error("--out is required (or use --list)")
    return args


# -- the character -------------------------------------------------------------

def find_character():
    """(armature, [meshes]) of the scene's character."""
    scene = bpy.context.scene
    armatures = [o for o in scene.objects if o.type == "ARMATURE"]
    if not armatures:
        fail("no armature in this file. Export the character from Tripo WITH its rig and "
             "animations (FBX or GLB), import it into Blender, and save the .blend.")

    def meshes_of(arm):
        """Meshes deformed by, or parented to, this armature."""
        return [o for o in scene.objects if o.type == "MESH" and (
            o.parent == arm or any(m.type == "ARMATURE" and m.object == arm for m in o.modifiers))]
    armature = max(armatures, key=lambda a: len(meshes_of(a)))
    meshes = meshes_of(armature)
    if not meshes:
        fail(f"the armature '{armature.name}' has no meshes attached (no Armature modifier "
             f"or parent). Is the character's body a separate, unrigged object?")
    return armature, meshes


def hide_extras(meshes):
    """Keep only the character in the render. Anything else that would show
    (e.g. the "Icosphere" that Blender's glTF importer adds as a bone display
    shape, or a ground plane from the export) is hidden from rendering."""
    for obj in bpy.context.scene.objects:
        if obj.type in ("MESH", "CURVE", "SURFACE", "META", "FONT") and obj not in meshes:
            obj.hide_render = True
            say(f"not rendering '{obj.name}' (not part of the character)")


def normalize(name):
    """'Armature|Run_Loop' -> 'run_loop' (for matching)."""
    return name.split("|")[-1].strip().lower()


def split_range(wanted):
    """'Jump@15-23' -> ('Jump', (15, 23)); 'Jump' -> ('Jump', None)."""
    name, at, frames = wanted.rpartition("@")
    start, dash, end = frames.partition("-")
    if at and dash and start.strip().isdigit() and end.strip().isdigit():
        first, last = int(start), int(end)
        if last < first:
            fail(f"frame range @{frames} ends before it starts")
        return name.strip(), (first, last)
    return wanted, None


def pick_actions(spec):
    """[(game name, bpy action, frame range or None)] for the --actions option."""
    actions = list(bpy.data.actions)
    if not actions:
        fail("the file has no actions (animations). In Tripo, add animation presets before "
             "exporting, or check the importer's 'Animation' option.")
    if not spec:
        return [(normalize(a.name).replace(" ", "_"), a, None) for a in actions]
    chosen = []
    for item in (s.strip() for s in spec.split(",") if s.strip()):
        game_name, _, wanted = item.partition("=")
        wanted, frame_range = split_range(wanted.strip() or game_name)
        exact = [a for a in actions if a.name == wanted]
        loose = [a for a in actions if normalize(a.name) == wanted.lower()] or \
                [a for a in actions if wanted.lower() in normalize(a.name)]
        found = exact or loose
        if not found:
            names = ", ".join(repr(a.name) for a in actions)
            fail(f"no action matches '{wanted}'. The actions in this file are: {names}. "
                 f"Use --actions \"{game_name.strip()}=<one of those names>\".")
        if len(found) > 1 and not exact:
            say(f"'{wanted}' matches several actions; using '{found[0].name}'")
        chosen.append((game_name.strip(), found[0], frame_range))
    return chosen


def use_action(armature, action):
    """Make action the armature's active animation (and silence the NLA)."""
    data = armature.animation_data or armature.animation_data_create()
    for track in data.nla_tracks:
        track.mute = True
    data.action = action
    slots = getattr(action, "slots", None)           # Blender 4.4+: slotted actions
    if slots and hasattr(data, "action_slot"):
        objects = [s for s in slots if getattr(s, "target_id_type", "OBJECT") == "OBJECT"]
        if objects:
            data.action_slot = objects[0]


def sample_frames(action, fps, frame_range=None):
    """The scene frames to render for an action (or part of it), at the
    requested fps."""
    scene = bpy.context.scene
    scene_fps = scene.render.fps / scene.render.fps_base
    step = max(1.0, scene_fps / fps)
    start, end = frame_range or (int(round(v)) for v in action.frame_range)
    frames, f = [], float(start)
    while f <= end + 1e-6:
        frames.append(int(round(f)))
        f += step
    return frames or [start]


def root_bone(armature):
    """The hips (or the first parentless bone): the bone that carries travel."""
    for bone in armature.data.bones:
        if "hips" in bone.name.lower():
            return bone.name
    return next(b.name for b in armature.data.bones if b.parent is None)


class Pin:
    """Keeps the root bone horizontally over the armature's origin (where
    the feet anchor is measured from), by sliding the whole armature on
    every frame. Up and down movement is untouched (see --in-place)."""

    def __init__(self, armature, active):
        self.armature, self.active = armature, active
        self.base = armature.location.copy()
        self.bone = root_bone(armature)

    def root(self):
        """The root bone's head in world space."""
        return self.armature.matrix_world @ self.armature.pose.bones[self.bone].head

    def show(self, frame, first=False):
        """Go to frame; if active, cancel the root's sideways offset.
        (first is accepted for symmetry with the callers; the target is the
        origin, the same for every frame.)"""
        self.armature.location = self.base
        bpy.context.scene.frame_set(frame)
        if not self.active:
            return
        bpy.context.view_layer.update()
        here = self.root()
        origin = self.armature.matrix_world.translation
        self.armature.location = self.base - Vector((here.x - origin.x, here.y - origin.y, 0.0))
        bpy.context.view_layer.update()


def wants_pin(spec, game_name):
    """True if --in-place lists this game animation (or says 'all')."""
    names = {n.strip() for n in spec.split(",") if n.strip()}
    return "all" in names or game_name in names


def measure(armature, meshes, actions, fps, in_place=""):
    """World-space bounds (min, max Vectors) over every sampled frame."""
    low = Vector((1e9, 1e9, 1e9))
    high = Vector((-1e9, -1e9, -1e9))
    for game_name, action, frame_range in actions:
        use_action(armature, action)
        pin = Pin(armature, wants_pin(in_place, game_name))
        for i, frame in enumerate(sample_frames(action, fps, frame_range)):
            pin.show(frame, first=i == 0)
            depsgraph = bpy.context.evaluated_depsgraph_get()
            for mesh in meshes:
                evaluated = mesh.evaluated_get(depsgraph)
                for corner in evaluated.bound_box:
                    p = evaluated.matrix_world @ Vector(corner)
                    low = Vector(map(min, low, p))
                    high = Vector(map(max, high, p))
        armature.location = pin.base
    if high.z <= low.z:
        fail("the character has no size (empty meshes?)")
    return low, high


# -- look -------------------------------------------------------------------------

def socket(sockets, name, kind=None):
    """A node socket by name (and type, for nodes with same-named sockets)."""
    for s in sockets:
        if s.name == name and (kind is None or s.type == kind):
            return s
    raise KeyError(name)


def ensure_nodes(material):
    """Give a material its node tree. Blender 5 always has one (and is
    deprecating use_nodes, so it's only touched when the tree is missing,
    as in 4.x)."""
    if material.node_tree is None:
        material.use_nodes = True


def toonify(material, bands):
    """Replace the material's shading with flat toon bands (see the docstring)."""
    ensure_nodes(material)
    nodes, links = material.node_tree.nodes, material.node_tree.links
    output = next((n for n in nodes if n.type == "OUTPUT_MATERIAL"), None) or \
        nodes.new("ShaderNodeOutputMaterial")
    principled = next((n for n in nodes if n.type == "BSDF_PRINCIPLED"), None)
    base_link, base_value = None, (0.8, 0.8, 0.8, 1.0)
    if principled:
        base = socket(principled.inputs, "Base Color")
        base_value = tuple(base.default_value)
        if base.is_linked:
            base_link = base.links[0].from_socket

    diffuse = nodes.new("ShaderNodeBsdfDiffuse")
    to_rgb = nodes.new("ShaderNodeShaderToRGB")
    links.new(diffuse.outputs["BSDF"], to_rgb.inputs["Shader"])
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    elements = ramp.color_ramp.elements
    bands = max(2, min(4, bands))
    while len(elements) < bands:
        elements.new(0.5)
    for i, element in enumerate(elements):
        element.position = 0.0 if i == 0 else 0.15 + 0.6 * i / bands
        shade = 0.45 + 0.55 * i / (bands - 1)          # darkest band 45 % bright
        element.color = (shade, shade, shade, 1.0)
    links.new(to_rgb.outputs["Color"], ramp.inputs["Fac"])

    mix = nodes.new("ShaderNodeMix")
    mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
    socket(mix.inputs, "Factor", "VALUE").default_value = 1.0
    a, b = socket(mix.inputs, "A", "RGBA"), socket(mix.inputs, "B", "RGBA")
    if base_link:
        links.new(base_link, a)
    else:
        a.default_value = base_value
    links.new(ramp.outputs["Color"], b)
    emission = nodes.new("ShaderNodeEmission")
    links.new(socket(mix.outputs, "Result", "RGBA"), emission.inputs["Color"])
    links.new(emission.outputs["Emission"], output.inputs["Surface"])


def outline_material():
    """Black, emission-only, backface-culled: the inverted hull's look."""
    material = bpy.data.materials.new("SpriteOutline")
    ensure_nodes(material)
    nodes = material.node_tree.nodes
    nodes.clear()
    emission = nodes.new("ShaderNodeEmission")
    emission.inputs["Color"].default_value = (0.02, 0.015, 0.01, 1.0)
    output = nodes.new("ShaderNodeOutputMaterial")
    material.node_tree.links.new(emission.outputs["Emission"], output.inputs["Surface"])
    material.use_backface_culling = True
    return material


def add_outline(mesh, material, world_thickness):
    """Inverted hull: a slightly bigger, inside-out copy of the mesh."""
    if material.name not in mesh.data.materials:
        mesh.data.materials.append(material)
    scale = max(mesh.matrix_world.to_scale())
    modifier = mesh.modifiers.new("SpriteOutline", "SOLIDIFY")   # after the Armature one
    modifier.thickness = world_thickness / max(scale, 1e-6)
    modifier.offset = 1.0                  # grow outward
    modifier.use_flip_normals = True       # inside out: only the rim shows
    modifier.use_rim = False
    modifier.material_offset = len(mesh.data.materials)   # clamps to the outline material


# -- camera, light, render ------------------------------------------------------------

def setup_scene(args, low, high, armature):
    """Camera, light and render settings; returns the anchor pixel (x, y)."""
    scene = bpy.context.scene
    size = args.size
    height, width = high.z - low.z, high.y - low.y
    ortho = max(height, width) * (1 + 2 * args.margin)
    cy, cz = (low.y + high.y) / 2, (low.z + high.z) / 2

    camera_data = bpy.data.cameras.new("SpriteCamera")
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = ortho
    camera_data.clip_start = 0.01
    camera_data.clip_end = (high.x - low.x) * 4 + 100
    camera = bpy.data.objects.new("SpriteCamera", camera_data)
    scene.collection.objects.link(camera)
    camera.location = (low.x - (high.x - low.x) - 10, cy, cz)
    camera.rotation_euler = (radians(90), 0, radians(-90))     # look along +X, Z up
    scene.camera = camera

    sun_data = bpy.data.lights.new("SpriteSun", "SUN")
    sun_data.energy = 3.0
    sun = bpy.data.objects.new("SpriteSun", sun_data)
    scene.collection.objects.link(sun)
    # Light from the camera's side, above and slightly in front of the character.
    sun.rotation_euler = Vector((1.0, -0.35, -0.9)).to_track_quat("-Z", "Y").to_euler()

    engines = bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items.keys()
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines \
        else "BLENDER_EEVEE"
    scene.render.film_transparent = True
    scene.render.resolution_x = scene.render.resolution_y = size
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Standard"      # flat colors stay flat

    # Anchor: where the feet (lowest point) are, below the armature's origin.
    # Screen x grows toward -Y; screen y grows downward (toward -Z).
    root_y = armature.matrix_world.translation.y
    anchor_x = size / 2 + (cy - root_y) / ortho * size
    anchor_y = size / 2 + (cz - low.z) / ortho * size
    return round(anchor_x, 1), round(anchor_y, 1)


def main():
    """Parse, inspect, set up, render, write meta.json."""
    args = parse_args()
    armature, meshes = find_character()
    if args.list:
        say(f"armature: {armature.name}  meshes: {', '.join(m.name for m in meshes)}")
        for action in bpy.data.actions:
            start, end = action.frame_range
            say(f"  action '{action.name}'  frames {start:.0f}-{end:.0f}")
        return
    actions = pick_actions(args.actions)
    hide_extras(meshes)
    if args.turn:
        # glTF imports use quaternion rotation, which ignores rotation_euler:
        # switch to Euler first (Blender converts the current rotation).
        armature.rotation_mode = "XYZ"
        armature.rotation_euler.z += radians(args.turn)
    say(f"armature '{armature.name}', {len(meshes)} mesh(es), actions: "
        + ", ".join(f"{g} <- '{a.name}'" + (f" @{r[0]}-{r[1]}" if r else "")
                    for g, a, r in actions))

    low, high = measure(armature, meshes, actions, args.fps, args.in_place)
    say(f"character bounds: {high.y - low.y:.2f} wide, {high.z - low.z:.2f} tall")
    if not args.no_toon:
        done = set()
        for mesh in meshes:
            for material in mesh.data.materials:
                if material and material.name not in done:
                    toonify(material, args.bands)
                    done.add(material.name)
        if args.outline > 0:
            outline = outline_material()
            for mesh in meshes:
                add_outline(mesh, outline, args.outline * (high.z - low.z))
    anchor = setup_scene(args, low, high, armature)

    out = Path(bpy.path.abspath(args.out)).resolve()
    out.mkdir(parents=True, exist_ok=True)
    meta = {"format": "tunjo-render/1", "size": [args.size, args.size], "fps": args.fps,
            "anchor": list(anchor), "actions": {}}
    scene = bpy.context.scene
    for game_name, action, frame_range in actions:
        use_action(armature, action)
        folder = out / game_name
        folder.mkdir(exist_ok=True)
        for old in folder.glob("*.png"):
            old.unlink()                       # a re-render replaces the old frames
        frames = sample_frames(action, args.fps, frame_range)
        pin = Pin(armature, wants_pin(args.in_place, game_name))
        for i, frame in enumerate(frames, 1):
            pin.show(frame, first=i == 1)
            scene.render.filepath = str(folder / f"{game_name}_{i:04d}.png")
            bpy.ops.render.render(write_still=True)
        armature.location = pin.base
        meta["actions"][game_name] = {"frames": len(frames), "source": action.name,
                                      "range": list(frame_range) if frame_range else None}
        say(f"{game_name}: {len(frames)} frames")
    (out / "meta.json").write_text(json.dumps(meta, indent=2))
    say(f"done: {out}  (anchor at {anchor[0]}, {anchor[1]} px)")
    say("next: .venv/bin/python tools/pack_sheets.py --in "
        f"{args.out} --out assets/sprites/<entity> --height <px>")


main()

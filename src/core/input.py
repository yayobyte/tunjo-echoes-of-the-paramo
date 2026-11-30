"""
Input mapping: turns keyboard and controller state into game *actions*.

The rest of the game never asks "is Space down?". It asks "is jump held?",
so bindings can change in data/bindings.json without touching code.

Devices:
- Keyboard: KEYDOWN events give presses (a quick tap is never lost between
  frames); pygame.key.get_pressed() gives what is held.
- Controller: SDL's GameController API, so "a" is the bottom face button on
  every Xbox-style pad: an Xbox pad on macOS, or the ROG Ally X under Steam
  Input on Bazzite. Pads SDL doesn't recognize fall back to raw joystick
  buttons, axis 0/1 and hat 0.
- Hot-plug: a controller connected or disconnected mid-game is picked up on
  the next device event.
- Steam's virtual pad: on Bazzite, InputPlumber hides the Ally X's own pad
  and Steam Input re-exposes it as a virtual Xbox 360 pad (USB id
  28de:11ff). SDL ignores that pad unless the hint
  SDL_GAMECONTROLLER_ALLOW_STEAM_VIRTUAL_GAMEPAD is set, so the game would
  see no controller at all. The hint is set below (unless Steam already
  set it) before pygame starts its joystick subsystem.
  The pads found are printed for tunjo.sh's launch log.

Presses reach two consumers at different rates:
- frame_pressed: this frame's presses, for UI and dev keys;
- pending presses: kept until the next physics step consumes them, so a
  press is never lost when a frame runs zero physics steps or duplicated
  when it runs several.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import json
import os
import time
from dataclasses import dataclass

# Must be set before pygame.init() enumerates the pads (see the docstring).
os.environ.setdefault("SDL_GAMECONTROLLER_ALLOW_STEAM_VIRTUAL_GAMEPAD", "1")

import pygame  # noqa: E402
from pygame._sdl2 import controller as sdl_controller  # noqa: E402

AXIS_MAX = 32767.0  # GameController axes range from -32768 to 32767

CONTROLLER_BUTTONS = {
    "a": pygame.CONTROLLER_BUTTON_A,
    "b": pygame.CONTROLLER_BUTTON_B,
    "x": pygame.CONTROLLER_BUTTON_X,
    "y": pygame.CONTROLLER_BUTTON_Y,
    "back": pygame.CONTROLLER_BUTTON_BACK,
    "start": pygame.CONTROLLER_BUTTON_START,
    "leftshoulder": pygame.CONTROLLER_BUTTON_LEFTSHOULDER,
    "rightshoulder": pygame.CONTROLLER_BUTTON_RIGHTSHOULDER,
    "dpad_up": pygame.CONTROLLER_BUTTON_DPAD_UP,
    "dpad_down": pygame.CONTROLLER_BUTTON_DPAD_DOWN,
    "dpad_left": pygame.CONTROLLER_BUTTON_DPAD_LEFT,
    "dpad_right": pygame.CONTROLLER_BUTTON_DPAD_RIGHT,
}

# How controller buttons are named on screen (Xbox layout, as on the Ally X).
BUTTON_LABELS = {
    "a": "A", "b": "B", "x": "X", "y": "Y", "back": "View", "start": "Menu",
    "leftshoulder": "LB", "rightshoulder": "RB", "dpad_up": "D-pad up",
    "dpad_down": "D-pad down", "dpad_left": "D-pad left", "dpad_right": "D-pad right",
}

DEVICE_EVENTS = (pygame.JOYDEVICEADDED, pygame.JOYDEVICEREMOVED,
                 pygame.CONTROLLERDEVICEADDED, pygame.CONTROLLERDEVICEREMOVED)


@dataclass(frozen=True)
class StepInput:
    """Snapshot of the input that one physics step needs."""

    move_x: float        # -1..1 (analog stick or digital keys)
    up: bool
    down: bool
    jump_held: bool
    jump_pressed: bool   # True on exactly one physics step per press
    attack_pressed: bool = False
    up_pressed: bool = False      # rest at an altar
    heal_held: bool = False


class InputMapper:
    """Reads keyboard and controllers and exposes held/pressed actions."""

    def __init__(self, bindings_path):
        """Load bindings from JSON and open any controller already connected."""
        with open(bindings_path, encoding="utf-8") as file:
            bindings = json.load(file)
        self.key_bindings = {
            action: {pygame.key.key_code(name) for name in names}
            for action, names in bindings["keyboard"].items()
        }
        self.pad_bindings = {
            action: [CONTROLLER_BUTTONS[name] for name in names]
            for action, names in bindings["controller"].items()
        }
        self.raw_bindings = bindings.get("raw_buttons", {})
        self.deadzone = float(bindings.get("stick_deadzone", 0.35))

        self.held = set()
        self.frame_pressed = set()
        self._pending = set()
        self._prev_pad_held = set()
        self.move_x = 0.0
        self.last_device = "keyboard"

        self.controllers = []   # recognized pads (SDL GameController)
        self.joysticks = []     # unrecognized pads (raw joystick)
        pygame.joystick.init()
        sdl_controller.init()
        self.scan_devices()

    # -- devices -------------------------------------------------------------

    def scan_devices(self):
        """(Re)open every connected pad; called at start and on hot-plug."""
        self.controllers, self.joysticks = [], []
        for index in range(pygame.joystick.get_count()):
            if sdl_controller.is_controller(index):
                self.controllers.append(sdl_controller.Controller(index))
            else:
                self.joysticks.append(pygame.joystick.Joystick(index))
        # For tunjo.sh's launch log (in Game Mode the terminal is invisible).
        names = ([f"{pad.name} (controller)" for pad in self.controllers]
                 + [f"{joy.get_name()} (joystick)" for joy in self.joysticks])
        print(f"[game {time.strftime('%H:%M:%S')}] pads: "
              f"{', '.join(names) if names else 'none'}", flush=True)

    # -- per-frame update ----------------------------------------------------

    def process_event(self, event):
        """Feed one pygame event: key presses and device hot-plug."""
        if event.type == pygame.KEYDOWN:
            for action, keys in self.key_bindings.items():
                if event.key in keys:
                    self._press(action)
                    self.last_device = "keyboard"
        elif event.type in DEVICE_EVENTS:
            self.scan_devices()

    def begin_frame(self):
        """Clear last frame's presses. Call before processing events."""
        self.frame_pressed = set()

    def update(self):
        """Poll held state after the events of this frame were processed."""
        keys = pygame.key.get_pressed()
        key_held = {action for action, codes in self.key_bindings.items()
                    if any(keys[code] for code in codes)}

        pad_held, stick_x = self._poll_pads()
        for action in pad_held - self._prev_pad_held:   # edge: just pressed
            self._press(action)
            self.last_device = "controller"
        self._prev_pad_held = pad_held

        self.held = key_held | pad_held
        digital_x = ("right" in self.held) - ("left" in self.held)
        # The analog stick wins when pushed past the dead zone; otherwise
        # keys and D-pad give -1, 0 or 1.
        self.move_x = stick_x if stick_x else float(digital_x)

    def _press(self, action):
        """Record a press for both the frame and the next physics step."""
        self.frame_pressed.add(action)
        self._pending.add(action)

    def _poll_pads(self):
        """Return (held actions, stick x) from every connected pad."""
        held = set()
        stick_x = 0.0
        for pad in self.controllers:
            for action, buttons in self.pad_bindings.items():
                if any(pad.get_button(button) for button in buttons):
                    held.add(action)
            x = pad.get_axis(pygame.CONTROLLER_AXIS_LEFTX) / AXIS_MAX
            y = pad.get_axis(pygame.CONTROLLER_AXIS_LEFTY) / AXIS_MAX
            stick_x = stick_x or self._apply_deadzone(x)
            self._stick_directions(x, y, held)
        for joy in self.joysticks:
            for action, indices in self.raw_bindings.items():
                if any(i < joy.get_numbuttons() and joy.get_button(i)
                       for i in indices):
                    held.add(action)
            if joy.get_numaxes() >= 2:
                x, y = joy.get_axis(0), joy.get_axis(1)
                stick_x = stick_x or self._apply_deadzone(x)
                self._stick_directions(x, y, held)
            if joy.get_numhats():
                hat_x, hat_y = joy.get_hat(0)
                if hat_x < 0: held.add("left")
                if hat_x > 0: held.add("right")
                if hat_y > 0: held.add("up")
                if hat_y < 0: held.add("down")
        return held, stick_x

    def _apply_deadzone(self, value):
        """0 inside the dead zone; outside it, rescaled so it starts at 0."""
        if abs(value) < self.deadzone:
            return 0.0
        sign = 1.0 if value > 0 else -1.0
        return sign * min(1.0, (abs(value) - self.deadzone) / (1.0 - self.deadzone))

    def _stick_directions(self, x, y, held):
        """Treat a pushed stick as digital directions too (menus, aiming)."""
        if x < -self.deadzone: held.add("left")
        if x > self.deadzone: held.add("right")
        if y < -self.deadzone: held.add("up")
        if y > self.deadzone: held.add("down")

    # -- consumers -----------------------------------------------------------

    def clear_presses(self):
        """Forget presses not yet consumed (used when screens change)."""
        self.frame_pressed = set()
        self._pending.clear()

    def take_step_input(self):
        """Input for one physics step; consumes the pending presses."""
        step = StepInput(
            move_x=self.move_x,
            up="up" in self.held,
            down="down" in self.held,
            jump_held="jump" in self.held,
            jump_pressed="jump" in self._pending,
            attack_pressed="attack" in self._pending,
            up_pressed="up" in self._pending,
            heal_held="heal" in self.held,
        )
        self._pending.clear()
        return step

    def action_names(self, action):
        """(keyboard keys, controller buttons) bound to an action, as text.

        "move" is the left/right pair; "up" also lists the stick.
        """
        if action == "move":
            pairs = zip(self._key_names("left"), self._key_names("right"))
            return "  or  ".join(f"{a} / {b}" for a, b in pairs), "Left stick / D-pad"
        keys = " / ".join(self._key_names(action)) or "-"
        names = {code: name for name, code in CONTROLLER_BUTTONS.items()}
        buttons = [BUTTON_LABELS[names[b]] for b in self.pad_bindings.get(action, [])]
        if action in ("up", "down"):
            buttons = ["Left stick " + action] + buttons
        return keys, " / ".join(buttons) or "-"

    def _key_names(self, action):
        """Readable names of the keys bound to an action."""
        return [pygame.key.name(code).capitalize() for code in sorted(self.key_bindings.get(action, ()))]

    def describe(self):
        """Text lines for the debug overlay: devices and raw state."""
        lines = [f"input: last={self.last_device} move_x={self.move_x:+.2f} "
                 f"held={sorted(self.held)}"]
        # Steam sets these when it launches a game: SteamGameId says it came
        # from Steam, SDL_GAMECONTROLLERCONFIG carries Steam Input's mapping
        # of its virtual pad for SDL (which pygame uses).
        lines.append(f"steam: launched={'yes' if os.environ.get('SteamGameId') else 'no'} "
                     f"sdl_mapping={'yes' if os.environ.get('SDL_GAMECONTROLLERCONFIG') else 'no'}")
        names = {code: name for name, code in CONTROLLER_BUTTONS.items()}
        for pad in self.controllers:
            buttons = [names[b] for b in names if pad.get_button(b)]
            lx = pad.get_axis(pygame.CONTROLLER_AXIS_LEFTX) / AXIS_MAX
            ly = pad.get_axis(pygame.CONTROLLER_AXIS_LEFTY) / AXIS_MAX
            lines.append(f"pad '{pad.name}': {buttons} stick=({lx:+.2f},{ly:+.2f})")
        for joy in self.joysticks:
            buttons = [i for i in range(joy.get_numbuttons()) if joy.get_button(i)]
            lines.append(f"raw '{joy.get_name()}': buttons={buttons}")
        if not (self.controllers or self.joysticks):
            lines.append("no controller connected")
        return lines

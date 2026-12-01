"""
Camera: which part of the room is on screen.

Three ideas, applied in order every physics step:

1. Look-ahead: the camera aims a little ahead of where Tunjo faces, so the
   player sees what is coming. The offset eases in, so turning around
   doesn't snap the view.
2. Dead zone: inside a central box the target can move without moving the
   camera. Only when it leaves the box is the camera dragged along, which
   removes jitter from small steps and hops.
3. Smoothing: the camera moves toward its goal with exponential decay,
       pos <- pos + (goal - pos) * (1 - e^(-k*dt))
   which behaves the same at any frame rate (unlike a fixed lerp factor).

Finally the view is clamped to the room bounds; a room smaller than the
screen is centered. A camera is a translation: screen = (world - offset) * WORLD_SCALE.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

from math import exp

from src.core.config import WORLD_SCALE

# Distances in room pixels, tuned for the 640x360 view (config.VIEW_W/H).
LOOK_AHEAD = 70.0           # px ahead of the facing direction
LOOK_AHEAD_SPEED = 3.0      # how fast the look-ahead eases in (1/s)
DEAD_ZONE_W = 56.0          # dead zone size around the screen center
DEAD_ZONE_H = 74.0
VERTICAL_BIAS = -30.0       # show more above Tunjo than below
FOLLOW_SPEED = 7.0          # smoothing constant k (1/s)


class Camera:
    """Tracks a target inside room bounds; gives the drawing offset."""

    def __init__(self, view_w, view_h):
        """Create a camera with the size of the internal screen."""
        self.view_w, self.view_h = view_w, view_h
        self.room_w, self.room_h = view_w, view_h
        self.cx = self.cy = 0.0           # center of the view, room pixels
        self.prev_cx = self.prev_cy = 0.0
        self.goal_x = self.goal_y = 0.0
        self.look = 0.0

    def set_room(self, room_w, room_h):
        """Set the bounds the view must stay inside."""
        self.room_w, self.room_h = room_w, room_h

    def snap_to(self, x, y):
        """Jump straight to a point (room load, respawn): no easing."""
        self.goal_x, self.goal_y = x, y + VERTICAL_BIAS
        self.cx, self.cy = self._clamp(self.goal_x, self.goal_y)
        self.prev_cx, self.prev_cy = self.cx, self.cy
        self.look = 0.0

    def update(self, dt, target_x, target_y, facing):
        """Advance one physics step following the target point."""
        self.prev_cx, self.prev_cy = self.cx, self.cy

        # 1. Look-ahead, eased toward the facing side.
        ease = 1 - exp(-LOOK_AHEAD_SPEED * dt)
        self.look += (facing * LOOK_AHEAD - self.look) * ease
        aim_x = target_x + self.look
        aim_y = target_y + VERTICAL_BIAS

        # 2. Dead zone: the goal only moves when the aim leaves the box.
        half_w, half_h = DEAD_ZONE_W / 2, DEAD_ZONE_H / 2
        if aim_x > self.goal_x + half_w:
            self.goal_x = aim_x - half_w
        elif aim_x < self.goal_x - half_w:
            self.goal_x = aim_x + half_w
        if aim_y > self.goal_y + half_h:
            self.goal_y = aim_y - half_h
        elif aim_y < self.goal_y - half_h:
            self.goal_y = aim_y + half_h

        # 3. Exponential smoothing toward the goal, then clamp to the room.
        follow = 1 - exp(-FOLLOW_SPEED * dt)
        self.cx += (self.goal_x - self.cx) * follow
        self.cy += (self.goal_y - self.cy) * follow
        self.cx, self.cy = self._clamp(self.cx, self.cy)

    def _clamp(self, cx, cy):
        """Keep the view inside the room, or centered if the room is smaller."""
        def axis(center, view, room):
            if room <= view:
                return room / 2
            return min(max(center, view / 2), room - view / 2)
        return axis(cx, self.view_w, self.room_w), axis(cy, self.view_h, self.room_h)

    def offset(self, alpha):
        """Top-left of the view in world pixels, interpolated between steps
        and snapped to the screen-pixel grid (multiples of 1/WORLD_SCALE):
        the view scrolls one screen pixel at a time, and every layer moves
        by whole screen pixels together."""
        cx = self.prev_cx + (self.cx - self.prev_cx) * alpha
        cy = self.prev_cy + (self.cy - self.prev_cy) * alpha
        return (round((cx - self.view_w / 2) * WORLD_SCALE) / WORLD_SCALE,
                round((cy - self.view_h / 2) * WORLD_SCALE) / WORLD_SCALE)

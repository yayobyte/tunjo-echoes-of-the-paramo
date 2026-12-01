"""
Map screen: the rooms Tunjo has visited, how they connect, the altars and
where Tunjo is.

Layout: each room has a rectangle in niveles/world.json ("map": x, y, w, h
in screen units). Those are scaled to fit the panel:
    scale = min(available width / map width, available height / map height)
    screen = origin + (map - map_min) * scale

Resolution: the layout is computed in design units (960x540, like every
screen) and rasterized at UI_SCALE x into a full-resolution Surface, so
the lines and circles are fine and smooth on the 1920x1080 UI layer.

What is drawn (all built ONCE when the screen opens, as one Surface):
- visited rooms: filled, with a Bresenham frame and their name;
- rooms not visited yet but reachable through a door of a visited room:
  a dashed Bresenham outline (a hint of where to explore);
- links: a Bresenham segment between the two doors of each connection.
  A door's map point is its position inside its room, scaled into the
  room's rectangle:  p = rect.xy + (door.xy / room_size) * rect.wh;
- altars: a midpoint-circle ring, filled for the altar you last rested at;
- behind it all, no panel: the paused game, dimmed, and a soft dark
  backdrop that fades out toward its edges, like the reward moments;
- fog seals: a small scanline-filled diamond, grey while sealed and gold
  once it has broken.
Per frame only Tunjo's marker pulses (a pre-rendered disc and glow).

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

from math import sin

import pygame

from src.core.config import GOLD, GOLD_DARK, INTERNAL_W, UI_H, UI_SCALE as S, UI_W
from src.fx.glow import draw_glow, make_glow
from src.raster.circle import circle_points, disc_spans
from src.raster.lines import bresenham
from src.raster.paint import fill_disc_spans, fill_spans, plot
from src.raster.scanline import polygon_spans
from src.ui.menus import MenuScene
from src.ui.cards import soft_band
from src.ui.splash import build_ornament
from src.ui.widgets import TEXT, TEXT_DIM, blit_center, text

CX = INTERNAL_W // 2
BACKDROP = (900, 520)                       # design units of the soft dark backdrop


def _backdrop():
    """A large dark backdrop that fades out toward its edges, like the reward
    moments: built small (1/8) with cards.soft_band and smooth-scaled up, so
    it costs almost nothing and has no visible steps."""
    w, h = BACKDROP[0] * S, BACKDROP[1] * S
    small = soft_band(w // 8, h // 8, 235)
    return pygame.transform.smoothscale(small, (w, h)).convert_alpha()
AREA = pygame.Rect(110, 110, 740, 330)      # where the rooms are drawn
ROOM_FILL = (44, 58, 70)
ROOM_DIM = (110, 122, 130)


def full_res(rect):
    """A design-unit Rect scaled to the full-resolution layer."""
    return pygame.Rect(rect.x * S, rect.y * S, rect.width * S, rect.height * S)


def rect_outline(surface, rect, color, dashed=False):
    """Bresenham rectangle (full-res Rect); dashed keeps 8 of every 16 pixels."""
    x0, y0, x1, y1 = rect.left, rect.top, rect.right - 1, rect.bottom - 1
    for segment in ((x0, y0, x1, y0), (x1, y0, x1, y1), (x1, y1, x0, y1), (x0, y1, x0, y0)):
        pixels = bresenham(*segment)
        if dashed:
            pixels = [p for i, p in enumerate(pixels) if i % 16 < 8]
        plot(surface, pixels, color, 2)


class MapScene(MenuScene):
    """The map overlay. Map, Back or Pause closes it."""

    hint_pairs = [("LB / B", "M / Esc", "close")]

    def __init__(self, app, play, back_to=None):
        """play: the paused play scene (drawn behind; its state is read)."""
        super().__init__(app, underlay=play)
        self.play = play
        self.back_to = back_to or play
        self.rects = self._layout(app.world)
        self.image = self._build(app.world, play.progress, play.room.room_id)
        r = 4 * S
        self.marker = pygame.Surface((2 * r + 1, 2 * r + 1), pygame.SRCALPHA)
        fill_disc_spans(self.marker, disc_spans(r, r, r), (255, 236, 180))
        self.marker = self.marker.convert_alpha()
        self.glow = app.assets.get("map_glow", lambda: make_glow(16 * S, GOLD, 1.0, scale=1), "global")
        self.backdrop = app.assets.get("map_backdrop", _backdrop, "global")
        self.ornament = app.assets.get("map_ornament", lambda: build_ornament(300), "global")

    @staticmethod
    def _layout(world):
        """{room id: pygame.Rect on screen} from the world.json map rectangles."""
        boxes = {rid: room["map"] for rid, room in world.rooms.items()}
        min_x = min(b[0] for b in boxes.values())
        min_y = min(b[1] for b in boxes.values())
        max_x = max(b[0] + b[2] for b in boxes.values())
        max_y = max(b[1] + b[3] for b in boxes.values())
        scale = min(AREA.width / (max_x - min_x), AREA.height / (max_y - min_y))
        left = AREA.centerx - (max_x - min_x) * scale / 2
        top = AREA.centery - (max_y - min_y) * scale / 2
        return {rid: pygame.Rect(round(left + (x - min_x) * scale), round(top + (y - min_y) * scale),
                                 round(w * scale) - 4, round(h * scale) - 4)
                for rid, (x, y, w, h) in boxes.items()}

    def point_in_room(self, room_id, x, y):
        """A room-pixel point -> its point on the map."""
        rect = self.rects[room_id]
        width, height = self.app.world.map_info[room_id]["size"]
        return (rect.left + x / width * rect.width, rect.top + y / height * rect.height)

    def _build(self, world, progress, current):
        """The static part of the map as one full-resolution Surface."""
        image = pygame.Surface((UI_W, UI_H), pygame.SRCALPHA)
        visited = set(progress.visited) | {current}
        known = set()
        for rid in visited:
            for _, target, _, _ in world.map_info[rid]["doors"]:
                known.add(target)

        for rid in sorted(known - visited):
            rect_outline(image, full_res(self.rects[rid]), ROOM_DIM, dashed=True)
        for rid in sorted(visited):
            rect = full_res(self.rects[rid])
            image.fill((*ROOM_FILL, 235), rect)
            rect_outline(image, rect, GOLD if rid == current else GOLD_DARK)
            label = text(world.map_info[rid]["title"], 18, TEXT if rid == current else TEXT_DIM)
            if label.get_width() < rect.width - 6 * S:
                image.blit(label, (rect.centerx - label.get_width() // 2, rect.top + 5 * S))

        # Links between the doors of visited rooms (each drawn from both ends).
        for rid in visited:
            for (dx, dy), target, target_door, _ in world.map_info[rid]["doors"]:
                info = world.map_info.get(target)
                other = next((c for c, t, n, name in info["doors"]
                              if name == target_door), None) if info else None
                if other is None:
                    continue
                a = self.point_in_room(rid, dx, dy)
                b = self.point_in_room(target, *other)
                plot(image, bresenham(round(a[0] * S), round(a[1] * S),
                                      round(b[0] * S), round(b[1] * S)), GOLD, 2)

        for rid in visited:                                  # altars
            for name, x, y in world.map_info[rid]["altars"]:
                ax, ay = (round(v * S) for v in self.point_in_room(rid, x, y - 20))
                plot(image, circle_points(ax, ay, 5 * S), GOLD, 2)
                if progress.last_altar == (rid, name):
                    fill_disc_spans(image, disc_spans(ax, ay, 3 * S), GOLD)
        for rid in visited:                                  # fog seals
            for name, x, y in world.map_info[rid].get("seals", []):
                sx, sy = (round(v * S) for v in self.point_in_room(rid, x, y))
                broken = f"{rid}:{name}" in progress.broken
                r = 5 * S
                fill_spans(image, polygon_spans([(sx, sy - r), (sx + r, sy), (sx, sy + r),
                                                 (sx - r, sy)]),
                           GOLD if broken else (120, 128, 136))
                if not broken:
                    plot(image, bresenham(sx - r, sy, sx, sy - r) + bresenham(sx, sy - r, sx + r, sy)
                         + bresenham(sx + r, sy, sx, sy + r) + bresenham(sx, sy + r, sx - r, sy),
                         (40, 44, 52), 1)
        return image.convert_alpha()

    def on_input(self, inp, moved, confirm, back):
        """Close with Map, Back or Pause."""
        if back or inp.frame_pressed & {"map", "pause"}:
            self.next_scene = self.back_to

    def draw_ui(self, ui, alpha):
        """Frozen game, a soft dark backdrop (no frame), the title and its
        ornament, the cached map and Tunjo's pulsing marker."""
        self.draw_backdrop(ui)
        ui.blit(self.backdrop, (CX - BACKDROP[0] / 2, 270 - BACKDROP[1] / 2))
        blit_center(ui, text("Páramo de las Brumas", 34, GOLD), CX, 46)
        blit_center(ui, self.ornament, CX, 82)
        ui.blit(self.image, (0, 0))
        body = self.play.player.body
        x, y = self.point_in_room(self.play.room.room_id, *body.center)
        if sin(self.time * 6) > -0.3:
            draw_glow(ui.surface, self.glow, (x * S, y * S), scale=1)
        ui.blit(self.marker, (x - 4, y - 4))
        progress = self.play.progress
        blit_center(ui, text(f"Gold {progress.gold}     Deaths {progress.deaths}     "
                                  f"Time {int(progress.time) // 60}:{int(progress.time) % 60:02d}",
                                  22, TEXT_DIM), CX, 448)
        self.draw_hints(ui)

    def debug_lines(self):
        """The paused game's lines."""
        return ["screen: MapScene"] + self.play.debug_lines()

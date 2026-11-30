"""
End of a run: results, name entry and the high-score table.

Results shows how the score was made (GDD 4.2):
    10 x gold  +  500 if the condor was freed  +  max(0, 1800 - seconds)
    -  100 x deaths        (never below 0)
If the score makes the top 10, the name entry comes next, then the table
with the new line highlighted.

Name entry works with the controller alone: an on-screen letter grid
(move with the stick or D-pad, A picks a letter, B deletes, Menu or the OK
key finishes). On a keyboard you can also simply type, with Backspace and
Enter.

The run is stored once only (RunRecord.submitted; see persistence/scores).

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

from math import sin

import pygame

from src.core.config import GOLD, INTERNAL_W
from src.persistence.scores import NAME_MAX, RunRecord
from src.ui.menus import MainMenuScene, MenuScene
from src.ui.widgets import TEXT, TEXT_DIM, blit_center, diamond, panel, text

CX = INTERNAL_W // 2
GRID = ["ABCDEFGHIJ", "KLMNOPQRST", "UVWXYZ0123", "456789-.!?"]
SPECIAL = ["SPACE", "DEL", "OK"]
ALLOWED = set("".join(GRID) + " abcdefghijklmnopqrstuvwxyz")


def clock(seconds):
    """Seconds as m:ss."""
    seconds = int(seconds)
    return f"{seconds // 60}:{seconds % 60:02d}"


class ResultsScene(MenuScene):
    """The score of a finished run, line by line."""

    hint_pairs = [("A", "Enter", "continue")]

    def __init__(self, app, progress):
        """Freeze the run into a RunRecord."""
        super().__init__(app)
        self.progress = progress
        condor = "stone_condor" in progress.bosses
        self.record = RunRecord(score=progress.score(), time=int(progress.time),
                                gold=progress.gold, deaths=progress.deaths, condor=condor)
        self.lines = [
            (f"Gold dust  {progress.gold} x 10", f"+{10 * progress.gold}"),
            ("The Stone Condor freed", "+500" if condor else "+0"),
            (f"Time  {clock(progress.time)}   (bonus: 1800 - seconds)",
             f"+{max(0, 1800 - int(progress.time))}"),
            (f"Deaths  {progress.deaths} x 100", f"-{100 * progress.deaths}"),
        ]

    def on_input(self, inp, moved, confirm, back):
        """Continue to the name entry, or straight to the table."""
        if self.time < 0.6 or not confirm:
            return
        if self.app.scores.qualifies(self.record.score):
            self.next_scene = NameEntryScene(self.app, self.record)
        else:
            self.next_scene = HighScoresScene(self.app, note="Not in the top 10 this time")

    def draw(self, surface, alpha):
        """Title, breakdown and total."""
        self.draw_backdrop(surface)
        surface.blit(panel(self.app.assets, 640, 400), (CX - 320, 60))
        blit_center(surface, text("The Sunken Temple Gate", 40, GOLD), CX, 82)
        blit_center(surface, text("End of the slice. The fog's source lies beyond...", 22,
                                  TEXT_DIM), CX, 124)
        for i, (label, value) in enumerate(self.lines):
            y = 176 + i * 40
            surface.blit(text(label, 28, TEXT), (CX - 270, y))
            image = text(value, 28, TEXT)
            surface.blit(image, (CX + 270 - image.get_width(), y))
        blit_center(surface, text(f"Score  {self.record.score}", 46, GOLD), CX, 350)
        self.draw_hints(surface)


class NameEntryScene(MenuScene):
    """Pick letters for the high-score table."""

    hint_pairs = [("A", "Type", "letter"), ("B", "Backspace", "delete"),
                  ("Menu", "Enter", "done")]

    def __init__(self, app, record):
        """Start on 'A' with an empty name."""
        super().__init__(app)
        self.record = record
        self.name = ""
        self.row, self.col = 0, 0
        self.typed = False
        self.submit_now = False

    @property
    def rows(self):
        """Grid rows plus the special keys row."""
        return [list(r) for r in GRID] + [SPECIAL]

    def handle_event(self, event, inp):
        """Keyboard typing: letters, Backspace, Enter."""
        if event.type == pygame.TEXTINPUT:
            for char in event.text:
                if char in ALLOWED and len(self.name) < NAME_MAX:
                    self.name += char.upper()
            self.typed = True
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_BACKSPACE:
                self.name = self.name[:-1]
                self.typed = True
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.submit_now = True

    def on_input(self, inp, moved, confirm, back):
        """Grid navigation and picking. Typing wins: letters like A, D, W, S
        and P are also movement and pause keys, so a frame with typed text
        ignores navigation."""
        if self.submit_now:
            self.submit()
        elif self.typed:
            pass
        else:
            self.navigate(inp, moved, confirm, back)
        self.typed = False
        self.submit_now = False

    def navigate(self, inp, moved, confirm, back):
        """Move on the grid, pick, delete or finish."""
        rows = self.rows
        if "up" in moved:
            self.row = (self.row - 1) % len(rows)
        if "down" in moved:
            self.row = (self.row + 1) % len(rows)
        self.col = min(self.col, len(rows[self.row]) - 1)
        if "left" in moved:
            self.col = (self.col - 1) % len(rows[self.row])
        if "right" in moved:
            self.col = (self.col + 1) % len(rows[self.row])

        if "pause" in inp.frame_pressed and inp.last_device == "controller":
            self.submit()
        elif confirm:
            self.pick(rows[self.row][self.col])
        elif back:
            self.name = self.name[:-1]

    def pick(self, key):
        """Apply one grid key."""
        if key == "OK":
            self.submit()
        elif key == "DEL":
            self.name = self.name[:-1]
        elif len(self.name) < NAME_MAX:
            self.name += " " if key == "SPACE" else key

    def submit(self):
        """Store the run once, then show the table."""
        name = self.name.strip() or "TUNJO"
        rank, error = self.app.scores.submit(name, self.record)
        if error:
            self.app.notices.append(f"High score not saved: {error}")
        self.next_scene = HighScoresScene(self.app, highlight=rank)

    def draw(self, surface, alpha):
        """The name so far, the grid and the selection."""
        self.draw_backdrop(surface)
        surface.blit(panel(self.app.assets, 640, 430), (CX - 320, 46))
        blit_center(surface, text("A new high score!", 36, GOLD), CX, 64)
        blit_center(surface, text(f"Score {self.record.score}", 24, TEXT_DIM), CX, 102)
        cursor = "_" if int(self.time * 2) % 2 == 0 and len(self.name) < NAME_MAX else " "
        blit_center(surface, text(self.name + cursor, 44, TEXT), CX, 132)
        surface.fill((150, 104, 38), (CX - 150, 176, 300, 2))
        marker = diamond(self.app.assets, 5)
        for r, row in enumerate(self.rows):
            y = 200 + r * 44
            special = r == len(GRID)
            step = 120 if special else 48
            x0 = CX - step * (len(row) - 1) / 2
            for c, key in enumerate(row):
                selected = (r, c) == (self.row, self.col)
                image = text(key, 26 if special else 32, GOLD if selected else TEXT)
                x = x0 + c * step
                blit_center(surface, image, x, y)
                if selected:
                    surface.blit(marker, (round(x - marker.get_width() / 2), y + 30))
        self.draw_hints(surface)


class HighScoresScene(MenuScene):
    """The top-10 table; a just-entered run is highlighted."""

    hint_pairs = [("A / B", "Enter / Esc", "back to the menu")]
    COLUMNS = [("#", -330), ("Name", -290), ("Score", -110), ("Time", 0), ("Gold", 80),
               ("Deaths", 160), ("Date", 250)]

    def __init__(self, app, highlight=None, note=None):
        """highlight: the row index of the run just added, or None."""
        super().__init__(app)
        self.highlight = highlight
        self.note = note or app.scores.message

    def on_input(self, inp, moved, confirm, back):
        """Back to the main menu."""
        if self.time > 0.3 and (confirm or back):
            self.next_scene = MainMenuScene(self.app)

    def draw(self, surface, alpha):
        """Title, column headers and up to ten rows."""
        self.draw_backdrop(surface)
        surface.blit(panel(self.app.assets, 780, 440), (CX - 390, 40))
        blit_center(surface, text("High Scores", 40, GOLD), CX, 58)
        for title, dx in self.COLUMNS:
            surface.blit(text(title, 22, TEXT_DIM), (CX + dx, 104))
        entries = self.app.scores.entries
        if not entries:
            blit_center(surface, text("No runs yet. Reach the Sunken Temple Gate!", 26,
                                      TEXT_DIM), CX, 220)
        for i, e in enumerate(entries):
            y = 132 + i * 30
            lit = i == self.highlight and sin(self.time * 5) > -0.4
            color = GOLD if lit else TEXT
            values = [str(i + 1), e["name"], str(e["score"]), clock(e["time"]),
                      str(e["gold"]), str(e["deaths"]), e["date"]]
            for (_, dx), value in zip(self.COLUMNS, values):
                surface.blit(text(value, 24, color), (CX + dx, y))
        if self.note:
            blit_center(surface, text(self.note, 20, (230, 160, 120)), CX, 446)
        self.draw_hints(surface)

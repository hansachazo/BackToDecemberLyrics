import math
import os
import random
import time
import tkinter as tk

# Always use the folder where this script is saved
os.chdir(os.path.dirname(os.path.abspath(__file__)))

# ===== TYPE YOUR LYRICS BETWEEN THE QUOTES =====
# The number is the second when the box pops up.
LYRICS = [
    (4.01, "I miss your tan skin,your sweet smile"),
    (7.39, " So good to me, so right"),
    (10.77, "And how you held me in your arms that September night"),
    (14.15, "The first time you ever saw me cry"),
    (17.53, "Maybe this is wishful thinkin'"),
    (20.91, "Probably mindless dreamin'"),
    (24.29, "But if we loved again, I swear I'd love you right"),
]
# ===============================================

TIMES_FILE = "times.txt"     # made when you tap your own timing
SONG_FILE = "song.mp3"
BPM = 71.0                   # beat speed measured from your audio
FIRST_BEAT = 0.63            # seconds before the first beat

BOX_W, BOX_H = 300, 250
FONT = ("Helvetica", 22, "bold")
RISE_SPEED = 3
KEY = "#010203"  # this color becomes see-through on Windows
# (name, box color, text color, note color)
THEMES = [
    ("December", "#1e4d8c", "#ffffff", "#9fd3ff"),
    ("Classic Red", "#b50000", "#ffffff", "#d01010"),
    ("Rose", "#c2477a", "#fff5f8", "#ff8fb8"),
]


def load_lyrics():
    """Use your tapped times if saved, else the times in LYRICS."""
    if os.path.exists(TIMES_FILE):
        with open(TIMES_FILE, encoding="utf-8") as f:
            times = [float(value) for value in f.read().split()]
        if len(times) == len(LYRICS):
            return [(t, text) for t, (_, text) in zip(times, LYRICS)]
    return sorted(LYRICS)


class App:
    def __init__(self, root):
        self.root = root
        root.overrideredirect(True)
        self.w, self.h = root.winfo_screenwidth(), root.winfo_screenheight()
        root.geometry(f"{self.w}x{self.h}+0+0")
        root.attributes("-topmost", True)
        try:
            root.attributes("-transparentcolor", KEY)
            bg = KEY
        except tk.TclError:
            bg = "#0b0f1a"
        self.canvas = tk.Canvas(root, width=self.w, height=self.h,
                                bg=bg, highlightthickness=0)
        self.canvas.pack()

        self.theme = 0
        self.tap_mode = False
        self.snow_on = True
        self.paused = False
        self.boxes, self.particles = [], []
        self.music = self.load_music()

        root.bind_all("<space>", self.toggle_pause)
        root.bind_all("<Escape>", lambda e: root.destroy())
        root.bind_all("<t>", self.next_theme)
        root.bind_all("<s>", self.toggle_snow)
        root.bind_all("<r>", lambda e: self.restart())
        root.bind_all("<Return>", self.tap)
        root.bind_all("<x>", self.retime)
        self.canvas.bind("<Button-1>", self.burst)

        self.restart()
        root.focus_force()
        self.tick()

    def load_music(self):
        if not os.path.exists(SONG_FILE):
            return None
        try:
            import pygame
            pygame.mixer.init()
            pygame.mixer.music.load(SONG_FILE)
            return pygame.mixer.music
        except Exception as error:
            print("No audio:", error)
            return None

    def restart(self):
        self.canvas.delete("all")
        self.boxes, self.particles = [], []
        self.next_line, self.clock = 0, 0.0
        self.beat = 0
        self.lyrics = [] if self.tap_mode else load_lyrics()
        self.waiting = [t for _, t in LYRICS] if self.tap_mode else []
        self.tapped = []
        self.hint = None
        if self.waiting:
            self.hint = self.canvas.create_text(
                self.w / 2, 60, font=FONT, fill="#ffd84d",
                text="TAP MODE: press Enter when each line starts")
        self.last = time.time()
        self.paused = False
        if self.music:
            self.music.play()

    def tap(self, event=None):
        """Show the next line now and remember when you pressed."""
        if self.paused or len(self.tapped) >= len(self.waiting):
            return
        line = self.waiting[len(self.tapped)]
        half = 30 / BPM  # snap your tap to the nearest half beat
        steps = round((self.clock - FIRST_BEAT) / half)
        self.tapped.append(FIRST_BEAT + steps * half)
        self.spawn_box(line)
        if len(self.tapped) == len(self.waiting):
            with open(TIMES_FILE, "w", encoding="utf-8") as f:
                f.write("\n".join(f"{t:.2f}" for t in self.tapped))
            self.tap_mode = False
            self.canvas.itemconfig(self.hint,
                                   text="Saved! Press R to replay")

    def retime(self, event=None):
        """Restart in tap mode to set your own timing."""
        self.tap_mode = True
        self.restart()

    def on_beat(self):
        """Flash the boxes and burst notes on every beat."""
        for box in self.boxes:
            self.canvas.itemconfig(box["rect"], outline="#ffffff", width=10)
        for _ in range(4):
            self.add_particle(random.choice("♪♫♥"), random.randint(0, self.w),
                              self.h - 40, random.uniform(-2, 2), -6,
                              THEMES[self.theme][3], 30, 60)
        self.root.after(120, self.end_flash)

    def end_flash(self):
        for box in self.boxes:
            self.canvas.itemconfig(box["rect"], outline="", width=1)

    def toggle_pause(self, event=None):
        self.paused = not self.paused
        if self.music:
            self.music.pause() if self.paused else self.music.unpause()

    def next_theme(self, event=None):
        self.theme = (self.theme + 1) % len(THEMES)
        for box in self.boxes:
            self.canvas.itemconfig(box["rect"], fill=THEMES[self.theme][1])
            self.canvas.itemconfig(box["text"], fill=THEMES[self.theme][2])

    def toggle_snow(self, event=None):
        self.snow_on = not self.snow_on

    def spawn_box(self, line):
        _, color, fg, _ = THEMES[self.theme]
        x = random.randint(20, max(21, self.w - BOX_W - 20))
        y = self.h - BOX_H - 60
        rect = self.canvas.create_rectangle(x, y, x + BOX_W, y + BOX_H,
                                            fill=color, outline="")
        text = self.canvas.create_text(x + BOX_W / 2, y + BOX_H / 2, fill=fg,
                                       font=FONT, width=BOX_W - 30,
                                       justify="center")
        self.boxes.append({"rect": rect, "text": text, "line": line,
                           "born": self.clock})

    def add_particle(self, char, x, y, dx, dy, color, size, life):
        item = self.canvas.create_text(x, y, text=char, fill=color,
                                       font=("Segoe UI Symbol", size))
        self.particles.append([item, dx, dy, life])

    def burst(self, event):
        """Click a box to pop it into hearts."""
        for box in reversed(self.boxes):
            x1, y1, x2, y2 = self.canvas.coords(box["rect"])
            if x1 <= event.x <= x2 and y1 <= event.y <= y2:
                for i in range(20):
                    a = i * math.tau / 20
                    self.add_particle("♥", event.x, event.y, math.cos(a) * 6,
                                      math.sin(a) * 6, "#ff4d7a", 20, 40)
                self.remove_box(box)
                return

    def remove_box(self, box):
        self.canvas.delete(box["rect"], box["text"])
        self.boxes.remove(box)

    def tick(self):
        now = time.time()
        if not self.paused:
            self.clock += now - self.last
            self.update_scene()
        self.last = now
        self.root.after(30, self.tick)

    def update_scene(self):
        if self.clock >= FIRST_BEAT + self.beat * 60 / BPM:
            self.beat += 1
            self.on_beat()

        while (self.next_line < len(self.lyrics)
               and self.clock >= self.lyrics[self.next_line][0]):
            self.spawn_box(self.lyrics[self.next_line][1])
            self.next_line += 1

        for box in self.boxes[:]:
            shown = int((self.clock - box["born"]) * 18)  # letters per second
            self.canvas.itemconfig(box["text"], text=box["line"][:shown])
            self.canvas.move(box["rect"], 0, -RISE_SPEED)
            self.canvas.move(box["text"], 0, -RISE_SPEED)
            if self.canvas.coords(box["rect"])[3] < 0:
                self.remove_box(box)

        if random.random() < 0.15:
            self.add_particle(random.choice("♪♫♬"), random.randint(0, self.w),
                              self.h - 40, random.uniform(-1, 1), -3,
                              THEMES[self.theme][3],
                              random.choice([18, 24, 30]), 250)
        if self.snow_on and random.random() < 0.3:
            self.add_particle("❄", random.randint(0, self.w), 0,
                              random.uniform(-1, 1), 3, "#dff3ff",
                              random.choice([10, 14, 18]), 350)

        alive = []
        for item, dx, dy, life in self.particles:
            self.canvas.move(item, dx, dy)
            if life > 1:
                alive.append([item, dx, dy, life - 1])
            else:
                self.canvas.delete(item)
        self.particles = alive


HEART_X_OFFSET, HEART_Y = 0, 150
HEART_SIZE = 70


class MoodApp(App):
    """Your original show, plus extra effects. Press E to toggle them."""

    effects_on = True

    def __init__(self, root):
        super().__init__(root)
        root.bind_all("<e>", self.toggle_effects)

    def restart(self):
        super().restart()
        self.heart = self.canvas.create_text(
            self.w / 2 + HEART_X_OFFSET, HEART_Y, text="💔", fill="#ff4d7a",
            font=("Segoe UI Emoji", HEART_SIZE))

    def toggle_effects(self, event=None):
        self.effects_on = not self.effects_on
        state = "normal" if self.effects_on else "hidden"
        self.canvas.itemconfig(self.heart, state=state)

    def spawn_box(self, line):
        """Each new box arrives with a ring of emojis."""
        super().spawn_box(line)
        if not self.effects_on:
            return
        x1, y1, x2, y2 = self.canvas.coords(self.boxes[-1]["rect"])
        emoji = random.choice(["🥀", "💌", "✨", "🤍", "🍂"])
        for i in range(12):
            angle = i * math.tau / 12
            self.add_particle(emoji, (x1 + x2) / 2, (y1 + y2) / 2,
                              math.cos(angle) * 8, math.sin(angle) * 8,
                              "#ffd1dc", 22, 30)

    def on_beat(self):
        """The big heart beats with the song."""
        super().on_beat()
        self.canvas.itemconfig(
            self.heart, font=("Segoe UI Emoji", HEART_SIZE + 25))
        self.root.after(150, self.shrink_heart)

    def shrink_heart(self):
        self.canvas.itemconfig(
            self.heart, font=("Segoe UI Emoji", HEART_SIZE))

    def update_scene(self):
        super().update_scene()
        if not self.effects_on:
            return
        # boxes sway gently as they rise
        for box in self.boxes:
            sway = math.sin((self.clock - box["born"]) * 2) * 2
            self.canvas.move(box["rect"], sway, 0)
            self.canvas.move(box["text"], sway, 0)
        # falling leaves and petals
        if random.random() < 0.12:
            self.add_particle(random.choice(["🍂", "🍁", "🌹"]),
                              random.randint(0, self.w), 0,
                              random.uniform(-2, 2), 4,
                              random.choice(["#d9822b", "#c0392b"]), 22, 260)
        # shooting stars
        if random.random() < 0.012:
            x = random.randint(0, self.w // 2)
            y = random.randint(0, self.h // 3)
            for i in range(6):
                self.add_particle("✦", x - i * 18, y - i * 7, 18, 7,
                                  "#fff3b0", 20 - i * 2, 40)


if __name__ == "__main__":
    window = tk.Tk()
    MoodApp(window)
    window.mainloop()

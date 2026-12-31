import math
import pathlib
import random
import sys
import time
import tkinter as tk
from tkinter import simpledialog
import webbrowser

from audio import AudioEngine
from config import (
    BOUNCE_VEL,
    COYOTE_TIME,
    FROST_PICKUP_RESPAWN,
    GRAVITY,
    JUMP2_VEL,
    JUMP_BUFFER,
    JUMP_VEL,
    LAVA_FREEZE_FROST,
    LAVA_FREEZE_NORMAL,
    LAVA_Y,
    LEVEL_NAMES,
    MAX_FALL,
    MOVE_SPEED,
    OPPONENT_FREEZE_TIME,
    PH,
    PW,
    SCORE_FILENAME,
    SNOWBALL_COOLDOWN,
    SNOWBALL_GRAVITY,
    SNOWBALL_KNOCK_TIME,
    SNOWBALL_KNOCK_VX,
    SNOWBALL_KNOCK_VY,
    SNOWBALL_RADIUS,
    SNOWBALL_SPEED,
    VH,
    VW,
    clamp,
)
from entities import Player
from levels import generate_level
from renderer import RendererMixin
from storage import load_scores, save_scores
from yandex_music import (
    load_saved_ym_url,
    save_ym_url,
    to_yandex_iframe_url,
    write_yandex_iframe_html,
)


class NewYearParkour(RendererMixin):
    def __init__(self, root):
        self.root = root
        self.root.title("New Year Parkour — Freeze + Snowballs + JSON Scores + 2 Phonk Tracks")
        self.root.geometry(f"{VW}x{VH}")
        self.root.minsize(640, 360)

        self.canvas = tk.Canvas(root, width=VW, height=VH, bg="#060d20", highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True)

        self.running = True
        self.fullscreen = False
        self.win_w, self.win_h = VW, VH
        self.base_scale, self.off_x, self.off_y = 1.0, 0.0, 0.0
        self.cam_x = self.cam_y = 0.0
        self.cam_zoom = 1.0

        self.audio = AudioEngine(root)
        self.ym_url = load_saved_ym_url()

        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        self.levels = [generate_level(i) for i in range(len(LEVEL_NAMES))]
        self.level_index = 0
        self.state = "menu"
        self.winner = None
        self.toast_text = ""
        self.toast_timer = 0.0
        self.menu_btn_boxes = {}
        self.hud_btn_boxes = {}

        self.keys = set()
        self.time = self.level_time = 0.0
        self.last_frame = time.perf_counter()

        self.p1 = Player(1, "Santa", {"left": "a", "right": "d", "jump": "w", "shoot": "s"}, "#ef4444")
        self.p2 = Player(2, "Elf", {"left": "left", "right": "right", "jump": "up", "shoot": "down"}, "#22c55e")
        self.players = [self.p1, self.p2]
        self.snowballs = []

        # Загружаем сохранённый счёт побед и очков из JSON
        saved = load_scores()
        self.p1.wins, self.p1.points = saved["p1_wins"], saved["p1_points"]
        self.p2.wins, self.p2.points = saved["p2_wins"], saved["p2_points"]
        self.score_path = saved["path"]

        self.stars = [
            (random.uniform(10, VW - 10), random.uniform(15, 390),
             random.uniform(1.0, 2.5), random.uniform(0, 6.28))
            for _ in range(55)
        ]
        self.snowflakes = [
            {"x": random.uniform(0, VW), "y": random.uniform(0, LAVA_Y),
             "r": random.uniform(1.4, 3.6), "vy": random.uniform(35, 88),
             "drift": random.uniform(0, 6.28)}
            for _ in range(60)
        ]
        self.lava_bubbles = [
            {"rx": random.random(), "phase": random.uniform(0, 6.28),
             "speed": random.uniform(0.9, 2.0), "r": random.uniform(4.0, 10.0)}
            for _ in range(22)
        ]
        self.embers = [
            {"rx": random.random(), "y": random.uniform(LAVA_Y - 120, LAVA_Y),
             "vy": random.uniform(28, 75), "r": random.uniform(1.5, 3.0),
             "drift": random.uniform(0, 6.28)}
            for _ in range(28)
        ]
        self.particles = []

        self.load_level(0)
        self.update_viewport()
        self.draw_static_bg()

        self.root.bind("<KeyPress>", self.on_key_press)
        self.root.bind("<KeyRelease>", self.on_key_release)
        self.root.bind("<F11>", self.toggle_fullscreen)
        self.root.bind("<Escape>", self.on_escape)
        self.root.bind("<Configure>", self.on_configure)
        self.canvas.bind("<Button-1>", self.on_canvas_click)
        self.root.focus_force()

        self.loop()

    def persist_scores(self):
        path = save_scores(self.p1, self.p2)
        if path:
            self.score_path = path

    def reset_saved_scores(self):
        self.p1.wins = self.p1.points = 0
        self.p2.wins = self.p2.points = 0
        self.persist_scores()
        self.audio.play_sfx("freeze")
        self.show_toast(f"Scores reset and saved to {SCORE_FILENAME}", 2.4)

    # === ЯНДЕКС МУЗЫКА ===
    def open_yandex_iframe(self):
        if self.audio.music_on:
            self.audio.stop_music()
        path = write_yandex_iframe_html(self.ym_url)
        if not path:
            self.show_toast("Failed to create HTML player file", 2.6)
            return
        webbrowser.open(pathlib.Path(path).resolve().as_uri())
        self.show_toast("Opened Yandex Music (iframe) in browser", 2.8)

    def prompt_yandex_url(self):
        raw = simpledialog.askstring(
            "Yandex Music (iframe)",
            "Paste the <iframe> HTML code from Share\n"
            "or a music.yandex.ru link (playlist / album / track):",
            initialvalue=self.ym_url,
            parent=self.root,
        )
        if raw is None:
            return
        parsed = to_yandex_iframe_url(raw)
        if not parsed:
            self.show_toast("Requires an <iframe> code or music.yandex.ru link", 2.8)
            return
        self.ym_url = parsed
        save_ym_url(parsed)
        self.open_yandex_iframe()

    # === СИСТЕМА, КАМЕРА, ВВОД ===
    def on_close(self):
        self.running = False
        self.persist_scores()
        self.audio.close_all()
        self.root.destroy()

    def toggle_fullscreen(self, event=None):
        self.fullscreen = not self.fullscreen
        self.root.attributes("-fullscreen", self.fullscreen)
        if not self.fullscreen:
            self.root.geometry(f"{VW}x{VH}")
        return "break"

    def on_escape(self, event=None):
        if self.fullscreen:
            self.toggle_fullscreen()
        elif self.state != "menu":
            self.state = "menu"
            self.keys.clear()
        return "break"

    def on_configure(self, event):
        if event.widget is self.root or event.widget is self.canvas:
            cw, ch = self.canvas.winfo_width(), self.canvas.winfo_height()
            if cw > 100 and ch > 100 and (cw != self.win_w or ch != self.win_h):
                self.win_w, self.win_h = cw, ch
                self.update_viewport()
                self.draw_static_bg()

    def update_viewport(self):
        self.base_scale = min(self.win_w / VW, self.win_h / VH)
        self.off_x = (self.win_w - VW * self.base_scale) * 0.5
        self.off_y = (self.win_h - VH * self.base_scale) * 0.5

    def fnt(self, size, weight="bold"):
        return ("Arial", max(7, int(round(size * self.base_scale))), weight)

    def wx_to_sx(self, wx):
        return (wx - self.cam_x) * (self.base_scale * self.cam_zoom) + self.off_x

    def wy_to_sy(self, wy):
        return (wy - self.cam_y) * (self.base_scale * self.cam_zoom) + self.off_y

    def ux(self, x):
        return x * self.base_scale + self.off_x

    def uy(self, y):
        return y * self.base_scale + self.off_y

    def show_toast(self, text, duration=2.2):
        self.toast_text = text
        self.toast_timer = duration

    def normalize_key(self, event):
        sym = event.keysym.lower()
        mapping = {
            "w": "w", "cyrillic_tse": "w", "ц": "w",
            "a": "a", "cyrillic_ef": "a", "ф": "a",
            "d": "d", "cyrillic_ve": "d", "в": "d",
            "s": "s", "cyrillic_yeru": "s", "ы": "s",
            "r": "r", "cyrillic_ka": "r", "к": "r",
            "m": "m", "cyrillic_softsign": "m", "ь": "m",
            "n": "n", "cyrillic_te": "n", "т": "n",
            "t": "t", "cyrillic_ie": "t", "е": "t",
            "g": "g", "cyrillic_pe": "g", "п": "g",
            "p": "p", "cyrillic_ze": "p", "з": "p",
            "l": "l", "cyrillic_de": "l", "д": "l",
            "1": "1", "2": "2", "3": "3", "4": "4",
            "bracketleft": "[", "cyrillic_ha": "[", "х": "[", "prior": "[",
            "bracketright": "]", "cyrillic_hardsign": "]", "ъ": "]", "next": "]",
            "up": "up", "down": "down", "left": "left", "right": "right",
            "space": "space", "return": "return",
        }
        if sym in mapping:
            return mapping[sym]
        if sys.platform == "win32":
            win_map = {
                87: "w", 65: "a", 68: "d", 83: "s", 82: "r", 77: "m",
                78: "n", 84: "t", 71: "g", 80: "p", 76: "l",
                49: "1", 50: "2", 51: "3", 52: "4",
                219: "[", 221: "]",
            }
            if event.keycode in win_map:
                return win_map[event.keycode]
        return sym

    def change_level(self, delta):
        self.load_level((self.level_index + delta) % len(self.levels))
        if self.state in ("win", "gameover"):
            self.state = "play"
        self.show_toast(self.level_name, 1.8)

    def handle_ui_action(self, action):
        if action == "prev":
            self.change_level(-1)
        elif action == "next":
            self.change_level(1)
        elif action == "reset_scores":
            self.reset_saved_scores()
        elif action == "phonk":
            self.audio.toggle_music(on_status=self.show_toast)
        elif action == "track":
            self.audio.switch_track(on_status=self.show_toast)
        elif action == "sfx":
            self.audio.toggle_sfx(on_status=self.show_toast)
        elif action == "pvol_down":
            self.audio.change_music_vol(-10, on_status=self.show_toast)
        elif action == "pvol_up":
            self.audio.change_music_vol(10, on_status=self.show_toast)
        elif action == "svol_down":
            self.audio.change_sfx_vol(-10, on_status=self.show_toast)
        elif action == "svol_up":
            self.audio.change_sfx_vol(10, on_status=self.show_toast)
        elif action == "ym":
            self.open_yandex_iframe()
        elif action == "ym_url":
            self.prompt_yandex_url()
        elif action == "play":
            self.load_level(self.level_index)
            self.state = "play"
            self.show_toast(self.level_name, 2.0)

    def on_key_press(self, event):
        key = self.normalize_key(event)
        fresh = key not in self.keys
        self.keys.add(key)

        if key == "[" and fresh and self.state != "menu":
            self.change_level(-1)
            return
        if key == "]" and fresh and self.state != "menu":
            self.change_level(1)
            return
        if key == "m" and fresh:
            self.state = "menu"
            return
        if key == "n" and fresh:
            self.audio.toggle_music(on_status=self.show_toast)
            return
        if key == "t" and fresh:
            self.audio.switch_track(on_status=self.show_toast)
            return
        if key == "g" and fresh:
            self.audio.toggle_sfx(on_status=self.show_toast)
            return
        if key == "1" and fresh:
            self.audio.change_music_vol(-10, on_status=self.show_toast)
            return
        if key == "2" and fresh:
            self.audio.change_music_vol(10, on_status=self.show_toast)
            return
        if key == "3" and fresh:
            self.audio.change_sfx_vol(-10, on_status=self.show_toast)
            return
        if key == "4" and fresh:
            self.audio.change_sfx_vol(10, on_status=self.show_toast)
            return
        if key == "p" and fresh:
            self.open_yandex_iframe()
            return
        if key == "l" and fresh:
            self.prompt_yandex_url()
            return

        if self.state == "menu" and key in ("space", "return"):
            self.load_level(self.level_index)
            self.state = "play"
            self.show_toast(self.level_name, 2.0)
            return
        if self.state == "win" and key in ("space", "return"):
            self.load_level((self.level_index + 1) % len(self.levels))
            self.state = "play"
            self.show_toast(self.level_name, 2.0)
            return
        if self.state == "gameover" and key in ("space", "return"):
            self.load_level(self.level_index)
            self.state = "play"
            return
        if key == "r" and self.state in ("play", "win", "gameover"):
            self.load_level(self.level_index)
            self.state = "play"
            return

        if self.state == "play" and fresh:
            for p in self.players:
                if not p.alive or p.freeze_timer > 0:
                    continue
                if key == p.controls["jump"]:
                    p.jump_buffer = JUMP_BUFFER
                elif key == p.controls["shoot"]:
                    self.throw_snowball(p)

    def on_key_release(self, event):
        self.keys.discard(self.normalize_key(event))

    def on_canvas_click(self, event):
        self.root.focus_force()
        mx, my = event.x, event.y
        boxes = self.menu_btn_boxes if self.state == "menu" else self.hud_btn_boxes
        for action, (x1, y1, x2, y2) in boxes.items():
            if x1 <= mx <= x2 and y1 <= my <= y2:
                self.handle_ui_action(action)
                return

    def load_level(self, idx):
        self.level_index = idx
        d = self.levels[idx]
        self.level_name, self.theme, self.level_len = d["name"], d["theme"], d["level_len"]
        self.level_time = 0.0
        self.winner = None
        self.particles.clear()
        self.snowballs.clear()

        self.platforms = []
        for p in d["platforms"]:
            plat = dict(p)
            plat["base_x"] = plat["prev_x"] = plat["x"] = float(p["x"])
            plat["base_y"] = plat["prev_y"] = plat["y"] = float(p["y"])
            plat["dx"] = plat["dy"] = 0.0
            if plat["type"] == "crumble":
                plat["c_state"], plat["c_timer"] = "solid", 0.0
            self.platforms.append(plat)

        self.bounces = [dict(b, anim=0.0) for b in d["bounces"]]
        self.checkpoints = [{"x": c["x"], "y": c["y"], "by": set()} for c in d["checkpoints"]]
        self.spikes = [dict(s) for s in d["spikes"]]
        self.lava_pools = [dict(lp, freeze_timer=0.0, freeze_max=LAVA_FREEZE_NORMAL) for lp in d["lava_pools"]]
        self.fireballs = [dict(fb) for fb in d["fireballs"]]
        self.gifts = [dict(g, taken=False) for g in d["gifts"]]
        self.frost_pickups = [dict(fp, active=True, respawn=0.0) for fp in d["frost_pickups"]]
        self.tree_pos = d["tree"]

        self.p1.reset(*d["spawn1"])
        self.p2.reset(*d["spawn2"])
        self.cam_x = self.cam_y = 0.0
        self.cam_zoom = 1.0
        self.draw_static_bg()

    def spawn_particles(self, x, y, count, colors, smin=40, smax=170, life=0.45, grav=250.0, size=3.5):
        if len(self.particles) > 250:
            return
        for _ in range(count):
            ang = random.uniform(0, 6.283)
            spd = random.uniform(smin, smax)
            self.particles.append({
                "x": x, "y": y, "vx": math.cos(ang) * spd, "vy": math.sin(ang) * spd - 45,
                "life": random.uniform(life * 0.6, life), "max_life": life,
                "color": random.choice(colors), "r": random.uniform(size * 0.6, size * 1.2), "g": grav,
            })

    # === ЛОГИКА, СНЕЖКИ, ЗАМОРОЗКА И ФИЗИКА ===
    def throw_snowball(self, p):
        if not p.alive or p.snow_cd > 0 or p.freeze_timer > 0:
            return
        is_frost = p.has_frost
        p.snow_cd = SNOWBALL_COOLDOWN
        p.throw_anim = 0.16
        sx = p.x + PW * 0.5 + p.facing * 18.0
        sy = p.y + 18.0
        svx = p.facing * SNOWBALL_SPEED + p.vx * 0.22
        svy = -95.0
        self.snowballs.append({
            "owner": p.id, "x": sx, "y": sy, "vx": svx, "vy": svy,
            "r": SNOWBALL_RADIUS + (2.0 if is_frost else 0.0),
            "life": 1.6, "frost": is_frost,
        })
        self.audio.play_sfx("snow_throw")
        cols = ["#86efac", "#22c55e", "#4ade80", "#dcfce7"] if is_frost else ["#ffffff", "#e0f2fe"]
        self.spawn_particles(sx, sy, 6 if is_frost else 5, cols, 30, 120, 0.26, 130, 3.0)

    def update_snowballs(self, dt):
        vw = VW / self.cam_zoom
        vl, vr = self.cam_x - 160.0, self.cam_x + vw + 160.0
        alive = []
        for sb in self.snowballs:
            sb["life"] -= dt
            if sb["life"] <= 0:
                continue
            sb["vy"] += SNOWBALL_GRAVITY * dt
            sb["x"] += sb["vx"] * dt
            sb["y"] += sb["vy"] * dt

            if random.random() < dt * (38 if sb["frost"] else 28):
                trail_cols = ["#86efac", "#22c55e", "#4ade80"] if sb["frost"] else ["#ffffff", "#bae6fd"]
                self.spawn_particles(sb["x"], sb["y"], 1, trail_cols, 8, 34, 0.20, 50, 2.5 if sb["frost"] else 2.2)

            if sb["x"] < vl or sb["x"] > vr or sb["x"] < -40 or sb["x"] > self.level_len + 40:
                continue
            if sb["y"] >= LAVA_Y:
                self.spawn_particles(sb["x"], LAVA_Y - 2, 8, ["#ffffff", "#e2e8f0", "#fb923c"], 40, 130, 0.35, -60, 3.4)
                continue

            # Проверяем попадание по лавовым лужам раньше платформ (чтобы легко замораживать их)
            hit_pool = False
            for lp in self.lava_pools:
                if (lp["x"] - 6.0 <= sb["x"] <= lp["x"] + lp["w"] + 6.0
                        and lp["y"] - lp["h"] - 12.0 <= sb["y"] <= lp["y"] + 8.0):
                    dur = LAVA_FREEZE_FROST if sb["frost"] else LAVA_FREEZE_NORMAL
                    was_hot = lp["freeze_timer"] <= 0
                    lp["freeze_timer"] = max(lp["freeze_timer"], dur)
                    lp["freeze_max"] = max(lp.get("freeze_max", dur), dur)
                    self.audio.play_sfx("freeze")
                    self.spawn_particles(
                        lp["x"] + lp["w"] * 0.5, lp["y"] - 5.0, 16,
                        ["#ffffff", "#bae6fd", "#22d3ee", "#e0f2fe"], 45, 165, 0.48, 130, 3.6,
                    )
                    if was_hot:
                        lbl = "10s (frost)" if sb["frost"] else "5.5s"
                        self.show_toast(f"Lava pool frozen for {lbl}!", 1.4)
                    hit_pool = True
                    break
            if hit_pool:
                continue

            hit_wall = False
            for plat in self.platforms:
                if plat["type"] == "crumble" and plat["c_state"] == "gone":
                    continue
                if (plat["x"] <= sb["x"] <= plat["x"] + plat["w"]
                        and plat["y"] <= sb["y"] <= plat["y"] + plat["h"]):
                    hit_wall = True
                    break
            if hit_wall:
                cols = ["#86efac", "#22c55e", "#4ade80", "#dcfce7"] if sb["frost"] else ["#ffffff", "#bae6fd", "#e0f2fe"]
                self.spawn_particles(sb["x"], sb["y"], 8, cols, 40, 140, 0.3, 240, 3.0)
                continue

            hit_player = False
            for other in self.players:
                if other.id == sb["owner"] or not other.alive or other.inv_timer > 0:
                    continue
                cx = clamp(sb["x"], other.x, other.x + PW)
                cy = clamp(sb["y"], other.y, other.y + PH)
                if math.hypot(sb["x"] - cx, sb["y"] - cy) <= sb["r"] + 3.0:
                    if sb["vx"] >= 0:
                        other.vx = max(other.vx, SNOWBALL_KNOCK_VX)
                    else:
                        other.vx = min(other.vx, -SNOWBALL_KNOCK_VX)
                    other.vy = min(other.vy, SNOWBALL_KNOCK_VY)
                    other.on_ground = False
                    other.on_platform = None
                    other.knock_timer = SNOWBALL_KNOCK_TIME

                    if sb["frost"]:
                        other.freeze_timer = max(other.freeze_timer, OPPONENT_FREEZE_TIME)
                        self.audio.play_sfx("freeze")
                        self.spawn_particles(
                            sb["x"], sb["y"], 18,
                            ["#ffffff", "#e0f2fe", "#22d3ee", "#67e8f9"], 70, 240, 0.50, 230, 4.0,
                        )
                        self.show_toast(f"❄ {other.name} frozen for {OPPONENT_FREEZE_TIME:.1f}s!", 1.4)
                    else:
                        self.audio.play_sfx("snow_hit")
                        self.spawn_particles(
                            sb["x"], sb["y"], 14,
                            ["#ffffff", "#bae6fd", "#38bdf8", other.color], 65, 220, 0.42, 260, 3.6,
                        )
                    hit_player = True
                    break
            if not hit_player:
                alive.append(sb)

        # Столкновение снежков друг с другом в воздухе
        removed = set()
        for i in range(len(alive)):
            if i in removed:
                continue
            for j in range(i + 1, len(alive)):
                if j in removed or alive[i]["owner"] == alive[j]["owner"]:
                    continue
                if math.hypot(alive[i]["x"] - alive[j]["x"], alive[i]["y"] - alive[j]["y"]) <= alive[i]["r"] + alive[j]["r"] + 2.0:
                    mx = (alive[i]["x"] + alive[j]["x"]) * 0.5
                    my = (alive[i]["y"] + alive[j]["y"]) * 0.5
                    is_f = alive[i]["frost"] or alive[j]["frost"]
                    cols = ["#86efac", "#22c55e", "#4ade80", "#dcfce7"] if is_f else ["#ffffff", "#bae6fd", "#e0f2fe"]
                    self.spawn_particles(mx, my, 12, cols, 50, 180, 0.35, 200, 3.2)
                    self.audio.play_sfx("freeze" if is_f else "snow_hit")
                    removed.add(i)
                    removed.add(j)
                    break
        self.snowballs = [sb for idx, sb in enumerate(alive) if idx not in removed]

    def hurt_player(self, p, cause="lava"):
        if not p.alive or p.inv_timer > 0:
            return
        self.audio.play_sfx("lava" if cause == "lava" else "spike")
        p.lives -= 1
        cols = ["#facc15", "#fb923c", "#ef4444", "#ffffff"] if cause == "lava" else [p.color, "#93c5fd", "#ffffff"]
        self.spawn_particles(p.x + PW / 2, min(p.y + PH / 2, LAVA_Y - 4), 20, cols, 70, 230, 0.55, 320, 4.4)
        if p.lives <= 0:
            p.alive = False
            self.show_toast(f"{p.name} is out! 0 lives", 2.4)
            if not any(pl.alive for pl in self.players):
                self.state = "gameover"
        else:
            p.respawn()
            self.spawn_particles(p.x + PW / 2, p.y + PH / 2, 10, ["#ffffff", "#fef08a"], 30, 110, 0.4, 90, 3.2)

    def update_platforms(self, dt):
        for plat in self.platforms:
            plat["prev_x"], plat["prev_y"] = plat["x"], plat["y"]
            t = plat["type"]
            if t == "moving_h":
                plat["x"] = plat["base_x"] + math.sin(self.level_time * plat["speed"] + plat["phase"]) * plat["amp"]
            elif t == "moving_v":
                plat["y"] = plat["base_y"] + math.sin(self.level_time * plat["speed"] + plat["phase"]) * plat["amp"]
            elif t == "crumble":
                if plat["c_state"] == "shaking":
                    plat["c_timer"] -= dt
                    if random.random() < dt * 10:
                        self.spawn_particles(plat["x"] + random.uniform(6, plat["w"] - 6), plat["y"] + plat["h"],
                                             1, ["#f8fafc", "#bae6fd"], 10, 45, 0.35, 280, 3.0)
                    if plat["c_timer"] <= 0:
                        plat["c_state"], plat["c_timer"] = "gone", 2.6
                        self.spawn_particles(plat["x"] + plat["w"] / 2, plat["y"] + plat["h"] / 2,
                                             14, ["#e2e8f0", "#bae6fd", "#ffffff"], 40, 150, 0.5, 380, 4.0)
                elif plat["c_state"] == "gone":
                    plat["c_timer"] -= dt
                    if plat["c_timer"] <= 0:
                        plat["c_state"] = "solid"
            plat["dx"], plat["dy"] = plat["x"] - plat["prev_x"], plat["y"] - plat["prev_y"]

    def update_fireballs(self):
        for fb in self.fireballs:
            s = (math.sin(self.level_time * fb["speed"] + fb["phase"]) + 1.0) * 0.5
            fb["y"] = fb["base_y"] + (fb["top_y"] - fb["base_y"]) * math.sqrt(s)

    def update_camera(self, dt):
        alive = [p for p in self.players if p.alive]
        if not alive:
            return
        xs = [p.x + PW / 2 for p in alive]
        min_px, max_px = min(xs), max(xs)
        target_zoom = clamp(VW / (max_px - min_px + 420.0), 0.66, 1.0)
        self.cam_zoom += (target_zoom - self.cam_zoom) * min(1.0, dt * 4.5)
        vw, vh = VW / self.cam_zoom, VH / self.cam_zoom
        target_x = clamp(0.62 * max_px + 0.38 * min_px - vw * 0.48, 0.0, max(0.0, self.level_len - vw))
        self.cam_x += (target_x - self.cam_x) * min(1.0, dt * 5.8)
        self.cam_y = VH - vh

        for p in alive:
            if p.x + PW < self.cam_x - 35.0:
                safe = next((pl for pl in self.platforms
                             if not (pl["type"] == "crumble" and pl["c_state"] == "gone")
                             and pl["x"] + pl["w"] * 0.5 >= self.cam_x + 70.0), None)
                if safe:
                    p.x = safe["x"] + safe["w"] * 0.5 - PW / 2
                    p.y = safe["y"] - PH - 4.0
                    p.vx = p.vy = 0.0
                    p.freeze_timer = 0.0
                    p.inv_timer = 1.0
                    self.spawn_particles(p.x + PW / 2, p.y + PH / 2, 16,
                                         ["#bae6fd", "#ffffff", p.color], 45, 160, 0.5, 90, 3.6)

    def update_player(self, p, dt):
        if not p.alive:
            return
        p.inv_timer = max(0.0, p.inv_timer - dt)
        p.snow_cd = max(0.0, p.snow_cd - dt)
        p.throw_anim = max(0.0, p.throw_anim - dt)
        p.knock_timer = max(0.0, p.knock_timer - dt)
        if p.freeze_timer > 0:
            p.freeze_timer = max(0.0, p.freeze_timer - dt)
            if p.freeze_timer == 0.0:
                self.spawn_particles(p.x + PW / 2, p.y + PH / 2, 12,
                                     ["#e0f2fe", "#67e8f9", "#ffffff"], 40, 150, 0.4, 210, 3.5)

        if p.on_platform and not (p.on_platform["type"] == "crumble" and p.on_platform["c_state"] == "gone"):
            p.x += p.on_platform["dx"]
            p.y += p.on_platform["dy"]
        p.jump_buffer = max(0.0, p.jump_buffer - dt)
        p.coyote_timer = max(0.0, p.coyote_timer - dt)

        on_ice = (p.on_platform is not None and p.on_platform["type"] == "ice")
        if p.on_ground and not on_ice:
            for lp in self.lava_pools:
                if (lp["freeze_timer"] > 0
                        and abs((p.y + PH) - lp["y"]) <= 4.0
                        and p.x + PW > lp["x"] and p.x < lp["x"] + lp["w"]):
                    on_ice = True
                    break

        if p.freeze_timer > 0:
            dir_x = 0
            p.jump_buffer = 0.0
            accel = 0.0
            friction = 210.0 if p.on_ground else 120.0
        else:
            dir_x = (1 if p.controls["right"] in self.keys else 0) - (1 if p.controls["left"] in self.keys else 0)
            accel = (650.0 if on_ice else 2900.0) if p.on_ground else 1800.0
            friction = (185.0 if on_ice else 2700.0) if p.on_ground else 260.0
            if p.knock_timer > 0:
                accel *= 0.25
                friction *= 0.22

        if dir_x:
            p.facing = dir_x
            tvx = dir_x * MOVE_SPEED
            p.vx = min(tvx, p.vx + accel * dt) if p.vx < tvx else max(tvx, p.vx - accel * dt)
            if p.on_ground:
                p.walk_phase += dt * 14.0
        else:
            p.vx = max(0.0, p.vx - friction * dt) if p.vx > 0 else min(0.0, p.vx + friction * dt)

        if p.jump_buffer > 0:
            if p.coyote_timer > 0:
                p.vy, p.coyote_timer, p.jumps_left = JUMP_VEL, 0.0, 1
                p.on_ground, p.on_platform, p.jump_buffer = False, None, 0.0
                self.audio.play_sfx("jump")
                self.spawn_particles(p.x + PW / 2, p.y + PH, 6, ["#ffffff", "#dbeafe"], 25, 95, 0.3, 120, 3.0)
            elif p.jumps_left > 0:
                p.vy, p.jumps_left = JUMP2_VEL, p.jumps_left - 1
                p.on_ground, p.on_platform, p.jump_buffer = False, None, 0.0
                self.audio.play_sfx("jump2")
                self.spawn_particles(p.x + PW / 2, p.y + PH, 10, ["#ffffff", "#fef08a", "#bae6fd"], 40, 130, 0.36, 90, 3.3)

        p.x = clamp(p.x + p.vx * dt, 0.0, self.level_len - PW)
        prev_bot = p.y + PH
        p.vy = min(MAX_FALL, p.vy + GRAVITY * dt)
        p.y += p.vy * dt
        curr_bot = p.y + PH

        landed = None
        if p.vy >= 0:
            for plat in self.platforms:
                if plat["type"] == "crumble" and plat["c_state"] == "gone":
                    continue
                if p.x + PW > plat["x"] + 3 and p.x < plat["x"] + plat["w"] - 3:
                    if prev_bot <= max(plat["y"], plat["prev_y"]) + 17 and curr_bot >= plat["y"]:
                        if landed is None or plat["y"] < landed["y"]:
                            landed = plat

        if landed:
            p.y, p.vy, p.on_ground, p.on_platform = landed["y"] - PH, 0.0, True, landed
            p.jumps_left, p.coyote_timer = 2, COYOTE_TIME
            if landed["type"] == "crumble" and landed["c_state"] == "solid":
                landed["c_state"], landed["c_timer"] = "shaking", 0.68
        else:
            p.on_ground, p.on_platform = False, None

        for pad in self.bounces:
            if (p.vy >= 0 and p.x + PW > pad["x"] + 2 and p.x < pad["x"] + pad["w"] - 2
                    and prev_bot <= pad["y"] + 8 and curr_bot >= pad["y"] - pad["h"]):
                p.y, p.vy = pad["y"] - pad["h"] - PH, BOUNCE_VEL
                p.on_ground, p.on_platform, p.jumps_left, p.coyote_timer = False, None, 1, 0.0
                pad["anim"] = 0.28
                self.audio.play_sfx("bounce")
                self.spawn_particles(pad["x"] + pad["w"] / 2, pad["y"] - pad["h"], 14,
                                     ["#ffd166", "#ffffff", "#ff4d6d"], 60, 200, 0.45, 220, 3.8)

        cx, cy, pcy = p.x + PW / 2, p.y + PH, p.y + PH / 2
        for cp in self.checkpoints:
            if abs(cx - cp["x"]) < 30 and cp["y"] - 60 <= cy <= cp["y"] + 10 and p.id not in cp["by"]:
                cp["by"].add(p.id)
                p.spawn_x, p.spawn_y = cp["x"] - PW / 2, cp["y"] - PH - 2
                self.audio.play_sfx("gift")
                self.spawn_particles(cp["x"], cp["y"] - 30, 14, [p.color, "#ffd166", "#ffffff"], 40, 140, 0.45, 110, 3.4)

        for g in self.gifts:
            if not g["taken"]:
                gy = g["y"] + math.sin(self.time * 3.5 + g["phase"]) * 4
                if math.hypot(cx - g["x"], pcy - gy) < 30:
                    g["taken"] = True
                    p.points += 10
                    self.persist_scores()
                    self.audio.play_sfx("gift")
                    self.spawn_particles(g["x"], gy, 12, ["#ffd166", g["color"], "#ffffff"], 45, 150, 0.45, 120, 3.5)

        for fp in self.frost_pickups:
            if fp["active"]:
                fy = fp["y"] + math.sin(self.time * 3.8 + fp["phase"]) * 5.0
                if math.hypot(cx - fp["x"], pcy - fy) < 32:
                    fp["active"] = False
                    fp["respawn"] = FROST_PICKUP_RESPAWN
                    p.has_frost = True
                    p.snow_cd = 0.0
                    self.audio.play_sfx("powerup")
                    self.spawn_particles(fp["x"], fy, 16, ["#86efac", "#22c55e", "#4ade80", "#dcfce7"], 50, 175, 0.48, 90, 3.8)
                    self.show_toast(f"{p.name}: ❄ green frost upgrade for the whole match!", 1.8)

        if p.inv_timer <= 0:
            for sp in self.spikes:
                if (p.x + PW > sp["x"] + 5 and p.x < sp["x"] + sp["w"] - 5
                        and p.y + PH > sp["y"] - sp["h"] + 5 and p.y < sp["y"]):
                    self.hurt_player(p, "spike")
                    return
            for lp in self.lava_pools:
                if (lp["freeze_timer"] <= 0
                        and p.x + PW > lp["x"] + 4 and p.x < lp["x"] + lp["w"] - 4
                        and lp["y"] - lp["h"] + 2 <= p.y + PH <= lp["y"] + 12):
                    self.hurt_player(p, "lava")
                    return
            for fb in self.fireballs:
                if math.hypot(cx - fb["x"], pcy - fb["y"]) < fb["r"] + 13:
                    self.hurt_player(p, "lava")
                    return
            if p.y + PH >= LAVA_Y + 6:
                self.hurt_player(p, "lava")

    def check_finish(self):
        tx, ty = self.tree_pos
        fin = [(abs(p.x + PW / 2 - tx), p) for p in self.players
               if p.alive and abs(p.x + PW / 2 - tx) < 38 and ty - 95 <= p.y + PH and p.y <= ty + 4]
        if fin:
            fin.sort(key=lambda pair: pair[0])
            self.winner = fin[0][1]
            self.winner.wins += 1
            self.persist_scores()
            self.state = "win"
            self.audio.play_sfx("gift")
            for _ in range(4):
                self.spawn_particles(tx + random.uniform(-70, 70), ty - random.uniform(45, 105), 24,
                                     ["#ffd166", "#ff4d6d", "#22c55e", "#38bdf8", "#f472b6", "#ffffff"],
                                     60, 260, 1.3, 220, 4.4)

    def update(self, dt):
        self.time += dt
        self.toast_timer = max(0.0, self.toast_timer - dt)

        for fl in self.snowflakes:
            fl["y"] += fl["vy"] * dt
            fl["x"] += math.sin(self.time * 1.4 + fl["drift"]) * 18 * dt
            if fl["y"] > LAVA_Y:
                fl["y"], fl["x"] = -6, random.uniform(0, VW)
            fl["x"] %= (VW + 8)
        for em in self.embers:
            em["y"] -= em["vy"] * dt
            if em["y"] < LAVA_Y - 140:
                em["y"], em["rx"] = LAVA_Y + 4, random.random()
        for pad in self.bounces:
            pad["anim"] = max(0.0, pad["anim"] - dt)

        alive_pts = []
        for pt in self.particles:
            pt["life"] -= dt
            if pt["life"] > 0:
                pt["vy"] += pt["g"] * dt
                pt["x"] += pt["vx"] * dt
                pt["y"] += pt["vy"] * dt
                alive_pts.append(pt)
        self.particles = alive_pts

        if self.state == "menu":
            self.level_time += dt * 0.75
            self.update_platforms(dt)
            self.update_fireballs()
            self.cam_x = (math.sin(self.time * 0.16) * 0.5 + 0.5) * min(max(0.0, self.level_len - VW), 900.0)
            self.cam_zoom, self.cam_y = 1.0, 0.0
        elif self.state == "play":
            self.level_time += dt
            self.update_platforms(dt)
            self.update_fireballs()
            for lp in self.lava_pools:
                if lp["freeze_timer"] > 0:
                    lp["freeze_timer"] = max(0.0, lp["freeze_timer"] - dt)
            for fp in self.frost_pickups:
                if not fp["active"]:
                    fp["respawn"] -= dt
                    if fp["respawn"] <= 0:
                        fp["active"] = True
                        self.spawn_particles(fp["x"], fp["y"], 10, ["#86efac", "#22c55e", "#dcfce7"], 30, 110, 0.35, 40, 3.0)
            for p in self.players:
                self.update_player(p, dt)
            self.update_snowballs(dt)
            self.update_camera(dt)
            if self.state == "play":
                self.check_finish()
        elif self.state == "win" and random.random() < dt * 2.8:
            tx, _ = self.tree_pos
            self.spawn_particles(tx + random.uniform(-260, 260), random.uniform(140, 360), 18,
                                 ["#ffd166", "#ff4d6d", "#22c55e", "#38bdf8", "#ffffff"],
                                 50, 200, 1.1, 210, 4.0)

    def loop(self):
        if not self.running:
            return
        now = time.perf_counter()
        dt = min(0.035, now - self.last_frame)
        self.last_frame = now
        self.update(dt)
        self.render()
        self.root.after(16, self.loop)

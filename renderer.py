import math

from config import (
    LAVA_FREEZE_NORMAL,
    LAVA_Y,
    MAX_LIVES,
    OPPONENT_FREEZE_TIME,
    PW,
    SCORE_FILENAME,
    SNOWBALL_COOLDOWN,
    TRACKS,
    VH,
    VW,
    clamp,
)


class RendererMixin:
    """Отвечает за отрисовку фона, уровня, персонажей, эффектов, HUD и меню."""

    def draw_static_bg(self):
        self.canvas.delete("bg")
        sky = self.theme["sky"]
        bh = self.win_h / len(sky)
        for i, col in enumerate(sky):
            self.canvas.create_rectangle(0, i * bh, self.win_w + 2, (i + 1) * bh + 2, fill=col, outline="", tags="bg")

        mx, my, s = self.ux(VW - 175), self.uy(132), self.base_scale
        self.canvas.create_oval(mx - 62 * s, my - 62 * s, mx + 62 * s, my + 62 * s, fill=sky[-2], outline="", tags="bg")
        self.canvas.create_oval(mx - 44 * s, my - 44 * s, mx + 44 * s, my + 44 * s, fill=sky[-1], outline="", tags="bg")
        self.canvas.create_oval(mx - 31 * s, my - 31 * s, mx + 31 * s, my + 31 * s, fill="#fff7cc", outline="", tags="bg")
        self.canvas.create_oval(mx - 15 * s, my - 23 * s, mx + 25 * s, my + 16 * s, fill="#efe1ab", outline="", tags="bg")

        ly = self.uy(LAVA_Y)
        self.canvas.create_rectangle(0, ly - 125 * s, self.win_w + 2, self.win_h + 2, fill="#2b1222", outline="", tags="bg")
        self.canvas.create_rectangle(0, ly - 60 * s, self.win_w + 2, self.win_h + 2, fill="#4d161b", outline="", tags="bg")

    def draw_parallax_bg(self):
        s = self.base_scale
        for sx, sy, sr, ph in self.stars:
            tw = 0.5 + 0.5 * math.sin(self.time * 2.4 + ph)
            if tw > 0.25:
                px, py = self.ux((sx - self.cam_x * 0.05) % VW), self.uy(sy)
                r = sr * (0.7 + 0.3 * tw) * s
                self.canvas.create_oval(px - r, py - r, px + r, py + r,
                                        fill="#ffffff" if tw > 0.7 else "#93c5fd", outline="", tags="dyn")
        hill_y = self.uy(LAVA_Y - 120)
        sh1 = int(self.cam_x * 0.14) % 520
        for hx in range(-520, VW + 520, 520):
            self.canvas.create_oval(self.ux(hx - sh1), hill_y - 30 * s, self.ux(hx - sh1 + 560),
                                    self.uy(LAVA_Y + 90), fill=self.theme["hill1"], outline="", tags="dyn")
        sh2 = int(self.cam_x * 0.28) % 240
        for tx in range(-240, VW + 260, 240):
            cx, by = self.ux(tx - sh2 + 70), self.uy(LAVA_Y - 12)
            for k in range(3):
                hw = (18 + k * 11) * s
                self.canvas.create_polygon(cx, by - (78 - k * 20) * s, cx - hw, by - (34 - k * 17) * s,
                                           cx + hw, by - (34 - k * 17) * s, fill=self.theme["tree"], outline="", tags="dyn")

    def draw_lava(self):
        vw = VW / self.cam_zoom
        top_scr = self.wy_to_sy(LAVA_Y)
        s = self.base_scale * self.cam_zoom
        self.canvas.create_rectangle(0, top_scr + 10 * s, self.win_w + 2, self.win_h + 4, fill="#991b1b", outline="", tags="dyn")
        self.canvas.create_rectangle(0, top_scr + 30 * s, self.win_w + 2, self.win_h + 4, fill="#7f1d1d", outline="", tags="dyn")

        pts_o, pts_y, wx = [0, self.win_h + 4], [], self.cam_x - 60
        while wx <= self.cam_x + vw + 96:
            wave_y = LAVA_Y + math.sin(wx * 0.025 + self.time * 3.8) * 5.5 + math.cos(wx * 0.055 - self.time * 2.5) * 3.0
            sx, sy = self.wx_to_sx(wx), self.wy_to_sy(wave_y)
            pts_o.extend([sx, sy])
            pts_y.extend([sx, sy])
            wx += 36.0
        pts_o.extend([self.win_w + 2, self.win_h + 4])
        self.canvas.create_polygon(pts_o, fill="#ea580c", outline="", tags="dyn")
        if len(pts_y) >= 4:
            self.canvas.create_line(pts_y, fill="#fde047", width=max(2, int(4.5 * s)), tags="dyn")

        for b in self.lava_bubbles:
            cyc = (self.time * b["speed"] + b["phase"]) % 2.4
            if cyc < 1.1:
                g = math.sin(cyc / 1.1 * math.pi)
                r = b["r"] * g * s
                if r > 1.2:
                    bx, by = self.wx_to_sx(self.cam_x + b["rx"] * vw), top_scr + 4 * s - g * 6 * s
                    self.canvas.create_oval(bx - r, by - r, bx + r, by + r, fill="#fb923c", outline="#fef08a", width=1, tags="dyn")
        for em in self.embers:
            ex = self.wx_to_sx(self.cam_x + em["rx"] * vw + math.sin(self.time * 2.5 + em["drift"]) * 16)
            ey, r = self.wy_to_sy(em["y"]), em["r"] * self.base_scale
            self.canvas.create_oval(ex - r, ey - r, ex + r, ey + r,
                                    fill="#fef08a" if em["y"] > LAVA_Y - 55 else "#fb923c", outline="", tags="dyn")

    def draw_platform(self, plat, vl, vr):
        if plat["x"] + plat["w"] < vl or plat["x"] > vr:
            return
        if plat["type"] == "crumble" and plat["c_state"] == "gone":
            self.canvas.create_rectangle(self.wx_to_sx(plat["x"]), self.wy_to_sy(plat["y"]),
                                         self.wx_to_sx(plat["x"] + plat["w"]), self.wy_to_sy(plat["y"] + plat["h"]),
                                         outline="#64748b", dash=(4, 4), width=1, tags="dyn")
            return
        jx = math.sin(self.time * 55.0) * 3.0 if (plat["type"] == "crumble" and plat["c_state"] == "shaking") else 0.0
        x1, y1 = self.wx_to_sx(plat["x"] + jx), self.wy_to_sy(plat["y"])
        x2, y2 = self.wx_to_sx(plat["x"] + plat["w"] + jx), self.wy_to_sy(plat["y"] + plat["h"])
        s, t = self.base_scale * self.cam_zoom, plat["type"]

        if t == "ice":
            self.canvas.create_rectangle(x1, y1, x2, y2, fill="#38bdf8", outline="#0284c7", width=max(1, int(2 * s)), tags="dyn")
            self.canvas.create_rectangle(x1 + 2 * s, y1 + 2 * s, x2 - 2 * s, y1 + 8 * s, fill="#bae6fd", outline="", tags="dyn")
        elif t in ("moving_h", "moving_v"):
            self.canvas.create_rectangle(x1, y1, x2, y2, fill="#991b1b", outline="#fbbf24", width=max(1, int(2 * s)), tags="dyn")
            self.canvas.create_rectangle(x1, y1, x2, y1 + 7 * s, fill="#f8fafc", outline="", tags="dyn")
            lx = plat["x"] + 16
            while lx < plat["x"] + plat["w"] - 12:
                lsx = self.wx_to_sx(lx)
                self.canvas.create_oval(lsx - 3 * s, y2 - 11 * s, lsx + 3 * s, y2 - 5 * s,
                                        fill="#fef08a" if int(self.time * 5 + lx) % 2 == 0 else "#4ade80", outline="", tags="dyn")
                lx += 22
        elif t == "crumble":
            self.canvas.create_rectangle(x1, y1, x2, y2,
                                         fill="#fca5a5" if plat["c_state"] == "shaking" else "#cbd5e1",
                                         outline="#64748b", width=max(1, int(2 * s)), tags="dyn")
            self.canvas.create_rectangle(x1, y1, x2, y1 + 7 * s, fill="#ffffff", outline="", tags="dyn")
        elif t == "finish":
            self.canvas.create_rectangle(x1, y1, x2, y2, fill="#7c2d12", outline="#ffd166", width=max(2, int(3 * s)), tags="dyn")
            self.canvas.create_rectangle(x1, y1, x2, y1 + 9 * s, fill="#ffffff", outline="", tags="dyn")
        else:
            self.canvas.create_rectangle(x1, y1, x2, y2, fill="#6b4423", outline="#3e2712", width=max(1, int(2 * s)), tags="dyn")
            self.canvas.create_rectangle(x1 - 2 * s, y1 - s, x2 + 2 * s, y1 + 9 * s, fill="#f8fafc", outline="", tags="dyn")

    def draw_player(self, p):
        if not p.alive or (p.inv_timer > 0 and int(self.time * 20) % 2 == 0):
            return
        x, y, s = self.wx_to_sx(p.x), self.wy_to_sy(p.y), self.base_scale * self.cam_zoom
        cx, f = x + PW * 0.5 * s, p.facing
        sw = (math.sin(p.walk_phase) * 4 if (p.on_ground and abs(p.vx) > 20 and p.freeze_timer <= 0) else 0) * s

        # Орбитирующие зелёные искорки при активном снежном апгрейде
        if p.has_frost and p.freeze_timer <= 0:
            for k in range(2):
                ang = self.time * 4.5 + k * math.pi
                ox = cx + math.cos(ang) * 20 * s
                oy = y + 20 * s + math.sin(ang * 1.4) * 10 * s
                self.canvas.create_oval(ox - 3.8 * s, oy - 3.8 * s, ox + 3.8 * s, oy + 3.8 * s,
                                        fill="#dcfce7", outline="#16a34a", width=1, tags="dyn")

        if p.id == 1:
            self.canvas.create_rectangle(cx - 10 * s + sw, y + 36 * s, cx - 2 * s + sw, y + 44 * s, fill="#111827", outline="", tags="dyn")
            self.canvas.create_rectangle(cx + 2 * s - sw, y + 36 * s, cx + 10 * s - sw, y + 44 * s, fill="#111827", outline="", tags="dyn")
            self.canvas.create_rectangle(cx - 11 * s, y + 18 * s, cx + 11 * s, y + 36 * s, fill="#e63946", outline="#991b1b", width=1, tags="dyn")
            self.canvas.create_rectangle(cx - 12 * s, y + 33 * s, cx + 12 * s, y + 38 * s, fill="#fff", outline="", tags="dyn")
            self.canvas.create_rectangle(cx - 11 * s, y + 26 * s, cx + 11 * s, y + 30 * s, fill="#111827", outline="", tags="dyn")
            self.canvas.create_rectangle(cx - 3 * s, y + 25 * s, cx + 3 * s, y + 31 * s, fill="#ffd166", outline="", tags="dyn")
            self.canvas.create_oval(cx - 9 * s, y + 4 * s, cx + 9 * s, y + 21 * s, fill="#fde6c4", outline="", tags="dyn")
            self.canvas.create_oval(cx - 9 * s, y + 14 * s, cx + 9 * s, y + 26 * s, fill="#fff", outline="", tags="dyn")
            self.canvas.create_oval(cx + (f * 3 - 2) * s, y + 10 * s, cx + (f * 3 + 2) * s, y + 14 * s, fill="#111827", outline="", tags="dyn")
            self.canvas.create_polygon(cx - 11 * s, y + 8 * s, cx + 11 * s, y + 8 * s, cx - f * 9 * s, y - 5 * s, fill="#e63946", outline="", tags="dyn")
            self.canvas.create_rectangle(cx - 11 * s, y + 4 * s, cx + 11 * s, y + 9 * s, fill="#fff", outline="", tags="dyn")
            self.canvas.create_oval(cx - (f * 9 + 4) * s, y - 9 * s, cx - (f * 9 - 4) * s, y - 1 * s, fill="#fff", outline="", tags="dyn")
        else:
            self.canvas.create_rectangle(cx - 10 * s + sw, y + 36 * s, cx - 2 * s + sw, y + 44 * s, fill="#78350f", outline="", tags="dyn")
            self.canvas.create_rectangle(cx + 2 * s - sw, y + 36 * s, cx + 10 * s - sw, y + 44 * s, fill="#78350f", outline="", tags="dyn")
            self.canvas.create_rectangle(cx - 10 * s, y + 18 * s, cx + 10 * s, y + 37 * s, fill="#16a34a", outline="#14532d", width=1, tags="dyn")
            self.canvas.create_rectangle(cx - 10 * s, y + 27 * s, cx + 10 * s, y + 31 * s, fill="#ffd166", outline="", tags="dyn")
            self.canvas.create_rectangle(cx - 10 * s, y + 17 * s, cx + 10 * s, y + 22 * s, fill="#ef4444", outline="", tags="dyn")
            self.canvas.create_oval(cx - 9 * s, y + 4 * s, cx + 9 * s, y + 20 * s, fill="#fde6c4", outline="", tags="dyn")
            self.canvas.create_oval(cx + (f * 3 - 2) * s, y + 10 * s, cx + (f * 3 + 2) * s, y + 14 * s, fill="#111827", outline="", tags="dyn")
            self.canvas.create_polygon(cx - 11 * s, y + 7 * s, cx + 11 * s, y + 7 * s, cx - f * 10 * s, y - 7 * s, fill="#16a34a", outline="", tags="dyn")
            self.canvas.create_rectangle(cx - 11 * s, y + 4 * s, cx + 11 * s, y + 8 * s, fill="#dc2626", outline="", tags="dyn")
            self.canvas.create_oval(cx - (f * 10 + 4) * s, y - 11 * s, cx - (f * 10 - 4) * s, y - 3 * s, fill="#ffd166", outline="", tags="dyn")

        if p.throw_anim > 0:
            hx, hy = cx + f * 14 * s, y + 20 * s
            fcol = "#22c55e" if p.has_frost else "#e0f2fe"
            fol = "#15803d" if p.has_frost else "#0284c7"
            self.canvas.create_oval(hx - 5 * s, hy - 5 * s, hx + 5 * s, hy + 5 * s, fill=fcol, outline=fol, width=1, tags="dyn")

        # Ледяная глыба поверх замороженного игрока
        if p.freeze_timer > 0:
            ice_ol = "#e0f2fe" if (p.freeze_timer > 0.55 or int(self.time * 14) % 2 == 0) else "#7dd3fc"
            self.canvas.create_rectangle(
                cx - 17 * s, y - 10 * s, cx + 17 * s, y + 45 * s,
                fill="#38bdf8", stipple="gray50", outline=ice_ol, width=max(2, int(2.5 * s)), tags="dyn",
            )
            self.canvas.create_line(cx - 12 * s, y - 4 * s, cx - 2 * s, y + 10 * s,
                                    fill="#ffffff", width=max(1, int(2 * s)), tags="dyn")
            self.canvas.create_line(cx + 4 * s, y + 20 * s, cx + 13 * s, y + 36 * s,
                                    fill="#f0f9ff", width=max(1, int(2 * s)), tags="dyn")
            frac = clamp(p.freeze_timer / OPPONENT_FREEZE_TIME, 0.0, 1.0)
            by_f = y - 31 * s
            self.canvas.create_line(cx - 18 * s, by_f, cx + 18 * s, by_f,
                                    fill="#0f172a", width=max(3, int(4.5 * s)), tags="dyn")
            self.canvas.create_line(cx - 18 * s, by_f, cx - 18 * s + 36 * s * frac, by_f,
                                    fill="#67e8f9", width=max(2, int(3.5 * s)), tags="dyn")

        self.canvas.create_text(cx, y - 20 * s, text=f"P{p.id} {'♥' * p.lives}",
                                fill="#67e8f9" if p.freeze_timer > 0 else p.color,
                                font=("Arial", max(7, int(round(10 * s))), "bold"), tags="dyn")

    def draw_snowballs(self, vl, vr):
        ps = self.base_scale * self.cam_zoom
        for sb in self.snowballs:
            if vl - 20 <= sb["x"] <= vr + 20:
                sx, sy, r = self.wx_to_sx(sb["x"]), self.wy_to_sy(sb["y"]), sb["r"] * ps
                if sb["frost"]:
                    self.canvas.create_oval(sx - r * 1.45, sy - r * 1.45, sx + r * 1.45, sy + r * 1.45,
                                            fill="#22c55e", outline="#dcfce7", width=1, tags="dyn")
                    self.canvas.create_oval(sx - r, sy - r, sx + r, sy + r,
                                            fill="#bbf7d0", outline="#15803d", width=1, tags="dyn")
                    self.canvas.create_line(sx - r * 0.65, sy, sx + r * 0.65, sy, fill="#15803d", width=max(1, int(1.6 * ps)), tags="dyn")
                    self.canvas.create_line(sx, sy - r * 0.65, sx, sy + r * 0.65, fill="#15803d", width=max(1, int(1.6 * ps)), tags="dyn")
                else:
                    self.canvas.create_oval(sx - r * 1.25, sy - r * 1.25, sx + r * 1.25, sy + r * 1.25,
                                            fill="#7dd3fc", outline="", tags="dyn")
                    self.canvas.create_oval(sx - r, sy - r, sx + r, sy + r,
                                            fill="#f8fafc", outline="#0284c7", width=1, tags="dyn")
                    self.canvas.create_oval(sx - r * 0.55, sy - r * 0.6, sx - r * 0.05, sy - r * 0.1,
                                            fill="#ffffff", outline="", tags="dyn")

    def draw_frost_pickups(self, vl, vr):
        ps = self.base_scale * self.cam_zoom
        for fp in self.frost_pickups:
            if fp["active"] and vl - 30 <= fp["x"] <= vr + 30:
                fx = self.wx_to_sx(fp["x"])
                fy = self.wy_to_sy(fp["y"] + math.sin(self.time * 3.8 + fp["phase"]) * 5.0)
                pulse = 1.0 + 0.14 * math.sin(self.time * 6.0 + fp["phase"])
                r = 12.0 * pulse * ps
                self.canvas.create_oval(fx - r * 1.25, fy - r * 1.25, fx + r * 1.25, fy + r * 1.25,
                                        fill="#166534", outline="#4ade80", width=1, tags="dyn")
                self.canvas.create_polygon(fx, fy - r, fx + r * 0.78, fy, fx, fy + r, fx - r * 0.78, fy,
                                           fill="#dcfce7", outline="#22c55e", width=max(1, int(2 * ps)), tags="dyn")
                for ang_deg in (0, 60, 120):
                    ang = math.radians(ang_deg) + self.time * 1.4
                    dx, dy = math.cos(ang) * r * 0.62, math.sin(ang) * r * 0.62
                    self.canvas.create_line(fx - dx, fy - dy, fx + dx, fy + dy,
                                            fill="#15803d", width=max(1, int(1.6 * ps)), tags="dyn")

    def draw_volume_meter(self, x1, y1, x2, y2, pct, fill_col, border_col, text, font_size):
        s = self.base_scale
        self.canvas.create_rectangle(x1, y1, x2, y2, fill="#091326", outline=border_col, width=max(1, int(1.8 * s)), tags="dyn")
        inner_w = max(0.0, (x2 - x1 - 4 * s) * (pct / 100.0))
        if inner_w > 1.0:
            self.canvas.create_rectangle(x1 + 2 * s, y1 + 2 * s, x1 + 2 * s + inner_w, y2 - 2 * s,
                                         fill=fill_col, outline="", tags="dyn")
        self.canvas.create_text((x1 + x2) * 0.5, (y1 + y2) * 0.5, text=text, fill="#fff", font=self.fnt(font_size), tags="dyn")

    def draw_garland(self):
        colors, segs, prev, s = ["#ff4d6d", "#ffd166", "#38bdf8", "#4ade80", "#e879f9"], 34, None, self.base_scale
        for i in range(segs + 1):
            x, y = self.ux(i * (VW / segs)), self.uy(8 + abs(math.sin(i * 0.35)) * 12)
            if prev:
                self.canvas.create_line(prev[0], prev[1], x, y, fill="#1f2937", width=max(1, int(2 * s)), tags="dyn")
            if 0 < i < segs:
                blink = math.sin(self.time * 4.5 + i * 0.8) > 0
                r = (6 if blink else 4) * s
                self.canvas.create_oval(x - r, y - r + 2 * s, x + r, y + r + 2 * s, fill=colors[i % 5], outline="", tags="dyn")
            prev = (x, y)

    def draw_hud(self):
        s = self.base_scale
        self.hud_btn_boxes.clear()

        for bx, p, label, col, lcol in [
            (18, self.p1, "Santa (WASD+S)", "#ef4444", "#f87171"),
            (950, self.p2, "Elf (←↑↓→)", "#22c55e", "#4ade80"),
        ]:
            self.canvas.create_rectangle(self.ux(bx), self.uy(26), self.ux(bx + 312), self.uy(76),
                                         fill="#0d1b36", outline="#4ade80" if p.has_frost else col,
                                         width=max(1, int(2 * s)), tags="dyn")
            hearts = ("♥" * p.lives + "♡" * (MAX_LIVES - p.lives)) if p.alive else "OUT"
            self.canvas.create_text(self.ux(bx + 14), self.uy(42), anchor="w",
                                    text=f"{label}  ★{p.wins}  ◆{p.points}", fill="#fff", font=self.fnt(12), tags="dyn")
            self.canvas.create_text(self.ux(bx + 14), self.uy(62), anchor="w",
                                    text=f"Lives: {hearts}", fill=lcol if p.alive else "#94a3b8", font=self.fnt(11), tags="dyn")
            if p.alive:
                if p.freeze_timer > 0:
                    self.canvas.create_text(self.ux(bx + 298), self.uy(62), anchor="e",
                                            text=f"ICE {p.freeze_timer:.1f}s", fill="#67e8f9", font=self.fnt(10), tags="dyn")
                elif p.has_frost:
                    self.canvas.create_text(self.ux(bx + 298), self.uy(62), anchor="e",
                                            text="❄ FROST: MATCH", fill="#4ade80", font=self.fnt(10), tags="dyn")
                elif p.snow_cd <= 0:
                    self.canvas.create_text(self.ux(bx + 298), self.uy(62), anchor="e",
                                            text="❄ Snowball", fill="#bae6fd", font=self.fnt(10), tags="dyn")
                else:
                    frac = clamp(1.0 - p.snow_cd / SNOWBALL_COOLDOWN, 0.0, 1.0)
                    rx1, rx2, ry = self.ux(bx + 224), self.ux(bx + 298), self.uy(62)
                    self.canvas.create_line(rx1, ry, rx2, ry, fill="#334155", width=max(3, int(6 * s)), tags="dyn")
                    self.canvas.create_line(rx1, ry, rx1 + (rx2 - rx1) * frac, ry, fill="#38bdf8", width=max(3, int(6 * s)), tags="dyn")

        self.canvas.create_rectangle(self.ux(360), self.uy(26), self.ux(920), self.uy(76),
                                     fill="#0d1b36", outline="#ffd166", width=max(1, int(2 * s)), tags="dyn")
        self.canvas.create_text(self.ux(640), self.uy(42),
                                text=f"{self.level_name} ({self.level_index + 1}/{len(self.levels)})",
                                fill="#fef08a", font=self.fnt(12), tags="dyn")
        bx1, bx2, by = self.ux(405), self.ux(875), self.uy(62)
        self.canvas.create_line(bx1, by, bx2, by, fill="#334155", width=max(3, int(6 * s)), tags="dyn")
        for pl in self.players:
            px = bx1 + (bx2 - bx1) * clamp(pl.x / max(1.0, self.tree_pos[0]), 0.0, 1.0)
            self.canvas.create_oval(px - 6 * s, by - 6 * s, px + 6 * s, by + 6 * s,
                                    fill=pl.color if pl.alive else "#64748b", outline="#fff", width=1, tags="dyn")
        self.canvas.create_text(bx2 + 16 * s, by, text="★", fill="#ffd166", font=self.fnt(14), tags="dyn")

        # Компактные кнопки громкости во время игры
        if self.state != "menu":
            panels = [
                (296, 628, "Phonk 1/2:", self.audio.music_vol, self.audio.music_on,
                 "#6d28d9", "#c4b5fd", "pvol_down", "pvol_up"),
                (652, 984, "SFX 3/4:", self.audio.sfx_vol, self.audio.sfx_on,
                 "#0f766e", "#5eead4", "svol_down", "svol_up"),
            ]
            for px1, px2, lbl, vol, is_on, fcol, bcol, act_dn, act_up in panels:
                self.canvas.create_rectangle(self.ux(px1), self.uy(664), self.ux(px2), self.uy(692),
                                             fill="#0f172a", outline=bcol, width=max(1, int(1.5 * s)), tags="dyn")
                self.canvas.create_text(self.ux(px1 + 52), self.uy(678), text=lbl,
                                        fill=bcol if is_on else "#64748b", font=self.fnt(10), tags="dyn")
                b_dn = (self.ux(px1 + 102), self.uy(667), self.ux(px1 + 132), self.uy(689))
                b_up = (self.ux(px2 - 36), self.uy(667), self.ux(px2 - 6), self.uy(689))
                self.hud_btn_boxes[act_dn] = b_dn
                self.hud_btn_boxes[act_up] = b_up
                for box, sym in ((b_dn, "−"), (b_up, "+")):
                    self.canvas.create_rectangle(*box, fill="#1e293b", outline=bcol, width=1, tags="dyn")
                    self.canvas.create_text((box[0] + box[2]) * 0.5, (box[1] + box[3]) * 0.5,
                                            text=sym, fill="#fff", font=self.fnt(11), tags="dyn")
                self.draw_volume_meter(
                    self.ux(px1 + 138), self.uy(667), self.ux(px2 - 42), self.uy(689),
                    vol, fcol if is_on else "#334155", bcol,
                    f"{vol}%" if is_on else f"{vol}% (off)", 9,
                )

        ph_state = "ON" if self.audio.music_on else "OFF"
        sfx_state = "ON" if self.audio.sfx_on else "OFF"
        tr_short = TRACKS[self.audio.track_index]["short"]
        self.canvas.create_text(
            self.ux(640), self.uy(VH - 13),
            text=(f"S/↓ — Snowball (freezes lava)  |  N/T — Phonk ({ph_state}/{tr_short})  |  G — SFX ({sfx_state})  |  "
                  "1-4 — Vol  |  P — Yandex  |  [/] — Lvl  |  R — Restart  |  M — Menu  |  F11"),
            fill="#fde68a", font=self.fnt(10, "normal"), tags="dyn",
        )
        if self.toast_timer > 0 and self.toast_text:
            self.canvas.create_rectangle(self.ux(360), self.uy(86), self.ux(920), self.uy(122),
                                         fill="#0f172a", outline="#38bdf8", width=max(1, int(2 * s)), tags="dyn")
            self.canvas.create_text(self.ux(640), self.uy(104), text=self.toast_text, fill="#fef08a", font=self.fnt(12), tags="dyn")

    def draw_menu_overlay(self):
        s = self.base_scale
        self.menu_btn_boxes.clear()
        self.canvas.create_rectangle(self.ux(180), self.uy(66), self.ux(1100), self.uy(616),
                                     fill="#0b1630", outline="#ffd166", width=max(2, int(4 * s)), tags="dyn")
        self.canvas.create_text(self.ux(640), self.uy(104), text="★ NEW YEAR PARKOUR (2 PLAYERS) ★",
                                fill="#ffd166", font=self.fnt(26), tags="dyn")
        self.canvas.create_text(self.ux(640), self.uy(136),
                                text="23 levels  •  3 lives  •  snowballs + freeze  •  JSON scores  •  2 Phonk tracks + SFX  •  F11",
                                fill="#cbd5e1", font=self.fnt(11, "normal"), tags="dyn")

        for x1, x2, col, tcol, title, l1, l2, l3 in [
            (215, 628, "#ef4444", "#f87171", "Player 1 — SANTA",
             "W — Jump (x2 double jump)", "A / D — Move left / right", "S — Snowball (freezes with ❄ upgrade!)"),
            (652, 1065, "#22c55e", "#4ade80", "Player 2 — ELF",
             "↑ — Jump (x2 double jump)", "← / → — Move left / right", "↓ — Snowball (freezes with ❄ upgrade!)"),
        ]:
            self.canvas.create_rectangle(self.ux(x1), self.uy(158), self.ux(x2), self.uy(258),
                                         fill="#14264a", outline=col, width=max(1, int(2 * s)), tags="dyn")
            cx = self.ux((x1 + x2) / 2)
            self.canvas.create_text(cx, self.uy(180), text=title, fill=tcol, font=self.fnt(15), tags="dyn")
            self.canvas.create_text(cx, self.uy(205), text=l1, fill="#fff", font=self.fnt(11, "normal"), tags="dyn")
            self.canvas.create_text(cx, self.uy(225), text=l2, fill="#fff", font=self.fnt(11, "normal"), tags="dyn")
            self.canvas.create_text(cx, self.uy(245), text=l3, fill="#67e8f9", font=self.fnt(11), tags="dyn")

        # Строка сохранённого счёта из JSON + кнопка сброса
        self.canvas.create_rectangle(self.ux(215), self.uy(268), self.ux(863), self.uy(304),
                                     fill="#0d2040", outline="#38bdf8", width=max(1, int(1.8 * s)), tags="dyn")
        self.canvas.create_text(
            self.ux(539), self.uy(286),
            text=f"Score ({SCORE_FILENAME}):   Santa ★{self.p1.wins} ◆{self.p1.points}   |   Elf ★{self.p2.wins} ◆{self.p2.points}",
            fill="#e0f2fe", font=self.fnt(11), tags="dyn",
        )
        rst_box = (self.ux(873), self.uy(268), self.ux(1065), self.uy(304))
        self.menu_btn_boxes["reset_scores"] = rst_box
        self.canvas.create_rectangle(*rst_box, fill="#451a1a", outline="#f87171", width=max(1, int(1.8 * s)), tags="dyn")
        self.canvas.create_text((rst_box[0] + rst_box[2]) * 0.5, (rst_box[1] + rst_box[3]) * 0.5,
                                text="Reset Score", fill="#fecaca", font=self.fnt(11), tags="dyn")

        # Current level info (switching is available in-game with [ and ])
        self.canvas.create_rectangle(self.ux(215), self.uy(314), self.ux(1065), self.uy(358),
                                     fill="#102140", outline="#60a5fa", width=max(1, int(2 * s)), tags="dyn")
        self.canvas.create_text(self.ux(640), self.uy(336),
                                text=f"{self.level_name}   ({self.level_index + 1}/{len(self.levels)})   —   Switch levels in-game with [ / ]",
                                fill="#fff", font=self.fnt(13), tags="dyn")

        # Ряд 1: Phonk toggle + громкость + переключение трека
        cur_tr = TRACKS[self.audio.track_index]
        ph_lbl = "♪ Phonk: ON (N)" if self.audio.music_on else "♪ Phonk: OFF (N)"
        tr_lbl = f"⇄ Track {self.audio.track_index + 1}/2: {cur_tr['name']} (T)"
        for key, x1, x2, bg, ol, txt in [
            ("phonk", 215, 425, "#15803d" if self.audio.music_on else "#4c1d95", "#c4b5fd", ph_lbl),
            ("pvol_down", 435, 477, "#1e293b", "#c4b5fd", "−"),
            ("pvol_up", 615, 657, "#1e293b", "#c4b5fd", "+"),
            ("track", 672, 1065, "#6d28d9" if self.audio.track_index == 0 else "#be123c", "#fde047", tr_lbl),
        ]:
            box = (self.ux(x1), self.uy(370), self.ux(x2), self.uy(414))
            self.menu_btn_boxes[key] = box
            self.canvas.create_rectangle(*box, fill=bg, outline=ol, width=max(1, int(2 * s)), tags="dyn")
            self.canvas.create_text((box[0] + box[2]) / 2, (box[1] + box[3]) / 2, text=txt, fill="#fff",
                                    font=self.fnt(16 if key.endswith(("down", "up")) else 11), tags="dyn")
        self.draw_volume_meter(
            self.ux(481), self.uy(370), self.ux(611), self.uy(414),
            self.audio.music_vol, "#6d28d9" if self.audio.music_on else "#334155",
            "#c4b5fd", f"{self.audio.music_vol}%  (1/2)", 11,
        )

        # Ряд 2: SFX toggle + громкость + Яндекс Музыка iframe
        sfx_lbl = "SFX: ON (G)" if self.audio.sfx_on else "SFX: OFF (G)"
        for key, x1, x2, bg, ol, txt in [
            ("sfx", 215, 425, "#0f766e" if self.audio.sfx_on else "#334155", "#5eead4", sfx_lbl),
            ("svol_down", 435, 477, "#1e293b", "#5eead4", "−"),
            ("svol_up", 615, 657, "#1e293b", "#5eead4", "+"),
            ("ym", 672, 863, "#92400e", "#ffd166", "Yandex iframe (P)"),
            ("ym_url", 873, 1065, "#1e3a5f", "#60a5fa", "URL (L)"),
        ]:
            box = (self.ux(x1), self.uy(424), self.ux(x2), self.uy(468))
            self.menu_btn_boxes[key] = box
            self.canvas.create_rectangle(*box, fill=bg, outline=ol, width=max(1, int(2 * s)), tags="dyn")
            self.canvas.create_text((box[0] + box[2]) / 2, (box[1] + box[3]) / 2, text=txt, fill="#fff",
                                    font=self.fnt(16 if key.endswith(("down", "up")) else 11), tags="dyn")
        self.draw_volume_meter(
            self.ux(481), self.uy(424), self.ux(611), self.uy(468),
            self.audio.sfx_vol, "#0f766e" if self.audio.sfx_on else "#334155",
            "#5eead4", f"{self.audio.sfx_vol}%  (3/4)", 11,
        )

        self.canvas.create_text(
            self.ux(640), self.uy(486),
            text="Volume:  1 / 2 — Phonk (− / +)   •   3 / 4 — SFX (− / +)   •   Green crystal ❄ — freeze upgrade all match",
            fill="#94a3b8", font=self.fnt(10, "normal"), tags="dyn",
        )

        play_box = (self.ux(455), self.uy(504), self.ux(825), self.uy(568))
        self.menu_btn_boxes["play"] = play_box
        self.canvas.create_rectangle(*play_box, fill="#b91c1c" if math.sin(self.time * 5) > -0.35 else "#991b1b",
                                     outline="#ffd166", width=max(2, int(3 * s)), tags="dyn")
        self.canvas.create_text(self.ux(640), self.uy(536), text="PLAY  (SPACE)", fill="#fef08a", font=self.fnt(19), tags="dyn")
        self.canvas.create_text(
            self.ux(640), self.uy(593),
            text="Any snowball freezes lava pools (5.5s). With ❄ green upgrade: freezes opponent (1.9s) + lava for 10s!",
            fill="#93c5fd", font=self.fnt(10, "normal"), tags="dyn",
        )

    def render(self):
        self.canvas.delete("dyn")
        vw = VW / self.cam_zoom
        vl, vr = self.cam_x - 80.0, self.cam_x + vw + 80.0
        ps = self.base_scale * self.cam_zoom

        self.draw_parallax_bg()
        for plat in self.platforms:
            self.draw_platform(plat, vl, vr)

        for lp in self.lava_pools:
            if lp["x"] + lp["w"] >= vl and lp["x"] <= vr:
                x1, x2 = self.wx_to_sx(lp["x"]), self.wx_to_sx(lp["x"] + lp["w"])
                y1, y2 = self.wy_to_sy(lp["y"] - lp["h"]), self.wy_to_sy(lp["y"] + 2)
                if lp["freeze_timer"] > 0:
                    thawing = lp["freeze_timer"] <= 1.5 and int(self.time * 10) % 2 == 0
                    ol = "#fde047" if thawing else "#e0f2fe"
                    fill = "#7dd3fc" if thawing else "#38bdf8"
                    self.canvas.create_rectangle(x1, y1, x2, y2, fill=fill, outline=ol, width=max(1, int(2 * ps)), tags="dyn")
                    self.canvas.create_rectangle(x1 + 2 * ps, y1 + 1 * ps, x2 - 2 * ps, y1 + 4 * ps, fill="#f0f9ff", outline="", tags="dyn")
                    frac = clamp(lp["freeze_timer"] / max(0.1, lp.get("freeze_max", LAVA_FREEZE_NORMAL)), 0.0, 1.0)
                    by_bar = y1 - 5 * ps
                    self.canvas.create_line(x1, by_bar, x2, by_bar, fill="#0f172a", width=max(2, int(3.5 * ps)), tags="dyn")
                    self.canvas.create_line(x1, by_bar, x1 + (x2 - x1) * frac, by_bar,
                                            fill="#67e8f9" if not thawing else "#fb923c", width=max(2, int(3 * ps)), tags="dyn")
                else:
                    col = "#facc15" if int(self.time * 7 + lp["x"]) % 2 == 0 else "#fb923c"
                    self.canvas.create_rectangle(x1, y1, x2, y2, fill="#dc2626", outline=col, width=2, tags="dyn")

        for cp in self.checkpoints:
            if vl - 20 <= cp["x"] <= vr + 20:
                x, y = self.wx_to_sx(cp["x"]), self.wy_to_sy(cp["y"])
                self.canvas.create_line(x, y, x, y - 42 * ps, fill="#94a3b8", width=max(2, int(4 * ps)), tags="dyn")
                by = cp["by"]
                col = "#ffd166" if (1 in by and 2 in by) else ("#ef4444" if 1 in by else ("#22c55e" if 2 in by else "#475569"))
                self.canvas.create_oval(x - 8 * ps, y - 50 * ps, x + 8 * ps, y - 34 * ps, fill=col, outline="#fff", width=max(1, int(2 * ps)), tags="dyn")
        for sp in self.spikes:
            if sp["x"] + sp["w"] >= vl and sp["x"] <= vr:
                sw = sp["w"] / 3
                for i in range(3):
                    sx = sp["x"] + i * sw
                    self.canvas.create_polygon(self.wx_to_sx(sx), self.wy_to_sy(sp["y"]),
                                               self.wx_to_sx(sx + sw / 2), self.wy_to_sy(sp["y"] - sp["h"]),
                                               self.wx_to_sx(sx + sw), self.wy_to_sy(sp["y"]),
                                               fill="#e0f2fe", outline="#0284c7", width=1, tags="dyn")
        for pad in self.bounces:
            if pad["x"] + pad["w"] >= vl and pad["x"] <= vr:
                sq = math.sin(pad["anim"] * 22) * 5 if pad["anim"] > 0 else 0
                x1, x2 = self.wx_to_sx(pad["x"]), self.wx_to_sx(pad["x"] + pad["w"])
                y1, y2 = self.wy_to_sy(pad["y"] - pad["h"] + sq), self.wy_to_sy(pad["y"])
                mid = (x1 + x2) / 2
                self.canvas.create_rectangle(x1, y1, x2, y2, fill="#dc2626", outline="#fef08a", width=max(1, int(2 * ps)), tags="dyn")
                self.canvas.create_rectangle(mid - 4 * ps, y1, mid + 4 * ps, y2, fill="#ffd166", outline="", tags="dyn")
        for g in self.gifts:
            if not g["taken"] and vl - 25 <= g["x"] <= vr + 25:
                gx, gy = self.wx_to_sx(g["x"]), self.wy_to_sy(g["y"] + math.sin(self.time * 3.5 + g["phase"]) * 4)
                self.canvas.create_rectangle(gx - 9 * ps, gy - 9 * ps, gx + 9 * ps, gy + 9 * ps, fill=g["color"], outline="#fff", width=1, tags="dyn")
                self.canvas.create_rectangle(gx - 2 * ps, gy - 9 * ps, gx + 2 * ps, gy + 9 * ps, fill="#ffd166", outline="", tags="dyn")
                self.canvas.create_rectangle(gx - 9 * ps, gy - 2 * ps, gx + 9 * ps, gy + 2 * ps, fill="#ffd166", outline="", tags="dyn")

        self.draw_frost_pickups(vl, vr)

        tx_w, ty_w = self.tree_pos
        if vl - 90 <= tx_w <= vr + 90:
            tx, ty = self.wx_to_sx(tx_w), self.wy_to_sy(ty_w)
            self.canvas.create_rectangle(tx - 9 * ps, ty - 18 * ps, tx + 9 * ps, ty, fill="#5c3a21", outline="", tags="dyn")
            for by_o, top_o, hw, col in [(-14, -50, 38, "#15803d"), (-36, -72, 30, "#16a34a"), (-58, -90, 22, "#22c55e")]:
                self.canvas.create_polygon(tx, ty + top_o * ps, tx - hw * ps, ty + by_o * ps, tx + hw * ps, ty + by_o * ps, fill=col, outline="#0f5132", width=1, tags="dyn")
            sy, ro, ri, pts = ty - 96 * ps, (14 + math.sin(self.time * 6) * 1.6) * ps, 6 * ps, []
            for k in range(10):
                a, r = -math.pi / 2 + k * math.pi / 5, ro if k % 2 == 0 else ri
                pts.extend([tx + math.cos(a) * r, sy + math.sin(a) * r])
            self.canvas.create_polygon(pts, fill="#ffd166", outline="#fef08a", width=1, tags="dyn")

        for fb in self.fireballs:
            if vl - 30 <= fb["x"] <= vr + 30:
                fx, fy, r = self.wx_to_sx(fb["x"]), self.wy_to_sy(fb["y"]), fb["r"] * ps
                self.canvas.create_oval(fx - r * 1.45, fy - r * 1.45, fx + r * 1.45, fy + r * 1.45, fill="#9a3412", outline="", tags="dyn")
                self.canvas.create_oval(fx - r, fy - r, fx + r, fy + r, fill="#f97316", outline="", tags="dyn")
                self.canvas.create_oval(fx - r * 0.55, fy - r * 0.55, fx + r * 0.55, fy + r * 0.55, fill="#fef08a", outline="", tags="dyn")

        for p in self.players:
            self.draw_player(p)
        self.draw_snowballs(vl, vr)
        for pt in self.particles:
            if vl <= pt["x"] <= vr:
                r = pt["r"] * (pt["life"] / pt["max_life"]) * ps
                if r > 0.6:
                    px, py = self.wx_to_sx(pt["x"]), self.wy_to_sy(pt["y"])
                    self.canvas.create_oval(px - r, py - r, px + r, py + r, fill=pt["color"], outline="", tags="dyn")
        for fl in self.snowflakes:
            fx, fy, r = self.ux(fl["x"]), self.uy(fl["y"]), fl["r"] * self.base_scale
            self.canvas.create_oval(fx - r, fy - r, fx + r, fy + r, fill="#f0f9ff", outline="", tags="dyn")

        self.draw_lava()
        self.draw_garland()
        self.draw_hud()

        if self.state == "menu":
            self.draw_menu_overlay()
        elif self.state == "win":
            s = self.base_scale
            self.canvas.create_rectangle(self.ux(320), self.uy(210), self.ux(960), self.uy(480),
                                         fill="#0b1630", outline=self.winner.color if self.winner else "#ffd166", width=max(2, int(4 * s)), tags="dyn")
            self.canvas.create_text(self.ux(640), self.uy(272), text=f"★ WINNER: {self.winner.name.upper()}! ★", fill="#ffd166", font=self.fnt(25), tags="dyn")
            self.canvas.create_text(self.ux(640), self.uy(328), text=f"Wins: Santa {self.p1.wins} : {self.p2.wins} Elf", fill="#fff", font=self.fnt(18), tags="dyn")
            self.canvas.create_text(self.ux(640), self.uy(366), text=f"Points: Santa {self.p1.points} : {self.p2.points} Elf  •  {SCORE_FILENAME}", fill="#67e8f9", font=self.fnt(12), tags="dyn")
            self.canvas.create_text(self.ux(640), self.uy(435), text="SPACE — next level  |  R — restart  |  M — menu", fill="#fde68a", font=self.fnt(13), tags="dyn")
        elif self.state == "gameover":
            s = self.base_scale
            self.canvas.create_rectangle(self.ux(340), self.uy(230), self.ux(940), self.uy(455),
                                         fill="#1f0d16", outline="#ef4444", width=max(2, int(4 * s)), tags="dyn")
            self.canvas.create_text(self.ux(640), self.uy(290), text="BOTH PLAYERS LOST ALL LIVES!", fill="#f87171", font=self.fnt(25), tags="dyn")
            self.canvas.create_text(self.ux(640), self.uy(398), text="SPACE / R — restart  |  ] — next level", fill="#fde68a", font=self.fnt(13), tags="dyn")

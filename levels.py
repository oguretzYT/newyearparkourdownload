import random

from config import LAVA_FREEZE_NORMAL, LAVA_Y, LEVEL_NAMES, PH, THEMES, clamp


# === 23-LEVEL GENERATOR ===
def generate_level(idx):
    num = idx + 1
    rng = random.Random(2026 + num * 137)
    name = f"Level {num}: {LEVEL_NAMES[idx]}"
    theme = THEMES[(idx // 2) % len(THEMES)]

    platforms, bounces, checkpoints = [], [], []
    spikes, lava_pools, fireballs, gifts, frost_pickups = [], [], [], [], []

    start_plat = {"x": 30.0, "y": 520.0, "w": 220.0, "h": 28.0, "type": "normal"}
    platforms.append(start_plat)
    curr_x, curr_y = start_plat["x"] + start_plat["w"], start_plat["y"]

    segments = 9 + int(round(idx * 0.6))
    cp_interval = 5 if num <= 10 else 6
    gift_idx = 0
    frost_idx = 0

    def add_gift(gx, gy):
        nonlocal gift_idx
        gifts.append({
            "x": gx, "y": gy, "taken": False, "phase": gift_idx * 0.85,
            "color": "#ff4d6d" if gift_idx % 2 == 0 else "#38bdf8",
        })
        gift_idx += 1

    def add_frost(fx, fy):
        nonlocal frost_idx
        frost_pickups.append({
            "x": fx, "y": fy, "active": True, "respawn": 0.0, "phase": frost_idx * 1.15,
        })
        frost_idx += 1

    last_was_bounce, last_was_cp = False, True

    for i in range(segments):
        if i > 0 and i % cp_interval == 0 and i < segments - 1 and not last_was_cp:
            gap = rng.randint(65, 110)
            w, x = 185.0, curr_x + gap
            y = clamp(curr_y + rng.randint(-60, 50), 260.0, 535.0)
            platforms.append({"x": x, "y": y, "w": w, "h": 26.0, "type": "normal"})
            checkpoints.append({"x": x + 46.0, "y": y, "by": set()})
            if rng.random() < 0.7:
                add_gift(x + w - 45.0, y - 50.0)
            curr_x, curr_y = x + w, y
            last_was_cp, last_was_bounce = True, False
            continue

        last_was_cp = False
        choices = ["normal", "normal", "ice", "moving_h", "bounce"]
        if num >= 2:
            choices.append("moving_v")
        if num >= 3:
            choices.extend(["fireball", "fireball"])
        if num >= 4:
            choices.extend(["crumble", "crumble"])
        if num >= 8:
            choices.extend(["ice", "moving_h"])

        kind = rng.choice(choices)
        if kind == "bounce" and last_was_bounce:
            kind = "normal"
        max_gap = min(135, 88 + num * 2)

        if kind == "bounce":
            w1, x1 = 128.0, curr_x + rng.randint(65, min(115, max_gap))
            y1 = clamp(curr_y + rng.randint(-45, 55), 390.0, 548.0)
            platforms.append({"x": x1, "y": y1, "w": w1, "h": 24.0, "type": "normal"})
            bounces.append({"x": x1 + 42.0, "y": y1, "w": 44.0, "h": 16.0, "anim": 0.0})

            gap2 = rng.randint(65, 125)
            y2 = clamp(y1 - rng.randint(135, 188), 195.0, 410.0)
            w2, x2 = float(rng.randint(125, 160)), x1 + w1 + gap2
            platforms.append({"x": x2, "y": y2, "w": w2, "h": 24.0, "type": "ice" if rng.random() < 0.3 else "normal"})
            add_gift(x1 + w1 + gap2 * 0.45, y2 - 42.0)
            curr_x, curr_y, last_was_bounce = x2 + w2, y2, True

        elif kind == "moving_h":
            amp, w = float(rng.randint(44, 68)), float(rng.randint(115, 142))
            base_x = curr_x + rng.randint(55, 92) + amp
            y = clamp(curr_y + rng.randint(-55, 55), 255.0, 520.0)
            platforms.append({
                "x": base_x, "y": y, "w": w, "h": 24.0, "type": "moving_h",
                "amp": amp, "speed": rng.uniform(1.2, min(2.3, 1.3 + num * 0.04)),
                "phase": rng.uniform(0.0, 6.28),
            })
            if rng.random() < 0.65:
                add_gift(base_x + w / 2, y - 56.0)
            curr_x, curr_y, last_was_bounce = base_x + w + amp * 0.45, y, False

        elif kind == "moving_v":
            amp, w = float(rng.randint(40, 62)), float(rng.randint(112, 138))
            x = curr_x + rng.randint(60, min(115, max_gap))
            base_y = clamp(curr_y + rng.randint(-30, 35), 290.0, 480.0)
            platforms.append({
                "x": x, "y": base_y, "w": w, "h": 24.0, "type": "moving_v",
                "amp": amp, "speed": rng.uniform(1.3, min(2.35, 1.35 + num * 0.04)),
                "phase": rng.uniform(0.0, 6.28),
            })
            if rng.random() < 0.65:
                add_gift(x + w / 2, base_y - amp - 48.0)
            curr_x, curr_y, last_was_bounce = x + w, base_y - 10.0, False

        elif kind == "crumble":
            count = 2 if (num < 12 or rng.random() < 0.65) else 3
            for c_i in range(count):
                w = float(rng.randint(98, 122))
                x = curr_x + rng.randint(58, min(105, max_gap))
                y = clamp(curr_y + rng.randint(-45, 45), 245.0, 535.0)
                platforms.append({
                    "x": x, "y": y, "w": w, "h": 22.0, "type": "crumble",
                    "c_state": "solid", "c_timer": 0.0,
                })
                if c_i == 0 and rng.random() < 0.55:
                    add_gift(x + w / 2, y - 50.0)
                curr_x, curr_y = x + w, y
            last_was_bounce = False

        elif kind == "fireball":
            gap = rng.randint(122, min(155, max(126, max_gap + 18)))
            w, x = float(rng.randint(132, 175)), curr_x + gap
            y = clamp(curr_y + rng.randint(-60, 55), 255.0, 530.0)
            fb_x = curr_x + gap / 2.0
            fb_top = clamp(min(curr_y, y) - rng.randint(45, 85), 185.0, 400.0)
            fireballs.append({
                "x": fb_x, "base_y": LAVA_Y + 18.0, "top_y": fb_top, "y": LAVA_Y + 18.0,
                "r": 12.0, "speed": rng.uniform(1.65, min(2.85, 1.7 + num * 0.045)),
                "phase": rng.uniform(0.0, 6.28),
            })
            platforms.append({
                "x": x, "y": y, "w": w, "h": 24.0,
                "type": "ice" if (num >= 7 and rng.random() < 0.35) else "normal",
            })
            add_gift(fb_x, fb_top - 42.0)
            curr_x, curr_y, last_was_bounce = x + w, y, False

        else:
            is_ice = (kind == "ice")
            x = curr_x + rng.randint(65, max_gap)
            w = float(rng.randint(135 if num <= 3 else 115, 215 if num <= 8 else 225))
            y = clamp(curr_y + rng.randint(-75, 70), 235.0, 540.0)
            platforms.append({"x": x, "y": y, "w": w, "h": 24.0, "type": "ice" if is_ice else "normal"})

            if not is_ice and w >= 180 and rng.random() < (0.48 if num >= 6 else 0.38):
                lava_pools.append({
                    "x": x + (w - 58.0) / 2.0, "y": y, "w": 58.0, "h": 9.0,
                    "freeze_timer": 0.0, "freeze_max": LAVA_FREEZE_NORMAL,
                })
                add_gift(x + w / 2.0, y - 78.0)
            elif num >= 2 and w >= 180 and rng.random() < 0.48 + idx * 0.012:
                spikes.append({"x": x + (w - 28.0) / 2.0, "y": y, "w": 28.0, "h": 22.0})
                add_gift(x + w / 2.0, y - 74.0)
            elif rng.random() < 0.55:
                add_gift(x + w / 2.0, y - 50.0)

            curr_x, curr_y, last_was_bounce = x + w, y, False

        # Periodically place green frost crystal pickups
        if i > 0 and i % 4 == 2 and i < segments - 1:
            last_p = platforms[-1]
            if last_p["type"] in ("normal", "ice"):
                add_frost(last_p["x"] + last_p["w"] * 0.5, last_p["y"] - 86.0)

    fin_x = curr_x + rng.randint(75, 118)
    fin_y = clamp(curr_y + rng.randint(-55, 45), 255.0, 470.0)
    fin_w = 260.0
    platforms.append({"x": fin_x, "y": fin_y, "w": fin_w, "h": 30.0, "type": "finish"})

    # Guarantee at least 1 lava pool starting from level 1
    if not lava_pools:
        for plat in platforms[1:-1]:
            if plat["type"] != "normal" or plat["w"] < 130:
                continue
            if any(plat["x"] <= cp["x"] <= plat["x"] + plat["w"] for cp in checkpoints):
                continue
            pw = min(58.0, plat["w"] * 0.42)
            spikes = [sp for sp in spikes if not (plat["x"] <= sp["x"] <= plat["x"] + plat["w"])]
            lava_pools.append({
                "x": plat["x"] + (plat["w"] - pw) / 2.0, "y": plat["y"], "w": pw, "h": 9.0,
                "freeze_timer": 0.0, "freeze_max": LAVA_FREEZE_NORMAL,
            })
            break

    # Always place the first frost crystal near the start of the level
    if len(platforms) >= 2:
        p_first = platforms[1]
        fx = p_first["x"] + p_first["w"] * 0.5
        fy = p_first["y"] - 86.0 if p_first["type"] == "moving_v" else p_first["y"] - 56.0
        has_haz = any(
            p_first["x"] <= h["x"] <= p_first["x"] + p_first["w"]
            for h in (spikes + lava_pools)
        )
        if has_haz:
            fy = p_first["y"] - 92.0
        add_frost(fx, fy)

    return {
        "name": name, "theme": theme, "level_len": fin_x + fin_w + 130.0,
        "spawn1": (62.0, 520.0 - PH - 2), "spawn2": (132.0, 520.0 - PH - 2),
        "platforms": platforms, "bounces": bounces, "checkpoints": checkpoints,
        "spikes": spikes, "lava_pools": lava_pools, "fireballs": fireballs,
        "gifts": gifts, "frost_pickups": frost_pickups, "tree": (fin_x + fin_w * 0.58, fin_y),
    }

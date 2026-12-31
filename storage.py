from datetime import datetime
import json
import os
import tempfile

from config import SCORE_FILENAME, get_app_dir


# === JSON SCORE STORAGE ===
def load_scores():
    default = {
        "p1_wins": 0, "p1_points": 0,
        "p2_wins": 0, "p2_points": 0,
        "path": os.path.join(get_app_dir(), SCORE_FILENAME),
    }
    for folder in (get_app_dir(), tempfile.gettempdir()):
        path = os.path.join(folder, SCORE_FILENAME)
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if not isinstance(data, dict):
                    continue
                p1 = data.get("p1", {}) if isinstance(data.get("p1"), dict) else {}
                p2 = data.get("p2", {}) if isinstance(data.get("p2"), dict) else {}
                return {
                    "p1_wins": max(0, int(p1.get("wins", 0))),
                    "p1_points": max(0, int(p1.get("points", 0))),
                    "p2_wins": max(0, int(p2.get("wins", 0))),
                    "p2_points": max(0, int(p2.get("points", 0))),
                    "path": path,
                }
            except (OSError, ValueError, TypeError, json.JSONDecodeError):
                continue
    return default


def save_scores(p1, p2):
    payload = {
        "p1": {"name": p1.name, "wins": int(p1.wins), "points": int(p1.points)},
        "p2": {"name": p2.name, "wins": int(p2.wins), "points": int(p2.points)},
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    for folder in (get_app_dir(), tempfile.gettempdir()):
        path = os.path.join(folder, SCORE_FILENAME)
        tmp_path = path + ".tmp"
        try:
            with open(tmp_path, "w", encoding="utf-8") as f:
                json.dump(payload, f, ensure_ascii=False, indent=2)
            os.replace(tmp_path, path)
            return path
        except OSError:
            try:
                if os.path.exists(tmp_path):
                    os.remove(tmp_path)
            except OSError:
                pass
            continue
    return None

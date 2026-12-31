import os
import sys
import tempfile

# === BASE SETTINGS & PHYSICS ===
VW, VH = 1280, 720
LAVA_Y = 638
PW, PH = 28, 44
MAX_LIVES = 3

GRAVITY = 1500.0
MOVE_SPEED = 300.0
JUMP_VEL = -575.0
JUMP2_VEL = -550.0
BOUNCE_VEL = -860.0
MAX_FALL = 920.0
COYOTE_TIME = 0.12
JUMP_BUFFER = 0.11

# Snowballs & freezing
SNOWBALL_SPEED = 640.0
SNOWBALL_GRAVITY = 320.0
SNOWBALL_RADIUS = 6.5
SNOWBALL_COOLDOWN = 0.55
SNOWBALL_KNOCK_VX = 430.0
SNOWBALL_KNOCK_VY = -225.0
SNOWBALL_KNOCK_TIME = 0.28

# Frost upgrade (green crystal) lasts for the entire match (until level restart/change)
FROST_PICKUP_RESPAWN = 9.0    # Seconds until the crystal respawns
OPPONENT_FREEZE_TIME = 1.9    # Seconds an opponent stays frozen in ice
LAVA_FREEZE_NORMAL = 5.5      # Lava pool freeze duration with normal snowball
LAVA_FREEZE_FROST = 10.0      # Lava pool freeze duration with green frost snowball

SCORE_FILENAME = "ny_parkour_scores.json"

LEVEL_NAMES = [
    "Snowy Yard", "Roofs & Garlands", "Tower Above Magma",
    "Ice Canyon", "Santa's Sleigh", "Icicle Bridge",
    "Fiery Snowdrifts", "Fragile Crust", "Northern Lights",
    "Lava Waterfall", "Toy Factory", "Gift Jumps",
    "Volcanic Tree", "Ice Slides", "Blizzard Dance",
    "Elves' Workshop", "Fiery Garland", "Moonlight Pass",
    "Heat Catacombs", "Sky Sleighs", "Crystal Peak",
    "Last Stand", "New Year Citadel",
]

THEMES = [
    {"sky": ["#060d20", "#09142f", "#0e1e43", "#142958", "#1c386e", "#264882"],
     "hill1": "#112447", "hill2": "#0c1b38", "tree": "#08142b"},
    {"sky": ["#05151f", "#08222f", "#0c3242", "#114354", "#185463", "#236673"],
     "hill1": "#0c2d38", "hill2": "#08212b", "tree": "#05161e"},
    {"sky": ["#100720", "#190c33", "#241347", "#301b5c", "#3f2670", "#4f3282"],
     "hill1": "#1f123d", "hill2": "#160c2e", "tree": "#0e0721"},
    {"sky": ["#180814", "#240d1d", "#331426", "#421b30", "#542339", "#692d44"],
     "hill1": "#29101f", "hill2": "#1f0b17", "tree": "#14060e"},
    {"sky": ["#12090d", "#1e1014", "#2c1718", "#3d201c", "#4f2a20", "#633424"],
     "hill1": "#241213", "hill2": "#1a0c0e", "tree": "#120709"},
]

TRACKS = [
    {"id": "drift",  "name": "Drift Phonk 132",  "short": "Drift",  "file": "ny_parkour_phonk_v1.wav"},
    {"id": "jingle", "name": "Jingle Phonk 148", "short": "Jingle", "file": "ny_parkour_phonk_v2.wav"},
]


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def get_app_dir():
    try:
        if getattr(sys, "frozen", False):
            d = os.path.dirname(os.path.abspath(sys.executable))
        else:
            d = os.path.dirname(os.path.abspath(__file__))
        if os.path.isdir(d) and os.access(d, os.W_OK):
            return d
    except Exception:
        pass
    return tempfile.gettempdir()

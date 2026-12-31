from config import MAX_LIVES


class Player:
    def __init__(self, pid, name, controls, color):
        self.id = pid
        self.name = name
        self.controls = controls
        self.color = color
        self.wins = 0
        self.points = 0
        self.reset(0, 0)

    def reset(self, x, y):
        self.spawn_x = self.x = float(x)
        self.spawn_y = self.y = float(y)
        self.vx = self.vy = 0.0
        self.facing = 1
        self.on_ground = False
        self.on_platform = None
        self.jumps_left = 2
        self.coyote_timer = self.jump_buffer = 0.0
        self.walk_phase = self.inv_timer = 0.0
        self.snow_cd = self.throw_anim = self.knock_timer = 0.0
        self.freeze_timer = 0.0
        self.has_frost = False
        self.lives = MAX_LIVES
        self.alive = True

    def respawn(self):
        self.x, self.y = self.spawn_x, self.spawn_y
        self.vx = self.vy = 0.0
        self.on_ground = False
        self.on_platform = None
        self.jumps_left = 2
        self.coyote_timer = self.jump_buffer = 0.0
        self.snow_cd = self.throw_anim = self.knock_timer = 0.0
        self.freeze_timer = 0.0
        self.inv_timer = 1.05

import pygame
import random
import math
import sys
import time

pygame.init()

WIDTH, HEIGHT = 900, 650
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("DODGE — Bullet Hell")

pygame.mouse.set_visible(False)
clock = pygame.time.Clock()

# ── Constants ────────────────────────────────────────────────────────────────
PLAYER_RADIUS    = 12
PLAYER_SPEED     = 7
PROJECTILE_RADIUS = 5
MAX_PROJECTILES  = 150
BASE_PROJECTILE_SPEED = 3.5
PROJECTILE_SPAWN_RATE = 45
SPAWN_INCREASE_RATE   = 0.995
MIN_SPAWN_RATE   = 22
HUGE_SPAWN_INTERVAL = 8
HUGE_SPLIT_DELAY    = 1.5
BULLET_LIFETIME  = 4.0
FADE_DURATION    = 0.5

# ── Colours ──────────────────────────────────────────────────────────────────
WHITE  = (255, 255, 255)
BLACK  = (0, 0, 0)
RED    = (255, 60,  60)
GREEN  = (50,  255, 120)
BLUE   = (60,  130, 255)
YELLOW = (255, 240, 60)
PURPLE = (190,  60, 255)
ORANGE = (255, 150, 50)
CYAN   = (50,  240, 255)
GRAY   = (140, 140, 155)
DARK_BG       = (8,   8,  18)
GRID_COLOR    = (20,  20,  35)
PANEL_COLOR   = (18,  18,  30)
PANEL_BORDER  = (55,  55,  90)

BULLET_COLORS = [RED, GREEN, BLUE, YELLOW, PURPLE, ORANGE, CYAN,
                 (255, 80, 180), (80, 255, 180)]

# Pattern constants
CROSS_SHOT_COUNT   = 4
RING_SHOT_COUNT    = 14
RANDOM_SPREAD_COUNT = 9
BOUNCE_SHOT_COUNT  = 6

# ── Fonts (prefer a clean system font) ───────────────────────────────────────
def _load_font(size):
    for name in ["Segoe UI", "Arial", "Helvetica", None]:
        try:
            return pygame.font.SysFont(name, size)
        except Exception:
            pass
    return pygame.font.Font(None, size)

FONT        = _load_font(20)
TITLE_FONT  = _load_font(28)
SCORE_FONT  = _load_font(40)
BIG_FONT    = _load_font(56)
SMALL_FONT  = _load_font(16)

# ── Game state ────────────────────────────────────────────────────────────────
hit_count            = 0
score                = 0.0
highest_score        = 0.0
start_time           = time.time()
spawn_timer          = 0
current_spawn_rate   = PROJECTILE_SPAWN_RATE
wave_count           = 0
base_follow_time     = 1.0
current_follow_time  = base_follow_time
follow_increase_rate = 1.06
bullet_follow_on     = False
huge_next_spawn      = start_time + HUGE_SPAWN_INTERVAL
pattern_timer        = 0
game_over            = False

# Screen shake
shake_frames  = 0
shake_strength = 0

# Starfield
stars = [(random.randint(0, WIDTH), random.randint(0, HEIGHT),
          random.uniform(0.3, 1.5)) for _ in range(120)]

patterns       = ["normal", "circle", "spiral", "shotgun", "cross",
                  "ring", "random_spread", "bounce"]
current_pattern = "normal"


def pattern_duration_for(name):
    if name == "normal":
        return random.randint(600, 900)
    return random.randint(180, 360)


pattern_duration = pattern_duration_for(current_pattern)

# Player
player_x = WIDTH  // 2
player_y = HEIGHT // 2
player_invincible = 0   # invincibility frames after being hit

keys_pressed = {
    pygame.K_LEFT: False, pygame.K_RIGHT: False,
    pygame.K_UP:   False, pygame.K_DOWN:  False,
    pygame.K_a:    False, pygame.K_d:     False,
    pygame.K_w:    False, pygame.K_s:     False,
}

# UI button rects
BUTTON_RECT       = pygame.Rect(WIDTH - 105, 15, 90, 32)
FOLLOW_TOGGLE_RECT = pygame.Rect(WIDTH - 105, 52, 90, 32)


# ── Helper: draw a glowing circle ────────────────────────────────────────────
def draw_glow(surface, color, pos, radius, layers=4, alpha_step=35):
    x, y = int(pos[0]), int(pos[1])
    for i in range(layers, 0, -1):
        r   = radius + i * 4
        dim = max(r * 2, 1)
        s   = pygame.Surface((dim, dim), pygame.SRCALPHA)
        alpha = alpha_step * (layers - i + 1)
        pygame.draw.circle(s, (*color[:3], min(alpha, 200)), (r, r), r)
        surface.blit(s, (x - r, y - r), special_flags=pygame.BLEND_RGBA_ADD)


def draw_circle_alpha(surface, color, pos, radius, alpha=255):
    """Draw a filled circle with per-pixel alpha."""
    r = max(int(radius), 1)
    s = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
    pygame.draw.circle(s, (*color[:3], alpha), (r, r), r)
    surface.blit(s, (int(pos[0]) - r, int(pos[1]) - r))


# ── Projectile ────────────────────────────────────────────────────────────────
class Projectile:
    def __init__(self, target_x, target_y, follow_duration, follow_enabled,
                 spawn_pos=None, is_huge=False, split_delay=HUGE_SPLIT_DELAY,
                 pattern="normal", angle_offset=0):
        self.is_huge       = is_huge
        self.pattern       = pattern
        self.angle_offset  = angle_offset
        self.pattern_timer = 0
        self.dead          = False  # flag set when huge bullet has split

        # Spawn position
        if spawn_pos is not None:
            self.x, self.y = float(spawn_pos[0]), float(spawn_pos[1])
        else:
            edge = random.choice(["top", "bottom", "left", "right"])
            if edge == "top":
                self.x = float(random.randint(0, WIDTH));  self.y = float(-PROJECTILE_RADIUS)
            elif edge == "bottom":
                self.x = float(random.randint(0, WIDTH));  self.y = float(HEIGHT + PROJECTILE_RADIUS)
            elif edge == "left":
                self.x = float(-PROJECTILE_RADIUS);        self.y = float(random.randint(0, HEIGHT))
            else:
                self.x = float(WIDTH + PROJECTILE_RADIUS); self.y = float(random.randint(0, HEIGHT))

        self.color = random.choice(BULLET_COLORS) if not is_huge else (255, 220, 60)

        # Speed
        if pattern == "shotgun":
            self.speed = random.uniform(BASE_PROJECTILE_SPEED * 0.9, BASE_PROJECTILE_SPEED * 1.3)
        elif pattern == "spiral":
            self.speed = BASE_PROJECTILE_SPEED * 0.7
        else:
            self.speed = random.uniform(BASE_PROJECTILE_SPEED * 0.85, BASE_PROJECTILE_SPEED * 1.25)

        if is_huge:
            self.speed      = max(1.0, BASE_PROJECTILE_SPEED * 0.6)
            self.radius     = 18
            self.split_timer = int(split_delay * 60)
        else:
            self.radius     = PROJECTILE_RADIUS if pattern != "shotgun" else PROJECTILE_RADIUS - 1
            self.split_timer = -1   # -1 means "already split / not applicable"

        self.follow_enabled = follow_enabled
        if follow_enabled:
            self.follow_timer    = int(follow_duration * 60)
            self.follow_duration = follow_duration
        else:
            self.follow_timer    = 0
            self.follow_duration = 0

        self.target_x = target_x
        self.target_y = target_y

        # Lifetime
        self.spawn_time = time.time()
        if is_huge:
            self.lifetime = BULLET_LIFETIME * 1.5
        elif pattern in ["spiral", "circle"]:
            self.lifetime = BULLET_LIFETIME * 1.2
        elif pattern == "bounce":
            self.lifetime = BULLET_LIFETIME * 2.0
        else:
            self.lifetime = BULLET_LIFETIME

        self.init_pattern_velocity()

        # Trail
        self.trail            = []
        self.max_trail_length = 10
        self.fly_away         = False
        self.bounce_count     = 3  # safe default

    # ── Initialise velocity based on pattern ──────────────────────────────────
    def init_pattern_velocity(self):
        dx = self.target_x - self.x
        dy = self.target_y - self.y
        distance = math.hypot(dx, dy)
        base_angle = math.atan2(dy, dx) if distance > 0 else random.uniform(0, 2 * math.pi)

        if self.pattern == "circle":
            self.angle            = base_angle + self.angle_offset
            self.vx               = math.cos(self.angle) * self.speed
            self.vy               = math.sin(self.angle) * self.speed
            self.angular_velocity = 0.05

        elif self.pattern == "spiral":
            self.angle            = base_angle
            self.vx               = math.cos(self.angle) * self.speed
            self.vy               = math.sin(self.angle) * self.speed
            self.angular_velocity = 0.08
            self.spiral_radius    = 0

        elif self.pattern == "shotgun":
            spread_angle = base_angle + random.uniform(-0.5, 0.5)
            self.vx = math.cos(spread_angle) * self.speed
            self.vy = math.sin(spread_angle) * self.speed

        elif self.pattern == "cross":
            directions = [0, math.pi / 2, math.pi, 3 * math.pi / 2]
            dir_angle = directions[int(self.angle_offset) % 4]
            self.vx = math.cos(dir_angle) * self.speed
            self.vy = math.sin(dir_angle) * self.speed

        elif self.pattern == "ring":
            ring_angle = self.angle_offset
            self.vx            = math.cos(ring_angle) * self.speed
            self.vy            = math.sin(ring_angle) * self.speed
            self.ring_center_x = self.target_x
            self.ring_center_y = self.target_y
            self.ring_radius   = 100

        elif self.pattern == "random_spread":
            spread_angle = base_angle + random.uniform(-0.8, 0.8)
            self.vx = math.cos(spread_angle) * self.speed * random.uniform(0.9, 1.4)
            self.vy = math.sin(spread_angle) * self.speed * random.uniform(0.9, 1.4)

        elif self.pattern == "bounce":
            angle    = base_angle + random.uniform(-0.3, 0.3)
            self.vx  = math.cos(angle) * self.speed
            self.vy  = math.sin(angle) * self.speed
            self.bounce_count = 3

        else:  # normal
            if distance > 0:
                self.vx = (dx / distance) * self.speed
                self.vy = (dy / distance) * self.speed
            else:
                angle   = random.uniform(0, 2 * math.pi)
                self.vx = math.cos(angle) * self.speed
                self.vy = math.sin(angle) * self.speed

    # ── Per-frame movement ────────────────────────────────────────────────────
    def move(self, target_x, target_y):
        if self.dead:
            return []

        # Trail
        self.trail.append((self.x, self.y))
        if len(self.trail) > self.max_trail_length:
            self.trail.pop(0)

        self.pattern_timer += 1

        # Fly-away after lifetime
        time_alive = time.time() - self.spawn_time
        if time_alive > self.lifetime and not self.fly_away:
            self.fly_away        = True
            angle                = random.uniform(0, 2 * math.pi)
            speed_factor         = random.uniform(1.2, 2.0)
            self.vx              = math.cos(angle) * self.speed * speed_factor
            self.vy              = math.sin(angle) * self.speed * speed_factor
            self.follow_enabled  = False
            self.follow_timer    = 0

        # Pattern movement
        if self.pattern == "circle" and not self.fly_away:
            self.angle += self.angular_velocity
            self.vx = math.cos(self.angle) * self.speed
            self.vy = math.sin(self.angle) * self.speed

        elif self.pattern == "spiral" and not self.fly_away:
            self.spiral_radius += 0.6
            self.angle         += self.angular_velocity
            if self.follow_enabled and self.follow_timer > 0:
                dx = target_x - self.x
                dy = target_y - self.y
                dist = math.hypot(dx, dy)
                if dist > 0:
                    self.vx = (dx / dist) * self.speed * 0.7 + math.cos(self.angle) * 2
                    self.vy = (dy / dist) * self.speed * 0.7 + math.sin(self.angle) * 2
                self.follow_timer -= 1

        elif self.pattern == "ring" and not self.fly_away:
            angle   = self.pattern_timer * 0.05 + self.angle_offset
            self.x  = self.ring_center_x + math.cos(angle) * self.ring_radius
            self.y  = self.ring_center_y + math.sin(angle) * self.ring_radius
            return []  # position set directly, skip translation below

        elif self.pattern == "bounce":
            self.x += self.vx
            self.y += self.vy

            bounced = False
            if self.x < 0:
                self.x = 0;     self.vx = abs(self.vx);  bounced = True
            elif self.x > WIDTH:
                self.x = WIDTH; self.vx = -abs(self.vx); bounced = True
            if self.y < 0:
                self.y = 0;     self.vy = abs(self.vy);  bounced = True
            elif self.y > HEIGHT:
                self.y = HEIGHT; self.vy = -abs(self.vy); bounced = True

            if bounced:
                self.bounce_count -= 1
                if self.bounce_count <= 0:
                    self.lifetime = min(self.lifetime, time_alive + 0.5)
            return []

        # Following (normal / cross / random_spread)
        if self.follow_enabled and self.follow_timer > 0 and self.pattern in ["normal", "cross", "random_spread"]:
            self.update_direction(target_x, target_y)
            self.follow_timer -= 1

        # Huge-bullet split — fires ONCE then marks self as dead
        spawned = []
        if self.is_huge and self.split_timer >= 0:
            self.split_timer -= 1
            if self.split_timer <= 0:
                for i in range(12):
                    angle   = (2 * math.pi / 12) * i
                    new_proj = Projectile(target_x, target_y, 0, False,
                                         spawn_pos=(self.x, self.y),
                                         pattern="circle", angle_offset=angle)
                    new_proj.color = (255, 220, 60)
                    spawned.append(new_proj)
                self.dead        = True
                self.split_timer = -1   # never fires again

        # Translate (only for non-bounce / non-ring)
        if self.pattern not in ("bounce", "ring"):
            self.x += self.vx
            self.y += self.vy

        return spawned

    def update_direction(self, target_x, target_y):
        dx   = target_x - self.x
        dy   = target_y - self.y
        dist = math.hypot(dx, dy)
        if dist > 0:
            self.vx = (dx / dist) * self.speed
            self.vy = (dy / dist) * self.speed

    def is_off_screen(self):
        margin = max(200, self.radius + 60)
        return (self.x < -margin or self.x > WIDTH  + margin or
                self.y < -margin or self.y > HEIGHT + margin)

    # ── Draw ──────────────────────────────────────────────────────────────────
    def draw(self, surf):
        col = self.color
        if self.fly_away:
            col = tuple(max(0, int(c * 0.6)) for c in col[:3])

        # Trail
        n = len(self.trail)
        for i, (tx, ty) in enumerate(self.trail):
            frac      = (i + 1) / max(n, 1)
            t_alpha   = int(180 * frac)
            t_radius  = max(int(self.radius * 0.6 * frac), 1)
            draw_circle_alpha(surf, col, (tx, ty), t_radius, t_alpha)

        # Glow
        if not self.fly_away:
            draw_glow(surf, col, (self.x, self.y), self.radius,
                      layers=3, alpha_step=25 if not self.is_huge else 40)

        # Core
        draw_circle_alpha(surf, col, (self.x, self.y), self.radius)

        # Huge ring
        if self.is_huge and not self.dead:
            pygame.draw.circle(surf, (255, 255, 180),
                               (int(self.x), int(self.y)), int(self.radius), 2)

        # Pattern border
        if not self.fly_away and self.pattern != "normal" and not self.is_huge:
            pcol = {
                "circle":        CYAN,
                "spiral":        PURPLE,
                "shotgun":       ORANGE,
                "cross":         (255, 100, 100),
                "ring":          (100, 255, 100),
                "random_spread": (100, 100, 255),
                "bounce":        (255, 200, 50),
            }.get(self.pattern, WHITE)
            pygame.draw.circle(surf, pcol, (int(self.x), int(self.y)),
                               int(self.radius) + 2, 1)

        # Follow ring
        if (not self.fly_away and self.follow_enabled
                and self.follow_timer > 0 and self.pattern == "normal"):
            pygame.draw.circle(surf, WHITE, (int(self.x), int(self.y)),
                               int(self.radius) + 4, 1)

    def collides_with_player(self, px, py):
        return math.hypot(self.x - px, self.y - py) <= self.radius + PLAYER_RADIUS


# ── Particle ──────────────────────────────────────────────────────────────────
class Particle:
    def __init__(self, x, y, color=None):
        self.x     = float(x)
        self.y     = float(y)
        angle      = random.uniform(0, 2 * math.pi)
        speed      = random.uniform(1.5, 5.0)
        self.vx    = math.cos(angle) * speed
        self.vy    = math.sin(angle) * speed
        self.life  = random.randint(18, 30)
        self.max_life = self.life
        self.color = color if color else random.choice([RED, ORANGE, YELLOW, (255, 200, 100)])
        self.size  = random.uniform(2.5, 5.0)

    def update(self):
        self.x  += self.vx
        self.y  += self.vy
        self.vx *= 0.88
        self.vy *= 0.88
        self.life -= 1

    def draw(self, surf):
        alpha = int(255 * (self.life / self.max_life))
        if alpha > 0:
            draw_circle_alpha(surf, self.color, (self.x, self.y), self.size * (self.life / self.max_life), alpha)


particles  = []
projectiles = []


# ── Reset helper ──────────────────────────────────────────────────────────────
def reset_game():
    global projectiles, particles, hit_count, score, start_time
    global current_spawn_rate, spawn_timer, wave_count, current_follow_time
    global player_x, player_y, huge_next_spawn, pattern_timer
    global current_pattern, pattern_duration, game_over, player_invincible
    projectiles          = []
    particles            = []
    hit_count            = 0
    score                = 0.0
    start_time           = time.time()
    current_spawn_rate   = PROJECTILE_SPAWN_RATE
    spawn_timer          = 0
    wave_count           = 0
    current_follow_time  = base_follow_time
    player_x             = WIDTH  // 2
    player_y             = HEIGHT // 2
    huge_next_spawn      = time.time() + HUGE_SPAWN_INTERVAL
    pattern_timer        = 0
    current_pattern      = "normal"
    pattern_duration     = pattern_duration_for(current_pattern)
    game_over            = False
    player_invincible    = 0


# ── Helpers: panel, button ────────────────────────────────────────────────────
def draw_panel(surf, rect, alpha=200):
    s = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
    s.fill((*PANEL_COLOR, alpha))
    surf.blit(s, rect.topleft)
    pygame.draw.rect(surf, PANEL_BORDER, rect, width=1, border_radius=getattr(rect, 'border_radius', 10))


def draw_button(surf, rect, text, base_col, hover_col, border_col, mx, my):
    hov = rect.collidepoint(mx, my)
    col = hover_col if hov else base_col
    s   = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
    s.fill((*col, 220))
    surf.blit(s, rect.topleft)
    pygame.draw.rect(surf, border_col, rect, width=1, border_radius=6)
    t = SMALL_FONT.render(text, True, WHITE)
    surf.blit(t, (rect.centerx - t.get_width() // 2,
                  rect.centery - t.get_height() // 2))


# ── Draw heart player ─────────────────────────────────────────────────────────
def draw_player(surf, px, py, invincible_frames):
    # Pulsing glow
    pulse = 0.5 + 0.5 * math.sin(time.time() * 6)
    glow_r = PLAYER_RADIUS + 4 + int(pulse * 6)
    col    = (255, 80, 80)
    if invincible_frames > 0 and (invincible_frames // 4) % 2 == 0:
        col = (255, 220, 220)  # flash white when invincible

    draw_glow(surf, col, (px, py), glow_r, layers=3, alpha_step=30)

    # Heart polygon
    heart_pts = []
    for deg in range(0, 360, 8):
        rad = math.radians(deg)
        x   = 11 * (math.sin(rad) ** 3)
        y   = -(9 * math.cos(rad) - 3.5 * math.cos(2*rad)
                - 2 * math.cos(3*rad) - math.cos(4*rad))
        heart_pts.append((px + x, py + y))

    if len(heart_pts) > 2:
        pygame.draw.polygon(surf, col, heart_pts)
        # Highlight
        highlight = [(x, y - 1) for x, y in heart_pts]
        pygame.draw.polygon(surf, (255, 160, 160), highlight, 1)


# ── Pattern colour lookup ─────────────────────────────────────────────────────
PATTERN_COLORS = {
    "normal":        WHITE,
    "circle":        CYAN,
    "spiral":        PURPLE,
    "shotgun":       ORANGE,
    "cross":         (255, 100, 100),
    "ring":          (100, 255, 100),
    "random_spread": (100, 100, 255),
    "bounce":        (255, 200, 50),
}

# ── Pattern flash ─────────────────────────────────────────────────────────────
pattern_flash_timer = 0   # frames of flash remaining


# ══════════════════════════════════════════════════════════════════════════════
#  MAIN LOOP
# ══════════════════════════════════════════════════════════════════════════════
running = True
while running:
    dt          = clock.tick(60)
    current_time = time.time()

    # ── Events ────────────────────────────────────────────────────────────────
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN:
            if event.key in keys_pressed:
                keys_pressed[event.key] = True
            elif event.key == pygame.K_t:
                bullet_follow_on = not bullet_follow_on
            elif event.key == pygame.K_r:
                reset_game()

        elif event.type == pygame.KEYUP:
            if event.key in keys_pressed:
                keys_pressed[event.key] = False

        if event.type == pygame.MOUSEBUTTONDOWN:
            mx, my = event.pos
            if BUTTON_RECT.collidepoint(mx, my):
                reset_game()
            elif FOLLOW_TOGGLE_RECT.collidepoint(mx, my):
                bullet_follow_on = not bullet_follow_on

    # ── Player movement ───────────────────────────────────────────────────────
    if not game_over:
        mdx = mdy = 0
        if keys_pressed[pygame.K_LEFT]  or keys_pressed[pygame.K_a]: mdx -= PLAYER_SPEED
        if keys_pressed[pygame.K_RIGHT] or keys_pressed[pygame.K_d]: mdx += PLAYER_SPEED
        if keys_pressed[pygame.K_UP]    or keys_pressed[pygame.K_w]: mdy -= PLAYER_SPEED
        if keys_pressed[pygame.K_DOWN]  or keys_pressed[pygame.K_s]: mdy += PLAYER_SPEED

        if mdx != 0 and mdy != 0:
            mdx *= 0.7071
            mdy *= 0.7071

        player_x = max(PLAYER_RADIUS, min(WIDTH  - PLAYER_RADIUS, player_x + mdx))
        player_y = max(PLAYER_RADIUS, min(HEIGHT - PLAYER_RADIUS, player_y + mdy))

        if player_invincible > 0:
            player_invincible -= 1

    # ── Screen shake offset ───────────────────────────────────────────────────
    ox = oy = 0
    if shake_frames > 0:
        ox = random.randint(-shake_strength, shake_strength)
        oy = random.randint(-shake_strength, shake_strength)
        shake_frames  -= 1

    # ── Draw Background ───────────────────────────────────────────────────────
    screen.fill(DARK_BG)

    # Scrolling star-field
    for i, (sx, sy, sbright) in enumerate(stars):
        stars[i] = (sx, (sy + sbright * 0.4) % HEIGHT, sbright)
        col_val   = int(sbright * 100)
        pygame.draw.circle(screen, (col_val, col_val, col_val + 40),
                           (int(sx + ox), int(sy + oy)), 1)

    # Subtle grid
    for gx in range(0, WIDTH, 40):
        pygame.draw.line(screen, GRID_COLOR, (gx + ox, oy), (gx + ox, HEIGHT + oy))
    for gy in range(0, HEIGHT, 40):
        pygame.draw.line(screen, GRID_COLOR, (ox, gy + oy), (WIDTH + ox, gy + oy))

    # ── Pattern switch ────────────────────────────────────────────────────────
    if not game_over:
        pattern_timer += 1
        if pattern_timer >= pattern_duration:
            pattern_timer    = 0
            old_pattern      = current_pattern
            current_pattern  = random.choice(patterns)
            pattern_duration = pattern_duration_for(current_pattern)
            if current_pattern != old_pattern:
                pattern_flash_timer = 60   # 1-second flash

    if pattern_flash_timer > 0:
        pattern_flash_timer -= 1
        frac  = pattern_flash_timer / 60
        pcol  = PATTERN_COLORS.get(current_pattern, WHITE)
        flash = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        flash.fill((*pcol, int(40 * frac)))
        screen.blit(flash, (0, 0))

    # ── Spawn projectiles ─────────────────────────────────────────────────────
    if not game_over:
        spawn_timer += 1

        # Huge bullet
        now = time.time()
        if now >= huge_next_spawn:
            huge_next_spawn += HUGE_SPAWN_INTERVAL
            projectiles.append(Projectile(player_x, player_y, 0, False,
                                          is_huge=True, split_delay=HUGE_SPLIT_DELAY))

        # Regular waves
        if spawn_timer >= current_spawn_rate and len(projectiles) < MAX_PROJECTILES:
            wave_count   += 1
            spawn_count   = min(1 + wave_count // 5, 6)

            for _ in range(spawn_count):
                if current_pattern == "circle":
                    for j in range(10):
                        angle = (2 * math.pi / 10) * j
                        projectiles.append(Projectile(player_x, player_y, current_follow_time,
                                                      bullet_follow_on, pattern="circle", angle_offset=angle))
                elif current_pattern == "spiral":
                    for j in range(8):
                        projectiles.append(Projectile(player_x, player_y, current_follow_time,
                                                      bullet_follow_on, pattern="spiral", angle_offset=j * 0.6))
                elif current_pattern == "shotgun":
                    for j in range(7):
                        projectiles.append(Projectile(player_x, player_y, 0.6,
                                                      bullet_follow_on, pattern="shotgun"))
                elif current_pattern == "cross":
                    for j in range(CROSS_SHOT_COUNT * 2):
                        projectiles.append(Projectile(player_x, player_y, current_follow_time * 0.6,
                                                      bullet_follow_on, pattern="cross", angle_offset=j))
                elif current_pattern == "ring":
                    for j in range(RING_SHOT_COUNT):
                        angle   = (2 * math.pi / RING_SHOT_COUNT) * j
                        spawn_x = player_x + math.cos(angle) * 150
                        spawn_y = player_y + math.sin(angle) * 150
                        proj = Projectile(player_x, player_y, 0, False,
                                          spawn_pos=(spawn_x, spawn_y),
                                          pattern="ring", angle_offset=angle)
                        proj.ring_center_x = player_x
                        proj.ring_center_y = player_y
                        projectiles.append(proj)
                elif current_pattern == "random_spread":
                    for j in range(RANDOM_SPREAD_COUNT):
                        projectiles.append(Projectile(player_x, player_y, current_follow_time * 0.8,
                                                      bullet_follow_on, pattern="random_spread"))
                elif current_pattern == "bounce":
                    for j in range(BOUNCE_SHOT_COUNT):
                        projectiles.append(Projectile(player_x, player_y, 0, False, pattern="bounce"))
                else:
                    for j in range(4 + wave_count // 8):
                        tx = player_x + random.randint(-40, 40)
                        ty = player_y + random.randint(-40, 40)
                        projectiles.append(Projectile(tx, ty, current_follow_time, bullet_follow_on))

            spawn_timer         = 0
            current_spawn_rate  = max(int(current_spawn_rate * SPAWN_INCREASE_RATE), MIN_SPAWN_RATE)

            if bullet_follow_on and wave_count % 5 == 0:
                current_follow_time *= follow_increase_rate

    # ── Update & draw projectiles ─────────────────────────────────────────────
    to_remove    = []
    hit_this_frame = False
    new_projs    = []

    for proj in projectiles:
        # Apply lifetime fly-away (also handled inside move, but keep consistent)
        if not proj.dead:
            time_alive = current_time - proj.spawn_time
            if time_alive > proj.lifetime and not proj.fly_away:
                proj.fly_away        = True
                angle                = random.uniform(0, 2 * math.pi)
                factor               = random.uniform(1.2, 2.0)
                proj.vx              = math.cos(angle) * proj.speed * factor
                proj.vy              = math.sin(angle) * proj.speed * factor
                proj.follow_enabled  = False
                proj.follow_timer    = 0

        spawned = proj.move(player_x, player_y)
        proj.draw(screen)

        if spawned:
            new_projs.extend(spawned)

        # Mark for removal
        if proj.dead or proj.is_off_screen():
            to_remove.append(proj)
            continue

        # Collision (only when not invincible and not flying away)
        if (not game_over and not hit_this_frame
                and not proj.fly_away and player_invincible == 0
                and proj.collides_with_player(player_x, player_y)):
            hit_count += 1
            score     -= 5
            if score < 0:
                score = 0.0
            hit_this_frame   = True
            player_invincible = 60   # 1 second grace period

            # Particles
            for _ in range(14):
                particles.append(Particle(player_x, player_y))

            # Screen shake
            shake_frames  = 18
            shake_strength = 7

            # Hit flash
            hit_flash = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            hit_flash.fill((255, 40, 40, 55))
            screen.blit(hit_flash, (0, 0))

            to_remove.append(proj)

            if score <= 0:
                game_over = True

    # Apply removals
    remove_set = set(id(p) for p in to_remove)
    projectiles = [p for p in projectiles if id(p) not in remove_set]
    projectiles.extend(new_projs)

    # ── Particles ─────────────────────────────────────────────────────────────
    for particle in particles[:]:
        particle.update()
        if particle.life <= 0:
            particles.remove(particle)
        else:
            particle.draw(screen)

    # ── Player ────────────────────────────────────────────────────────────────
    if not game_over:
        draw_player(screen, player_x + ox, player_y + oy, player_invincible)

    # ── Score update ──────────────────────────────────────────────────────────
    if not game_over and not hit_this_frame:
        score += 0.1
    if score > highest_score:
        highest_score = score

    # ── UI ────────────────────────────────────────────────────────────────────
    mx, my = pygame.mouse.get_pos()
    elapsed = current_time - start_time

    # Stats panel
    stats_rect = pygame.Rect(10, 10, 200, 155)
    s = pygame.Surface((stats_rect.width, stats_rect.height), pygame.SRCALPHA)
    s.fill((*PANEL_COLOR, 210))
    screen.blit(s, stats_rect.topleft)
    pygame.draw.rect(screen, PANEL_BORDER, stats_rect, width=1, border_radius=10)

    def ui_text(text, color, y_off):
        t = FONT.render(text, True, color)
        screen.blit(t, (20, stats_rect.y + y_off))

    ui_text(f"Time:    {elapsed:.1f}s",       GREEN,  14)
    ui_text(f"Hits:    {hit_count}",            RED,    34)
    ui_text(f"Score:   {int(score)}",           YELLOW, 54)
    ui_text(f"Best:    {int(highest_score)}",   ORANGE, 74)
    ui_text(f"Bullets: {len(projectiles)}",     BLUE,   94)

    pcol = PATTERN_COLORS.get(current_pattern, WHITE)
    pt   = FONT.render(f"Pattern: {current_pattern.upper()}", True, pcol)
    screen.blit(pt, (20, stats_rect.y + 114))

    # Follow status
    fcol = GREEN if bullet_follow_on else GRAY
    ft   = FONT.render(f"Follow: {'ON' if bullet_follow_on else 'OFF'}", True, fcol)
    screen.blit(ft, (WIDTH - 220, 20))

    # Buttons
    draw_button(screen, BUTTON_RECT, "RESET [R]",
                (70, 30, 30), (100, 45, 45), (140, 60, 60), mx, my)
    tog_base  = (30, 70, 30) if bullet_follow_on else (30, 30, 70)
    tog_hover = (50, 100, 50) if bullet_follow_on else (50, 50, 100)
    tog_bord  = (80, 160, 80) if bullet_follow_on else (80, 80, 160)
    draw_button(screen, FOLLOW_TOGGLE_RECT,
                f"Follow [T]: {'ON' if bullet_follow_on else 'OFF'}",
                tog_base, tog_hover, tog_bord, mx, my)

    # Title
    title     = TITLE_FONT.render("BULLET HELL DODGE", True, YELLOW)
    shadow    = TITLE_FONT.render("BULLET HELL DODGE", True, (80, 60, 0))
    tx        = WIDTH // 2 - title.get_width() // 2
    screen.blit(shadow, (tx + 2, 12))
    screen.blit(title,  (tx, 10))

    # Live score at bottom
    if score > 0:
        ls = SCORE_FONT.render(f"{int(score)}", True, YELLOW)
        screen.blit(ls, (WIDTH // 2 - ls.get_width() // 2, HEIGHT - 55))

    # FPS
    fps     = int(clock.get_fps())
    fps_col = GREEN if fps >= 55 else (YELLOW if fps >= 30 else RED)
    fps_t   = SMALL_FONT.render(f"FPS: {fps}", True, fps_col)
    screen.blit(fps_t, (WIDTH - 65, HEIGHT - 22))

    # ── Game Over overlay ─────────────────────────────────────────────────────
    if game_over:
        ov = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 160))
        screen.blit(ov, (0, 0))

        go_text = BIG_FONT.render("GAME OVER", True, RED)
        go_shadow = BIG_FONT.render("GAME OVER", True, (100, 0, 0))
        gx = WIDTH // 2 - go_text.get_width() // 2
        screen.blit(go_shadow, (gx + 3, HEIGHT // 2 - 58))
        screen.blit(go_text,   (gx,     HEIGHT // 2 - 60))

        hs = TITLE_FONT.render(f"Best Score: {int(highest_score)}", True, ORANGE)
        screen.blit(hs, (WIDTH // 2 - hs.get_width() // 2, HEIGHT // 2))

        rtext = FONT.render("Press  R  or click  RESET  to play again", True, GRAY)
        screen.blit(rtext, (WIDTH // 2 - rtext.get_width() // 2, HEIGHT // 2 + 40))

    pygame.display.flip()

pygame.quit()
sys.exit()

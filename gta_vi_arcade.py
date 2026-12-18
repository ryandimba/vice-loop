import math
import random
import pygame

WIDTH, HEIGHT = 1280, 800
WORLD_W, WORLD_H = 3000, 2200
FPS = 60

# Palette
OCEAN_DEEP = (14, 72, 122)
OCEAN_SHORE = (42, 162, 198)
SAND = (224, 194, 134)
ASPHALT = (36, 39, 50)
SIDEWALK = (92, 95, 112)
CROSSWALK = (218, 222, 232)
NEON_PINK = (255, 72, 178)
NEON_CYAN = (64, 235, 255)
SUNSET_ORANGE = (255, 132, 72)
PURPLE = (182, 92, 255)
GOLD = (255, 214, 76)
WHITE = (245, 247, 252)
RED = (245, 65, 85)
BLUE_LIGHT = (70, 145, 255)
FUEL_GREEN = (68, 224, 132)
PALM_GREEN = (42, 146, 84)

TIME_MODES = [
    ("SUNSET", (255, 120, 70), 40),
    ("NIGHT", (24, 34, 88), 120),
    ("DAWN", (140, 175, 235), 22),
]

OUTFITS = {
    "LUCIA": [(255, 86, 138), (64, 235, 255), (255, 214, 76), (182, 92, 255)],
    "JASON": [(44, 136, 152), (245, 65, 85), (68, 224, 132), (255, 132, 72)],
}


def clamp(val, lo, hi):
    return max(lo, min(hi, val))


def angle_diff(a, b):
    return (b - a + math.pi) % (2 * math.pi) - math.pi


def resolve_circle_rect(cx, cy, radius, rect):
    closest_x = clamp(cx, rect.left, rect.right)
    closest_y = clamp(cy, rect.top, rect.bottom)
    dx = cx - closest_x
    dy = cy - closest_y
    dist_sq = dx * dx + dy * dy

    if dist_sq >= radius * radius:
        return cx, cy, False, 0.0, 0.0

    dist = math.sqrt(dist_sq)
    if dist > 1e-5:
        nx, ny = dx / dist, dy / dist
        overlap = radius - dist
        return cx + nx * overlap, cy + ny * overlap, True, nx, ny

    left_pen = abs(cx - rect.left)
    right_pen = abs(rect.right - cx)
    top_pen = abs(cy - rect.top)
    bottom_pen = abs(rect.bottom - cy)
    m = min(left_pen, right_pen, top_pen, bottom_pen)
    if m == left_pen:
        return rect.left - radius, cy, True, -1.0, 0.0
    if m == right_pen:
        return rect.right + radius, cy, True, 1.0, 0.0
    if m == top_pen:
        return cx, rect.top - radius, True, 0.0, -1.0
    return cx, rect.bottom + radius, True, 0.0, 1.0


class Building:
    def __init__(self, rect, wall_color, roof_color, neon, label, height=34):
        self.rect = rect
        self.wall_color = wall_color
        self.roof_color = roof_color
        self.neon = neon
        self.label = label
        self.height = height

    def draw_shadow_and_wall(self, surf, cam_x, cam_y, night_alpha):
        r = self.rect.move(-cam_x, -cam_y)
        if not r.inflate(140, 140).colliderect(surf.get_rect()):
            return
        pygame.draw.rect(surf, SIDEWALK, r.inflate(22, 22), border_radius=8)
        pygame.draw.rect(surf, (10, 12, 18), pygame.Rect(r.x + 12, r.y + 14, r.w, r.h), border_radius=6)
        wall = pygame.Rect(r.x, r.y + r.h - self.height, r.w, self.height)
        pygame.draw.rect(surf, self.wall_color, wall, border_bottom_left_radius=6, border_bottom_right_radius=6)
        win_col = GOLD if night_alpha > 70 else (180, 215, 235)
        for wx in range(r.x + 14, r.right - 18, 28):
            pygame.draw.rect(surf, win_col, (wx, wall.y + 9, 14, 12), border_radius=2)

    def draw_roof(self, surf, cam_x, cam_y, font):
        r = self.rect.move(-cam_x, -cam_y)
        if not r.inflate(140, 140).colliderect(surf.get_rect()):
            return
        roof = pygame.Rect(r.x, r.y - 10, r.w, r.h - 8)
        pygame.draw.rect(surf, self.roof_color, roof, border_radius=6)
        pygame.draw.rect(surf, self.neon, roof, 2, border_radius=6)
        lbl = font.render(self.label, True, WHITE)
        surf.blit(lbl, (roof.centerx - lbl.get_width() // 2, roof.centery - lbl.get_height() // 2))


def draw_portrait(surf, x, y, name, wanted, in_car, hp, outfit_col, tick):
    card = pygame.Rect(x, y, 124, 146)
    pygame.draw.rect(surf, (14, 16, 28), card, border_radius=12)
    border = NEON_PINK if name == "LUCIA" else NEON_CYAN
    if wanted >= 1 and (tick // 10) % 2 == 0:
        border = RED
    pygame.draw.rect(surf, border, card, 2, border_radius=12)

    cx, cy = x + 62, y + 60
    pygame.draw.circle(surf, (44, 32, 66) if name == "LUCIA" else (24, 46, 68), (cx, cy), 44)

    if name == "LUCIA":
        pygame.draw.ellipse(surf, (36, 20, 16), (cx - 32, cy - 30, 64, 72))
        pygame.draw.rect(surf, (214, 158, 120), (cx - 9, cy + 22, 18, 18))
        pygame.draw.ellipse(surf, outfit_col, (cx - 36, cy + 36, 72, 36))
        pygame.draw.ellipse(surf, (226, 170, 128), (cx - 24, cy - 25, 48, 52))
        pygame.draw.arc(surf, (36, 20, 16), (cx - 30, cy - 30, 60, 44), 0.2, math.pi - 0.2, 11)
        pygame.draw.circle(surf, GOLD, (cx - 25, cy + 7), 5, 2)
        pygame.draw.circle(surf, GOLD, (cx + 25, cy + 7), 5, 2)
        tilt = 3 if (wanted >= 1 or hp < 50) else 0
        pygame.draw.line(surf, (34, 18, 14), (cx - 15, cy - 7 - tilt), (cx - 5, cy - 8 + tilt), 2)
        pygame.draw.line(surf, (34, 18, 14), (cx + 5, cy - 8 + tilt), (cx + 15, cy - 7 - tilt), 2)
        for ex in (cx - 9, cx + 9):
            pygame.draw.ellipse(surf, WHITE, (ex - 6, cy - 4, 12, 7))
            pygame.draw.circle(surf, (58, 36, 24), (ex, cy), 3)
        pygame.draw.line(surf, (182, 128, 94), (cx, cy + 2), (cx - 2, cy + 10), 2)
        if wanted >= 2 or hp < 40:
            pygame.draw.arc(surf, (180, 60, 74), (cx - 9, cy + 13, 18, 10), 0.1, math.pi - 0.1, 2)
        else:
            pygame.draw.arc(surf, (205, 72, 96), (cx - 9, cy + 12, 18, 9), math.pi + 0.15, math.tau - 0.15, 2)
    else:
        pygame.draw.rect(surf, (218, 174, 142), (cx - 10, cy + 22, 20, 18))
        pygame.draw.ellipse(surf, outfit_col, (cx - 38, cy + 36, 76, 36))
        pygame.draw.ellipse(surf, (232, 186, 152), (cx - 25, cy - 25, 50, 52))
        pygame.draw.arc(surf, (88, 62, 38), (cx - 26, cy - 32, 52, 32), 0, math.pi, 12)
        pygame.draw.arc(surf, (130, 98, 76), (cx - 18, cy + 6, 36, 20), math.pi + 0.3, math.tau - 0.3, 4)
        if in_car or wanted >= 1:
            pygame.draw.rect(surf, (18, 22, 34), (cx - 17, cy - 6, 15, 9), border_radius=2)
            pygame.draw.rect(surf, (18, 22, 34), (cx + 2, cy - 6, 15, 9), border_radius=2)
            pygame.draw.line(surf, (18, 22, 34), (cx - 2, cy - 2), (cx + 2, cy - 2), 2)
        else:
            for ex in (cx - 9, cx + 9):
                pygame.draw.ellipse(surf, WHITE, (ex - 6, cy - 4, 12, 7))
                pygame.draw.circle(surf, (62, 96, 134), (ex, cy), 3)
        pygame.draw.line(surf, (162, 108, 88), (cx - 8, cy + 15), (cx + 8, cy + 15), 2)

    f = pygame.font.SysFont("consolas", 15, bold=True)
    lbl = f.render(name, True, border)
    surf.blit(lbl, (cx - lbl.get_width() // 2, y + 118))


class Bullet:
    def __init__(self, x, y, angle, speed=920, from_player=True, dmg=28):
        self.x = x
        self.y = y
        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed
        self.from_player = from_player
        self.dmg = dmg
        self.life = 1.1

    def update(self, dt, buildings):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.life -= dt
        for b in buildings:
            if b.rect.collidepoint(self.x, self.y):
                self.life = 0
                break

    def draw(self, surf, cam_x, cam_y):
        sx, sy = int(self.x - cam_x), int(self.y - cam_y)
        col = GOLD if self.from_player else RED
        pygame.draw.circle(surf, col, (sx, sy), 4)


class Car:
    def __init__(self, x, y, color, is_police=False, max_speed=490):
        self.x = x
        self.y = y
        self.vx = 0.0
        self.vy = 0.0
        self.angle = random.choice([0.0, math.pi / 2, math.pi, -math.pi / 2])
        self.color = color
        self.is_police = is_police
        self.max_speed = max_speed
        self.radius = 22
        self.fuel = 100.0
        self.health = 100.0
        self.ai_speed = random.uniform(110, 155)
        self.turn_cd = 0.0
        self.shoot_cd = random.uniform(1.0, 2.0)

    def update(self, dt, buildings, controls=None, target=None, boost=False):
        self.turn_cd = max(0.0, self.turn_cd - dt)
        self.shoot_cd = max(0.0, self.shoot_cd - dt)
        if controls:
            has_fuel = self.fuel > 0.5
            accel_pow = 980 if (boost and has_fuel) else 690
            accel = (accel_pow if controls["up"] else (-440 if controls["down"] else 0)) if has_fuel else 0
            steer = (controls["right"] - controls["left"]) * 3.15
            fx, fy = math.cos(self.angle), math.sin(self.angle)
            speed = self.vx * fx + self.vy * fy
            if abs(speed) > 12 or accel != 0:
                direction = 1 if speed >= -10 else -1
                self.angle += steer * direction * dt
            fx, fy = math.cos(self.angle), math.sin(self.angle)
            self.vx += fx * accel * dt
            self.vy += fy * accel * dt
            drag = 0.935 if controls["brake"] else 0.985
            self.vx *= drag ** (dt * 60)
            self.vy *= drag ** (dt * 60)
            if accel != 0:
                self.fuel = max(0.0, self.fuel - dt * (2.2 if boost else 0.85))
        elif self.is_police and target is not None:
            tx, ty = target
            desired = math.atan2(ty - self.y, tx - self.x)
            diff = angle_diff(self.angle, desired)
            self.angle += clamp(diff, -2.5 * dt, 2.5 * dt)
            fx, fy = math.cos(self.angle), math.sin(self.angle)
            self.vx += fx * 485 * dt
            self.vy += fy * 485 * dt
            self.vx *= 0.975 ** (dt * 60)
            self.vy *= 0.975 ** (dt * 60)
        else:
            fx, fy = math.cos(self.angle), math.sin(self.angle)
            self.vx = fx * self.ai_speed
            self.vy = fy * self.ai_speed
            if self.x < 95 or self.x > WORLD_W - 410 or self.y < 95 or self.y > WORLD_H - 95:
                self.angle += math.pi * 0.5

        cap = self.max_speed * (1.28 if boost else 1.0)
        spd = math.hypot(self.vx, self.vy)
        if spd > cap:
            self.vx *= cap / spd
            self.vy *= cap / spd

        self.x = clamp(self.x + self.vx * dt, 45, WORLD_W - 375)
        self.y = clamp(self.y + self.vy * dt, 45, WORLD_H - 45)

        for b in buildings:
            nx_pos, ny_pos, hit, nx, ny = resolve_circle_rect(self.x, self.y, self.radius, b.rect)
            if hit:
                impact = abs(self.vx * nx + self.vy * ny)
                self.x, self.y = nx_pos, ny_pos
                vn = self.vx * nx + self.vy * ny
                if vn < 0:
                    self.vx -= 1.45 * vn * nx
                    self.vy -= 1.45 * vn * ny
                if impact > 140:
                    self.health = max(0.0, self.health - impact * 0.04)
                if not controls and not self.is_police and self.turn_cd <= 0:
                    self.angle += random.choice([math.pi / 2, -math.pi / 2, math.pi])
                    self.turn_cd = 0.8

    def draw(self, surf, cam_x, cam_y, tick):
        cx, cy = self.x - cam_x, self.y - cam_y
        if cx < -90 or cx > WIDTH + 90 or cy < -90 or cy > HEIGHT + 90:
            return
        car_surf = pygame.Surface((58, 36), pygame.SRCALPHA)
        body = pygame.Rect(5, 6, 48, 24)
        pygame.draw.rect(car_surf, (0, 0, 0, 105), body.move(4, 5), border_radius=6)
        pygame.draw.rect(car_surf, self.color, body, border_radius=6)
        pygame.draw.rect(car_surf, (20, 32, 52), (31, 9, 12, 18), border_radius=3)
        pygame.draw.rect(car_surf, (20, 32, 52), (11, 10, 9, 16), border_radius=2)
        pygame.draw.rect(car_surf, (255, 250, 200), (51, 8, 3, 5))
        pygame.draw.rect(car_surf, (255, 250, 200), (51, 23, 3, 5))
        pygame.draw.rect(car_surf, (255, 45, 70), (3, 8, 3, 5))
        pygame.draw.rect(car_surf, (255, 45, 70), (3, 23, 3, 5))
        if self.is_police:
            light = RED if (tick // 7) % 2 == 0 else BLUE_LIGHT
            pygame.draw.rect(car_surf, light, (22, 9, 8, 18), border_radius=2)
        rot = pygame.transform.rotate(car_surf, -math.degrees(self.angle))
        surf.blit(rot, rot.get_rect(center=(cx, cy)))


class Pedestrian:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.angle = random.uniform(0, math.tau)
        self.shirt = random.choice([NEON_PINK, NEON_CYAN, SUNSET_ORANGE, FUEL_GREEN, WHITE])
        self.skin = random.choice([(226, 170, 128), (174, 120, 84), (236, 196, 164)])
        self.timer = random.uniform(1.0, 3.5)
        self.hp = 60.0
        self.hostile = False
        self.hit_cd = 0.0
        self.flash = 0.0

    def update(self, dt, buildings, player_pos):
        self.hit_cd = max(0.0, self.hit_cd - dt)
        self.flash = max(0.0, self.flash - dt)
        if self.hostile:
            px, py = player_pos
            self.angle = math.atan2(py - self.y, px - self.x)
            spd = 98
        else:
            self.timer -= dt
            if self.timer <= 0:
                self.angle += random.uniform(-1.6, 1.6)
                self.timer = random.uniform(1.5, 4.0)
            spd = 44

        nx = clamp(self.x + math.cos(self.angle) * spd * dt, 50, WORLD_W - 380)
        ny = clamp(self.y + math.sin(self.angle) * spd * dt, 50, WORLD_H - 50)
        for b in buildings:
            nx, ny, hit, _, _ = resolve_circle_rect(nx, ny, 10, b.rect)
            if hit:
                self.angle += math.pi * 0.75
        self.x, self.y = nx, ny

    def draw(self, surf, cam_x, cam_y):
        px, py = int(self.x - cam_x), int(self.y - cam_y)
        if px < -25 or px > WIDTH + 25 or py < -25 or py > HEIGHT + 25:
            return
        pygame.draw.circle(surf, (0, 0, 0), (px + 2, py + 3), 9)
        shirt = RED if self.flash > 0 else self.shirt
        pygame.draw.circle(surf, shirt, (px, py), 9)
        pygame.draw.circle(surf, self.skin, (px, py), 5)
        if self.hostile or self.hp < 60:
            bw = 22
            pygame.draw.rect(surf, (30, 30, 30), (px - bw // 2, py - 18, bw, 4))
            pygame.draw.rect(surf, RED, (px - bw // 2, py - 18, int(bw * clamp(self.hp / 60.0, 0, 1)), 4))


def build_world():
    buildings = []
    palms = []
    labels = ["OCEAN VIEW", "VICE MOTEL", "NEON CLUB", "PALM TOWER", "AUTO SHOP", "SUNSET MALL", "HARBOR APT", "BAYSIDE"]
    idx = 0
    for gx in range(190, WORLD_W - 600, 440):
        for gy in range(170, WORLD_H - 220, 380):
            neon = random.choice([NEON_PINK, NEON_CYAN, SUNSET_ORANGE])
            wall = random.choice([(68, 56, 86), (52, 68, 88), (84, 58, 66), (54, 78, 76)])
            roof = random.choice([(44, 48, 72), (58, 46, 76), (40, 60, 78), (64, 50, 64)])
            buildings.append(Building(pygame.Rect(gx, gy, 236, 186), wall, roof, neon, labels[idx % len(labels)]))
            idx += 1
            palms.append((gx - 26, gy - 24))
            palms.append((gx + 262, gy + 210))

    shops = {
        "FUEL": pygame.Rect(70, 560, 110, 110),
        "REPAIR": pygame.Rect(70, 740, 110, 110),
        "BURGER": pygame.Rect(70, 960, 110, 110),
        "AMMO": pygame.Rect(70, 1160, 110, 110),
        "STYLE": pygame.Rect(70, 1360, 110, 110),
    }

    for py in range(100, WORLD_H - 100, 160):
        palms.append((WORLD_W - 320, py))
    return buildings, palms, shops


def random_road_point(buildings):
    while True:
        x = random.randint(200, WORLD_W - 430)
        y = random.randint(95, WORLD_H - 95)
        if not any(b.rect.inflate(46, 46).collidepoint(x, y) for b in buildings):
            return x, y


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Vice Loop 6 — Full GTA Sandbox Prototype")
    clock = pygame.time.Clock()

    font = pygame.font.SysFont("consolas", 16, bold=True)
    big_font = pygame.font.SysFont("consolas", 23, bold=True)
    roof_font = pygame.font.SysFont("consolas", 14, bold=True)

    buildings, palms, shops = build_world()
    player_x, player_y = 260.0, 1020.0
    player_angle = 0.0
    player_hp = 100.0
    player_armor = 0.0
    player_hunger = 100.0
    player_car = None
    character = "LUCIA"
    outfit_idx = 0
    time_idx = 0

    weapon = "PISTOL"  # FISTS, PISTOL, SMG
    has_smg = False
    ammo = 45
    fire_cd = 0.0
    melee_flash = 0.0

    cash = 350
    score = 0
    wanted = 0.0
    tick = 0

    car_colors = [NEON_PINK, NEON_CYAN, SUNSET_ORANGE, FUEL_GREEN, PURPLE, WHITE]
    cars = [Car(*random_road_point(buildings), random.choice(car_colors)) for _ in range(14)]
    police_cars = []
    bullets = []
    peds = [Pedestrian(*random_road_point(buildings)) for _ in range(28)]
    cash_pickups = [random_road_point(buildings) for _ in range(8)]

    def spawn_mission():
        px, py = random_road_point(buildings)
        dx, dy = random_road_point(buildings)
        while math.hypot(dx - px, dy - py) < 650:
            dx, dy = random_road_point(buildings)
        return {"pickup": (px, py), "dropoff": (dx, dy), "picked": False}

    mission = spawn_mission()
    status_msg = "Click/K: Shoot | J: Punch | B: Buy/Eat in Shops | 1/2/3: Weapon | E: Car | C: Swap"
    status_timer = 7.0

    def try_buy_at_shop():
        nonlocal cash, player_hp, player_hunger, player_armor, ammo, has_smg, outfit_idx, status_msg, status_timer
        if shops["BURGER"].collidepoint(player_x, player_y):
            if cash >= 20:
                cash -= 20
                player_hunger = min(100.0, player_hunger + 55.0)
                player_hp = min(100.0, player_hp + 35.0)
                status_msg = "Ate at BURGER SHOT! +Hunger +HP (-$20)"
            else:
                status_msg = "Need $20 for Burger Shot!"
            status_timer = 2.4
            return True
        if shops["AMMO"].collidepoint(player_x, player_y):
            if not has_smg and cash >= 150:
                cash -= 150
                has_smg = True
                ammo += 60
                status_msg = "Bought SMG + 60 Ammo at AMMU-NATION! Press 3"
            elif cash >= 60:
                cash -= 60
                ammo += 35
                player_armor = min(100.0, player_armor + 40.0)
                status_msg = "Bought +35 Ammo & +40 Armor! (-$60)"
            else:
                status_msg = "Need $60 for Ammo/Armor (or $150 for SMG)!"
            status_timer = 2.4
            return True
        if shops["STYLE"].collidepoint(player_x, player_y):
            if cash >= 40:
                cash -= 40
                outfit_idx = (outfit_idx + 1) % len(OUTFITS[character])
                status_msg = f"Fresh new outfit for {character}! (-$40)"
            else:
                status_msg = "Need $40 for a new outfit!"
            status_timer = 2.4
            return True
        return False

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0
        tick += 1
        fire_cd = max(0.0, fire_cd - dt)
        melee_flash = max(0.0, melee_flash - dt)

        cam_x = clamp(player_x - WIDTH / 2, 0, WORLD_W - WIDTH)
        cam_y = clamp(player_y - HEIGHT / 2, 0, WORLD_H - HEIGHT)
        mx_w, my_w = pygame.mouse.get_pos()
        mx_world, my_world = mx_w + cam_x, my_w + cam_y

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_1:
                    weapon = "FISTS"
                elif event.key == pygame.K_2:
                    weapon = "PISTOL"
                elif event.key == pygame.K_3 and has_smg:
                    weapon = "SMG"
                elif event.key == pygame.K_c:
                    character = "JASON" if character == "LUCIA" else "LUCIA"
                    status_msg = f"Switched to {character}"
                    status_timer = 1.8
                elif event.key == pygame.K_t:
                    time_idx = (time_idx + 1) % len(TIME_MODES)
                    status_msg = f"Time: {TIME_MODES[time_idx][0]}"
                    status_timer = 1.6
                elif event.key == pygame.K_b:
                    try_buy_at_shop()
                elif event.key == pygame.K_e:
                    if player_car is not None:
                        ex = player_car.x + math.cos(player_car.angle + math.pi / 2) * 38
                        ey = player_car.y + math.sin(player_car.angle + math.pi / 2) * 38
                        for b in buildings:
                            ex, ey, _, _, _ = resolve_circle_rect(ex, ey, 14, b.rect)
                        player_x, player_y = ex, ey
                        player_car = None
                    else:
                        nearest = min(cars, key=lambda c: math.hypot(c.x - player_x, c.y - player_y), default=None)
                        if nearest and math.hypot(nearest.x - player_x, nearest.y - player_y) < 76:
                            player_car = nearest
                elif event.key == pygame.K_j:
                    # Melee punch
                    melee_flash = 0.16
                    hit_any = False
                    for p in peds[:]:
                        if math.hypot(p.x - player_x, p.y - player_y) < 52:
                            p.hp -= 24
                            p.hostile = True
                            p.flash = 0.18
                            hit_any = True
                            if p.hp <= 0:
                                peds.remove(p)
                                cash += 45
                                score += 60
                                wanted = min(5.0, wanted + 0.4)
                                cash_pickups.append((p.x, p.y))
                                status_msg = "KO! +$45"
                                status_timer = 1.5
                    if hit_any:
                        wanted = min(5.0, wanted + 0.25)

        keys = pygame.key.get_pressed()
        mouse_down = pygame.mouse.get_pressed()[0]
        shooting = (mouse_down or keys[pygame.K_k]) and player_car is None

        if player_car is None:
            player_angle = math.atan2(my_world - player_y, mx_world - player_x)
            if shooting and fire_cd <= 0:
                if weapon == "FISTS":
                    melee_flash = 0.16
                    fire_cd = 0.3
                    for p in peds[:]:
                        if math.hypot(p.x - player_x, p.y - player_y) < 52:
                            p.hp -= 24
                            p.hostile = True
                            p.flash = 0.18
                            if p.hp <= 0:
                                peds.remove(p)
                                cash += 45
                                score += 60
                                wanted = min(5.0, wanted + 0.4)
                elif ammo > 0:
                    ammo -= 1
                    spread = random.uniform(-0.08, 0.08) if weapon == "SMG" else random.uniform(-0.02, 0.02)
                    fire_cd = 0.11 if weapon == "SMG" else 0.28
                    dmg = 20 if weapon == "SMG" else 32
                    bullets.append(Bullet(player_x, player_y, player_angle + spread, from_player=True, dmg=dmg))
                    wanted = min(5.0, wanted + 0.08)

        controls = {
            "up": keys[pygame.K_w] or keys[pygame.K_UP],
            "down": keys[pygame.K_s] or keys[pygame.K_DOWN],
            "left": keys[pygame.K_a] or keys[pygame.K_LEFT],
            "right": keys[pygame.K_d] or keys[pygame.K_RIGHT],
            "brake": keys[pygame.K_SPACE],
        }
        boost = keys[pygame.K_f] or keys[pygame.K_LSHIFT]

        if player_car is not None:
            player_car.update(dt, buildings, controls=controls, boost=boost)
            player_x, player_y = player_car.x, player_car.y
        else:
            spd = 290 if boost else 205
            vx = (controls["right"] - controls["left"]) * spd
            vy = (controls["down"] - controls["up"]) * spd
            nx = clamp(player_x + vx * dt, 24, WORLD_W - 220)
            ny = clamp(player_y + vy * dt, 24, WORLD_H - 24)
            for b in buildings:
                nx, ny, _, _, _ = resolve_circle_rect(nx, ny, 14, b.rect)
            player_x, player_y = nx, ny

        # Hunger drains gently
        player_hunger = max(0.0, player_hunger - dt * 0.65)
        if player_hunger <= 0:
            player_hp = max(5.0, player_hp - dt * 2.5)

        # Fuel & Repair auto-pads
        if player_car is not None:
            if shops["FUEL"].collidepoint(player_x, player_y) and player_car.fuel < 100 and cash >= 2:
                player_car.fuel = min(100.0, player_car.fuel + 35 * dt)
                cash = max(0, cash - int(18 * dt))
            if shops["REPAIR"].collidepoint(player_x, player_y) and player_car.health < 100 and cash >= 5:
                player_car.health = min(100.0, player_car.health + 40 * dt)
                cash = max(0, cash - int(25 * dt))

        # Update bullets & hits
        for bul in bullets[:]:
            bul.update(dt, buildings)
            if bul.life <= 0:
                bullets.remove(bul)
                continue
            if bul.from_player:
                hit_done = False
                for p in peds[:]:
                    if math.hypot(p.x - bul.x, p.y - bul.y) < 16:
                        p.hp -= bul.dmg
                        p.hostile = True
                        p.flash = 0.2
                        bul.life = 0
                        hit_done = True
                        if p.hp <= 0:
                            peds.remove(p)
                            cash += 55
                            score += 75
                            wanted = min(5.0, wanted + 0.5)
                            cash_pickups.append((p.x, p.y))
                        break
                if not hit_done:
                    for cop in police_cars[:]:
                        if math.hypot(cop.x - bul.x, cop.y - bul.y) < 26:
                            cop.health -= bul.dmg
                            bul.life = 0
                            wanted = min(5.0, wanted + 0.4)
                            if cop.health <= 0:
                                police_cars.remove(cop)
                                score += 200
                                cash += 150
                                status_msg = "Cop disabled! +$150"
                                status_timer = 1.8
                            break
            else:
                if math.hypot(player_x - bul.x, player_y - bul.y) < 18:
                    bul.life = 0
                    if player_armor > 0:
                        player_armor = max(0.0, player_armor - bul.dmg)
                    else:
                        player_hp = max(0.0, player_hp - bul.dmg * 0.6)

        # Pedestrians update & fight back
        if len(peds) < 20:
            peds.append(Pedestrian(*random_road_point(buildings)))
        for p in peds:
            p.update(dt, buildings, (player_x, player_y))
            if p.hostile and math.hypot(p.x - player_x, p.y - player_y) < 28 and p.hit_cd <= 0:
                p.hit_cd = 0.9
                if player_armor > 0:
                    player_armor = max(0.0, player_armor - 8)
                else:
                    player_hp = max(0.0, player_hp - 8)

        # Respawn at hospital if wasted
        if player_hp <= 0:
            player_hp = 100.0
            player_hunger = 100.0
            wanted = 0.0
            cash = max(0, cash - 100)
            police_cars.clear()
            player_car = None
            player_x, player_y = 260.0, 1020.0
            status_msg = "WASTED! Respawned outside shops (-$100 hospital fee)"
            status_timer = 3.5

        # Traffic & police
        for c in cars:
            if c is not player_car:
                c.update(dt, buildings)
        while len(police_cars) < int(wanted):
            px, py = random_road_point(buildings)
            if math.hypot(px - player_x, py - player_y) > 480:
                police_cars.append(Car(px, py, WHITE, is_police=True, max_speed=510))
        for cop in police_cars:
            cop.update(dt, buildings, target=(player_x, player_y))
            dist = math.hypot(cop.x - player_x, cop.y - player_y)
            if wanted >= 2 and dist < 420 and cop.shoot_cd <= 0:
                cop.shoot_cd = random.uniform(1.1, 1.9)
                ang = math.atan2(player_y - cop.y, player_x - cop.x)
                bullets.append(Bullet(cop.x, cop.y, ang, speed=620, from_player=False, dmg=12))

        for i in range(len(cash_pickups) - 1, -1, -1):
            cx, cy = cash_pickups[i]
            if math.hypot(player_x - cx, player_y - cy) < 34:
                cash += 90
                score += 90
                cash_pickups.pop(i)

        wanted = max(0.0, wanted - dt * 0.045)
        if status_timer > 0:
            status_timer -= dt

        # Mission
        if not mission["picked"]:
            if math.hypot(player_x - mission["pickup"][0], player_y - mission["pickup"][1]) < 58:
                mission["picked"] = True
                status_msg = "Package grabbed! Deliver to MAGENTA zone."
                status_timer = 2.8
        else:
            if math.hypot(player_x - mission["dropoff"][0], player_y - mission["dropoff"][1]) < 62:
                reward = 350 + int(wanted * 120)
                cash += reward
                score += reward
                mission = spawn_mission()
                status_msg = f"Delivered! +${reward}"
                status_timer = 2.8

        # Render world
        _, tint_col, night_alpha = TIME_MODES[time_idx]
        screen.fill(ASPHALT)
        beach_x = WORLD_W - 350 - cam_x
        if beach_x < WIDTH:
            pygame.draw.rect(screen, SAND, (beach_x, 0, 140, HEIGHT))
            pygame.draw.rect(screen, OCEAN_SHORE, (beach_x + 140, 0, 40, HEIGHT))
            pygame.draw.rect(screen, OCEAN_DEEP, (beach_x + 180, 0, WIDTH, HEIGHT))

        for x in range(0, WORLD_W - 350, 220):
            sx = x - cam_x
            if -30 <= sx <= WIDTH + 30:
                for y in range(0, HEIGHT, 50):
                    pygame.draw.line(screen, (215, 182, 96), (sx, y), (sx, y + 22), 2)
        for y in range(0, WORLD_H, 380):
            sy = y - cam_y
            if -30 <= sy <= HEIGHT + 30:
                for x in range(0, WIDTH, 44):
                    pygame.draw.rect(screen, CROSSWALK, (x, sy - 6, 20, 12))

        # Draw Shops
        shop_styles = {
            "FUEL": ((24, 66, 46), FUEL_GREEN, "FUEL"),
            "REPAIR": ((24, 46, 78), NEON_CYAN, "REPAIR"),
            "BURGER": ((78, 42, 22), SUNSET_ORANGE, "BURGER $20"),
            "AMMO": ((56, 26, 76), PURPLE, "AMMO $60"),
            "STYLE": ((78, 28, 56), NEON_PINK, "SHOP $40"),
        }
        for key, rect in shops.items():
            bg, col, lbl = shop_styles[key]
            sr = rect.move(-cam_x, -cam_y)
            pygame.draw.rect(screen, bg, sr, border_radius=10)
            pygame.draw.rect(screen, col, sr, 3, border_radius=10)
            t = font.render(lbl, True, col)
            screen.blit(t, (sr.centerx - t.get_width() // 2, sr.centery - 8))
            if key in ("BURGER", "AMMO", "STYLE") and rect.collidepoint(player_x, player_y):
                hint = font.render("PRESS [B]", True, WHITE)
                screen.blit(hint, (sr.centerx - hint.get_width() // 2, sr.bottom - 24))

        for b in buildings:
            b.draw_shadow_and_wall(screen, cam_x, cam_y, night_alpha)

        for cx, cy in cash_pickups:
            sx, sy = int(cx - cam_x), int(cy - cam_y)
            pygame.draw.circle(screen, FUEL_GREEN, (sx, sy), 9)
            pygame.draw.circle(screen, GOLD, (sx, sy), 4)

        mx, my = mission["dropoff"] if mission["picked"] else mission["pickup"]
        mcol = NEON_PINK if mission["picked"] else NEON_CYAN
        pygame.draw.circle(screen, mcol, (int(mx - cam_x), int(my - cam_y)), int(36 + 9 * math.sin(tick * 0.14)), 3)

        for p in peds:
            p.draw(screen, cam_x, cam_y)
        for c in cars:
            c.draw(screen, cam_x, cam_y, tick)
        for cop in police_cars:
            cop.draw(screen, cam_x, cam_y, tick)
        for bul in bullets:
            bul.draw(screen, cam_x, cam_y)

        outfit_col = OUTFITS[character][outfit_idx]
        if player_car is None:
            px, py = int(player_x - cam_x), int(player_y - cam_y)
            if melee_flash > 0:
                pygame.draw.circle(screen, GOLD, (px, py), 42, 3)
            pygame.draw.circle(screen, (0, 0, 0), (px + 3, py + 4), 13)
            pygame.draw.circle(screen, outfit_col, (px, py), 13)
            pygame.draw.circle(screen, (36, 20, 16) if character == "LUCIA" else (88, 62, 38), (px - 2, py - 2), 9)
            pygame.draw.circle(screen, (226, 170, 128) if character == "LUCIA" else (232, 186, 152), (px, py), 6)
            pygame.draw.line(
                screen, WHITE, (px, py),
                (px + int(math.cos(player_angle) * 20), py + int(math.sin(player_angle) * 20)), 3
            )

        for b in buildings:
            b.draw_roof(screen, cam_x, cam_y, roof_font)

        for px, py in palms:
            sx, sy = int(px - cam_x), int(py - cam_y)
            if -45 <= sx <= WIDTH + 45 and -45 <= sy <= HEIGHT + 45:
                for i in range(6):
                    ang = i * (math.tau / 6) + math.sin(tick * 0.02 + px) * 0.07
                    pygame.draw.line(screen, PALM_GREEN, (sx, sy), (sx + int(math.cos(ang) * 21), sy + int(math.sin(ang) * 21)), 5)
                pygame.draw.circle(screen, (112, 74, 42), (sx, sy), 5)

        if night_alpha > 0:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((*tint_col, night_alpha))
            screen.blit(overlay, (0, 0))

        # HUD
        draw_portrait(screen, 16, 16, character, wanted, player_car is not None, player_hp, outfit_col, tick)
        hud = pygame.Surface((410, 146), pygame.SRCALPHA)
        hud.fill((12, 14, 24, 215))
        screen.blit(hud, (150, 16))

        stars = "★" * int(round(wanted)) + "☆" * (5 - int(round(wanted)))
        screen.blit(big_font.render(f"${cash}   PTS {score}   {stars}", True, GOLD if wanted < 1 else RED), (164, 24))
        screen.blit(font.render(f"HP:{int(player_hp):3d}  ARMOR:{int(player_armor):3d}  FOOD:{int(player_hunger):3d}", True, NEON_CYAN), (164, 58))
        screen.blit(font.render(f"WPN: {weapon}  AMMO: {ammo}  [1]Fist [2]Pst [3]SMG", True, WHITE), (164, 86))
        screen.blit(font.render("Click/K Shoot | J Punch | B Buy/Eat | E Car", True, (195, 204, 232)), (164, 118))

        if status_timer > 0:
            msg = font.render(status_msg, True, WHITE)
            screen.blit(msg, (WIDTH // 2 - msg.get_width() // 2, 18))

        # Minimap
        mw, mh = 216, 158
        radar = pygame.Surface((mw, mh), pygame.SRCALPHA)
        radar.fill((10, 12, 22, 215))
        pygame.draw.rect(radar, NEON_CYAN, (0, 0, mw, mh), 2)
        pygame.draw.rect(radar, OCEAN_DEEP, (mw - 26, 0, 26, mh))

        def to_map(wx, wy):
            return int(wx / WORLD_W * mw), int(wy / WORLD_H * mh)

        for b in buildings:
            rx, ry = to_map(b.rect.x, b.rect.y)
            pygame.draw.rect(radar, (72, 78, 106), (rx, ry, max(4, int(b.rect.w / WORLD_W * mw)), max(4, int(b.rect.h / WORLD_H * mh))))
        for k, rect in shops.items():
            pygame.draw.circle(radar, shop_styles[k][1], to_map(rect.centerx, rect.centery), 3)
        pygame.draw.circle(radar, mcol, to_map(mx, my), 4)
        for cop in police_cars:
            pygame.draw.circle(radar, RED, to_map(cop.x, cop.y), 3)
        pygame.draw.circle(radar, GOLD, to_map(player_x, player_y), 4)
        screen.blit(radar, (WIDTH - mw - 16, HEIGHT - mh - 16))

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
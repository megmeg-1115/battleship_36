# main.py
import pygame
import random
import sys
import math

# --------------- 基本設定 ---------------
WIDTH, HEIGHT = 460, 620
FPS = 60

# 色
OCEAN = (196, 226, 255)
OCEAN_D1 = (176, 210, 245)
OCEAN_D2 = (156, 196, 235)
NAVY  = (20, 40, 70)
WHITE = (255, 255, 255)
RED   = (220, 70, 70)
ORANGE= (255, 150, 40)
GRAY  = (140, 150, 165)
DARK  = (40, 50, 70)
BLACK = (0, 0, 0)

def jp_font(size):
    candidates = 'meiryo,ms gothic,arial unicode ms'
    path = pygame.font.match_font(candidates)
    return pygame.font.Font(path, size) if path else pygame.font.SysFont(None, size)

PLAYER_W, PLAYER_H = 48, 16
PLAYER_SPEED = 6
SHOT_COOLDOWN = 10
BULLET_W, BULLET_H = 4, 12
BULLET_SPEED = 10
EN_BULLET_W, EN_BULLET_H = 6, 14
EN_BULLET_SPEED = 6.2
EN_SHOOT_PROB = 0.008
ENEMY_W, ENEMY_H = 46, 22
ENEMY_BASE_SPEED = 2.5
ROW_Y_LIST = [100, 150, 200]

class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Battleship")
        self.clock = pygame.time.Clock()
        self.font  = jp_font(20)
        self.big   = jp_font(36)
        self.mid   = jp_font(16)
        self.state = "TITLE"
        self.reset_all()

    def reset_all(self):
        self.score = 0
        self.wave = 1
        self.lives = 3
        self.player = pygame.Rect(WIDTH//2 - PLAYER_W//2, HEIGHT - 80, PLAYER_W, PLAYER_H)
        self.player_cd = 0
        self.flash_timer = 0  # ← フラッシュ効果タイマー
        self.bullets = []
        self.en_bullets = []
        self.spawn_wave()

    def spawn_wave(self):
        self.enemies = []
        rows = min(3, 1 + (self.wave-1)//2)
        per_row = min(8, 5 + self.wave)
        speed = ENEMY_BASE_SPEED + 0.25*(self.wave-1)
        for r in range(rows):
            y = ROW_Y_LIST[r]
            margin = 24
            span = (WIDTH - margin*2 - ENEMY_W)
            step = span // (per_row-1) if per_row > 1 else 0
            for i in range(per_row):
                x = margin + i*step
                rect = pygame.Rect(x, y, ENEMY_W, ENEMY_H)
                direction = random.choice([-1, 1])
                self.enemies.append({"rect": rect, "spd": speed, "dir": direction})

    def handle_input(self):
        keys = pygame.key.get_pressed()
        if self.state == "PLAY":
            if keys[pygame.K_LEFT]:
                self.player.x -= PLAYER_SPEED
            if keys[pygame.K_RIGHT]:
                self.player.x += PLAYER_SPEED
            self.player.x = max(8, min(WIDTH - self.player.width - 8, self.player.x))

    def update(self):
        if self.state in ("TITLE", "GAMEOVER", "CLEAR"):
            return
        if self.player_cd > 0:
            self.player_cd -= 1
        if self.flash_timer > 0:
            self.flash_timer -= 1  # ← チカチカ時間を減らす

        for b in self.bullets:
            b.y -= BULLET_SPEED
        self.bullets = [b for b in self.bullets if b.bottom > 0]

        for e in self.enemies:
            rect = e["rect"]
            rect.x += int(e["spd"] * e["dir"])
            if rect.left <= 8 or rect.right >= WIDTH-8:
                e["dir"] *= -1
                rect.y += 6
            if random.random() < EN_SHOOT_PROB:
                bx = rect.centerx - EN_BULLET_W//2
                by = rect.bottom + 2
                self.en_bullets.append(pygame.Rect(bx, by, EN_BULLET_W, EN_BULLET_H))

        for eb in self.en_bullets:
            eb.y += EN_BULLET_SPEED
        self.en_bullets = [eb for eb in self.en_bullets if eb.top < HEIGHT+20]

        new_bullets = []
        for b in self.bullets:
            hit_idx = None
            for i, e in enumerate(self.enemies):
                if b.colliderect(e["rect"]):
                    hit_idx = i
                    break
            if hit_idx is None:
                new_bullets.append(b)
            else:
                self.enemies.pop(hit_idx)
                self.score += 100
        self.bullets = new_bullets

        hit = False
        keep = []
        for eb in self.en_bullets:
            if eb.colliderect(self.player):
                hit = True
            else:
                keep.append(eb)
        self.en_bullets = keep
        if hit:
            self.lives -= 1
            self.en_bullets.clear()
            self.flash_timer = 10  # ← 被弾時に10フレームのフラッシュ
            if self.lives <= 0:
                self.state = "GAMEOVER"

        danger_line = HEIGHT - 180
        if any(e["rect"].bottom >= danger_line for e in self.enemies):
            self.lives -= 1
            for e in self.enemies:
                e["rect"].y -= 40
            self.flash_timer = 10  # 敵が迫った時も軽くフラッシュ
            if self.lives <= 0:
                self.state = "GAMEOVER"

        if not self.enemies and self.state == "PLAY":
            self.wave += 1
            if self.wave > 8:
                self.state = "CLEAR"
            else:
                self.spawn_wave()

    # ---------- 描画 ----------
    def draw_ocean(self):
        self.screen.fill(OCEAN)
        band_h = 56
        pygame.draw.rect(self.screen, OCEAN_D1, (0, int(HEIGHT*0.35), WIDTH, band_h))
        pygame.draw.rect(self.screen, OCEAN_D2, (0, int(HEIGHT*0.35)+band_h+8, WIDTH, band_h))
        for y in range(60, HEIGHT, 60):
            pygame.draw.line(self.screen, WHITE, (0, y), (WIDTH, y), 1)
        step_x = 28
        for row, y0 in enumerate(range(80, HEIGHT, 70)):
            offset = (row % 2) * (step_x//2)
            for x in range(-20 + offset, WIDTH, step_x):
                rect = pygame.Rect(x, y0, 26, 12)
                pygame.draw.arc(self.screen, WHITE, rect, math.pi, 2*math.pi, 1)

    def draw_player_ship(self, rect):
        self.draw_ship_common(rect, hull_color=NAVY, deck_color=NAVY, outline=DARK, cabin_color=(230,236,255))

    def draw_enemy_ship(self, rect):
        self.draw_ship_common(rect, hull_color=GRAY, deck_color=(185,190,200), outline=BLACK, cabin_color=(235,240,248))

    def draw_ship_common(self, rect, hull_color, deck_color, outline, cabin_color):
        x, y, w, h = rect
        hull = [
            (x + 4, y + h - 2),
            (x + 6, y + h - 6),
            (x + w - 10, y + h - 6),
            (x + w - 4, y + h - 10),
            (x + w - 8, y + 6),
            (x + 8, y + 6),
            (x + 4, y + h - 2)
        ]
        pygame.draw.polygon(self.screen, hull_color, hull)
        pygame.draw.lines(self.screen, outline, False, hull, 2)
        deck = pygame.Rect(x + 8, y + 2, w - 16, 6)
        pygame.draw.rect(self.screen, deck_color, deck, border_radius=2)
        pygame.draw.rect(self.screen, outline, deck, 1, border_radius=2)
        cabin = pygame.Rect(x + w//3, y - 4, w//3, 8)
        pygame.draw.rect(self.screen, cabin_color, cabin, border_radius=2)
        pygame.draw.rect(self.screen, outline, cabin, 1, border_radius=2)
        win_w = max(3, w//12)
        for i in range(3):
            wx = cabin.x + 3 + i*(win_w + 3)
            wy = cabin.y + 2
            pygame.draw.rect(self.screen, (200,225,255), (wx, wy, win_w, 4))
        stack = pygame.Rect(x + w - 14, y - 2, 6, 10)
        pygame.draw.rect(self.screen, deck_color, stack, border_radius=1)
        pygame.draw.rect(self.screen, outline, stack, 1, border_radius=1)
        spray = [
            (x + w - 6, y + h - 12),
            (x + w - 10, y + h - 16),
            (x + w - 14, y + h - 12),
            (x + w - 10, y + h - 8)
        ]
        pygame.draw.polygon(self.screen, WHITE, spray)

    def draw_ui(self):
        score_surf = self.font.render(f"スコア {self.score}", True, NAVY)
        self.screen.blit(score_surf, (10, 8))
        wave_surf = self.font.render(f"ウェーブ {self.wave}", True, NAVY)
        self.screen.blit(wave_surf, (WIDTH//2 - wave_surf.get_width()//2, 8))
        x = WIDTH - 10
        for _ in range(self.lives):
            life = pygame.Rect(0, 0, 20, 12)
            life.top = 10
            life.right = x
            pygame.draw.rect(self.screen, RED, life, border_radius=3)
            pygame.draw.rect(self.screen, BLACK, life, 2, border_radius=3)
            x -= 26

    def draw(self):
        self.draw_ocean()

        if self.state == "TITLE":
            title = self.big.render("BATTLESHIP", True, NAVY)
            sub = self.font.render("スペースで開始 / ←→で移動 / スペースで発射", True, NAVY)
            hint = self.mid.render("敵弾に当たるか、敵が押し寄せるとライフ減少。3回で終了。", True, NAVY)
            self.screen.blit(title, (WIDTH//2 - title.get_width()//2, HEIGHT//2 - 90))
            self.screen.blit(sub,   (WIDTH//2 - sub.get_width()//2,   HEIGHT//2 - 22))
            self.screen.blit(hint,  (WIDTH//2 - hint.get_width()//2,  HEIGHT//2 + 10))
            pygame.display.flip()
            return

        for e in self.enemies:
            self.draw_enemy_ship(e["rect"])
        for eb in self.en_bullets:
            pygame.draw.rect(self.screen, ORANGE, eb, border_radius=2)
        self.draw_player_ship(self.player)
        for b in self.bullets:
            pygame.draw.rect(self.screen, WHITE, b)
        self.draw_ui()

        # ← ここがフラッシュ処理
        if self.flash_timer > 0:
            # 白い半透明の層を重ねることでチカッと光る
            surf = pygame.Surface((WIDTH, HEIGHT))
            surf.set_alpha(120)  # 透明度（低いほど透ける）
            surf.fill(WHITE)
            self.screen.blit(surf, (0, 0))

        if self.state == "GAMEOVER":
            t = self.big.render("ゲームオーバー", True, RED)
            s = self.font.render("Rでリスタート", True, NAVY)
            self.screen.blit(t, (WIDTH//2 - t.get_width()//2, HEIGHT//2 - 40))
            self.screen.blit(s, (WIDTH//2 - s.get_width()//2, HEIGHT//2 + 14))
        elif self.state == "CLEAR":
            t = self.big.render("完全勝利！", True, NAVY)
            s = self.font.render("Rでもう一度", True, NAVY)
            self.screen.blit(t, (WIDTH//2 - t.get_width()//2, HEIGHT//2 - 40))
            self.screen.blit(s, (WIDTH//2 - s.get_width()//2, HEIGHT//2 + 14))

        pygame.display.flip()

    def shoot(self):
        if self.player_cd > 0 or self.state != "PLAY":
            return
        bx = self.player.centerx - BULLET_W//2
        by = self.player.top - BULLET_H
        self.bullets.append(pygame.Rect(bx, by, BULLET_W, BULLET_H))
        self.player_cd = SHOT_COOLDOWN

    def run(self):
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit(); sys.exit()
                if event.type == pygame.KEYDOWN:
                    if self.state == "TITLE" and event.key == pygame.K_SPACE:
                        self.state = "PLAY"
                    elif self.state == "PLAY":
                        if event.key == pygame.K_SPACE:
                            self.shoot()
                    elif self.state in ("GAMEOVER", "CLEAR"):
                        if event.key == pygame.K_r:
                            self.state = "TITLE"
                            self.reset_all()
            self.handle_input()
            self.update()
            self.draw()
            self.clock.tick(FPS)

if __name__ == "__main__":
    Game().run()

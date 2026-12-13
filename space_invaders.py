"""A basic Space Invaders game.

Requires pygame:   pip install pygame
Run:               python space_invaders.py

Controls: Left/Right (or A/D) to move, Space to fire,
          R to restart after game over, Esc to quit.
"""

import random
import sys

import pygame

# Screen
WIDTH, HEIGHT = 800, 600
FPS = 60

# Colours
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GREEN = (0, 220, 0)
RED = (230, 50, 50)
YELLOW = (250, 220, 0)
BLUE = (50, 50, 230)

# Gameplay settings (tweak these to change the difficulty)
PLAYER_SPEED = 6
PLAYER_BULLET_SPEED = 10
ENEMY_BULLET_SPEED = 5
SHOT_COOLDOWN = 400       # milliseconds between player shots
ENEMY_ROWS, ENEMY_COLS = 5, 10
ENEMY_DROP = 18           # pixels the fleet drops at each edge
ENEMY_FIRE_CHANCE = 0.02  # chance per frame that an invader fires
START_LIVES = 3


class Player:
    def __init__(self):
        self.rect = pygame.Rect(0, 0, 50, 20)
        self.rect.midbottom = (WIDTH // 2, HEIGHT - 20)
        self.last_shot = -SHOT_COOLDOWN

    def move(self, keys):
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.rect.x -= PLAYER_SPEED
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.rect.x += PLAYER_SPEED
        self.rect.clamp_ip(pygame.Rect(0, 0, WIDTH, HEIGHT))

    def shoot(self, now):
        """Return a new bullet, or None if still cooling down."""
        if now - self.last_shot < SHOT_COOLDOWN:
            return None
        self.last_shot = now
        return pygame.Rect(self.rect.centerx - 2, self.rect.top - 12, 4, 12)

    def draw(self, screen):
        pygame.draw.rect(screen, BLUE, self.rect)
        turret = pygame.Rect(0, 0, 8, 10)
        turret.midbottom = self.rect.midtop
        pygame.draw.rect(screen, YELLOW, turret)


class Enemy:
    def __init__(self, x, y, row):
        self.rect = pygame.Rect(x, y, 36, 24)
        self.points = (ENEMY_ROWS - row) * 10  # higher rows score more
        self.colour = [RED, YELLOW, YELLOW, WHITE, WHITE][row % 5]

    def draw(self, screen):
        r = self.rect
        pygame.draw.rect(screen, self.colour, (r.x + 4, r.y + 4, r.w - 8, r.h - 10))
        for x in (r.x + 4, r.right - 10):           # legs
            pygame.draw.rect(screen, self.colour, (x, r.bottom - 8, 6, 8))
        for x in (r.x + 10, r.right - 16):          # eyes
            pygame.draw.rect(screen, BLACK, (x, r.y + 9, 6, 5))


class Game:
    def __init__(self):
        self.reset()

    def reset(self):
        self.player = Player()
        self.bullets = []
        self.enemy_bullets = []
        self.score = 0
        self.lives = START_LIVES
        self.wave = 1
        self.game_over = False
        self.spawn_wave()

    def spawn_wave(self):
        self.enemies = [
            Enemy(80 + col * 56, 60 + row * 40, row)
            for row in range(ENEMY_ROWS)
            for col in range(ENEMY_COLS)
        ]
        self.direction = 1
        self.bullets.clear()
        self.enemy_bullets.clear()

    def update(self, keys, now):
        if self.game_over:
            return

        self.player.move(keys)
        if keys[pygame.K_SPACE]:
            bullet = self.player.shoot(now)
            if bullet:
                self.bullets.append(bullet)

        self.move_enemies()
        self.enemy_fire()
        self.move_bullets()
        self.check_collisions()

        if not self.enemies and not self.game_over:
            self.wave += 1
            self.spawn_wave()

    def move_enemies(self):
        if not self.enemies:
            return
        # The fleet speeds up as it thins out and with each new wave.
        total = ENEMY_ROWS * ENEMY_COLS
        speed = 1 + (total - len(self.enemies)) // 12 + (self.wave - 1) // 2

        for enemy in self.enemies:
            enemy.rect.x += speed * self.direction

        if any(e.rect.right >= WIDTH - 10 or e.rect.left <= 10 for e in self.enemies):
            self.direction *= -1
            for enemy in self.enemies:
                enemy.rect.y += ENEMY_DROP
                enemy.rect.x += speed * self.direction

        # Invaders reaching the player's level ends the game.
        if any(e.rect.bottom >= self.player.rect.top for e in self.enemies):
            self.game_over = True

    def enemy_fire(self):
        if self.enemies and random.random() < ENEMY_FIRE_CHANCE:
            shooter = random.choice(self.enemies)
            self.enemy_bullets.append(
                pygame.Rect(shooter.rect.centerx - 2, shooter.rect.bottom, 4, 12)
            )

    def move_bullets(self):
        for b in self.bullets:
            b.y -= PLAYER_BULLET_SPEED
        for b in self.enemy_bullets:
            b.y += ENEMY_BULLET_SPEED
        self.bullets = [b for b in self.bullets if b.bottom > 0]
        self.enemy_bullets = [b for b in self.enemy_bullets if b.top < HEIGHT]

    def check_collisions(self):
        # Player bullets vs invaders
        for bullet in self.bullets[:]:
            hit = bullet.collidelist([e.rect for e in self.enemies])
            if hit != -1:
                self.score += self.enemies.pop(hit).points
                self.bullets.remove(bullet)

        # Invader bullets vs player
        if self.player.rect.collidelist(self.enemy_bullets) != -1:
            self.lives -= 1
            self.enemy_bullets.clear()
            if self.lives <= 0:
                self.game_over = True

    def draw(self, screen, font, big_font):
        screen.fill(BLACK)
        self.player.draw(screen)
        for enemy in self.enemies:
            enemy.draw(screen)
        for b in self.bullets:
            pygame.draw.rect(screen, WHITE, b)
        for b in self.enemy_bullets:
            pygame.draw.rect(screen, RED, b)

        hud = f"Score: {self.score}    Lives: {self.lives}    Wave: {self.wave}"
        screen.blit(font.render(hud, True, WHITE), (10, 10))

        if self.game_over:
            for text, fnt, offset in (
                ("GAME OVER", big_font, -20),
                ("Press R to restart or Esc to quit", font, 30),
            ):
                surface = fnt.render(text, True, WHITE)
                screen.blit(surface, surface.get_rect(center=(WIDTH // 2, HEIGHT // 2 + offset)))


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Space Invaders")
    clock = pygame.time.Clock()
    font = pygame.font.Font(None, 30)
    big_font = pygame.font.Font(None, 72)
    game = Game()

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_r and game.game_over:
                    game.reset()

        game.update(pygame.key.get_pressed(), pygame.time.get_ticks())
        game.draw(screen, font, big_font)
        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
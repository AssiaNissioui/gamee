"""
Pygame Music/Character project
-------------------------------
An endless-runner style game: obstacles come toward your character and you
must dodge them by JUMPING over them or SWITCHING LANES (left / right).
Background music plays automatically while you play.

Controls:
    LEFT / A   : move to the lane on the left
    RIGHT / D  : move to the lane on the right
    SPACE / UP / W : jump
    M          : mute / unmute music
    R          : restart after game over
    ESC        : quit

Requirements:
    pip install pygame

Run:
    python3 game.py
"""

import os
import sys
import random
import pygame

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
SCREEN_WIDTH = 900
SCREEN_HEIGHT = 600
FPS = 60

ASSETS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
CHARACTER_IMAGE = os.path.join(ASSETS_DIR, "character.png")
MUSIC_FILE = os.path.join(ASSETS_DIR, "music.wav")

CHARACTER_SIZE = (110, 110)
GROUND_Y = 470                       # y position of the ground line
LANE_X = [180, 450, 720]             # three lanes: left, middle, right

GRAVITY = 0.9
JUMP_VELOCITY = -16

OBSTACLE_W, OBSTACLE_H = 60, 70
BASE_OBSTACLE_SPEED = 6.0
LANE_MOVE_SPEED = 18                 # how fast the character slides between lanes

BG_SKY_TOP = (185, 225, 240)
BG_SKY_BOTTOM = (235, 245, 225)
GROUND_COLOR = (120, 160, 110)
OBSTACLE_COLOR = (150, 90, 60)

STATE_MENU = "menu"
STATE_PLAYING = "playing"
STATE_GAME_OVER = "game_over"


def load_character_image():
    if os.path.isfile(CHARACTER_IMAGE):
        img = pygame.image.load(CHARACTER_IMAGE).convert_alpha()
        return pygame.transform.smoothscale(img, CHARACTER_SIZE)
    surf = pygame.Surface(CHARACTER_SIZE, pygame.SRCALPHA)
    pygame.draw.circle(surf, (230, 120, 160), (CHARACTER_SIZE[0] // 2, CHARACTER_SIZE[1] // 2),
                        CHARACTER_SIZE[0] // 2)
    return surf


def draw_gradient(screen, top, bottom, y0, y1):
    height = y1 - y0
    if height <= 0:
        return
    for i in range(height):
        t = i / height
        color = [int(top[c] + (bottom[c] - top[c]) * t) for c in range(3)]
        pygame.draw.line(screen, color, (0, y0 + i), (SCREEN_WIDTH, y0 + i))


class Obstacle:
    def __init__(self, lane, speed):
        self.lane = lane
        self.x = LANE_X[lane]
        self.y = -OBSTACLE_H
        self.speed = speed
        self.passed = False

    def rect(self):
        return pygame.Rect(self.x - OBSTACLE_W // 2, int(self.y), OBSTACLE_W, OBSTACLE_H)

    def update(self):
        self.y += self.speed


class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Character Runner")
        self.clock = pygame.time.Clock()
        self.font_big = pygame.font.SysFont(None, 64)
        self.font = pygame.font.SysFont(None, 30)
        self.character = load_character_image()

        self.music_enabled = False
        try:
            pygame.mixer.init()
            if os.path.isfile(MUSIC_FILE):
                pygame.mixer.music.load(MUSIC_FILE)
                pygame.mixer.music.set_volume(0.4)
                self.music_enabled = True
        except pygame.error:
            self.music_enabled = False

        self.reset()
        self.state = STATE_MENU

    def reset(self):
        self.lane = 1
        self.target_x = LANE_X[self.lane]
        self.char_x = float(self.target_x)
        self.char_y_offset = 0.0     # 0 = on ground, negative = in the air
        self.vy = 0.0
        self.is_jumping = False
        self.obstacles = []
        self.spawn_timer = 0.0
        self.score = 0.0
        self.speed = BASE_OBSTACLE_SPEED
        self.facing = 1

    def start_music(self):
        if self.music_enabled:
            pygame.mixer.music.play(-1)

    def handle_menu_input(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_SPACE, pygame.K_RETURN):
                self.reset()
                self.state = STATE_PLAYING
                self.start_music()

    def handle_gameover_input(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_r:
                self.reset()
                self.state = STATE_PLAYING
                self.start_music()

    def handle_playing_input(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_LEFT, pygame.K_a):
                if self.lane > 0:
                    self.lane -= 1
                    self.target_x = LANE_X[self.lane]
                    self.facing = -1
            elif event.key in (pygame.K_RIGHT, pygame.K_d):
                if self.lane < 2:
                    self.lane += 1
                    self.target_x = LANE_X[self.lane]
                    self.facing = 1
            elif event.key in (pygame.K_SPACE, pygame.K_UP, pygame.K_w):
                if not self.is_jumping:
                    self.is_jumping = True
                    self.vy = JUMP_VELOCITY

    def update_playing(self):
        # slide toward target lane
        if self.char_x < self.target_x:
            self.char_x = min(self.target_x, self.char_x + LANE_MOVE_SPEED)
        elif self.char_x > self.target_x:
            self.char_x = max(self.target_x, self.char_x - LANE_MOVE_SPEED)

        # jump physics
        if self.is_jumping:
            self.vy += GRAVITY
            self.char_y_offset += self.vy
            if self.char_y_offset >= 0:
                self.char_y_offset = 0
                self.vy = 0
                self.is_jumping = False

        # difficulty ramps up with score
        self.speed = BASE_OBSTACLE_SPEED + self.score * 0.03

        # spawn obstacles
        self.spawn_timer -= 1
        if self.spawn_timer <= 0:
            lane = random.randint(0, 2)
            self.obstacles.append(Obstacle(lane, self.speed))
            self.spawn_timer = random.randint(45, 75)

        # update obstacles + scoring + collision
        player_rect = pygame.Rect(0, 0, 70, 90)
        player_rect.midbottom = (int(self.char_x), int(GROUND_Y + self.char_y_offset))

        for obs in self.obstacles:
            obs.speed = self.speed
            obs.update()
            if not obs.passed and obs.y > GROUND_Y:
                obs.passed = True
                self.score += 1

            if obs.rect().colliderect(player_rect):
                self.state = STATE_GAME_OVER
                if self.music_enabled:
                    pygame.mixer.music.stop()

        self.obstacles = [o for o in self.obstacles if o.y < SCREEN_HEIGHT + OBSTACLE_H]

        self.score += 0.02  # slow passive score for survival time

    def draw_scene(self):
        draw_gradient(self.screen, BG_SKY_TOP, BG_SKY_BOTTOM, 0, GROUND_Y)
        pygame.draw.rect(self.screen, GROUND_COLOR, (0, GROUND_Y, SCREEN_WIDTH, SCREEN_HEIGHT - GROUND_Y))
        for lx in LANE_X:
            pygame.draw.line(self.screen, (255, 255, 255), (lx, GROUND_Y), (lx, SCREEN_HEIGHT), 1)

    def draw_obstacles(self):
        for obs in self.obstacles:
            r = obs.rect()
            pygame.draw.rect(self.screen, OBSTACLE_COLOR, r, border_radius=8)
            pygame.draw.rect(self.screen, (90, 55, 35), r, width=3, border_radius=8)

    def draw_character(self):
        sprite = self.character if self.facing == 1 else pygame.transform.flip(self.character, True, False)
        rect = sprite.get_rect(midbottom=(int(self.char_x), int(GROUND_Y + self.char_y_offset)))
        self.screen.blit(sprite, rect)

    def draw_hud(self):
        score_surf = self.font.render(f"Score: {int(self.score)}", True, (30, 30, 30))
        self.screen.blit(score_surf, (16, 16))
        hint = "LEFT/RIGHT: switch lane   SPACE/UP: jump   M: mute   ESC: quit"
        hint_surf = self.font.render(hint, True, (30, 30, 30))
        self.screen.blit(hint_surf, (16, SCREEN_HEIGHT - 32))

    def draw_menu(self):
        self.draw_scene()
        self.draw_character()
        title = self.font_big.render("Character Runner", True, (40, 40, 40))
        self.screen.blit(title, title.get_rect(center=(SCREEN_WIDTH // 2, 140)))
        prompt = self.font.render("Press SPACE to start", True, (40, 40, 40))
        self.screen.blit(prompt, prompt.get_rect(center=(SCREEN_WIDTH // 2, 220)))
        instructions = [
            "Obstacles will come at you from the top of the screen.",
            "Switch lanes with LEFT/RIGHT (or A/D) to dodge them,",
            "or jump over them with SPACE / UP / W.",
        ]
        for i, line in enumerate(instructions):
            surf = self.font.render(line, True, (60, 60, 60))
            self.screen.blit(surf, surf.get_rect(center=(SCREEN_WIDTH // 2, 280 + i * 28)))

    def draw_game_over(self):
        self.draw_scene()
        self.draw_obstacles()
        self.draw_character()
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 120))
        self.screen.blit(overlay, (0, 0))
        title = self.font_big.render("Game Over", True, (255, 255, 255))
        self.screen.blit(title, title.get_rect(center=(SCREEN_WIDTH // 2, 220)))
        score_surf = self.font.render(f"Final score: {int(self.score)}", True, (255, 255, 255))
        self.screen.blit(score_surf, score_surf.get_rect(center=(SCREEN_WIDTH // 2, 280)))
        prompt = self.font.render("Press R to restart", True, (255, 255, 255))
        self.screen.blit(prompt, prompt.get_rect(center=(SCREEN_WIDTH // 2, 320)))

    def run(self):
        running = True
        while running:
            self.clock.tick(FPS)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    running = False
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_m:
                    if self.music_enabled:
                        if pygame.mixer.music.get_busy():
                            pygame.mixer.music.pause()
                        else:
                            pygame.mixer.music.unpause()

                if self.state == STATE_MENU:
                    self.handle_menu_input(event)
                elif self.state == STATE_PLAYING:
                    self.handle_playing_input(event)
                elif self.state == STATE_GAME_OVER:
                    self.handle_gameover_input(event)

            if self.state == STATE_PLAYING:
                self.update_playing()

            if self.state == STATE_MENU:
                self.draw_menu()
            elif self.state == STATE_PLAYING:
                self.draw_scene()
                self.draw_obstacles()
                self.draw_character()
                self.draw_hud()
            elif self.state == STATE_GAME_OVER:
                self.draw_game_over()

            pygame.display.flip()

        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    Game().run()

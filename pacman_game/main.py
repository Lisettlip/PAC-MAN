from __future__ import annotations

import random
import sys
from collections import deque
from pathlib import Path

import pygame


TILE = 20
COLS = 28
ROWS = 31
HUD_TOP = 50
HUD_BOTTOM = 50
WIDTH = COLS * TILE
HEIGHT = ROWS * TILE + HUD_TOP + HUD_BOTTOM
FPS = 60

BLACK = (0, 0, 0)
WHITE = (245, 245, 245)
YELLOW = (255, 235, 0)
BLUE = (25, 70, 255)
RED = (255, 45, 45)
PINK = (255, 150, 190)
CYAN = (40, 220, 255)
ORANGE = (255, 180, 30)

UP = (0, -1)
DOWN = (0, 1)
LEFT = (-1, 0)
RIGHT = (1, 0)
DIRECTIONS = (UP, LEFT, DOWN, RIGHT)

MAP = (
    "############################",
    "#o...........##...........o#",
    "#.####.#####.##.#####.####.#",
    "#.####.#####.##.#####.####.#",
    "#.####.#####.##.#####.####.#",
    "#..........................#",
    "#.####.##.########.##.####.#",
    "#.####.##.########.##.####.#",
    "#o.....##....##....##.....o#",
    "######.#####.##.#####.######",
    "######.#####.##.#####.######",
    "######.##..........##.######",
    "######.##.###--###.##.######",
    "######.##.#      #.##.######",
    "      ....#      #....      ",
    "######.##.#      #.##.######",
    "######.##.########.##.######",
    "######.##..........##.######",
    "######.##.########.##.######",
    "######.##.########.##.######",
    "#o...........##...........o#",
    "#.####.#####.##.#####.####.#",
    "#.####.#####.##.#####.####.#",
    "#...##................##...#",
    "###.##.##.########.##.##.###",
    "###.##.##.########.##.##.###",
    "#......##....##....##......#",
    "#.##########.##.##########.#",
    "#.##########.##.##########.#",
    "#............P.............#",
    "############################",
)

ASSET_DIR = Path(__file__).resolve().parent / "assets"


def add_pos(a: tuple[int, int], b: tuple[int, int]) -> tuple[int, int]:
    return a[0] + b[0], a[1] + b[1]


def grid_center(pos: tuple[int, int]) -> tuple[int, int]:
    return pos[0] * TILE + TILE // 2, HUD_TOP + pos[1] * TILE + TILE // 2


def load_image(name: str, size: tuple[int, int] = (18, 18)) -> pygame.Surface:
    image = pygame.image.load(ASSET_DIR / name).convert_alpha()
    return pygame.transform.scale(image, size)


class Sounds:
    def __init__(self) -> None:
        self.enabled = True
        self.sounds: dict[str, pygame.mixer.Sound] = {}
        if not pygame.mixer.get_init():
            return
        for key, filename in {
            "munch1": "munch_1.wav",
            "munch2": "munch_2.wav",
            "power": "power_pellet.wav",
            "ghost": "eat_ghost.wav",
            "death": "pacman_death.wav",
            "retreat": "retreating.wav",
        }.items():
            try:
                self.sounds[key] = pygame.mixer.Sound(ASSET_DIR / filename)
                self.sounds[key].set_volume(0.35)
            except pygame.error:
                pass
        try:
            pygame.mixer.music.load(ASSET_DIR / "pacman.mp3")
            pygame.mixer.music.set_volume(0.18)
            pygame.mixer.music.play(-1)
        except pygame.error:
            pass

    def play(self, name: str) -> None:
        if self.enabled and name in self.sounds:
            self.sounds[name].play()

    def toggle(self) -> None:
        self.enabled = not self.enabled
        if pygame.mixer.get_init():
            pygame.mixer.music.set_volume(0.18 if self.enabled else 0.0)


class Maze:
    def __init__(self) -> None:
        self.walls: set[tuple[int, int]] = set()
        self.dots: set[tuple[int, int]] = set()
        self.pellets: set[tuple[int, int]] = set()
        self.gates: set[tuple[int, int]] = set()
        self.player_start = (13, 29)
        for y, row in enumerate(MAP):
            for x, cell in enumerate(row):
                pos = (x, y)
                if cell == "#":
                    self.walls.add(pos)
                elif cell == ".":
                    self.dots.add(pos)
                elif cell == "o":
                    self.pellets.add(pos)
                elif cell == "-":
                    self.gates.add(pos)
                elif cell == "P":
                    self.player_start = pos

    def walkable(self, pos: tuple[int, int], ghost: bool = False) -> bool:
        x, y = pos
        if y == 14 and x in (-1, COLS):
            return True
        if not (0 <= x < COLS and 0 <= y < ROWS):
            return False
        if pos in self.walls:
            return False
        return ghost or pos not in self.gates

    def draw(self, screen: pygame.Surface, blink: bool) -> None:
        for x, y in self.walls:
            rect = pygame.Rect(x * TILE + 2, HUD_TOP + y * TILE + 2, TILE - 4, TILE - 4)
            pygame.draw.rect(screen, BLUE, rect, width=2, border_radius=4)
        for x, y in self.gates:
            pygame.draw.line(screen, PINK, (x * TILE, HUD_TOP + y * TILE + 10),
                             ((x + 1) * TILE, HUD_TOP + y * TILE + 10), 2)
        for pos in self.dots:
            pygame.draw.circle(screen, WHITE, grid_center(pos), 2)
        if blink:
            for pos in self.pellets:
                pygame.draw.circle(screen, WHITE, grid_center(pos), 6)


class MovingActor:
    def __init__(self, maze: Maze, start: tuple[int, int], speed: float) -> None:
        self.maze = maze
        self.start = start
        self.pos = start
        self.direction = (0, 0)
        self.speed = speed
        self.progress = 0.0
        self.from_pos = start
        self.to_pos = start

    def reset(self) -> None:
        self.pos = self.start
        self.direction = (0, 0)
        self.progress = 0.0
        self.from_pos = self.start
        self.to_pos = self.start

    def begin_step(self, direction: tuple[int, int], ghost: bool = False) -> bool:
        target = add_pos(self.pos, direction)
        if not self.maze.walkable(target, ghost):
            return False
        self.direction = direction
        self.from_pos = self.pos
        self.to_pos = target
        self.progress = 0.0001
        return True

    def advance(self, dt: float) -> bool:
        if self.progress <= 0:
            return False
        self.progress += self.speed * dt
        if self.progress < 1:
            return False
        self.pos = self.to_pos
        if self.pos[1] == 14:
            if self.pos[0] < 0:
                self.pos = (COLS - 1, 14)
            elif self.pos[0] >= COLS:
                self.pos = (0, 14)
        self.progress = 0.0
        return True

    def pixel_pos(self) -> tuple[float, float]:
        if self.progress <= 0:
            return grid_center(self.pos)
        ax, ay = grid_center(self.from_pos)
        bx, by = grid_center(self.to_pos)
        t = min(self.progress, 1.0)
        return ax + (bx - ax) * t, ay + (by - ay) * t


class Player(MovingActor):
    def __init__(self, maze: Maze) -> None:
        super().__init__(maze, maze.player_start, 7.4)
        self.wanted_direction = LEFT
        self.animation = 0.0
        self.frames = {
            RIGHT: [load_image("right1.png"), load_image("right2.png")],
            LEFT: [load_image("left1.png"), load_image("left2.png")],
            UP: [load_image("up1.png"), load_image("up2.png")],
            DOWN: [load_image("down1.png"), load_image("down2.png")],
        }

    def update(self, dt: float) -> None:
        self.animation += dt * 10
        arrived = self.advance(dt)
        if self.progress <= 0 or arrived:
            if self.maze.walkable(add_pos(self.pos, self.wanted_direction)):
                self.begin_step(self.wanted_direction)
            elif self.maze.walkable(add_pos(self.pos, self.direction)):
                self.begin_step(self.direction)

    def draw(self, screen: pygame.Surface) -> None:
        direction = self.direction if self.direction != (0, 0) else LEFT
        frame = self.frames[direction][int(self.animation) % 2]
        screen.blit(frame, frame.get_rect(center=self.pixel_pos()))


class Ghost(MovingActor):
    STARTS = ((12, 14), (13, 14), (14, 14), (15, 14))
    NAMES = ("Blinky", "Pinky", "Inky", "Clyde")
    COLORS = (RED, PINK, CYAN, ORANGE)
    PREFIXES = ("", " (3)", " (2)", " (1)")

    def __init__(self, maze: Maze, index: int) -> None:
        super().__init__(maze, self.STARTS[index], 5.0 + index * 0.15)
        self.index = index
        self.name = self.NAMES[index]
        suffix = self.PREFIXES[index]
        right_first = f"right2{suffix}.png" if index == 1 else f"right1{suffix}.png"
        self.frames = {
            RIGHT: [load_image(right_first), load_image(f"right2{suffix}.png")],
            LEFT: [load_image(f"left1{suffix}.png"), load_image(f"left2{suffix}.png")],
            UP: [load_image(f"up1{suffix}.png"), load_image(f"up2{suffix}.png")],
            DOWN: [load_image(f"down1{suffix}.png"), load_image(f"down2{suffix}.png")],
        }
        self.scared_frames = [load_image("scared_1.png"), load_image("scared_2.png")]
        self.eyes = {
            RIGHT: load_image("eyes_right.png"), LEFT: load_image("eyes_left.png"),
            UP: load_image("eyes_up.png"), DOWN: load_image("eyes_down.png"),
        }
        self.animation = random.random() * 2
        self.eaten = False

    def reset(self) -> None:
        super().reset()
        self.eaten = False

    def choose_target(self, player: Player) -> tuple[int, int]:
        if self.index == 0:
            return player.pos
        if self.index == 1:
            return add_pos(player.pos, (player.direction[0] * 3, player.direction[1] * 3))
        if self.index == 2:
            return (player.pos[0], max(1, player.pos[1] - 4))
        distance = abs(self.pos[0] - player.pos[0]) + abs(self.pos[1] - player.pos[1])
        return player.pos if distance > 8 else (1, ROWS - 2)

    def bfs_direction(self, target: tuple[int, int], flee: bool) -> tuple[int, int]:
        options = [d for d in DIRECTIONS if self.maze.walkable(add_pos(self.pos, d), True)]
        reverse = (-self.direction[0], -self.direction[1])
        if len(options) > 1 and reverse in options:
            options.remove(reverse)
        if not options:
            return reverse
        if flee:
            return max(options, key=lambda d: abs(add_pos(self.pos, d)[0] - target[0]) +
                       abs(add_pos(self.pos, d)[1] - target[1]))

        target = (min(COLS - 1, max(0, target[0])), min(ROWS - 1, max(0, target[1])))
        queue = deque([self.pos])
        parents: dict[tuple[int, int], tuple[int, int] | None] = {self.pos: None}
        destination = self.pos
        while queue:
            current = queue.popleft()
            destination = current
            if current == target:
                break
            for direction in DIRECTIONS:
                neighbour = add_pos(current, direction)
                if neighbour not in parents and self.maze.walkable(neighbour, True):
                    parents[neighbour] = current
                    queue.append(neighbour)
        while parents.get(destination) not in (None, self.pos):
            destination = parents[destination]  # type: ignore[assignment]
        direction = (destination[0] - self.pos[0], destination[1] - self.pos[1])
        return direction if direction in options else random.choice(options)

    def update(self, dt: float, player: Player, frightened: bool) -> None:
        self.animation += dt * 8
        arrived = self.advance(dt)
        if self.progress <= 0 or arrived:
            if self.eaten and self.pos == self.start:
                self.eaten = False
            target = self.start if self.eaten else self.choose_target(player)
            self.begin_step(self.bfs_direction(target, frightened and not self.eaten), True)

    def draw(self, screen: pygame.Surface, frightened: bool) -> None:
        direction = self.direction if self.direction != (0, 0) else LEFT
        if self.eaten:
            frame = self.eyes[direction]
        elif frightened:
            frame = self.scared_frames[int(self.animation) % 2]
        else:
            frame = self.frames[direction][int(self.animation) % 2]
        screen.blit(frame, frame.get_rect(center=self.pixel_pos()))


class Game:
    def __init__(self) -> None:
        pygame.init()
        try:
            pygame.mixer.init()
        except pygame.error:
            pass
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Pac-Man - kooliprojekt")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("arialblack", 20)
        self.big_font = pygame.font.SysFont("arialblack", 42)
        self.sounds = Sounds()
        self.state = "start"
        self.paused = False
        self.high_score = 0
        self.reset_game()

    def reset_game(self) -> None:
        self.maze = Maze()
        self.player = Player(self.maze)
        self.ghosts = [Ghost(self.maze, index) for index in range(4)]
        self.score = 0
        self.lives = 3
        self.frightened_until = 0
        self.ghost_combo = 0
        self.munch_toggle = False

    def reset_positions(self) -> None:
        self.player.reset()
        self.player.wanted_direction = LEFT
        for ghost in self.ghosts:
            ghost.reset()

    def text(self, value: str, pos: tuple[int, int], color=WHITE,
             center: bool = False, big: bool = False) -> None:
        surface = (self.big_font if big else self.font).render(value, True, color)
        rect = surface.get_rect(center=pos) if center else surface.get_rect(topleft=pos)
        self.screen.blit(surface, rect)

    def handle_events(self) -> bool:
        key_directions = {
            pygame.K_UP: UP, pygame.K_w: UP, pygame.K_DOWN: DOWN, pygame.K_s: DOWN,
            pygame.K_LEFT: LEFT, pygame.K_a: LEFT, pygame.K_RIGHT: RIGHT, pygame.K_d: RIGHT,
        }
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return False
                if event.key == pygame.K_m:
                    self.sounds.toggle()
                elif event.key == pygame.K_p and self.state == "play":
                    self.paused = not self.paused
                elif event.key in (pygame.K_RETURN, pygame.K_SPACE) and self.state != "play":
                    self.reset_game()
                    self.state = "play"
                elif event.key in key_directions and self.state == "play":
                    self.player.wanted_direction = key_directions[event.key]
        return True

    def collect_items(self) -> None:
        pos = self.player.pos
        if pos in self.maze.dots:
            self.maze.dots.remove(pos)
            self.score += 10
            self.munch_toggle = not self.munch_toggle
            self.sounds.play("munch2" if self.munch_toggle else "munch1")
        if pos in self.maze.pellets:
            self.maze.pellets.remove(pos)
            self.score += 50
            self.frightened_until = pygame.time.get_ticks() + 8000
            self.ghost_combo = 0
            self.sounds.play("power")

    def check_ghost_collisions(self) -> None:
        frightened = pygame.time.get_ticks() < self.frightened_until
        px, py = self.player.pixel_pos()
        for ghost in self.ghosts:
            gx, gy = ghost.pixel_pos()
            if (px - gx) ** 2 + (py - gy) ** 2 > 13 ** 2:
                continue
            if frightened and not ghost.eaten:
                ghost.eaten = True
                self.ghost_combo += 1
                self.score += 200 * (2 ** (self.ghost_combo - 1))
                self.sounds.play("ghost")
            elif not ghost.eaten:
                self.lives -= 1
                self.sounds.play("death")
                if self.lives <= 0:
                    self.high_score = max(self.high_score, self.score)
                    self.state = "gameover"
                else:
                    self.reset_positions()
                    pygame.time.delay(650)
                return

    def update(self, dt: float) -> None:
        if self.state != "play" or self.paused:
            return
        self.player.update(dt)
        frightened = pygame.time.get_ticks() < self.frightened_until
        for ghost in self.ghosts:
            ghost.update(dt, self.player, frightened)
        self.collect_items()
        self.check_ghost_collisions()
        if not self.maze.dots and not self.maze.pellets:
            self.high_score = max(self.high_score, self.score)
            self.state = "won"

    def draw_play(self) -> None:
        now = pygame.time.get_ticks()
        frightened = now < self.frightened_until
        self.text(f"SKOOR  {self.score}", (12, 12), YELLOW)
        self.text(f"REKORD  {max(self.high_score, self.score)}", (WIDTH - 190, 12))
        self.maze.draw(self.screen, (now // 250) % 2 == 0)
        self.player.draw(self.screen)
        for ghost in self.ghosts:
            ghost.draw(self.screen, frightened)
        self.text("ELUD", (12, HEIGHT - 38))
        life = self.player.frames[RIGHT][0]
        for index in range(self.lives):
            self.screen.blit(life, (80 + index * 24, HEIGHT - 38))
        self.text("P paus   M heli", (WIDTH - 190, HEIGHT - 38), (170, 170, 170))
        if self.paused:
            self.overlay("PAUS", "P vajutamisel mäng jätkub")

    def overlay(self, title: str, subtitle: str) -> None:
        panel = pygame.Surface((470, 170), pygame.SRCALPHA)
        panel.fill((30, 30, 30, 225))
        self.screen.blit(panel, panel.get_rect(center=(WIDTH // 2, HEIGHT // 2)))
        self.text(title, (WIDTH // 2, HEIGHT // 2 - 35), YELLOW, True, True)
        self.text(subtitle, (WIDTH // 2, HEIGHT // 2 + 35), WHITE, True)

    def draw(self) -> None:
        self.screen.fill(BLACK)
        if self.state == "start":
            self.text("PAC-MAN", (WIDTH // 2, 180), YELLOW, True, True)
            self.text("Söö kõik täpid ja väldi kummitusi", (WIDTH // 2, 285), WHITE, True)
            self.text("Alustamiseks vajuta ENTER või SPACE", (WIDTH // 2, 350), CYAN, True)
            self.text("Liikumine: nooled või WASD", (WIDTH // 2, 400), (180, 180, 180), True)
        else:
            self.draw_play()
            if self.state == "gameover":
                self.overlay("MÄNG LÄBI", "Uueks mänguks vajuta ENTER")
            elif self.state == "won":
                self.overlay("VÕIT!", "Uueks mänguks vajuta ENTER")
        pygame.display.flip()

    def run(self) -> None:
        running = True
        while running:
            dt = min(self.clock.tick(FPS) / 1000.0, 0.05)
            running = self.handle_events()
            self.update(dt)
            self.draw()
        pygame.quit()


if __name__ == "__main__":
    try:
        Game().run()
    except FileNotFoundError as error:
        print(f"Puuduv fail: {error}")
        sys.exit(1)

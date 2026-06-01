# renderer.py – zeichnet alles auf den Bildschirm

import pygame
from constants import (
    WIDTH, HEIGHT, COLS, ROWS, CELL, MARGIN,
    BG, GRID, HEAD_COL, BODY_COL, EYE_COL,
    TEXT_LIGHT, TEXT_DIM, TEXT_GREEN, TEXT_RED
)


class Renderer:
    def __init__(self, screen):
        self.screen = screen
        self.f_big   = pygame.font.SysFont('Consolas, monospace', 24, bold=True)
        self.f_small = pygame.font.SysFont('Consolas, monospace', 13)
        self.f_title = pygame.font.SysFont('Consolas, monospace', 36, bold=True)
        self.f_sub   = pygame.font.SysFont('Consolas, monospace', 15)

    def _text(self, txt, font, color, cx, cy):
        img = font.render(txt, True, color)
        self.screen.blit(img, img.get_rect(center=(cx, cy)))

    def draw_background(self):
        self.screen.fill(BG)
        # Gitterlinien
        for x in range(COLS + 1):
            pygame.draw.line(self.screen, GRID,
                             (x * CELL, MARGIN), (x * CELL, MARGIN + ROWS * CELL))
        for y in range(ROWS + 1):
            pygame.draw.line(self.screen, GRID,
                             (0, MARGIN + y * CELL), (WIDTH, MARGIN + y * CELL))

    def draw_hud(self, score, best):
        # Trennlinie
        pygame.draw.line(self.screen, GRID, (0, MARGIN - 4), (WIDTH, MARGIN - 4), 1)
        # Score links, Best rechts
        self._text('SCORE', self.f_small, TEXT_DIM,   WIDTH // 4,     14)
        self._text(str(score), self.f_big, TEXT_LIGHT, WIDTH // 4,     36)
        self._text('BEST',  self.f_small, TEXT_DIM,   WIDTH * 3 // 4, 14)
        self._text(str(best),  self.f_big, TEXT_LIGHT, WIDTH * 3 // 4, 36)

    def draw_snake(self, snake):
        for i, (col, row) in enumerate(snake.body):
            color = HEAD_COL if i == 0 else BODY_COL
            rect  = pygame.Rect(col * CELL + 2, MARGIN + row * CELL + 2,
                                 CELL - 4, CELL - 4)
            pygame.draw.rect(self.screen, color, rect, border_radius=5)

        # Augen
        hcol, hrow = snake.head
        dx, dy = snake.dir
        px, py = -dy, dx   # senkrechter Vektor zur Fahrtrichtung
        for sign in (+1, -1):
            ex = hcol * CELL + CELL // 2 + dx * (CELL // 2 - 6) + sign * px * 4
            ey = MARGIN + hrow * CELL + CELL // 2 + dy * (CELL // 2 - 6) + sign * py * 4
            pygame.draw.circle(self.screen, EYE_COL, (int(ex), int(ey)), 3)

    def draw_overlay(self, title, lines, title_color=TEXT_GREEN):
        # Dunkle Fläche über dem Spielfeld
        surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        surf.fill((10, 12, 18, 180))
        self.screen.blit(surf, (0, 0))

        # Rahmen
        bw, bh = 340, 100 + len(lines) * 34
        bx = (WIDTH - bw) // 2
        by = (HEIGHT - bh) // 2
        pygame.draw.rect(self.screen, (22, 27, 42), (bx, by, bw, bh), border_radius=10)
        pygame.draw.rect(self.screen, TEXT_GREEN,   (bx, by, bw, bh), width=2, border_radius=10)

        self._text(title, self.f_title, title_color, WIDTH // 2, by + 46)
        for i, line in enumerate(lines):
            self._text(line, self.f_sub, TEXT_DIM, WIDTH // 2, by + 82 + i * 34)

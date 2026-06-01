# food.py – Klasse für den Apfel

import random
import pygame
from constants import COLS, ROWS, CELL, MARGIN, FOOD_COL


class Food:
    def __init__(self, occupied):
        self.pos = self._random(occupied)

    def _random(self, occupied):
        # Solange würfeln, bis eine freie Zelle gefunden wird
        while True:
            p = (random.randint(0, COLS - 1), random.randint(0, ROWS - 1))
            if p not in occupied:
                return p

    def respawn(self, occupied):
        self.pos = self._random(occupied)

    def draw(self, screen):
        col, row = self.pos
        cx = col * CELL + CELL // 2
        cy = MARGIN + row * CELL + CELL // 2
        pygame.draw.circle(screen, FOOD_COL, (cx, cy), CELL // 2 - 5)

# game_logic.py – Spielzustand und Logik

import pygame
from constants import SPEED
from snake import Snake
from food  import Food


class GameLogic:

    DIR_KEYS = {
        pygame.K_UP:    (0, -1),
        pygame.K_w:     (0, -1),
        pygame.K_DOWN:  (0,  1),
        pygame.K_s:     (0,  1),
        pygame.K_LEFT:  (-1, 0),
        pygame.K_a:     (-1, 0),
        pygame.K_RIGHT: (1,  0),
        pygame.K_d:     (1,  0),
    }

    def __init__(self):
        self.best  = 0
        self.state = 'menu'   # menu | running | paused | dead
        self._new()

    def _new(self):
        self.snake    = Snake()
        self.food     = Food(self.snake.cells)
        self.score    = 0
        self._acc     = 0.0   # akkumulierte Zeit in Tick-Einheiten
        self._speed   = float(SPEED)

    def handle_event(self, event):
        if event.type != pygame.KEYDOWN:
            return
        k = event.key

        if self.state == 'menu':
            if k in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_r):
                self._new()
                self.state = 'running'

        elif self.state == 'running':
            if k in self.DIR_KEYS:
                self.snake.turn(self.DIR_KEYS[k])
            elif k in (pygame.K_p, pygame.K_SPACE):
                self.state = 'paused'
            elif k == pygame.K_r:
                self._new()

        elif self.state == 'paused':
            if k in (pygame.K_p, pygame.K_SPACE):
                self.state = 'running'
            elif k == pygame.K_r:
                self._new(); self.state = 'running'

        elif self.state == 'dead':
            if k in (pygame.K_r, pygame.K_RETURN, pygame.K_SPACE):
                self._new(); self.state = 'running'

    def update(self, dt):
        if self.state != 'running':
            return
        self._acc += dt * self._speed
        while self._acc >= 1.0:
            self._acc -= 1.0
            self._tick()

    def _tick(self):
        if not self.snake.step():
            self.best  = max(self.best, self.score)
            self.state = 'dead'
            return
        if self.snake.head == self.food.pos:
            self.snake.eat()
            self.score += 1
            self.food.respawn(self.snake.cells)

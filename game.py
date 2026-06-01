# game.py – Einstiegspunkt, Hauptschleife

import sys
import pygame

from constants  import WIDTH, HEIGHT, FPS, TEXT_GREEN, TEXT_RED, TEXT_DIM
from game_logic import GameLogic
from renderer   import Renderer


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption('Snake')
    clock = pygame.time.Clock()

    logic    = GameLogic()
    renderer = Renderer(screen)

    while True:
        dt = clock.tick(FPS) / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                pygame.quit(); sys.exit()
            logic.handle_event(event)

        logic.update(dt)

        renderer.draw_background()
        renderer.draw_hud(logic.score, logic.best)
        logic.food.draw(screen)
        renderer.draw_snake(logic.snake)

        if logic.state == 'menu':
            renderer.draw_overlay('SNAKE',
                                  ['ENTER  →  Start'])

        elif logic.state == 'paused':
            renderer.draw_overlay('PAUSE',
                                  ['LEERTASTE  →  Weiter', 'R  →  Neustart'])

        elif logic.state == 'dead':
            renderer.draw_overlay('GAME OVER',
                                  [f'Score: {logic.score}',
                                   'R  ·  ENTER  →  Neustart'],
                                  title_color=TEXT_RED)

        pygame.display.flip()


if __name__ == '__main__':
    main()

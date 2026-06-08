# main.py – Einstiegspunkt des Spiels

import sys      # Für sys.exit() – Programm sauber beenden
import pygame   # Spiel-Framework
from game import DB, GameLogic, Renderer, LoginScreen, WIDTH, HEIGHT, FPS, T_RED
# Alle benötigten Klassen und Konstanten aus game.py importieren


def main():
    pygame.init()   # Pygame und alle seine Module initialisieren (muss als erstes aufgerufen werden)
    screen = pygame.display.set_mode((WIDTH, HEIGHT))   # Spielfenster mit berechneter Größe erstellen
    pygame.display.set_caption('Snake')                 # Fenstertitel setzen
    clock  = pygame.time.Clock()                        # Uhr-Objekt für Framerate-Steuerung

    db       = DB()                     # Datenbankverbindung öffnen (erstellt snake.db falls nötig)
    login    = LoginScreen(screen, db)  # Login-Screen erstellen (braucht Fenster und DB)
    user     = None                     # Aktuell eingeloggter User (None = niemand eingeloggt)
    logic    = None                     # Spiellogik (None bis jemand eingeloggt ist)
    renderer = Renderer(screen)         # Renderer erstellen (zeichnet Spielfeld, Schlange usw.)

    while True:                         # Hauptschleife – läuft bis das Programm beendet wird
        dt = clock.tick(FPS) / 1000.0   # Warten bis zum nächsten Frame, dt = vergangene Zeit in Sekunden

        for event in pygame.event.get():    # Alle seit dem letzten Frame aufgelaufenen Events abholen
            if event.type == pygame.QUIT:
                db.conn.close(); pygame.quit(); sys.exit()
                # Fenster-X geklickt → DB schließen, Pygame beenden, Programm beenden

            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                # ESC-Taste gedrückt
                if user:
                    user, logic = None, None            # Benutzer ausloggen (Variablen zurücksetzen)
                    login = LoginScreen(screen, db)     # Frischen Login-Screen erstellen
                else:
                    db.conn.close(); pygame.quit(); sys.exit()
                    # Im Login-Screen: ESC beendet das Programm

            if user is None:
                # Noch kein Benutzer eingeloggt → Login-Screen verarbeitet Events
                result = login.handle_event(event)      # Event an Login-Screen weiterleiten
                if result:                              # Login-Screen gibt User-Dict zurück bei Erfolg
                    user  = result                      # Eingeloggten User speichern
                    logic = GameLogic(db, user)         # Spiellogik mit DB und User erstellen
            else:
                logic.handle_event(event)               # Eingeloggt → Spiellogik verarbeitet Events

        if user is None:
            # Login-Phase: Update und Zeichnen des Login-Screens
            login.update(dt)    # Cursor-Blink und andere zeitbasierte Animationen aktualisieren
            login.draw()        # Login-Screen auf den Bildschirm zeichnen
        else:
            # Spiel-Phase: Update und Zeichnen des Spiels
            logic.update(dt)                            # Spielzustand einen Schritt weiterführen
            renderer.draw_background()                  # Hintergrund und Gitter zeichnen
            renderer.draw_hud(logic.score, logic.best, user['username'])
            # Punktestand, Highscore und Username-Zeile zeichnen
            logic.food.draw(screen)                     # Apfel zeichnen
            renderer.draw_snake(logic.snake)            # Schlange zeichnen

            if logic.state == 'menu':
                renderer.draw_overlay('SNAKE', ['ENTER  →  Start'])
                # Startmenü-Overlay anzeigen
            elif logic.state == 'paused':
                renderer.draw_overlay('PAUSE', ['LEERTASTE  →  Weiter', 'R  →  Neustart'])
                # Pause-Overlay anzeigen
            elif logic.state == 'dead':
                renderer.draw_overlay('GAME OVER',
                    [f'Score: {logic.score}', f'Best: {logic.best}', 'R · ENTER  →  Neustart'],
                    title_color=T_RED)
                # Game-Over-Overlay mit aktuellem Score und Highscore anzeigen

        pygame.display.flip()   # Alles was gezeichnet wurde auf den Bildschirm übertragen (Buffer-Swap)


if __name__ == '__main__':
    main()  # main() nur ausführen wenn diese Datei direkt gestartet wird (nicht wenn importiert)

# game.py – Alle Klassen: DB, Snake, Food, Renderer, LoginScreen, GameLogic

import random    # Für zufällige Apfel-Positionen
import sqlite3   # Eingebaute Python-Datenbank (keine Installation nötig)
import hashlib   # Zum sicheren Hashen von Passwörtern
import os        # Für os.urandom() – zufälligen Salt erzeugen
import pygame    # Spiel-Framework für Fenster, Grafik und Eingaben


# ──────────────────────────────────────────────
# KONSTANTEN  –  feste Werte für das gesamte Spiel
# ──────────────────────────────────────────────

COLS   = 9          # Anzahl der Spalten im Spielfeld
ROWS   = 9          # Anzahl der Zeilen im Spielfeld
CELL   = 44         # Größe einer Zelle in Pixeln
MARGIN = 55         # Platz oben für HUD (Punkteanzeige)
WIDTH  = COLS * CELL              # Fensterbreite in Pixeln
HEIGHT = ROWS * CELL + MARGIN     # Fensterhöhe inkl. HUD
FPS    = 60         # Bildwiederholrate (Frames pro Sekunde)
SPEED  = 7          # Schritte der Schlange pro Sekunde

BG        = (15,  17,  26)   # Hintergrundfarbe (sehr dunkles Blau)
GRID      = (60,  70,  95)   # Gitterlinie-Farbe
HEAD_COL  = (74,  222, 128)  # Farbe des Schlangenkopfes (helles Grün)
BODY_COL  = (34,  197, 94)   # Farbe des Schlangenkörpers (dunkleres Grün)
EYE_COL   = (10,  12,  18)   # Farbe der Augen (fast schwarz)
FOOD_COL  = (249, 115, 22)   # Farbe des Apfels (orange)
T_LIGHT   = (229, 231, 235)  # Helle Textfarbe (fast weiß)
T_DIM     = (75,  85,  99)   # Gedimmte Textfarbe (grau)
T_GREEN   = (74,  222, 128)  # Grüne Textfarbe (Akzentfarbe)
T_RED     = (239, 68,  68)   # Rote Textfarbe (Game Over)
BOX_BG    = (22,  27,  42)   # Hintergrund von Overlay-Boxen


# ──────────────────────────────────────────────
# DATENBANK
# ──────────────────────────────────────────────

class DB:
    """Speichert Benutzer und Highscores in einer lokalen SQLite-Datei."""

    def __init__(self, path="snake.db"):
        self.conn = sqlite3.connect(path)   # Datenbankdatei öffnen (wird erstellt falls nicht vorhanden)
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,  -- eindeutige ID, automatisch hochzählen
                username  TEXT UNIQUE NOT NULL,               -- Benutzername, darf nicht doppelt vorkommen
                salt      TEXT NOT NULL,                      -- zufälliger Salt für das Passwort-Hashing
                password  TEXT NOT NULL,                      -- gehashtes Passwort (kein Klartext!)
                highscore INTEGER DEFAULT 0                   -- Highscore, startet bei 0
            )
        """)                                # SQL-Befehl: Tabelle anlegen falls noch nicht vorhanden
        self.conn.commit()                  # Änderungen in die Datei schreiben

    def _hash(self, password, salt):
        return hashlib.sha256((salt + password).encode()).hexdigest()
        # Salt + Passwort zusammenfügen, als Bytes kodieren, SHA-256 hashen, als Hex-String zurückgeben

    def register(self, username, password):
        """Neuen Benutzer anlegen. Gibt (True, '') oder (False, Fehlermeldung) zurück."""
        if len(username.strip()) < 2:               # Username zu kurz → Fehler
            return False, "Username zu kurz"
        if len(password) < 4:                       # Passwort zu kurz → Fehler
            return False, "Passwort zu kurz (min. 4)"
        salt = os.urandom(16).hex()                 # 16 zufällige Bytes als Hex-String (z.B. "3f8a2b...")
        try:
            self.conn.execute(
                "INSERT INTO users (username, salt, password) VALUES (?,?,?)",
                # Fragezeichen sind Platzhalter → schützt vor SQL-Injection
                (username.strip(), salt, self._hash(password, salt))
                # Username (ohne Leerzeichen), Salt und gehashtes Passwort einfügen
            )
            self.conn.commit()                      # Änderungen speichern
            return True, ""                         # Erfolg zurückgeben
        except sqlite3.IntegrityError:              # Tritt auf wenn Username bereits existiert (UNIQUE)
            return False, "Username vergeben"

    def login(self, username, password):
        """Login prüfen. Gibt User-Dict zurück oder None bei falschem Login."""
        row = self.conn.execute(
            "SELECT id, username, salt, password, highscore FROM users WHERE username=?",
            # Benutzerzeile anhand des Usernames suchen
            (username.strip(),)                     # Komma macht es zu einem Tuple (Pflicht für sqlite3)
        ).fetchone()                                # Erste (und einzige) passende Zeile holen
        if row and self._hash(password, row[2]) == row[3]:
            # Zeile gefunden UND eingegebenes Passwort ergibt denselben Hash wie gespeichert
            return {"id": row[0], "username": row[1], "highscore": row[4]}
            # Benutzer-Dict mit ID, Name und Highscore zurückgeben
        return None                                 # Kein Treffer → Login fehlgeschlagen

    def save_highscore(self, user_id, score):
        self.conn.execute(
            "UPDATE users SET highscore=? WHERE id=? AND ?>highscore",
            # Highscore nur überschreiben wenn neuer Score größer ist als der gespeicherte
            (score, user_id, score)                 # Werte für die drei Fragezeichen
        )
        self.conn.commit()                          # Änderungen in Datei schreiben

        return self.conn.execute()
# ──────────────────────────────────────────────
# SNAKE
# ──────────────────────────────────────────────

class Snake:
    def __init__(self):
        cx, cy = COLS // 2, ROWS // 2              # Startposition: Mitte des Spielfelds
        self.body = [(cx, cy), (cx-1, cy), (cx-2, cy)]
        # Körper als Liste von (Spalte, Zeile)-Tupeln, Index 0 = Kopf
        self.dir  = (1, 0)                          # Aktuelle Richtung: nach rechts
        self.next = (1, 0)                          # Nächste Richtung (durch Tastendruck gesetzt)
        self.grew = False                           # Flag: soll die Schlange beim nächsten Schritt wachsen?

    def turn(self, d):
        if (d[0] + self.dir[0], d[1] + self.dir[1]) != (0, 0):
            # 180°-Drehung verhindern: Summe von neuer + alter Richtung wäre (0,0) bei Umkehr
            self.next = d                           # Neue Richtung vormerken (gilt ab nächstem Schritt)

    def step(self):
        self.dir = self.next                        # Vorgemerkte Richtung übernehmen
        head = (self.body[0][0] + self.dir[0], self.body[0][1] + self.dir[1])
        # Neue Kopfposition berechnen: aktueller Kopf + Richtungsvektor
        if not (0 <= head[0] < COLS and 0 <= head[1] < ROWS):
            return False                            # Kopf außerhalb des Spielfelds → Kollision
        if head in self.body:
            return False                            # Kopf trifft eigenen Körper → Kollision
        self.body.insert(0, head)                   # Neuen Kopf vorne einfügen
        if self.grew:
            self.grew = False                       # Wachstums-Flag zurücksetzen (Schwanz bleibt)
        else:
            self.body.pop()                         # Letztes Körperteil entfernen (normale Bewegung)
        return True                                 # Schritt erfolgreich

    def eat(self):
        self.grew = True                            # Beim nächsten step() wird der Schwanz nicht entfernt

    @property
    def head(self):
        return self.body[0]                         # Kopf ist immer das erste Element der body-Liste

    @property
    def cells(self):
        return set(self.body)                       # Alle belegten Zellen als Set (für schnelle Suche)


# ──────────────────────────────────────────────
# FOOD
# ──────────────────────────────────────────────

class Food:
    def __init__(self, occupied):
        self.pos = self._rand(occupied)             # Beim Start sofort eine freie Position suchen

    def _rand(self, occupied):
        while True:                                 # Wiederholen bis eine freie Zelle gefunden wird
            p = (random.randint(0, COLS-1), random.randint(0, ROWS-1))
            # Zufällige Spalte und Zeile innerhalb des Spielfelds
            if p not in occupied:                   # Nur nehmen wenn die Zelle nicht von der Schlange belegt ist
                return p

    def respawn(self, occupied):
        self.pos = self._rand(occupied)             # Neue Position suchen nachdem der Apfel gefressen wurde

    def draw(self, screen):
        col, row = self.pos                         # Spalte und Zeile der Apfelposition auspacken
        pygame.draw.circle(screen, FOOD_COL,
                           (col*CELL + CELL//2, MARGIN + row*CELL + CELL//2),
                           # Mittelpunkt der Zelle berechnen (Pixel-Koordinaten)
                           CELL//2 - 5)             # Radius: etwas kleiner als die halbe Zellgröße


# ──────────────────────────────────────────────
# RENDERER
# ──────────────────────────────────────────────

class Renderer:
    def __init__(self, screen):
        self.screen  = screen                                              # Referenz auf das Pygame-Fenster
        self.f_big   = pygame.font.SysFont('Consolas,monospace', 24, bold=True)  # Große Schrift für Score-Zahlen
        self.f_small = pygame.font.SysFont('Consolas,monospace', 13)             # Kleine Schrift für Labels
        self.f_title = pygame.font.SysFont('Consolas,monospace', 36, bold=True)  # Titelschrift für Overlays
        self.f_sub   = pygame.font.SysFont('Consolas,monospace', 15)             # Untertext in Overlays
        self.f_tiny  = pygame.font.SysFont('Consolas,monospace', 11)             # Sehr kleine Schrift (Username)

    def _c(self, txt, font, color, cx, cy):
        s = font.render(txt, True, color)           # Text als Surface rendern (True = Anti-Aliasing)
        self.screen.blit(s, s.get_rect(center=(cx, cy)))
        # Surface auf den Bildschirm zeichnen, zentriert am Punkt (cx, cy)

    def draw_background(self):
        self.screen.fill(BG)                        # Gesamten Hintergrund mit der BG-Farbe füllen
        for x in range(COLS + 1):                   # Für jede Spalte (inkl. rechter Rand)
            pygame.draw.line(self.screen, GRID, (x*CELL, MARGIN), (x*CELL, MARGIN+ROWS*CELL))
            # Vertikale Gitterlinie von oben (MARGIN) bis unten zeichnen
        for y in range(ROWS + 1):                   # Für jede Zeile (inkl. unterer Rand)
            pygame.draw.line(self.screen, GRID, (0, MARGIN+y*CELL), (WIDTH, MARGIN+y*CELL))
            # Horizontale Gitterlinie von links bis rechts zeichnen

    def draw_hud(self, score, best, username=""):
        pygame.draw.line(self.screen, GRID, (0, MARGIN-4), (WIDTH, MARGIN-4), 1)
        # Trennlinie zwischen HUD-Bereich und Spielfeld
        self._c('SCORE',    self.f_small, T_DIM,   WIDTH//4,   14)   # Label "SCORE" links
        self._c(str(score), self.f_big,   T_LIGHT, WIDTH//4,   36)   # Aktuelle Punktzahl links
        self._c('BEST',     self.f_small, T_DIM,   WIDTH*3//4, 14)   # Label "BEST" rechts
        self._c(str(best),  self.f_big,   T_LIGHT, WIDTH*3//4, 36)   # Highscore rechts
        if username:                                                   # Username nur anzeigen wenn vorhanden
            s = self.f_tiny.render(f'▸ {username}  ESC=Logout', True, (45, 52, 70))
            # Username-Text als Surface rendern
            self.screen.blit(s, (WIDTH//2 - s.get_width()//2, 4))    # Zentriert ganz oben platzieren

    def draw_snake(self, snake):
        for i, (col, row) in enumerate(snake.body):        # Über alle Körperteile iterieren
            color = HEAD_COL if i == 0 else BODY_COL       # Index 0 = Kopf → andere Farbe
            pygame.draw.rect(self.screen, color,
                             pygame.Rect(col*CELL+2, MARGIN+row*CELL+2, CELL-4, CELL-4),
                             # Rechteck: 2px Abstand zum Zellenrand auf jeder Seite
                             border_radius=5)               # Abgerundete Ecken
        hcol, hrow = snake.head                             # Kopfposition auspacken
        dx, dy = snake.dir                                  # Bewegungsrichtung auspacken
        px, py = -dy, dx                                    # Senkrechter Vektor (90° zur Bewegung)
        for sign in (+1, -1):                               # Zwei Augen: links (+1) und rechts (-1)
            ex = hcol*CELL + CELL//2 + dx*(CELL//2-6) + sign*px*4
            # X-Position des Auges: Zellmitte + Versatz in Bewegungsrichtung + seitlicher Versatz
            ey = MARGIN + hrow*CELL + CELL//2 + dy*(CELL//2-6) + sign*py*4
            # Y-Position des Auges (gleiche Logik, Y-Achse)
            pygame.draw.circle(self.screen, EYE_COL, (int(ex), int(ey)), 3)
            # Auge als kleinen Kreis zeichnen

    def draw_overlay(self, title, lines, title_color=T_GREEN):
        surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        # Neue transparente Surface in Fenstergröße erstellen (SRCALPHA = Alpha-Kanal aktivieren)
        surf.fill((10, 12, 18, 180))                        # Mit halbtransparentem Dunkel füllen (180/255)
        self.screen.blit(surf, (0, 0))                      # Transparente Fläche über Spielfeld legen
        bw = 340                                            # Breite der Overlay-Box
        bh = 100 + len(lines) * 34                          # Höhe: Basishöhe + 34px pro Textzeile
        bx = (WIDTH - bw) // 2                              # X-Position: horizontal zentriert
        by = (HEIGHT - bh) // 2                             # Y-Position: vertikal zentriert
        pygame.draw.rect(self.screen, BOX_BG,  (bx, by, bw, bh), border_radius=10)
        # Box-Hintergrund zeichnen
        pygame.draw.rect(self.screen, T_GREEN, (bx, by, bw, bh), width=2, border_radius=10)
        # Grüner Rahmen um die Box (width=2 → nur Umriss, kein Füllen)
        self._c(title, self.f_title, title_color, WIDTH//2, by+46)
        # Titel zentriert in der oberen Hälfte der Box
        for i, line in enumerate(lines):                    # Für jede Textzeile
            self._c(line, self.f_sub, T_DIM, WIDTH//2, by+82+i*34)
            # Zeile zentriert zeichnen, 34px Abstand zwischen den Zeilen


# ──────────────────────────────────────────────
# LOGIN SCREEN
# ──────────────────────────────────────────────

class LoginScreen:
    def __init__(self, screen, db):
        self.screen   = screen          # Referenz auf das Pygame-Fenster
        self.db       = db              # Referenz auf die Datenbank
        self.mode     = 'login'         # Aktueller Modus: 'login' oder 'register'
        self.field    = 'user'          # Aktives Eingabefeld: 'user' oder 'pass'
        self.username = ''              # Aktuell eingetippter Username
        self.password = ''              # Aktuell eingetipptes Passwort
        self.msg      = ''              # Meldung die unten angezeigt wird (Fehler / Erfolg)
        self.msg_ok   = True            # True = grüne Meldung, False = rote Meldung
        self._blink   = 0.0             # Zähler für Cursor-Blink-Timing (in Sekunden)
        self._cursor  = True            # Cursor aktuell sichtbar (True) oder unsichtbar (False)
        self._r_user  = None            # Pygame-Rect des Username-Feldes (für Mausklick-Erkennung)
        self._r_pass  = None            # Pygame-Rect des Passwort-Feldes
        self._r_btn   = None            # Pygame-Rect des Submit-Buttons
        self._r_tog   = None            # Pygame-Rect des Toggle-Links (Login ↔ Register)
        self.f_title = pygame.font.SysFont('Consolas,monospace', 36, bold=True)  # Titelschrift
        self.f_lbl   = pygame.font.SysFont('Consolas,monospace', 13)             # Label-Schrift
        self.f_inp   = pygame.font.SysFont('Consolas,monospace', 20)             # Eingabe-Schrift
        self.f_btn   = pygame.font.SysFont('Consolas,monospace', 15, bold=True)  # Button-Schrift
        self.f_hint  = pygame.font.SysFont('Consolas,monospace', 12)             # Hinweis-Schrift

    def handle_event(self, event):
        """Verarbeitet ein Pygame-Event. Gibt User-Dict bei Erfolg zurück, sonst None."""
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            # Linke Maustaste gedrückt
            if   self._r_user and self._r_user.collidepoint(event.pos): self.field = 'user'
            # Klick auf Username-Feld → Username-Feld aktivieren
            elif self._r_pass and self._r_pass.collidepoint(event.pos): self.field = 'pass'
            # Klick auf Passwort-Feld → Passwort-Feld aktivieren
            elif self._r_btn  and self._r_btn.collidepoint(event.pos):  return self._submit()
            # Klick auf Button → Login/Register ausführen
            elif self._r_tog  and self._r_tog.collidepoint(event.pos):  self._toggle()
            # Klick auf Toggle-Link → Modus wechseln
        elif event.type == pygame.KEYDOWN:
            return self._key(event)         # Tastatureingabe verarbeiten
        return None                         # Kein relevantes Event → nichts zurückgeben

    def update(self, dt):
        self._blink += dt                   # Vergangene Zeit zum Blink-Zähler addieren
        if self._blink >= 0.5:              # Alle 0.5 Sekunden umschalten
            self._blink = 0.0               # Zähler zurücksetzen
            self._cursor = not self._cursor # Cursor ein- oder ausblenden

    def draw(self):
        self.screen.fill(BG)                # Hintergrund füllen
        for x in range(COLS+1):             # Vertikale Gitterlinien zeichnen (wie im Spiel)
            pygame.draw.line(self.screen, GRID, (x*CELL, MARGIN), (x*CELL, MARGIN+ROWS*CELL))
        for y in range(ROWS+1):             # Horizontale Gitterlinien zeichnen
            pygame.draw.line(self.screen, GRID, (0, MARGIN+y*CELL), (WIDTH, MARGIN+y*CELL))

        cx = WIDTH // 2                     # Horizontale Mitte des Fensters
        bw, bh = 320, 305                   # Breite und Höhe der Login-Box
        bx, by = cx - bw//2, HEIGHT//2 - bh//2 - 10
        # Box-Position: horizontal zentriert, vertikal leicht nach oben verschoben

        pygame.draw.rect(self.screen, BOX_BG,  (bx, by, bw, bh), border_radius=10)
        # Box-Hintergrund zeichnen
        pygame.draw.rect(self.screen, T_GREEN, (bx, by, bw, bh), width=2, border_radius=10)
        # Grüner Rahmen um die Box

        self._c('LOGIN' if self.mode=='login' else 'REGISTRIEREN', self.f_title, T_GREEN, cx, by+44)
        # Titel je nach Modus: "LOGIN" oder "REGISTRIEREN"
        pygame.draw.line(self.screen, GRID, (bx+20, by+72), (bx+bw-20, by+72))
        # Trennlinie unter dem Titel

        uy, py = by+100, by+170             # Y-Positionen der beiden Eingabefelder
        self._field('USERNAME', self.username,          cx, uy, self.field=='user', 'user')
        # Username-Feld zeichnen (aktiv wenn self.field == 'user')
        self._field('PASSWORT', '●'*len(self.password), cx, py, self.field=='pass', 'pass')
        # Passwort-Feld zeichnen, Zeichen als ● maskieren

        btn_y = py + 64                     # Y-Position des Submit-Buttons
        btn = pygame.Rect(cx-120, btn_y, 240, 38)   # Rect des Buttons (240px breit, 38px hoch)
        self._r_btn = btn                   # Rect speichern für spätere Klick-Erkennung
        pygame.draw.rect(self.screen, T_GREEN, btn, border_radius=6)
        # Button-Hintergrund in Grün zeichnen
        self._c('EINLOGGEN' if self.mode=='login' else 'REGISTRIEREN', self.f_btn, BG, cx, btn_y+19)
        # Button-Beschriftung (dunkle Schrift auf grünem Hintergrund)

        tog_y = btn_y + 50                  # Y-Position des Toggle-Links
        tog_txt = ('Kein Account?  →  Registrieren' if self.mode=='login' else '←  Zurück zum Login')
        # Text des Links je nach aktuellem Modus
        ts = self.f_hint.render(tog_txt, True, T_DIM)   # Text als Surface rendern
        tr = ts.get_rect(center=(cx, tog_y))             # Rect des Textes (zentriert)
        self.screen.blit(ts, tr)                         # Text auf Bildschirm zeichnen
        self._r_tog = tr.inflate(20, 10)                 # Klickbereich etwas größer als der Text

        if self.msg:                        # Meldung nur anzeigen wenn vorhanden
            self._c(self.msg, self.f_hint, T_GREEN if self.msg_ok else T_RED, cx, tog_y+24)
            # Grün bei Erfolg (msg_ok=True), Rot bei Fehler

        self._c('TAB = Feld wechseln  ·  ENTER = Bestätigen', self.f_hint, (200,52,70), cx, HEIGHT-14)
        # Tastatur-Hinweis ganz unten im Fenster

    def _field(self, label, value, cx, cy, active, name):
        w, h = 260, 36                                  # Breite und Höhe des Eingabefeldes
        r = pygame.Rect(cx - w//2, cy, w, h)            # Rect zentriert an cx
        if name == 'user': self._r_user = r              # Rect für Mausklick-Erkennung speichern
        else:              self._r_pass = r
        pygame.draw.rect(self.screen, BG,                          r, border_radius=5)
        # Feld-Hintergrund zeichnen
        pygame.draw.rect(self.screen, T_GREEN if active else GRID, r, width=2, border_radius=5)
        # Rahmen: grün wenn aktiv, grau wenn inaktiv
        ls = self.f_lbl.render(label, True, T_DIM)       # Label-Text rendern
        self.screen.blit(ls, (r.x, r.y-18))              # Label über dem Feld platzieren
        disp = value + ('|' if active and self._cursor else '')
        # Angezeigter Text: Eingabewert + Cursor-Zeichen (wenn aktiv und Cursor sichtbar)
        ts = self.f_inp.render(disp, True, T_LIGHT)      # Eingabetext rendern
        self.screen.blit(ts, (r.x+8, r.y + h//2 - ts.get_height()//2))
        # Text linksbündig, vertikal zentriert im Feld

    def _c(self, txt, font, color, cx, cy):
        s = font.render(txt, True, color)                # Text als Surface rendern
        self.screen.blit(s, s.get_rect(center=(cx, cy))) # Zentriert auf Bildschirm zeichnen

    def _key(self, event):
        k = event.key                                    # Gedrückte Taste
        if k == pygame.K_TAB:
            self.field = 'pass' if self.field == 'user' else 'user'
            # TAB: zwischen Username- und Passwort-Feld wechseln
        elif k == pygame.K_RETURN:
            return self._submit()                        # ENTER: Login/Register ausführen
        elif k == pygame.K_BACKSPACE:
            if self.field == 'user': self.username = self.username[:-1]
            # BACKSPACE im Username-Feld: letztes Zeichen löschen
            else:                    self.password = self.password[:-1]
            # BACKSPACE im Passwort-Feld: letztes Zeichen löschen
        elif event.unicode and event.unicode.isprintable():
            # Druckbares Zeichen eingegeben (Buchstaben, Zahlen, Symbole)
            if self.field == 'user' and len(self.username) < 20:
                self.username += event.unicode           # Zeichen zum Username hinzufügen (max. 20)
            elif self.field == 'pass' and len(self.password) < 30:
                self.password += event.unicode           # Zeichen zum Passwort hinzufügen (max. 30)
        return None                                      # Kein User zurückgeben (noch kein Login)

    def _submit(self):
        if not self.username or not self.password:
            self.msg, self.msg_ok = 'Felder ausfüllen!', False
            return None                                  # Abbrechen wenn ein Feld leer ist
        if self.mode == 'login':
            user = self.db.login(self.username, self.password)
            # Login-Versuch in der Datenbank prüfen
            if user:
                return user                              # Erfolgreich → User-Dict zurückgeben
            self.msg, self.msg_ok = 'Falscher Username oder Passwort', False
            # Fehlermeldung setzen
        else:
            ok, err = self.db.register(self.username, self.password)
            # Registrierung versuchen
            if ok:
                self.msg, self.msg_ok = 'Registriert! Jetzt einloggen.', True
                # Erfolgsmeldung anzeigen
                self.mode = 'login'                      # Zurück zum Login-Modus wechseln
                self.password = ''                       # Passwortfeld leeren
            else:
                self.msg, self.msg_ok = err, False       # Fehlermeldung aus der DB anzeigen
        return None                                      # Noch kein User zurückgeben

    def _toggle(self):
        self.mode = 'register' if self.mode == 'login' else 'login'
        # Zwischen Login- und Register-Modus umschalten
        self.msg = ''                                    # Alte Meldung löschen
        self.password = ''                               # Passwortfeld leeren beim Wechsel


# ──────────────────────────────────────────────
# GAME LOGIC
# ──────────────────────────────────────────────

class GameLogic:
    DIR_KEYS = {
        pygame.K_UP:    (0, -1), pygame.K_w: (0, -1),   # Hoch: Y-Achse negativ
        pygame.K_DOWN:  (0,  1), pygame.K_s: (0,  1),   # Runter: Y-Achse positiv
        pygame.K_LEFT:  (-1, 0), pygame.K_a: (-1, 0),   # Links: X-Achse negativ
        pygame.K_RIGHT: (1,  0), pygame.K_d: (1,  0),   # Rechts: X-Achse positiv
    }   # Klassen-Attribut: Zuordnung Taste → Richtungsvektor (gilt für alle Instanzen)

    def __init__(self, db, user):
        self.db    = db                     # Referenz auf die Datenbank
        self.user  = user                   # Eingeloggter Benutzer als Dict {id, username, highscore}
        self.best  = user['highscore']      # Highscore aus der DB als Startwert laden
        self.state = 'menu'                 # Startzustand: Hauptmenü anzeigen
        self._new()                         # Spielobjekte initialisieren

    def _new(self):
        self.snake = Snake()                # Neue Schlange in der Mitte erstellen
        self.food  = Food(self.snake.cells) # Apfel auf einer freien Zelle platzieren
        self.score = 0                      # Punktestand zurücksetzen
        self._acc  = 0.0                    # Zeit-Akkumulator für Schritt-Steuerung zurücksetzen

    def handle_event(self, event):
        if event.type != pygame.KEYDOWN:
            return                          # Nur Tastendruck-Events verarbeiten, alles andere ignorieren
        k = event.key                       # Gedrückte Taste speichern
        if self.state == 'menu':
            if k in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_r):
                self._new(); self.state = 'running'     # Neues Spiel starten
        elif self.state == 'running':
            if k in self.DIR_KEYS:                  self.snake.turn(self.DIR_KEYS[k])
            # Pfeiltaste/WASD → Richtung der Schlange ändern
            elif k in (pygame.K_p, pygame.K_SPACE): self.state = 'paused'
            # P oder Leertaste → Spiel pausieren
            elif k == pygame.K_r:                   self._new()
            # R → Neustart ohne Zustandswechsel (bleibt 'running')
        elif self.state == 'paused':
            if k in (pygame.K_p, pygame.K_SPACE):   self.state = 'running'
            # P oder Leertaste → Spiel fortsetzen
            elif k == pygame.K_r:                   self._new(); self.state = 'running'
            # R → Neustart aus der Pause
        elif self.state == 'dead':
            if k in (pygame.K_r, pygame.K_RETURN, pygame.K_SPACE):
                self._new(); self.state = 'running'     # Neustart nach Game Over

    def update(self, dt):
        if self.state != 'running':
            return                          # Nur im laufenden Spiel aktualisieren
        self._acc += dt * SPEED             # Vergangene Zeit (gewichtet mit Speed) aufaddieren
        while self._acc >= 1.0:             # Solange genug Zeit für einen Schritt angesammelt
            self._acc -= 1.0               # Einen Schritt "verbrauchen"
            self._tick()                   # Einen Spielschritt ausführen

    def _tick(self):
        if not self.snake.step():           # Schlange einen Schritt bewegen, bei Kollision False
            if self.score > self.best:      # Neuer Highscore?
                self.best = self.score      # Lokalen Highscore aktualisieren
                self.db.save_highscore(self.user['id'], self.score)
                # Neuen Highscore in der Datenbank speichern
            self.state = 'dead'             # Spielzustand auf 'tot' setzen
            return                          # Tick beenden
        if self.snake.head == self.food.pos:    # Kopf der Schlange auf Apfel-Position?
            self.snake.eat()                    # Schlange zum Wachsen vormerken
            self.score += 1                     # Einen Punkt gutschreiben
            self.food.respawn(self.snake.cells) # Neuen Apfel auf freier Zelle erzeugen

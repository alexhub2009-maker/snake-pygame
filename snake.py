# snake.py – Klasse für die Schlange

from constants import COLS, ROWS


class Snake:
    def __init__(self):
        cx, cy = COLS // 2, ROWS // 2
        # body = Liste von (col, row); Index 0 ist der Kopf
        self.body = [(cx, cy), (cx - 1, cy), (cx - 2, cy)]
        self.dir  = (1, 0)   # aktuelle Richtung
        self.next = (1, 0)   # nächste Richtung (per Taste gesetzt)
        self.grew = False    # soll die Schlange beim nächsten Schritt wachsen?

    def turn(self, new_dir):
        # 180°-Wende verhindern: Summe der Richtungsvektoren wäre (0,0)
        if (new_dir[0] + self.dir[0], new_dir[1] + self.dir[1]) != (0, 0):
            self.next = new_dir

    def step(self):
        # Richtung übernehmen und neuen Kopf berechnen
        self.dir = self.next
        head = (self.body[0][0] + self.dir[0],
                self.body[0][1] + self.dir[1])

        # Wandkollision
        if not (0 <= head[0] < COLS and 0 <= head[1] < ROWS):
            return False
        # Selbstkollision
        if head in self.body:
            return False

        self.body.insert(0, head)
        if self.grew:
            self.grew = False   # Schwanz bleibt → Schlange ist länger
        else:
            self.body.pop()     # Schwanz entfernen → normale Bewegung
        return True

    def eat(self):
        self.grew = True

    @property
    def head(self):
        return self.body[0]

    @property
    def cells(self):
        return set(self.body)

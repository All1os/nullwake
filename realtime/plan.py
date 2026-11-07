"""The dungeon the tutorial video builds (shared by tts/build.py and tutorial.py).

Cells are (x, z) in rooms from the Safe Zone; +z is north (up on screen). ROOMS is the order the rooms
come off the room deck in the video, with the token put on each one (monster or treasure; None for an empty
room or the Integration Chamber). SHAPE says which of the printed layouts each room is and how far it is
turned, so its drawn doorways meet the rooms beside it.

v2.6 re-plan (Yavuz, 2026-11-07: "nullwake için bi gameplay videosu lazım ... yeniden yap"): the rooms are the
team's printed tiles now, each kind in three layouts with their doorways drawn in (tts/art/NNa/b/c.png), so the
plan picks a layout and a turn for each room instead of drawing its own doors. The deck keeps the printed counts
of each layout (a b c a b c a ...); the rooms the video doesn't open take the layouts left over.

The story (rules: GDD 2026-11-05 and the component list of 2026-11-07; README):
- Round 1, one player at a time: Bora opens an empty room, moves in and beats a 3 HP Anomaly in two cycles.
  Amira opens the Integration Chamber (third card: it is always in the top 5) and takes a special object.
  Anastasya takes a Module, an Archive and a Specimen (3, 2 and 1 points).
- Then everyone at once. Esma opens a Recovery Storage at (1,0) but has no Magic for its Specimen and goes on.
- Round 2, event Black Holes: one opens at (1,0), the only room with treasure left. Esma's way home goes
  through it: she loses 1 point. Anastasya, far in the west, has two bad rolls and is still on her way at 0:00.
- Scores: Amira 6 (Scraper 1 + Carrier 2 + Module 3), Bora 5 (Anomaly 3 + Archive 2), Esma 2 (Scraper 1 +
  Carrier 2 - 1 black hole); Anastasya is trapped and loses her 6.

    z= 2   .     .     M    .     .            T Recovery Storage (treasure), M Infested Sector (monster),
    z= 1   .   T(Sp)  M  CHAMBER  T(Mo)        E Unregistered Sector (empty), S Safe Zone
    z= 0  T(Ar) T(Mo)  S   T(Sp)   E
    z=-1   .     .     E    M     M
    z=-2   .   T(Ar)   M    .     .
          x=-2  -1     0    1     2
"""
ROOMS = [
    # one player at a time (top of the deck first)
    ((0, -1), "empty", None),               # Bora: the first new room, then he moves in
    ((0, -2), "monster", "m-strong-1"),     # Bora: an Anomaly, 3 HP
    ((0, 1), "special", None),              # Amira: the Integration Chamber
    ((-1, 0), "treasure", "t-module-1"),    # Anastasya: Module
    ((-2, 0), "treasure", "t-archive-1"),   # Anastasya: Archive
    ((-2, 1), "treasure", "t-specimen-1"),  # Anastasya: Specimen
    # everyone at once
    ((1, 0), "treasure", "t-specimen-2"),   # Esma: left there; the black hole of round 2
    ((-1, -2), "treasure", "t-archive-2"),  # Bora: Archive
    ((-1, 1), "monster", "m-medium-1"),     # Amira: Carrier
    ((2, 0), "empty", None),                # Esma
    ((0, 2), "monster", "m-weak-3"),        # Amira: Scraper
    ((2, -1), "monster", "m-weak-1"),       # Esma: Scraper
    ((1, 1), "treasure", "t-module-2"),     # Amira: Module
    ((1, -1), "monster", "m-medium-2"),     # Esma: Carrier
]

# Layout (0 = a, 1 = b, 2 = c: the drawing tts/art/NNa/b/c.png) and quarter turns clockwise, seen from above.
# Doorways of the drawings, top of the image north: empty a W E, b N W, c all four; monster and treasure
# a W E, b W, c W S; the Safe Zone and the chamber all four. Every pair of rooms side by side has doorways on
# both sides or on neither (rules: a passage never meets a wall).
SHAPE = {
    (0, -1): (2, 0),    # empty, all four: N Safe Zone, S Anomaly, E (1,-1), W unused
    (0, -2): (2, 1),    # monster, N W
    (-1, 0): (0, 0),    # treasure, W E
    (-2, 0): (2, 2),    # treasure, E N
    (-2, 1): (1, 3),    # treasure, S
    (1, 0): (0, 0),     # treasure, W E
    (-1, -2): (1, 2),   # treasure, E
    (-1, 1): (1, 2),    # monster, E
    (2, 0): (1, 3),     # empty, W S
    (0, 2): (0, 1),     # monster, N S
    (2, -1): (2, 1),    # monster, N W
    (1, 1): (0, 0),     # treasure, W E
    (1, -1): (0, 0),    # monster, W E
}

LAYOUT_DOORS = {"empty": ["WE", "NW", "NSWE"], "monster": ["WE", "W", "WS"], "treasure": ["WE", "W", "WS"],
                "special": ["NSWE"], "safe": ["NSWE"]}
_SIDE = {"N": (0, 1), "E": (1, 0), "S": (0, -1), "W": (-1, 0)}


def doors(cell):
    """The sides of cell with a doorway, after its turn."""
    kind = "safe" if cell == (0, 0) else next(k for c, k, _ in ROOMS if c == cell)
    v, r = SHAPE.get(cell, (0, 0))
    return {"NESW"[("NESW".index(s) + r) % 4] for s in LAYOUT_DOORS[kind][v]}


_CELLS = {(0, 0)} | {c for c, _, _ in ROOMS}
# The passages, from the doorways: build.py draws them on its own tiles when a drawing is missing.
LINKS = sorted({tuple(sorted((c, (c[0] + _SIDE[s][0], c[1] + _SIDE[s][1])))) for c in _CELLS for s in doors(c)
                if (c[0] + _SIDE[s][0], c[1] + _SIDE[s][1]) in _CELLS})


def _check():
    opp = {"N": "S", "S": "N", "E": "W", "W": "E"}
    for c in _CELLS:
        for s, (dx, dz) in _SIDE.items():
            n = (c[0] + dx, c[1] + dz)
            if n in _CELLS:
                assert (s in doors(c)) == (opp[s] in doors(n)), f"doorway of {c} {s} meets a wall of {n}"


_check()

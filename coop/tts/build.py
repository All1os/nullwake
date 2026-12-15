"""Builds the Tabletop Simulator save for NULLWAKE v3, the cooperative game of December 2026.

The game: the team's GDD, "TEXT FOR RULEBOOK" and the finished rulebook (Drive folder of 2026-12-14, see SRC):
2-4 players, 3 Action Points a turn, a station of room tiles laid as players explore, a Challenge Deck of 18 cards
that is the timer, a shared quota of 8 Resource Points, and the Exit at the bottom of the room deck. Where the
two texts disagree, the rulebook's "Verified Decisions" (Rulebook/BRIEF_AND_ASSETS.md) win: they were checked
against the printed pieces (Challenge Cards, not Hazard Cards; the quota is always 8; Exit always at the bottom).

Every face is the team's own drawing, as printed. Only three kinds of piece have no drawing yet, so they are made
from drawings that exist: the character figures are cut from the portraits on the character sheets, the monster
figures are the monster cards stood up, and the HP Tracking Tokens are rings that sit on a heart of the sheet.

This replaces the real-time game in ../../realtime (v2.6), which the team no longer plays.
Images are copied into TTS's Mods/ folder (macOS doesn't let TTS read ~/Desktop or ~/Downloads); their names
carry a content hash so TTS never shows a stale cached image.
Run: python3 build.py            (NULLWAKE_SRC=<folder> to build from another copy of the Drive folder)
"""
import hashlib, json, math, os, random, shutil, time
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps

VERSION = "3.0"
ROOT = Path(__file__).parent
OUT = ROOT / "output"
SRC = Path(os.environ.get("NULLWAKE_SRC", Path.home() / "Downloads/drive-download-20261214T152814Z-1-001"))
ASSETS = Path.home() / "Library/Tabletop Simulator/Mods/nullwake-v3"
SAVES = Path.home() / "Library/Tabletop Simulator/Saves/prototipler"
SAVE_NAME = "NULLWAKE"
for p in (OUT, ASSETS, SAVES):
    p.mkdir(parents=True, exist_ok=True)

COPY = " adlı dosyanın kopyası"   # Google Drive's Turkish "copy of" suffix in the file names
def src(folder, name): return SRC / folder / name


# ------------------------------------------------------------------ the pieces (rulebook, "Components")
# Room tiles by the photo number in their file name. Counts from the file names of the card backs ("31 pieces")
# and the rulebook: 1 Start, 1 Exit, 3 Empty, 8 Resource, 4 Flood, 4 Falling Debris, 3 Earthquake, 4 Black Hole,
# 3 Monster. The two 1161 files and the extra 1138 are separate printed tiles with the same layout.
ROOM_FILES = (
    [(f"IMG_{n}.PNG{COPY}.png", "flood") for n in (1133, 1134, 1135, 1136)]
    + [(f"IMG_{n}.PNG{COPY}.png", "debris") for n in (1137, 1138, 1139)] + [(f"Копия Копия IMG_1138.PNG{COPY}.png", "debris")]
    + [(f"IMG_{n}.PNG{COPY}.png", "earthquake") for n in (1140, 1141, 1142)]
    + [(f"IMG_{n}.PNG{COPY}.png", "blackhole") for n in (1143, 1144, 1145, 1146)]
    + [(f"IMG_1147.PNG{COPY}.png", "exit"), (f"IMG_1148.PNG{COPY}.png", "start")]
    + [(f"IMG_{n}.PNG{COPY}.png", "monster") for n in (1149, 1150, 1151)]
    + [(f"IMG_{n}.PNG{COPY}.png", "resource") for n in range(1152, 1160)]
    + [(f"IMG_1160.PNG{COPY}.png", "empty"), (f"IMG_1161.PNG{COPY}.png", "empty"), (f"IMG_1161.PNG{COPY} (1).png", "empty")])
ROOM_NAME = {"start": "Safe Room (Start Tile)", "exit": "Exit Tile", "empty": "Empty Room", "flood": "Flood Room",
             "debris": "Falling Debris Room", "resource": "Resource Room", "earthquake": "Earthquake Room",
             "monster": "Monster Room", "blackhole": "Black Hole Room"}
ROOM_TEXT = {  # rulebook §8 Room Tiles
    "start": "The starting room. All players begin the game here. It has four corridors.",
    "exit": "The evacuation point. Find it, complete the quota and bring every surviving player here.",
    "empty": "A room without hazards or resources.",
    "flood": "Flooding: when a Flood card is revealed, players standing on or passing through it lose 1 HP.",
    "debris": "Falling debris: when a Falling Debris card is revealed, players standing on or passing through it lose 3 HP and its passages are blocked.",
    "resource": "Put a Resource Token on it. Collect (1 AP): move the token to the Quota Tracker. Once per tile.",
    "earthquake": "Earthquake: when an Earthquake card is revealed, players standing on or passing through it roll the die: 1-3 lose 2 HP.",
    "monster": "A monster appears on the nearest free Monster Room when a Monster card is revealed.",
    "blackhole": "Gravity anomaly: when a Black Hole card is revealed, players standing on or passing through it lose 2 HP."}
assert len(ROOM_FILES) == 31

# Challenge cards (rulebook §9, §10): name, kind (the room kind it needs), count, file.
CHALLENGES = [
    ("Falling Debris", "debris", 4, f"4 pieces.PNG"),
    ("Flood", "flood", 4, f"4 pieces.PNG{COPY}(1).png"),
    ("Black Hole", "blackhole", 4, f"4 pieces.PNG{COPY}.png"),
    ("Earthquake", "earthquake", 3, f"3 pieces.PNG{COPY}.png"),
    ("Scraper", "monster", 1, f"IMG_1167.PNG{COPY}.png"),
    ("Anomaly", "monster", 1, f"IMG_1168.PNG{COPY}.png"),
    ("Carrier", "monster", 1, f"IMG_1169.PNG{COPY}.png")]
CHAL_TEXT = {
    "debris": "Place a Debris Token on every revealed Falling Debris Room. Anyone standing on or passing through one loses 3 HP. Its passages are blocked until the Miner clears them (2 AP).",
    "flood": "Place a Flood Token on every revealed Flood Room. Anyone standing on or passing through one loses 1 HP. The Soldier can swim across (2 AP).",
    "blackhole": "Place a Black Hole Token on every revealed Black Hole Room. Anyone standing on or passing through one loses 2 HP.",
    "earthquake": "Place an Earthquake Token on every revealed Earthquake Room. Anyone standing on or passing through one rolls the die: 1-3 lose 2 HP, 4-6 no damage.",
    "monster": "Place this monster's figure on the nearest free revealed Monster Room. During the next round it moves 1 room toward the nearest player after each player's turn; a player it reaches loses all HP. At the end of that round, discard the card and remove the monster."}
assert sum(c[2] for c in CHALLENGES) == 18

# Room tokens (rulebook "Components": 23): name, file, count.
TOKENS = [("Resource Token", f"8 pieces.jpeg{COPY}.jpg", 8, "resource"),
          ("Flood Token", f"4 pieces.jpeg{COPY}(2).jpg", 4, "flood"),
          ("Debris Token", f"4 pieces.jpeg{COPY}.jpg", 4, "debris"),
          ("Black Hole Token", f"4 pieces.jpeg{COPY}(1).jpg", 4, "blackhole"),
          ("Earthquake Token", f"3 pieces.PNG{COPY}.png", 3, "earthquake")]
assert sum(t[2] for t in TOKENS) == 23

# Characters (rulebook §11): sheet file, HP, ability title, abilities, TTS seat colour, the hearts on the sheet
# (centres as fractions of the uncropped sheet, measured by eye on a grid) and the suit colour for the HP ring.
CHARS = {
    "Soldier": (f"IMG_1119.PNG{COPY}.png", 4, "Team Support",
                "Can protect teammates and take some of their damage (up to 2 HP). Can swim across flooded tiles (2 AP).",
                "Red", [(0.595, 0.345), (0.685, 0.345), (0.775, 0.345), (0.865, 0.345)], (214, 64, 52)),
    "Miner": (f"WhatsApp Image 2026-12-12 at 7.32.04 PM.jpeg{COPY}.jpg", 3, "Demolition",
              "Can break walls to create new passages between rooms (2 AP). Can clear passages blocked by debris and remove the Falling Debris effect (2 AP).",
              "Orange", [(0.625, 0.34), (0.715, 0.34), (0.81, 0.34)], (236, 140, 40)),
    "Doctor": (f"WhatsApp Image 2026-12-12 at 7.32.03 PM.jpeg{COPY}.jpg", 3, "Medical",
               "Healing costs 1 AP instead of 2. Passive: can restore 1 HP to a teammate in the same room.",
               "Green", [(0.627, 0.343), (0.718, 0.343), (0.809, 0.343)], (150, 190, 120)),
    "Scout": (f"WhatsApp Image 2026-12-12 at 7.32.03 PM (1).jpeg{COPY}.jpg", 3, "Explorer",
              "Can give 1 AP to another player once per round. Passive: can look at the next room tile before it is revealed.",
              "White", [(0.625, 0.34), (0.715, 0.34), (0.81, 0.34)], (200, 204, 210))}
SHEETS = "Character and Quota Sheets"
BACKS = "Back side of Cards"


# ------------------------------------------------------------------ images
def save(im, fn):
    im.save(OUT / fn, optimize=True)
    return fn


def flat(im, bg=(2, 2, 2)):
    """RGBA onto a solid colour: TTS draws a transparent pixel's colour, not the table."""
    im = im.convert("RGBA")
    base = Image.new("RGBA", im.size, bg + (255,))
    return Image.alpha_composite(base, im).convert("RGB")


def crop_white(im, corner=(2, 2, 2)):
    """Cut the white margin around a scanned/exported card and turn the white left in its rounded corners dark."""
    rgb = flat(im, (255, 255, 255))
    mask = rgb.convert("L").point(lambda v: 255 if v < 235 else 0)
    rgb = rgb.crop(mask.getbbox())
    for p in [(0, 0), (rgb.width - 1, 0), (0, rgb.height - 1), (rgb.width - 1, rgb.height - 1)]:
        if min(rgb.getpixel(p)) > 225:
            ImageDraw.floodfill(rgb, p, corner, thresh=60)
    return rgb


def pad_to(im, ratio, bg=(2, 2, 2)):
    """Make a card back as wide as its front (width / height = ratio) with dark side bands, without stretching it."""
    w, h = im.size
    if w / h < ratio:
        out = Image.new("RGB", (round(h * ratio), h), bg)
        out.paste(im, ((out.width - w) // 2, 0))
    else:
        out = Image.new("RGB", (w, round(w / ratio)), bg)
        out.paste(im, (0, (out.height - h) // 2))
    return out


def fit(im, width):
    return im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)


# Room tiles: 800 px cells on one sheet, the 30 tiles of the deck; the Safe Room is a card of its own sheet.
ROOM_PX = 800
rooms = [(fn, kind, fit(flat(Image.open(src("Tiles", fn))), ROOM_PX)) for fn, kind in ROOM_FILES]
room_back = fit(flat(Image.open(src(BACKS, "31 pieces.png"))), ROOM_PX)
save(room_back, "room-back.png")
DECK_ROOMS = [r for r in rooms if r[1] != "start"]
START_ROOM = next(r for r in rooms if r[1] == "start")
ROOM_COLS, ROOM_ROWS = 6, 5


def sheet(images, cols, rows, cell, fn):
    s = Image.new("RGB", (cell[0] * cols, cell[1] * rows), (0, 0, 0))
    for i, im in enumerate(images):
        s.paste(im.resize(cell, Image.LANCZOS), ((i % cols) * cell[0], (i // cols) * cell[1]))
    return save(s, fn)


sheet([r[2] for r in DECK_ROOMS], ROOM_COLS, ROOM_ROWS, (ROOM_PX, ROOM_PX), "room-sheet.png")
sheet([START_ROOM[2], START_ROOM[2]], 2, 1, (ROOM_PX, ROOM_PX), "start-sheet.png")   # a sheet has two cells at least

# Challenge cards: the faces lose their white margin; 3:4 like the back (18 pieces.png is 1728 x 2304).
CHAL_CELL = (750, 1000)
chal_faces = [crop_white(Image.open(src("Challange Cards", c[3]))) for c in CHALLENGES]
sheet(chal_faces, 4, 2, CHAL_CELL, "challenge-sheet.png")
save(flat(Image.open(src(BACKS, "18 pieces.png"))).resize(CHAL_CELL, Image.LANCZOS), "challenge-back.png")

# Character sheets, the Quota Tracker and the Action Reference cards: tiles with a front and a back.
CHAR_BACK = flat(Image.open(src(BACKS, "4 pieces(1).png")))
SHEET_INFO = {}
for name, (fn, hp, *_rest) in CHARS.items():
    raw = Image.open(src(SHEETS, fn))
    front = fit(crop_white(raw), 2000)
    save(front, f"sheet-{name.lower()}.png")
    SHEET_INFO[name] = (raw.size, crop_white(raw).size)
ratio = Image.open(OUT / "sheet-doctor.png").size
save(fit(pad_to(CHAR_BACK, ratio[0] / ratio[1]), 2000), "sheet-back.png")
quota = fit(crop_white(Image.open(src(SHEETS, f"IMG_1171.PNG{COPY}.png"))), 2000)
save(quota, "quota.png")
save(fit(pad_to(flat(Image.open(src(BACKS, "1 piec.png"))), quota.width / quota.height), 2000), "quota-back.png")
ref = fit(flat(Image.open(src(SHEETS, "4 pieces.png"))), 1200)
save(ref, "reference.png")
save(fit(pad_to(flat(Image.open(src(BACKS, "4 pieces.png"))), ref.width / ref.height), 1200), "reference-back.png")

# Room tokens.
for name, fn, n, kind in TOKENS:
    save(flat(Image.open(src("Tokens", fn))).resize((400, 400), Image.LANCZOS), f"token-{kind}.png")

# Character figures: the portrait on each sheet (left box), its helmet included where it rises above the frame.
for name, (fn, *_r) in CHARS.items():
    raw = flat(Image.open(src(SHEETS, fn)), (255, 255, 255))
    w, h = raw.size
    fig = raw.crop((round(w * 0.075), round(h * 0.105), round(w * 0.47), round(h * 0.885)))
    save(fit(fig, 600), f"figure-{name.lower()}.png")
# Monster figures: the monster's card (no figure is drawn yet).
for (name, kind, n, fn), face in zip(CHALLENGES, chal_faces):
    if kind == "monster":
        save(fit(face, 500), f"figure-{name.lower()}.png")


# HP Tracking Tokens: a chip in the suit's colour with a white heart, laid on the heart of the current HP. (A ring
# with a see-through middle doesn't work: a Custom_Token is cut along its outline only, its hole came out black.)
def ring(col, fn, px=256):
    im = Image.new("RGBA", (px, px), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((4, 4, px - 5, px - 5), fill=(18, 18, 18, 255))
    d.ellipse((18, 18, px - 19, px - 19), fill=col + (255,))
    c, r = px / 2, px * 0.2          # the heart: two circles and a point
    d.ellipse((c - 1.9 * r, c - 1.3 * r, c - 0.1 * r, c + 0.5 * r), fill=(255, 255, 255, 255))
    d.ellipse((c + 0.1 * r, c - 1.3 * r, c + 1.9 * r, c + 0.5 * r), fill=(255, 255, 255, 255))
    d.polygon([(c - 1.82 * r, c - 0.2 * r), (c + 1.82 * r, c - 0.2 * r), (c, c + 1.75 * r)], fill=(255, 255, 255, 255))
    im.save(OUT / fn)
    return fn


for name, c in CHARS.items():
    ring(c[6], f"hp-{name.lower()}.png")


# The box: one texture for a cuboid model, the lid's front on top, the back cover underneath, a side band each way.
BOX_TEX = 2048
box = Image.new("RGB", (BOX_TEX * 2, BOX_TEX * 2), (23, 30, 36))
box.paste(Image.open(src("Box Covers", "nullwake_box_front.png")).convert("RGB").resize((BOX_TEX, BOX_TEX), Image.LANCZOS), (0, 0))
box.paste(Image.open(src("Box Covers", "nullwake_box_back.png")).convert("RGB").resize((BOX_TEX, BOX_TEX), Image.LANCZOS), (BOX_TEX, 0))
SIDE_H = 426   # the side bands are 4.8 : 1
for i, side in enumerate("ABCD"):
    band = Image.open(src("Box Covers", f"nullwake_side{side}.png")).convert("RGB").resize((BOX_TEX, SIDE_H), Image.LANCZOS)
    box.paste(band, (0, BOX_TEX + i * (SIDE_H + 16)))
save(box, "box.png")
BOX_W, BOX_H = 6.0, round(6.0 / 4.8, 3)   # inches: 6 x 6 lid, as high as the side bands allow


def box_obj():
    """A cuboid with the atlas above. UV v grows upward, so a pixel row y is v = 1 - y / height."""
    W, H = BOX_W / 2, BOX_H
    T = BOX_TEX * 2
    def uv(x, y): return (x / T, 1 - y / T)
    v = []
    vt = []
    f = []
    def quad(corners, uvs):
        base = len(v)
        v.extend(corners)
        vt.extend(uvs)
        f.append((base + 1, base + 2, base + 3))
        f.append((base + 1, base + 3, base + 4))
    # top (y = H), seen from above: front cover upright when read from the -z side
    quad([(-W, H, -W), (W, H, -W), (W, H, W), (-W, H, W)],
         [uv(0, BOX_TEX), uv(BOX_TEX, BOX_TEX), uv(BOX_TEX, 0), uv(0, 0)])
    # bottom (y = 0), seen from below
    quad([(-W, 0, W), (W, 0, W), (W, 0, -W), (-W, 0, -W)],
         [uv(BOX_TEX, BOX_TEX), uv(2 * BOX_TEX, BOX_TEX), uv(2 * BOX_TEX, 0), uv(BOX_TEX, 0)])
    sides = [  # (corners bottom-left, bottom-right, top-right, top-left seen from outside)
        [(-W, 0, -W), (W, 0, -W), (W, H, -W), (-W, H, -W)],   # -z
        [(W, 0, -W), (W, 0, W), (W, H, W), (W, H, -W)],       # +x
        [(W, 0, W), (-W, 0, W), (-W, H, W), (W, H, W)],       # +z
        [(-W, 0, W), (-W, 0, -W), (-W, H, -W), (-W, H, W)]]   # -x
    for i, c in enumerate(sides):
        y0 = BOX_TEX + i * (SIDE_H + 16)
        quad(c, [uv(0, y0 + SIDE_H), uv(BOX_TEX, y0 + SIDE_H), uv(BOX_TEX, y0), uv(0, y0)])
    # TTS's OBJ reader mirrors x (seen 2026-12-15: written as is, the top showed the bottom's image; with the faces
    # turned round, the cover read mirrored), so the file holds the box mirrored and TTS turns it back.
    lines = [f"v {-x:.4f} {y:.4f} {z:.4f}" for x, y, z in v] + [f"vt {a:.5f} {b:.5f}" for a, b in vt]
    lines += [f"f {a}/{a} {b}/{b} {c}/{c}" for a, b, c in f]
    (OUT / "box.obj").write_text("\n".join(lines) + "\n")


box_obj()

# The rulebook as the team exported it (A5, 16 pages).
shutil.copy(src("Rulebook", "NULLWAKE-Rulebook-fixed.pdf"), OUT / "rulebook.pdf")

# ------------------------------------------------------------------ files into Mods/
for old in ASSETS.iterdir():
    old.unlink()
HASHED = {}
for p in sorted(OUT.iterdir()):
    if p.suffix in (".png", ".obj", ".pdf"):
        data = p.read_bytes()
        name = f"{p.stem}.{hashlib.sha1(data).hexdigest()[:10]}{p.suffix}"
        (ASSETS / name).write_bytes(data)
        HASHED[p.name] = name
CLOUD = json.loads((ROOT / "cloud_urls.json").read_text()) if (ROOT / "cloud_urls.json").exists() else {}
LOCAL = set()


def url(fn):
    """Steam Cloud address when the file was uploaded unchanged (cloud_urls.json), else the local copy."""
    c = CLOUD.get(fn)
    if c and c["sha1"] == hashlib.sha1((OUT / fn).read_bytes()).hexdigest():
        return c["url"]
    LOCAL.add(fn)
    return str(ASSETS / HASHED[fn])


# ------------------------------------------------------------------ save JSON
guid_n = 0


def guid():
    global guid_n
    guid_n += 1
    return f"{0xc30000 + guid_n:06x}"


def tr(x, z, rot_y=180.0, face_down=False, s=1.0, y=1.2, sy=1.0, sz=None):
    return {"posX": x, "posY": y, "posZ": z, "rotX": 0.0, "rotY": rot_y, "rotZ": 180.0 if face_down else 0.0,
            "scaleX": s, "scaleY": sy, "scaleZ": s if sz is None else sz}


def base(name, transform, nick="", desc="", **kw):
    o = {"GUID": guid(), "Name": name, "Transform": transform, "Nickname": nick, "Description": desc,
         "GMNotes": "", "Locked": False, "Grid": False, "Snap": True, "Tooltip": True, "Hands": False,
         "LuaScript": "", "LuaScriptState": "", "XmlUI": ""}
    o.update(kw)
    return o


TILE_TYPE = {"box": 0, "hex": 1, "circle": 2, "rounded": 3}


def tile(fn, transform, nick, back=None, shape="rounded", thick=0.05, desc="", stack=False, **kw):
    # Measured in v0.1: Stretch off draws the tile square (2 x scale); Stretch on keeps the image's shape
    # (2 x scale deep, wider by width / height).
    w, h = Image.open(OUT / fn).size
    return base("Custom_Tile", transform, nick, desc,
                CustomImage={"ImageURL": url(fn), "ImageSecondaryURL": url(back) if back else "", "ImageScalar": 1.0,
                             "WidthScale": 0.0, "CustomTile": {"Type": TILE_TYPE[shape], "Thickness": thick,
                                                               "Stackable": stack, "Stretch": w != h}}, **kw)


def tile_scale(fn, depth):
    """Stretch on: the tile is 2 x scale deep."""
    return round(depth / 2, 4)


def tile_size(fn, depth):
    w, h = Image.open(OUT / fn).size
    return depth * w / h, depth


# Table_RPG: the felt ends near x = +-28.3 and z = +-18.3 (measured on Kingbound). TTS seats a colour where its
# hand zone is; each player's character sheet faces them on their own side. rot is the Y rotation that reads from
# that side: 180 from the south, 0 from the north, 270 from the west, 90 from the east.
SHEET_DEPTH = 5.0
SHEET_W = tile_size("sheet-doctor.png", SHEET_DEPTH)[0]
EDGE_Z, EDGE_X = round(18.1 - SHEET_DEPTH / 2, 2), round(28.1 - SHEET_DEPTH / 2, 2)
SEATS = {"Soldier": (0.0, -EDGE_Z, 180), "Doctor": (0.0, EDGE_Z, 0), "Miner": (-EDGE_X, 0.0, 270), "Scout": (EDGE_X, 0.0, 90)}
REF_DEPTH = 4.4
REF_W = tile_size("reference.png", REF_DEPTH)[0]


def local_to_world(cx, cz, rot, u, v):
    """A point u to the reader's right and v toward the reader's far side, on an object at (cx, cz) turned rot."""
    t = math.radians(rot)
    # rot 0 is read from the north (the reader looks south): right is -x, far is -z.
    return round(cx - u * math.cos(t) - v * math.sin(t), 3), round(cz + u * math.sin(t) - v * math.cos(t), 3)


def sheet_point(name, fx, fy):
    """A point of a character sheet given as a fraction of the uncropped image."""
    (rw, rh), (cw, ch) = SHEET_INFO[name]
    # the cropped sheet starts (rw - cw) / 2 in, near enough: the margins are even
    ux = (fx * rw - (rw - cw) / 2) / cw - 0.5
    uy = (fy * rh - (rh - ch) / 2) / ch - 0.5
    cx, cz, rot = SEATS[name]
    return local_to_world(cx, cz, rot, ux * SHEET_W, -uy * SHEET_DEPTH)


# Rooms (cards cut from a square cell: 3.06 across at scale 1, 0.027 thick, at y 0.974 on the felt).
CARD_W = 3.06
ROOM_W = 3.6
ROOM_S = round(ROOM_W / CARD_W, 4)
GRID = 3.65                      # corridor to corridor, a hair apart: rooms touching edge to edge tilted (3.6, 2026-12-15)
ROOM_DECK_POS = (-21.2, 14.6)
CHAL_POS, CHAL_SHOW, CHAL_DISCARD = (11.2, 14.6), (15.0, 14.6), (18.8, 14.6)
CHAL_S = 1.3              # a card cut from a 3:4 cell is 2.30 x 3.06 at scale 1 (measured): 3.0 x 4.0
QUOTA_POS = (19.5, -14.8)
QUOTA_DEPTH = 5.4
BOX_POS = (-13.5, 15.0)
BOOK_POS = (24.6, 14.4)
BOOK_S = 1.45             # the PDF is 2.82 x 4.0 at scale 1 (measured)
TOKEN_W = 1.3
TOKEN_ROW = (-25.2, -15.6)
DIE_POS = (-13.6, -15.4)
MONSTER_ROW = (-25.0, -11.6)

objs = []
SHAPE = {"rounded": 0, "square": 1, "circle": 4}


def cdeck(face, back, cols_rows, shape):
    return {"FaceURL": url(face), "BackURL": url(back), "NumWidth": cols_rows[0], "NumHeight": cols_rows[1],
            "BackIsHidden": True, "UniqueBack": False, "Type": SHAPE[shape]}


def card(nick, desc, key, cd, index, notes, s, face_down=True, pos=(0, 0), rot=180.0, tags=()):
    return base("Card", tr(*pos, rot_y=rot, face_down=face_down, s=s, y=1.0), nick, desc, GMNotes=notes,
                CardID=key * 100 + index, CustomDeck={str(key): cd}, SidewaysCard=False, HideWhenFaceDown=True,
                Tags=list(tags))


def deck(nick, pos, key, cd, cards, s, desc=""):
    return base("Deck", tr(*pos, face_down=True, s=s, y=1.2), nick, desc, DeckIDs=[c["CardID"] for c in cards],
                CustomDeck={str(key): cd}, ContainedObjects=cards, SidewaysCard=False, HideWhenFaceDown=True)


ROOM_KEY, START_KEY, CHAL_KEY = 1, 2, 3
ROOM_DECK = cdeck("room-sheet.png", "room-back.png", (ROOM_COLS, ROOM_ROWS), "square")
room_cards = [card(ROOM_NAME[k], ROOM_TEXT[k], ROOM_KEY, ROOM_DECK, i, f"room:{k}", ROOM_S, tags=["room"])
              for i, (_f, k, _im) in enumerate(DECK_ROOMS)]
# The Exploration Deck (setup steps 6-7): shuffled, the Exit at the very bottom. In a TTS deck the last of
# ContainedObjects is the bottom card (checked live, 2026-12-15). SETUP GAME shuffles again on the table.
exit_card = next(c for c in room_cards if c["GMNotes"] == "room:exit")
others = [c for c in room_cards if c is not exit_card]
random.Random(16).shuffle(others)
objs.append(deck("Exploration Deck", ROOM_DECK_POS, ROOM_KEY, ROOM_DECK, others + [exit_card], ROOM_S,
                 "30 room tiles, face down. The Exit Tile is always the bottom card. Explore (1 AP): draw the top tile "
                 "and place it next to your room, corridor to corridor."))
objs[-1]["Tags"] = ["roomdeck"]
START_DECK = cdeck("start-sheet.png", "room-back.png", (2, 1), "square")
objs.append(card(ROOM_NAME["start"], ROOM_TEXT["start"], START_KEY, START_DECK, 0, "room:start", ROOM_S,
                 face_down=False, pos=(0.0, 0.0), tags=["room"]))
objs[-1]["Locked"] = True    # the station grows from it; nobody should knock it out of the grid

CHAL_DECK = cdeck("challenge-sheet.png", "challenge-back.png", (4, 2), "rounded")
chal_cards = []
for i, (name, kind, n, _fn) in enumerate(CHALLENGES):
    label = f"Monster: {name}" if kind == "monster" else name
    for j in range(n):
        chal_cards.append(card(label, CHAL_TEXT[kind], CHAL_KEY, CHAL_DECK, i, f"chal:{kind}:{name}", CHAL_S, tags=["challenge"]))
random.Random(16).shuffle(chal_cards)
objs.append(deck("Challenge Deck", CHAL_POS, CHAL_KEY, CHAL_DECK, chal_cards, CHAL_S,
                 "18 cards: the team's timer. At the end of every round, reveal the top card (DRAW CHALLENGE). "
                 "When the last card is resolved and the team hasn't evacuated, the mission is lost."))
objs[-1]["Tags"] = ["chaldeck"]

# Room tokens: a pile of each kind, stackable tiles that never join the room cards.
for i, (name, fn, n, kind) in enumerate(TOKENS):
    x = TOKEN_ROW[0] + i * (TOKEN_W + 0.5)
    for j in range(n):
        objs.append(tile(f"token-{kind}.png", tr(x, TOKEN_ROW[1], s=TOKEN_W / 2, y=1.0 + 0.12 * j), name, shape="box",
                         thick=0.1, stack=True, desc=(ROOM_TEXT["resource"] if kind == "resource" else CHAL_TEXT[kind].split(".")[0] + "."),
                         Tags=["token", kind]))

# The die (Earthquake), the Quota Tracker with a snap point on every slot.
objs.append(base("Die_6", tr(*DIE_POS, s=1.0, y=1.5), "Die", "Earthquake: 1-3 lose 2 HP, 4-6 no damage."))
qw, qd = tile_size("quota.png", QUOTA_DEPTH)
slots = [(fx, fy) for fy in (0.357, 0.640) for fx in (0.191, 0.398, 0.604, 0.81)]
# AttachedSnapPoints are in the tile's local units: the tile is 2 x 2 x (w/h) before scale, so a fraction f of the
# width is (f - 0.5) * 2 * w/h along local x. Measured 2026-12-15: local x points to the reader's left, local z
# toward the reader (a fraction f of the height down from the top is +(f - 0.5) * 2).
QUOTA_S = tile_scale("quota.png", QUOTA_DEPTH)
qa = qw / qd
quota_snaps = [{"Position": {"x": round(-(fx - 0.5) * 2 * qa, 3), "y": 0.1, "z": round((fy - 0.5) * 2, 3)}} for fx, fy in slots]
objs.append(tile("quota.png", tr(*QUOTA_POS, s=QUOTA_S, y=1.0), "Quota Tracker", back="quota-back.png", thick=0.06,
                 desc="The team's shared Resource Pool. Collect 8 Resource Points to unlock the evacuation.",
                 Locked=True, AttachedSnapPoints=quota_snaps, Tags=["quota"]))

# Character sheets, Action Reference cards, HP rings, hand zones; the figures start in the Safe Room.
SHEET_S = tile_scale("sheet-doctor.png", SHEET_DEPTH)
REF_S = tile_scale("reference.png", REF_DEPTH)
HP_RING = round(0.62 / 3.43, 3)   # a Custom_Token of a 256 px image is 3.43 across at scale 1 (measured)
FIG_OFF = {"Soldier": (-0.9, -0.9), "Miner": (-0.9, 0.9), "Doctor": (0.9, 0.9), "Scout": (0.9, -0.9)}
HAND = {"Soldier": (0.0, -21.0, 0), "Doctor": (0.0, 21.0, 180), "Miner": (-31.0, 0.0, 90), "Scout": (31.0, 0.0, 270)}
LAYOUT_HEARTS = {}
for name, (fn, hp, title, ability, color, hearts, col) in CHARS.items():
    cx, cz, rot = SEATS[name]
    aspect = SHEET_W / SHEET_DEPTH
    snaps = []
    for fx, fy in hearts:
        (rw, rh), (cw, ch) = SHEET_INFO[name]
        ux = (fx * rw - (rw - cw) / 2) / cw - 0.5
        uy = (fy * rh - (rh - ch) / 2) / ch - 0.5
        snaps.append({"Position": {"x": round(-ux * 2 * aspect, 3), "y": 0.1, "z": round(uy * 2, 3)}})
    objs.append(tile(f"sheet-{name.lower()}.png", tr(cx, cz, rot_y=rot, s=SHEET_S, y=1.0), f"{name} — {hp} HP",
                     back="sheet-back.png", thick=0.06, desc=f"{title}. {ability}", Locked=True,
                     AttachedSnapPoints=snaps, Tags=["sheet"], GMNotes=name))
    rx, rz = local_to_world(cx, cz, rot, SHEET_W / 2 + 0.4 + REF_W / 2, 0.0)
    objs.append(tile("reference.png", tr(rx, rz, rot_y=rot, s=REF_S, y=1.0), "Action Reference", back="reference-back.png",
                     thick=0.04, desc="3 AP a turn. Move 1, Explore 1, Run 2, Heal 2, Collect 1. Unused AP is lost.",
                     Tags=["reference"]))
    hx, hz = sheet_point(name, *hearts[-1])
    LAYOUT_HEARTS[name] = [sheet_point(name, *h) for h in hearts]
    objs.append(base("Custom_Token", tr(hx, hz, rot_y=rot, s=HP_RING, y=1.2), f"{name} HP",
                     f"Sits on the heart of {name}'s current HP. Starts on heart {hp}.",
                     CustomImage={"ImageURL": url(f"hp-{name.lower()}.png"), "ImageSecondaryURL": "", "ImageScalar": 1.0,
                                  "WidthScale": 0.0, "CustomToken": {"Thickness": 0.15, "MergeDistancePixels": 15.0,
                                                                     "StandUp": False, "Stackable": False}},
                     Tags=["hp"], GMNotes=name))
    hzx, hzz, hrot = HAND[name]
    objs.append(base("HandTrigger", {"posX": hzx, "posY": 4.8, "posZ": hzz, "rotX": 0.0, "rotY": hrot, "rotZ": 0.0,
                                     "scaleX": 11.8, "scaleY": 9.2, "scaleZ": 4.9}, FogColor=color))
    ox, oz = FIG_OFF[name]
    objs.append(base("Figurine_Custom", tr(ox, oz, rot_y=180, s=0.7, y=1.6), name, f"{title}. {ability}",
                     CustomImage={"ImageURL": url(f"figure-{name.lower()}.png"), "ImageSecondaryURL": "", "ImageScalar": 1.0,
                                  "WidthScale": 0.0}, Tags=["figure", "character"], GMNotes=name))

# Monster figures wait beside the board until their card turns up.
for i, (name, kind, n, _fn) in enumerate([c for c in CHALLENGES if c[1] == "monster"]):
    objs.append(base("Figurine_Custom", tr(MONSTER_ROW[0] + i * 1.8, MONSTER_ROW[1], rot_y=180, s=0.7, y=1.6),
                     f"Monster: {name}", CHAL_TEXT["monster"],
                     CustomImage={"ImageURL": url(f"figure-{name.lower()}.png"), "ImageSecondaryURL": "", "ImageScalar": 1.0,
                                  "WidthScale": 0.0}, Tags=["figure", "monster"], GMNotes=name))

# The box and the rulebook.
objs.append(base("Custom_Model", tr(*BOX_POS, rot_y=0, s=1.0, y=1.0), "NULLWAKE",
                 "Cooperative sci-fi survival for 2-4 players. 31 room tiles, 18 challenge cards, 23 room tokens, "
                 "4 character sheets, 1 quota tracker, 4 action reference cards, 7 figures, 4 HP tokens, 1 die, 1 rulebook.",
                 CustomMesh={"MeshURL": url("box.obj"), "DiffuseURL": url("box.png"), "NormalURL": "", "ColliderURL": "",
                             "Convex": True, "MaterialIndex": 3, "TypeIndex": 0, "CastShadows": True,
                             "CustomShader": {"SpecularColor": {"r": 1.0, "g": 1.0, "b": 1.0}, "SpecularIntensity": 0.05,
                                              "SpecularSharpness": 3.0, "FresnelStrength": 0.0}},
                 Tags=["box"]))
objs.append(base("Custom_PDF", tr(*BOOK_POS, rot_y=180, s=BOOK_S, y=1.2), "NULLWAKE Rulebook",
                 "The complete rulebook, 16 pages. Scroll the pages with the arrows above it.",
                 CustomPDF={"PDFUrl": url("rulebook.pdf"), "PDFPassword": "", "PDFPage": 0, "PDFPageOffset": 0},
                 Tags=["rulebook"]))

# A save must not carry a wrong type in a field TTS knows (v0.1: a text in "Locked" made TTS refuse the whole save).
def check(o):
    for key in ("Locked", "Tooltip", "Grid", "Snap", "Hands"):
        assert isinstance(o[key], bool), (o["Nickname"], key)
    for c in o.get("ContainedObjects", []):
        check(c)
for o in objs:
    check(o)

# ------------------------------------------------------------------ Lua and UI
TOKEN_POS = {kind: (round(TOKEN_ROW[0] + i * (TOKEN_W + 0.5), 3), TOKEN_ROW[1]) for i, (_n, _f, _c, kind) in enumerate(TOKENS)}
MONSTER_HOME = {name: (round(MONSTER_ROW[0] + i * 1.8, 3), MONSTER_ROW[1])
                for i, (name, kind, _n, _f) in enumerate([c for c in CHALLENGES if c[1] == "monster"])}
LAYOUT = {"grid": GRID, "room_deck": ROOM_DECK_POS, "chal": CHAL_POS, "chal_show": CHAL_SHOW,
          "tokens": TOKEN_POS, "token_name": {kind: name for name, _f, _c, kind in TOKENS},
          "token_off": round(ROOM_W / 2 - TOKEN_W / 2 - 0.12, 3), "monster_home": MONSTER_HOME,
          "chal_discard": CHAL_DISCARD, "chal_total": len(chal_cards), "station": [23.0, 12.6],
          "text": CHAL_TEXT, "hearts": LAYOUT_HEARTS, "version": VERSION}
LUA = (ROOT / "global.lua").read_text().replace("__LAYOUT__", json.dumps(LAYOUT))
XML = (ROOT / "global.xml").read_text()

now = time.localtime()
save_json = {
    "SaveName": SAVE_NAME, "EpochTime": int(time.time()), "Date": time.strftime("%m/%d/%Y %I:%M:%S %p", now),
    "VersionNumber": "v14.2.2", "GameMode": "NULLWAKE", "GameAuthor": "NULLWAKE team",
    "GameDescription": "Cooperative sci-fi survival horror for 2-4 players.", "Tags": [], "Gravity": 0.5,
    "PlayArea": 0.5, "Table": "Table_RPG", "Sky": "Sky_Regal", "Note": "",
    "Rules": "", "Hands": {"Enable": True, "DisableUnused": False, "Hiding": 0},
    "LuaScript": LUA, "LuaScriptState": "", "XmlUI": XML, "SnapPoints": [], "ObjectStates": objs,
}
(OUT / f"{SAVE_NAME}.json").write_text(json.dumps(save_json, indent=1, ensure_ascii=False))
old = SAVES / f"{SAVE_NAME}.json"
if old.exists() and json.loads(old.read_text()).get("LuaScript", "").find("NULLWAKE v3") < 0:
    backup = SAVES / f"{SAVE_NAME}-v2.6.json"   # the real-time game's last save, kept once
    if not backup.exists():
        shutil.copy(old, backup)
shutil.copy(OUT / f"{SAVE_NAME}.json", SAVES / f"{SAVE_NAME}.json")
print(f"{len(objs)} objects: {len(room_cards)} rooms in the deck + the Safe Room, {len(chal_cards)} challenge cards, "
      f"{sum(t[2] for t in TOKENS)} tokens")
print(f"files: {len(HASHED)}, {len(LOCAL)} local only (not on Steam Cloud)")
print(f"save → {SAVES / (SAVE_NAME + '.json')}")

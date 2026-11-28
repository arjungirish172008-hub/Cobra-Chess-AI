import os
import sys
import math
import time
import pygame
import chess
from engine import get_bot_move, get_top_lines, format_eval, explain_move, evaluate_user_move, safe_san

# --- Window & Unified Cobra Palette Constants ---
INITIAL_WIDTH = 1080
INITIAL_HEIGHT = 640
MAX_FPS = 30

BG_DARK       = pygame.Color("#141514")
PANEL_BG      = pygame.Color("#1E201F")
CARD_BG       = pygame.Color("#262927")
CARD_HOVER    = pygame.Color("#313633")
BTN_BG        = pygame.Color("#2A2E2C")
BTN_HOVER     = pygame.Color("#363D39")
BTN_BORDER    = pygame.Color("#434A46")
BTN_DISABLED  = pygame.Color("#202221")
ACCENT_GREEN  = pygame.Color("#00E676")
ACCENT_CYAN   = pygame.Color("#00E5FF")
ACCENT_GOLD   = pygame.Color("#FFD54F")
TEXT_PRIMARY  = pygame.Color("#F5F7F6")
TEXT_MUTED    = pygame.Color("#9EA6A1")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
IMAGES_DIR = os.path.join(BASE_DIR, "images")

RAW_IMAGES = {}
SCALED_IMAGES = {}
CURRENT_SQ_SIZE = 0

# --- 5 Bots + 6th Grandpa Cobra Analysis Slot (2 Rows x 3 Columns) ---
MENU_CARDS = [
    {"elo": 400,  "mascot": "hatchling",     "name": "HATCHLING",     "tag": "400 ELO • BABY SNAKE",    "desc": "Playful & clumsy • Leaves pieces hanging",  "color": "#66BB6A", "mode": "bot"},
    {"elo": 800,  "mascot": "viper",         "name": "VIPER",         "tag": "800 ELO • VIPER SNAKE",   "desc": "Sneaky ambusher • Spots 1-move threats",    "color": "#26A69A", "mode": "bot"},
    {"elo": 1200, "mascot": "python",        "name": "PYTHON",        "tag": "1200 ELO • PYTHON",       "desc": "Steady constrictor • Solid fundamentals",   "color": "#29B6F6", "mode": "bot"},
    {"elo": 1800, "mascot": "king_cobra",    "name": "KING COBRA",    "tag": "1800 ELO • KING COBRA",   "desc": "Royal tactician • Sharp combinations",      "color": "#AB47BC", "mode": "bot"},
    {"elo": 2400, "mascot": "apex_cobra",    "name": "APEX COBRA",    "tag": "2400 ELO • APEX PREDATOR","desc": "Ruthless grandmaster • Deep calculation",   "color": "#FFA726", "mode": "bot"},
    {"elo": 0,    "mascot": "grandpa_cobra", "name": "GRANDPA COBRA", "tag": "ENGINE • PLAY BOTH SIDES","desc": "Wise coach • Live lines & move feedback",   "color": "#00E676", "mode": "analysis"},
]

# --- Smart Image Loader ---
def load_raw_images():
    pieces = ['wp', 'wR', 'wN', 'wB', 'wQ', 'wK', 'bp', 'bR', 'bN', 'bB', 'bQ', 'bK']
    if not os.path.exists(IMAGES_DIR):
        print(f"ERROR: Could not find 'images' folder at: {IMAGES_DIR}")
        sys.exit()

    existing_files = os.listdir(IMAGES_DIR)
    for piece in pieces:
        possible_names = [
            f"{piece}.png",
            f"{piece}.png.png",
            f"{piece[0]}P.png" if piece[1] == 'p' else f"{piece}.png",
            f"{piece[0]}P.png.png" if piece[1] == 'p' else f"{piece}.png.png",
        ]
        found_file = next((name for name in possible_names if name in existing_files), None)
        if found_file:
            img_path = os.path.join(IMAGES_DIR, found_file)
            RAW_IMAGES[piece] = pygame.image.load(img_path)
        else:
            print(f"ERROR: Missing piece image for '{piece}'.")
            sys.exit()

def get_scaled_images(sq_size):
    global CURRENT_SQ_SIZE, SCALED_IMAGES
    if sq_size != CURRENT_SQ_SIZE and sq_size > 0:
        CURRENT_SQ_SIZE = sq_size
        SCALED_IMAGES = {k: pygame.transform.smoothscale(img, (sq_size, sq_size)) for k, img in RAW_IMAGES.items()}
    return SCALED_IMAGES

# --- Dynamic Font Fitting Helper ---
def fit_font(text, max_size, min_size, max_width, bold=True):
    for size in range(max_size, min_size - 1, -1):
        f = pygame.font.SysFont("Arial", size, bold=bold)
        if f.size(text)[0] <= max_width:
            return f
    return pygame.font.SysFont("Arial", min_size, bold=bold)

# --- Cartoonish Green Striking Cobra Logo ---
def draw_cobra_brand_logo(surface, cx, cy, scale=1.0, t=0.0):
    s = scale
    bob = int(math.sin(t * 3.5) * 3 * s)

    rad = max(18, int(68 * s))
    pygame.draw.circle(surface, pygame.Color("#1A221D"), (cx, cy), rad)
    pygame.draw.circle(surface, ACCENT_GREEN, (cx, cy), rad, max(2, int(3.5 * s)))

    def pt(nx, ny):
        return (cx + int(nx * s), cy + int(ny * s) + bob)

    outer_cobra = [
        pt(16, 52), pt(32, 26), pt(42, -4), pt(34, -30), pt(10, -44),
        pt(-18, -45), pt(-38, -38), pt(-46, -28), pt(-43, -21), pt(-24, -18),
        pt(-17, -4), pt(-21, 14), pt(-15, 16), pt(-7, 2), pt(-5, -20),
        pt(12, -24), pt(24, -8), pt(23, 20),
    ]
    pygame.draw.polygon(surface, pygame.Color("#00C853"), outer_cobra)
    pygame.draw.polygon(surface, pygame.Color("#69F0AE"), outer_cobra, max(1, int(2 * s)))

    ridge_pts = [pt(32, 16), pt(35, -6), pt(26, -26), pt(6, -37), pt(-18, -38)]
    pygame.draw.lines(surface, pygame.Color("#B9F6CA"), False, ridge_pts, max(1, int(2.5 * s)))

    inner_rib = [pt(-4, 46), pt(3, 22), pt(7, -2), pt(3, -15), pt(-3, -16), pt(-2, 4)]
    pygame.draw.polygon(surface, pygame.Color("#00E676"), inner_rib)
    pygame.draw.polygon(surface, pygame.Color("#1B5E20"), inner_rib, max(1, int(1.5 * s)))

    eye_pts = [pt(-34, -31), pt(-20, -34), pt(-25, -26), pt(-35, -26)]
    pygame.draw.polygon(surface, (255, 255, 255), eye_pts)
    pygame.draw.circle(surface, pygame.Color("#1B5E20"), pt(-28, -29), max(1, int(2.3 * s)))

    f1 = [pt(-39, -21), pt(-35, -20), pt(-36, -11)]
    f2 = [pt(-33, -20), pt(-29, -19), pt(-30, -10)]
    pygame.draw.polygon(surface, (255, 255, 255), f1)
    pygame.draw.polygon(surface, (255, 255, 255), f2)

    flick = int(math.sin(t * 14.0) * 3 * s)
    t1 = pt(-21, 1)
    t2 = (cx + int(-26 * s), cy + int(14 * s) + bob)
    t3 = (cx + int(-25 * s) + flick, cy + int(25 * s) + bob)
    w_t = max(1, int(2 * s))
    pygame.draw.lines(surface, pygame.Color("#FF5252"), False, [t1, t2, t3], w_t)
    pygame.draw.line(surface, pygame.Color("#FF5252"), t3, (t3[0] - int(4 * s), t3[1] + int(5 * s)), w_t)
    pygame.draw.line(surface, pygame.Color("#FF5252"), t3, (t3[0] + int(3 * s), t3[1] + int(5 * s)), w_t)

# --- Animated Playful Snake Mascots for the 6 Cards ---
def draw_snake_mascot(surface, mascot_id, cx, cy, scale=1.0, t=0.0, excited=False):
    s = scale
    speed = 1.6 if excited else 1.0
    phase = t * speed

    rad = max(14, int(36 * s))
    pygame.draw.circle(surface, pygame.Color("#181A19"), (cx, cy), rad)

    if mascot_id == "hatchling":
        pygame.draw.circle(surface, pygame.Color("#66BB6A"), (cx, cy), rad, max(1, int(2 * s)))
        bob = int(math.sin(phase * 4.2) * 3 * s)
        tilt = int(math.cos(phase * 3.1) * 2 * s)

        hx, hy = cx + tilt, cy - int(6 * s) + bob
        pygame.draw.circle(surface, pygame.Color("#81C784"), (hx, hy), max(6, int(14 * s)))
        pygame.draw.circle(surface, pygame.Color("#A5D6A7"), (hx, hy - int(2 * s)), max(5, int(11 * s)))

        blink = (math.sin(phase * 1.9) > 0.92)
        if blink:
            pygame.draw.line(surface, pygame.Color("#1B5E20"), (hx - int(8 * s), hy - int(3 * s)), (hx - int(2 * s), hy - int(3 * s)), max(1, int(2 * s)))
            pygame.draw.line(surface, pygame.Color("#1B5E20"), (hx + int(2 * s), hy - int(4 * s)), (hx + int(9 * s), hy - int(4 * s)), max(1, int(2 * s)))
        else:
            pygame.draw.circle(surface, (255, 255, 255), (hx - int(5 * s), hy - int(3 * s)), max(2, int(4.2 * s)))
            pygame.draw.circle(surface, (255, 255, 255), (hx + int(5 * s), hy - int(4 * s)), max(2, int(5.2 * s)))
            pygame.draw.circle(surface, (20, 20, 20), (hx - int(4 * s), hy - int(3 * s)), max(1, int(2.1 * s)))
            pygame.draw.circle(surface, (20, 20, 20), (hx + int(4 * s), hy - int(4 * s)), max(1, int(2.4 * s)))

        pygame.draw.circle(surface, pygame.Color("#FF8A80"), (hx - int(8 * s), hy + int(2 * s)), max(1, int(2.3 * s)))
        pygame.draw.circle(surface, pygame.Color("#FF8A80"), (hx + int(8 * s), hy + int(2 * s)), max(1, int(2.3 * s)))
        pygame.draw.arc(surface, pygame.Color("#1B5E20"), pygame.Rect(hx - int(4 * s), hy + int(1 * s), int(8 * s), int(6 * s)), 3.3, 6.1, max(1, int(2 * s)))

        egg_pts = [
            (cx - int(18 * s), cy + int(4 * s)), (cx - int(12 * s), cy + int(10 * s)),
            (cx - int(6 * s),  cy + int(3 * s)), (cx,               cy + int(11 * s)),
            (cx + int(6 * s),  cy + int(3 * s)), (cx + int(12 * s), cy + int(10 * s)),
            (cx + int(18 * s), cy + int(4 * s)), (cx + int(14 * s), cy + int(23 * s)),
            (cx - int(14 * s), cy + int(23 * s)),
        ]
        pygame.draw.polygon(surface, pygame.Color("#FFFDE7"), egg_pts)
        pygame.draw.polygon(surface, pygame.Color("#D7CCC8"), egg_pts, max(1, int(1.5 * s)))

        q_y = cy - int(21 * s) - int(abs(math.sin(phase * 3.0)) * 4 * s)
        q_font = pygame.font.SysFont("Arial", max(10, int(13 * s)), bold=True)
        surface.blit(q_font.render("?", True, ACCENT_GOLD), (cx + int(15 * s), q_y))

    elif mascot_id == "viper":
        pygame.draw.circle(surface, pygame.Color("#26A69A"), (cx, cy), rad, max(1, int(2 * s)))
        spring = int(math.sin(phase * 4.8) * 3 * s)

        pygame.draw.ellipse(surface, pygame.Color("#00796B"), pygame.Rect(cx - int(21 * s), cy + int(10 * s), int(42 * s), int(13 * s)))
        pygame.draw.ellipse(surface, pygame.Color("#26A69A"), pygame.Rect(cx - int(17 * s), cy + int(2 * s) + spring // 2, int(34 * s), int(12 * s)))

        hy = cy - int(10 * s) + spring
        head_pts = [
            (cx, hy - int(12 * s)), (cx + int(14 * s), hy - int(2 * s)),
            (cx + int(8 * s),  hy + int(9 * s)), (cx - int(8 * s),  hy + int(9 * s)),
            (cx - int(14 * s), hy - int(2 * s)),
        ]
        pygame.draw.polygon(surface, pygame.Color("#00897B"), head_pts)
        pygame.draw.polygon(surface, pygame.Color("#80CBC4"), head_pts, max(1, int(1.5 * s)))

        eye_shift = int(math.sin(phase * 2.5) * 1.5 * s)
        pygame.draw.ellipse(surface, ACCENT_GOLD, pygame.Rect(cx - int(9 * s), hy - int(4 * s), int(6 * s), int(5 * s)))
        pygame.draw.ellipse(surface, ACCENT_GOLD, pygame.Rect(cx + int(3 * s), hy - int(4 * s), int(6 * s), int(5 * s)))
        pygame.draw.line(surface, (15, 15, 15), (cx - int(6 * s) + eye_shift, hy - int(4 * s)), (cx - int(6 * s) + eye_shift, hy + int(1 * s)), max(1, int(2 * s)))
        pygame.draw.line(surface, (15, 15, 15), (cx + int(6 * s) + eye_shift, hy - int(4 * s)), (cx + int(6 * s) + eye_shift, hy + int(1 * s)), max(1, int(2 * s)))

        pygame.draw.polygon(surface, (255, 255, 255), [(cx - int(4 * s), hy + int(8 * s)), (cx - int(2 * s), hy + int(8 * s)), (cx - int(3 * s), hy + int(12 * s))])
        pygame.draw.polygon(surface, (255, 255, 255), [(cx + int(2 * s), hy + int(8 * s)), (cx + int(4 * s), hy + int(8 * s)), (cx + int(3 * s), hy + int(12 * s))])

        if math.sin(phase * 11.0) > -0.1:
            t_len = int((7 + 4 * math.sin(phase * 16.0)) * s)
            t_start = (cx, hy + int(9 * s))
            t_mid = (cx, hy + int(9 * s) + t_len)
            pygame.draw.line(surface, pygame.Color("#FF5252"), t_start, t_mid, max(1, int(2 * s)))
            pygame.draw.line(surface, pygame.Color("#FF5252"), t_mid, (cx - int(4 * s), t_mid[1] + int(4 * s)), max(1, int(1.5 * s)))
            pygame.draw.line(surface, pygame.Color("#FF5252"), t_mid, (cx + int(4 * s), t_mid[1] + int(4 * s)), max(1, int(1.5 * s)))

    elif mascot_id == "python":
        pygame.draw.circle(surface, pygame.Color("#29B6F6"), (cx, cy), rad, max(1, int(2 * s)))
        squeeze = int(math.sin(phase * 3.0) * 2 * s)

        rook_col = pygame.Color("#CFD8DC")
        pygame.draw.rect(surface, rook_col, pygame.Rect(cx - int(8 * s), cy - int(15 * s), int(16 * s), int(36 * s)), border_radius=2)
        pygame.draw.rect(surface, rook_col, pygame.Rect(cx - int(11 * s), cy - int(20 * s), int(22 * s), int(6 * s)))
        pygame.draw.rect(surface, rook_col, pygame.Rect(cx - int(12 * s), cy + int(17 * s), int(24 * s), int(6 * s)))

        pygame.draw.ellipse(surface, pygame.Color("#0277BD"), pygame.Rect(cx - int(16 * s) + squeeze, cy + int(4 * s), int(32 * s) - 2 * squeeze, int(10 * s)))
        pygame.draw.ellipse(surface, pygame.Color("#29B6F6"), pygame.Rect(cx - int(15 * s) - squeeze, cy - int(6 * s), int(30 * s) + 2 * squeeze, int(10 * s)))
        pygame.draw.ellipse(surface, pygame.Color("#FFD54F"), pygame.Rect(cx - int(9 * s), cy - int(4 * s), int(6 * s), int(4 * s)))
        pygame.draw.ellipse(surface, pygame.Color("#FFD54F"), pygame.Rect(cx + int(4 * s), cy + int(6 * s), int(6 * s), int(4 * s)))

        hy = cy - int(15 * s) + int(math.cos(phase * 3.0) * 1.5 * s)
        pygame.draw.ellipse(surface, pygame.Color("#0288D1"), pygame.Rect(cx - int(10 * s), hy - int(8 * s), int(20 * s), int(15 * s)))
        pygame.draw.circle(surface, ACCENT_GOLD, (cx - int(4 * s), hy - int(2 * s)), max(2, int(2.8 * s)))
        pygame.draw.circle(surface, ACCENT_GOLD, (cx + int(4 * s), hy - int(2 * s)), max(2, int(2.8 * s)))
        pygame.draw.circle(surface, (15, 15, 15), (cx - int(4 * s), hy - int(2 * s)), max(1, int(1.4 * s)))
        pygame.draw.circle(surface, (15, 15, 15), (cx + int(4 * s), hy - int(2 * s)), max(1, int(1.4 * s)))

    elif mascot_id == "king_cobra":
        pygame.draw.circle(surface, pygame.Color("#AB47BC"), (cx, cy), rad, max(1, int(2 * s)))
        sway = int(math.sin(phase * 3.2) * 3.2 * s)
        hood_w = int((22 + 2 * math.sin(phase * 4.0)) * s)

        hood_pts = [
            (cx + sway, cy - int(17 * s)), (cx + hood_w + sway, cy - int(4 * s)),
            (cx + int(15 * s) + sway // 2, cy + int(17 * s)), (cx + int(8 * s), cy + int(25 * s)),
            (cx - int(8 * s), cy + int(25 * s)), (cx - int(15 * s) + sway // 2, cy + int(17 * s)),
            (cx - hood_w + sway, cy - int(4 * s)),
        ]
        pygame.draw.polygon(surface, pygame.Color("#6A1B9A"), hood_pts)
        pygame.draw.polygon(surface, pygame.Color("#CE93D8"), hood_pts, max(1, int(2 * s)))

        pygame.draw.circle(surface, ACCENT_GOLD, (cx - int(11 * s) + sway, cy + int(2 * s)), max(2, int(2.8 * s)), 1)
        pygame.draw.circle(surface, ACCENT_GOLD, (cx + int(11 * s) + sway, cy + int(2 * s)), max(2, int(2.8 * s)), 1)

        head_pts = [
            (cx + sway, cy - int(14 * s)), (cx + int(9 * s) + sway, cy - int(4 * s)),
            (cx + int(6 * s) + sway // 2, cy + int(23 * s)), (cx - int(6 * s) + sway // 2, cy + int(23 * s)),
            (cx - int(9 * s) + sway, cy - int(4 * s)),
        ]
        pygame.draw.polygon(surface, pygame.Color("#4A148C"), head_pts)

        pygame.draw.circle(surface, ACCENT_GOLD, (cx - int(4 * s) + sway, cy - int(5 * s)), max(2, int(2.6 * s)))
        pygame.draw.circle(surface, ACCENT_GOLD, (cx + int(4 * s) + sway, cy - int(5 * s)), max(2, int(2.6 * s)))

        cr_y = cy - int(19 * s) + int(math.sin(phase * 4.5) * 1.5 * s)
        crown_pts = [
            (cx - int(10 * s) + sway, cr_y), (cx - int(12 * s) + sway, cr_y - int(9 * s)),
            (cx - int(5 * s) + sway,  cr_y - int(4 * s)), (cx + sway, cr_y - int(11 * s)),
            (cx + int(5 * s) + sway,  cr_y - int(4 * s)), (cx + int(12 * s) + sway, cr_y - int(9 * s)),
            (cx + int(10 * s) + sway, cr_y),
        ]
        pygame.draw.polygon(surface, ACCENT_GOLD, crown_pts)
        pygame.draw.polygon(surface, pygame.Color("#FF8F00"), crown_pts, 1)

    elif mascot_id == "apex_cobra":
        pulse_r = rad + int(math.sin(phase * 5.0) * 2 * s)
        pygame.draw.circle(surface, pygame.Color("#FF5252"), (cx, cy), pulse_r, max(1, int(2 * s)))

        hood_pts = [
            (cx, cy - int(24 * s)), (cx + int(24 * s), cy - int(9 * s)),
            (cx + int(19 * s), cy + int(4 * s)), (cx + int(22 * s), cy + int(11 * s)),
            (cx + int(9 * s), cy + int(25 * s)), (cx - int(9 * s), cy + int(25 * s)),
            (cx - int(22 * s), cy + int(11 * s)), (cx - int(19 * s), cy + int(4 * s)),
            (cx - int(24 * s), cy - int(9 * s)),
        ]
        pygame.draw.polygon(surface, pygame.Color("#212121"), hood_pts)
        pygame.draw.polygon(surface, pygame.Color("#FF6D00"), hood_pts, max(1, int(2 * s)))

        v_pts = [
            (cx, cy - int(15 * s)), (cx + int(12 * s), cy - int(2 * s)),
            (cx + int(6 * s), cy + int(21 * s)), (cx - int(6 * s), cy + int(21 * s)),
            (cx - int(12 * s), cy - int(2 * s)),
        ]
        pygame.draw.polygon(surface, pygame.Color("#B71C1C"), v_pts)

        pygame.draw.polygon(surface, ACCENT_GOLD, [(cx - int(8 * s), cy - int(5 * s)), (cx - int(3 * s), cy - int(2 * s)), (cx - int(7 * s), cy - int(1 * s))])
        pygame.draw.polygon(surface, ACCENT_GOLD, [(cx + int(8 * s), cy - int(5 * s)), (cx + int(3 * s), cy - int(2 * s)), (cx + int(7 * s), cy - int(1 * s))])

        for i in range(3):
            prog = (phase * 1.4 + i * 0.33) % 1.0
            ex = cx + int(math.sin(phase * 4.0 + i * 2.1) * 16 * s)
            ey = cy + int((17 - prog * 42) * s)
            er = max(1, int((2.8 * (1.0 - prog)) * s))
            pygame.draw.circle(surface, ACCENT_GOLD if i % 2 == 0 else pygame.Color("#FF5252"), (ex, ey), er)

    else:
        pygame.draw.circle(surface, ACCENT_GREEN, (cx, cy), rad, max(1, int(2 * s)))
        nod = int(math.sin(phase * 2.6) * 2 * s)

        hood_pts = [
            (cx, cy - int(19 * s) + nod), (cx + int(21 * s), cy - int(4 * s) + nod),
            (cx + int(15 * s), cy + int(17 * s)), (cx + int(8 * s),  cy + int(25 * s)),
            (cx - int(8 * s),  cy + int(25 * s)), (cx - int(15 * s), cy + int(17 * s)),
            (cx - int(21 * s), cy - int(4 * s) + nod),
        ]
        pygame.draw.polygon(surface, pygame.Color("#2E7D32"), hood_pts)
        pygame.draw.polygon(surface, ACCENT_GREEN, hood_pts, max(1, int(2 * s)))

        hy = cy - int(4 * s) + nod
        pygame.draw.ellipse(surface, pygame.Color("#43A047"), pygame.Rect(cx - int(11 * s), hy - int(11 * s), int(22 * s), int(22 * s)))

        pygame.draw.arc(surface, (245, 245, 245), pygame.Rect(cx - int(7 * s), hy - int(17 * s), int(14 * s), int(9 * s)), 0.2, 2.9, max(2, int(2.2 * s)))
        pygame.draw.line(surface, (245, 245, 245), (cx - int(10 * s), hy - int(7 * s)), (cx - int(3 * s), hy - int(6 * s)), max(2, int(2.2 * s)))
        pygame.draw.line(surface, (245, 245, 245), (cx + int(3 * s), hy - int(6 * s)), (cx + int(10 * s), hy - int(7 * s)), max(2, int(2.2 * s)))

        glass_r = max(3, int(5.2 * s))
        lx, rx = cx - int(6 * s), cx + int(6 * s)
        gy = hy - int(1 * s)
        pygame.draw.circle(surface, pygame.Color("#E0F2F1"), (lx, gy), glass_r)
        pygame.draw.circle(surface, pygame.Color("#E0F2F1"), (rx, gy), glass_r)
        pygame.draw.circle(surface, (25, 25, 25), (lx, gy), max(1, int(2 * s)))
        pygame.draw.circle(surface, (25, 25, 25), (rx, gy), max(1, int(2 * s)))
        pygame.draw.circle(surface, ACCENT_GOLD, (lx, gy), glass_r, max(1, int(2 * s)))
        pygame.draw.circle(surface, ACCENT_GOLD, (rx, gy), glass_r, max(1, int(2 * s)))
        pygame.draw.line(surface, ACCENT_GOLD, (lx + glass_r, gy), (rx - glass_r, gy), max(1, int(2 * s)))

        beard_pts = [(cx - int(7 * s), hy + int(7 * s)), (cx + int(7 * s), hy + int(7 * s)), (cx, hy + int(19 * s))]
        pygame.draw.polygon(surface, (240, 240, 240), beard_pts)

        spark_alpha = int(160 + 95 * math.sin(phase * 4.5))
        bx, by = cx + int(20 * s), cy - int(19 * s) + nod
        pygame.draw.circle(surface, ACCENT_GOLD, (bx, by), max(2, int(4 * s)))
        if spark_alpha > 200:
            pygame.draw.line(surface, ACCENT_GOLD, (bx, by - int(7 * s)), (bx, by - int(5 * s)), 1)
            pygame.draw.line(surface, ACCENT_GOLD, (bx + int(5 * s), by - int(4 * s)), (bx + int(7 * s), by - int(5 * s)), 1)

# --- Text Wrapping Helper ---
def wrap_text(text, font, max_width):
    words = text.split(" ")
    lines = []
    current = ""
    for word in words:
        test = f"{current} {word}".strip()
        if font.size(test)[0] <= max_width:
            current = test
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines

# --- Directional Move Arrow on Board ---
def draw_board_arrow(screen, move, board_x, board_y, sq_size, flipped, color=(0, 230, 118, 175)):
    if not move:
        return
    f_file = chess.square_file(move.from_square)
    f_rank = chess.square_rank(move.from_square)
    t_file = chess.square_file(move.to_square)
    t_rank = chess.square_rank(move.to_square)

    f_col = (7 - f_file) if flipped else f_file
    f_row = f_rank if flipped else (7 - f_rank)
    t_col = (7 - t_file) if flipped else t_file
    t_row = t_rank if flipped else (7 - t_rank)

    x1 = f_col * sq_size + sq_size / 2
    y1 = f_row * sq_size + sq_size / 2
    x2 = t_col * sq_size + sq_size / 2
    y2 = t_row * sq_size + sq_size / 2

    dx, dy = x2 - x1, y2 - y1
    dist = math.hypot(dx, dy)
    if dist < 1:
        return

    ux, uy = dx / dist, dy / dist
    px, py = -uy, ux

    x1 += ux * (sq_size * 0.18)
    y1 += uy * (sq_size * 0.18)

    head_len = sq_size * 0.36
    head_w   = sq_size * 0.28
    shaft_w  = sq_size * 0.11

    bx = x2 - ux * head_len
    by = y2 - uy * head_len

    pts = [
        (x1 + px * shaft_w, y1 + py * shaft_w),
        (bx + px * shaft_w, by + py * shaft_w),
        (bx + px * head_w,  by + py * head_w),
        (x2, y2),
        (bx - px * head_w,  by - py * head_w),
        (bx - px * shaft_w, by - py * shaft_w),
        (x1 - px * shaft_w, y1 - py * shaft_w),
    ]

    board_px = sq_size * 8
    arrow_surf = pygame.Surface((board_px, board_px), pygame.SRCALPHA)
    pygame.draw.polygon(arrow_surf, color, pts)
    screen.blit(arrow_surf, (board_x, board_y))

# --- Splash Screen Renderer ---
def draw_splash(screen, elapsed, now):
    screen.fill(BG_DARK)
    w, h = screen.get_size()
    cx, cy = w // 2, h // 2

    scale = min(w, h) / 480.0
    draw_cobra_brand_logo(screen, cx, cy - int(65 * scale), scale=1.22 * scale, t=now)

    title_font = pygame.font.SysFont("Arial", max(28, int(46 * scale)), bold=True)
    sub_font   = pygame.font.SysFont("Arial", max(13, int(16 * scale)), bold=True)

    title_surf = title_font.render("COBRA CHESS", True, TEXT_PRIMARY)
    screen.blit(title_surf, title_surf.get_rect(center=(cx, cy + int(45 * scale))))

    sub_surf = sub_font.render("5 ELO BOTS & GRANDPA COBRA ANALYSIS SUITE", True, ACCENT_GREEN)
    screen.blit(sub_surf, sub_surf.get_rect(center=(cx, cy + int(80 * scale))))

    bar_w = int(300 * scale)
    bar_h = max(6, int(8 * scale))
    progress = min(1.0, elapsed / 2.0)
    bar_rect = pygame.Rect(cx - bar_w // 2, cy + int(112 * scale), bar_w, bar_h)
    pygame.draw.rect(screen, CARD_BG, bar_rect, border_radius=4)
    fill_rect = pygame.Rect(bar_rect.x, bar_rect.y, int(bar_w * progress), bar_h)
    pygame.draw.rect(screen, ACCENT_GREEN, fill_rect, border_radius=4)

# --- Main Menu ---
def draw_menu(screen, mouse_pos, now, player_color):
    screen.fill(BG_DARK)
    w, h = screen.get_size()

    margin_x = max(22, int(w * 0.038))
    header_h = max(84, int(h * 0.155))

    logo_x = margin_x + 28
    logo_y = header_h // 2 + 2
    draw_cobra_brand_logo(screen, logo_x, logo_y, scale=0.40, t=now)

    title_font = fit_font("COBRA CHESS", max(20, int(h * 0.046)), 16, max(160, w // 2 - 120), bold=True)
    sub_font   = fit_font("Select a bot or Grandpa Cobra to begin", max(13, int(h * 0.021)), 10, max(180, w // 2 - 80), bold=False)

    screen.blit(title_font.render("COBRA CHESS", True, TEXT_PRIMARY), (logo_x + 38, logo_y - 22))
    screen.blit(sub_font.render("Select a bot or Grandpa Cobra to begin", True, TEXT_MUTED), (logo_x + 38, logo_y + 7))

    # Top-Right Corner: Play as White / Black Selector
    toggle_w = 216
    toggle_h = 38
    toggle_x = w - margin_x - toggle_w
    toggle_y = header_h // 2 - toggle_h // 2

    lbl_f = pygame.font.SysFont("Arial", 12, bold=True)
    lbl_s = lbl_f.render("PLAY AS:", True, TEXT_MUTED)
    screen.blit(lbl_s, lbl_s.get_rect(midright=(toggle_x - 10, toggle_y + toggle_h // 2)))

    container_rect = pygame.Rect(toggle_x, toggle_y, toggle_w, toggle_h)
    pygame.draw.rect(screen, CARD_BG, container_rect, border_radius=8)
    pygame.draw.rect(screen, BTN_BORDER, container_rect, 1, border_radius=8)

    half_w = (toggle_w - 6) // 2
    white_btn = pygame.Rect(toggle_x + 3, toggle_y + 3, half_w, toggle_h - 6)
    black_btn = pygame.Rect(toggle_x + 3 + half_w, toggle_y + 3, half_w, toggle_h - 6)

    for btn_r, is_active, label_txt, is_w in [
        (white_btn, player_color == chess.WHITE, "White", True),
        (black_btn, player_color == chess.BLACK, "Black", False),
    ]:
        if is_active:
            pygame.draw.rect(screen, pygame.Color("#1E3A2B"), btn_r, border_radius=6)
            pygame.draw.rect(screen, ACCENT_GREEN, btn_r, 1, border_radius=6)
        elif btn_r.collidepoint(mouse_pos):
            pygame.draw.rect(screen, CARD_HOVER, btn_r, border_radius=6)

        swatch_x = btn_r.x + 18
        swatch_y = btn_r.centery
        pygame.draw.circle(screen, (245, 245, 245) if is_w else (22, 22, 22), (swatch_x, swatch_y), 7)
        pygame.draw.circle(screen, (120, 120, 120), (swatch_x, swatch_y), 7, 1)

        t_col = ACCENT_GREEN if is_active else TEXT_PRIMARY
        t_s = lbl_f.render(label_txt, True, t_col)
        screen.blit(t_s, t_s.get_rect(midleft=(swatch_x + 13, swatch_y)))

    cols, rows = 3, 2
    gap_x = max(14, int(w * 0.02))
    gap_y = max(14, int(h * 0.024))
    footer_h = 34

    grid_w = w - 2 * margin_x
    grid_h = h - header_h - footer_h - 6
    card_w = (grid_w - gap_x * (cols - 1)) // cols
    card_h = (grid_h - gap_y * (rows - 1)) // rows

    card_rects = []

    for idx, card in enumerate(MENU_CARDS):
        r = idx // cols
        c = idx % cols
        cx = margin_x + c * (card_w + gap_x)
        cy = header_h + r * (card_h + gap_y)
        rect = pygame.Rect(cx, cy, card_w, card_h)
        card_rects.append((rect, card))

        hovered = rect.collidepoint(mouse_pos)
        accent = pygame.Color(card["color"])

        pygame.draw.rect(screen, CARD_HOVER if hovered else CARD_BG, rect, border_radius=12)
        border_w = 2 if (hovered or card["mode"] == "analysis") else 1
        border_col = accent if (hovered or card["mode"] == "analysis") else BTN_BORDER
        pygame.draw.rect(screen, border_col, rect, border_w, border_radius=12)

        mascot_scale = max(0.56, min(0.95, min(card_w / 300.0, card_h / 215.0)))
        mascot_rad = int(36 * mascot_scale)
        m_x = rect.right - mascot_rad - 12
        m_y = rect.y + mascot_rad + 12
        draw_snake_mascot(screen, card["mascot"], m_x, m_y, scale=mascot_scale, t=now, excited=hovered)

        avail_text_w = max(80, (m_x - mascot_rad) - (cx + 14) - 8)

        strip_rect = pygame.Rect(cx + 14, cy + 12, min(int(card_w * 0.24), avail_text_w), 4)
        pygame.draw.rect(screen, accent, strip_rect, border_radius=2)

        tag_font  = fit_font(card["tag"],  max(11, int(card_h * 0.068)), 9,  avail_text_w, bold=True)
        name_font = fit_font(card["name"], max(16, int(card_h * 0.115)), 11, avail_text_w, bold=True)

        tag_surf = tag_font.render(card["tag"], True, accent)
        screen.blit(tag_surf, (cx + 14, cy + 21))

        name_surf = name_font.render(card["name"], True, TEXT_PRIMARY)
        screen.blit(name_surf, (cx + 14, cy + 23 + tag_font.get_height() + 4))

        desc_top = max(m_y + mascot_rad + 8, cy + int(card_h * 0.52))
        desc_font = fit_font("Sample description text", max(12, int(card_h * 0.072)), 10, card_w - 28, bold=False)
        wrapped = wrap_text(card["desc"], desc_font, card_w - 28)
        for line_i, line_txt in enumerate(wrapped[:2]):
            d_surf = desc_font.render(line_txt, True, TEXT_MUTED)
            screen.blit(d_surf, (cx + 14, desc_top + line_i * (desc_font.get_height() + 2)))

        cta_label = "OPEN GRANDPA COBRA →" if card["mode"] == "analysis" else "PLAY MATCH →"
        cta_font = fit_font(cta_label, max(12, int(card_h * 0.075)), 10, card_w - 28, bold=True)
        cta_surf = cta_font.render(cta_label, True, accent if hovered else TEXT_PRIMARY)
        screen.blit(cta_surf, (cx + 14, cy + card_h - cta_font.get_height() - 12))

    tip_font = pygame.font.SysFont("Arial", 12)
    tip_surf = tip_font.render("Press F11 anytime for Fullscreen • Choose White or Black in the top-right corner", True, TEXT_MUTED)
    screen.blit(tip_surf, tip_surf.get_rect(center=(w // 2, h - 16)))

    return card_rects, white_btn, black_btn

# --- Board & Coordinates Rendering ---
def draw_board(screen, board, board_x, board_y, sq_size, sq_selected, hint_move, best_arrow, coord_font, flipped):
    colors = [pygame.Color("#EEEED2"), pygame.Color("#769656")]
    board_px = sq_size * 8

    for row in range(8):
        for col in range(8):
            color = colors[(row + col) % 2]
            pygame.draw.rect(screen, color, pygame.Rect(board_x + col * sq_size, board_y + row * sq_size, sq_size, sq_size))

    if board.move_stack:
        last_m = board.peek()
        for sq in (last_m.from_square, last_m.to_square):
            r = chess.square_rank(sq)
            f = chess.square_file(sq)
            l_row = r if flipped else (7 - r)
            l_col = (7 - f) if flipped else f
            s = pygame.Surface((sq_size, sq_size))
            s.set_alpha(75)
            s.fill(pygame.Color("#CDD26A"))
            screen.blit(s, (board_x + l_col * sq_size, board_y + l_row * sq_size))

    files = ['h', 'g', 'f', 'e', 'd', 'c', 'b', 'a'] if flipped else ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h']
    ranks = ['1', '2', '3', '4', '5', '6', '7', '8'] if flipped else ['8', '7', '6', '5', '4', '3', '2', '1']

    for row in range(8):
        sq_color = colors[row % 2]
        txt_color = colors[1] if sq_color == colors[0] else colors[0]
        lbl = coord_font.render(ranks[row], True, txt_color)
        screen.blit(lbl, (board_x + 4, board_y + row * sq_size + 2))

    for col in range(8):
        sq_color = colors[(7 + col) % 2]
        txt_color = colors[1] if sq_color == colors[0] else colors[0]
        lbl = coord_font.render(files[col], True, txt_color)
        lbl_rect = lbl.get_rect(bottomright=(board_x + col * sq_size + sq_size - 4, board_y + board_px - 2))
        screen.blit(lbl, lbl_rect)

    if board.is_check():
        king_sq = board.king(board.turn)
        if king_sq is not None:
            kr = chess.square_rank(king_sq)
            kf = chess.square_file(king_sq)
            k_row = kr if flipped else (7 - kr)
            k_col = (7 - kf) if flipped else kf
            pygame.draw.rect(screen, pygame.Color("#FF4444"),
                             pygame.Rect(board_x + k_col * sq_size, board_y + k_row * sq_size, sq_size, sq_size))

    if hint_move:
        for sq in [hint_move.from_square, hint_move.to_square]:
            hr = chess.square_rank(sq)
            hf = chess.square_file(sq)
            h_row = hr if flipped else (7 - hr)
            h_col = (7 - hf) if flipped else hf
            s = pygame.Surface((sq_size, sq_size))
            s.set_alpha(135)
            s.fill(ACCENT_CYAN)
            screen.blit(s, (board_x + h_col * sq_size, board_y + h_row * sq_size))

    if sq_selected:
        row, col = sq_selected
        s = pygame.Surface((sq_size, sq_size))
        s.set_alpha(120)
        s.fill(pygame.Color("yellow"))
        screen.blit(s, (board_x + col * sq_size, board_y + row * sq_size))

        sel_file = (7 - col) if flipped else col
        sel_rank = row if flipped else (7 - row)
        selected_sq = chess.square(sel_file, sel_rank)
        piece = board.piece_at(selected_sq)

        if piece and piece.color == board.turn:
            legal_dests = [m.to_square for m in board.legal_moves if m.from_square == selected_sq]
            for dest in legal_dests:
                dr = chess.square_rank(dest)
                df = chess.square_file(dest)
                d_row = dr if flipped else (7 - dr)
                d_col = (7 - df) if flipped else df
                hint_surf = pygame.Surface((sq_size, sq_size), pygame.SRCALPHA)
                if board.piece_at(dest):
                    pygame.draw.circle(hint_surf, (230, 50, 50, 180),
                                       (sq_size // 2, sq_size // 2), sq_size // 2 - 4, max(2, sq_size // 16))
                else:
                    pygame.draw.circle(hint_surf, (0, 0, 0, 75),
                                       (sq_size // 2, sq_size // 2), sq_size // 6)
                screen.blit(hint_surf, (board_x + d_col * sq_size, board_y + d_row * sq_size))

    images = get_scaled_images(sq_size)
    for square in chess.SQUARES:
        piece = board.piece_at(square)
        if piece:
            r = chess.square_rank(square)
            f = chess.square_file(square)
            row = r if flipped else (7 - r)
            col = (7 - f) if flipped else f
            sym = piece.symbol()
            prefix = 'w' if piece.color == chess.WHITE else 'b'
            key = f"{prefix}{sym.upper() if sym.lower() != 'p' else 'p'}"
            screen.blit(images[key], pygame.Rect(board_x + col * sq_size, board_y + row * sq_size, sq_size, sq_size))

    if best_arrow:
        draw_board_arrow(screen, best_arrow, board_x, board_y, sq_size, flipped, color=(0, 230, 118, 185))

# --- Unified Button Renderer ---
def draw_button(screen, rect, text, font, hover=False, disabled=False, active=False):
    if disabled:
        bg = BTN_DISABLED
        border = pygame.Color("#2D302E")
        t_col = pygame.Color("#686E6B")
    elif active:
        bg = pygame.Color("#1E3A2B")
        border = ACCENT_GREEN
        t_col = ACCENT_GREEN
    elif hover:
        bg = BTN_HOVER
        border = ACCENT_GREEN
        t_col = TEXT_PRIMARY
    else:
        bg = BTN_BG
        border = BTN_BORDER
        t_col = TEXT_PRIMARY

    pygame.draw.rect(screen, bg, rect, border_radius=7)
    pygame.draw.rect(screen, border, rect, 1, border_radius=7)
    txt_surf = font.render(text, True, t_col)
    screen.blit(txt_surf, txt_surf.get_rect(center=rect.center))

# --- 4-Card Grandpa Cobra Panel (Shown ONLY in Grandpa Cobra Mode) ---
def draw_engine_lines_panel(screen, panel_rect, board, top_lines, move_review):
    pygame.draw.rect(screen, PANEL_BG, panel_rect)
    pygame.draw.line(screen, pygame.Color("#323634"), (panel_rect.x, 0), (panel_rect.x, panel_rect.height), 2)

    pad = 14
    x = panel_rect.x + pad
    w = panel_rect.width - 2 * pad
    y = 14

    hdr_font  = pygame.font.SysFont("Arial", 15, bold=True)
    sub_font  = pygame.font.SysFont("Arial", 12)
    eval_font = pygame.font.SysFont("Arial", 13, bold=True)
    line_font = pygame.font.SysFont("Consolas", 12)
    why_font  = pygame.font.SysFont("Arial", 12)

    hdr_surf = hdr_font.render("GRANDPA COBRA • ENGINE LINES", True, ACCENT_GREEN)
    screen.blit(hdr_surf, (x, y))
    y += 22

    turn_label = "White to move" if board.turn == chess.WHITE else "Black to move"
    sub_surf = sub_font.render(f"Top 3 Best Moves & Move Review • {turn_label}", True, TEXT_MUTED)
    screen.blit(sub_surf, (x, y))
    y += 24

    avail_h = panel_rect.height - y - 14
    gap = 9
    card_h = max(84, (avail_h - gap * 3) // 4)

    # --- CARDS 1 to 3: TOP 3 BEST MOVES ---
    for idx in range(3):
        c_rect = pygame.Rect(x, y, w, card_h)
        pygame.draw.rect(screen, CARD_BG, c_rect, border_radius=8)

        if idx < len(top_lines) and not board.is_game_over():
            score_cp, pv = top_lines[idx]
            border_col = ACCENT_GREEN if idx == 0 else BTN_BORDER
            pygame.draw.rect(screen, border_col, c_rect, 2 if idx == 0 else 1, border_radius=8)

            eval_str = format_eval(score_cp)
            eval_bg = pygame.Color("#1B5E20") if score_cp >= 25 else (pygame.Color("#8E1C1C") if score_cp <= -25 else pygame.Color("#3A3E3C"))

            first_san = safe_san(board, pv[0]) if pv else "-"
            rank_surf = eval_font.render(f"#{idx + 1} Best: {first_san}", True, ACCENT_GOLD if idx == 0 else TEXT_PRIMARY)
            screen.blit(rank_surf, (c_rect.x + 10, c_rect.y + 7))

            pill_w = max(52, eval_font.size(eval_str)[0] + 14)
            pill_rect = pygame.Rect(c_rect.right - pill_w - 8, c_rect.y + 6, pill_w, 20)
            pygame.draw.rect(screen, eval_bg, pill_rect, border_radius=5)
            ev_surf = eval_font.render(eval_str, True, TEXT_PRIMARY)
            screen.blit(ev_surf, ev_surf.get_rect(center=pill_rect.center))

            try:
                san_line = board.variation_san(pv)
            except Exception:
                san_line = " ".join(m.uci() for m in pv)
            line_wrapped = wrap_text(san_line, line_font, w - 20)
            l_surf = line_font.render(line_wrapped[0] if line_wrapped else "", True, ACCENT_CYAN)
            screen.blit(l_surf, (c_rect.x + 10, c_rect.y + 29))

            why_txt = f"Why: {explain_move(board, pv[0])}"
            why_wrapped = wrap_text(why_txt, why_font, w - 20)
            wy = c_rect.y + 47
            for w_line in why_wrapped[:max(1, (card_h - 50) // 15)]:
                w_surf = why_font.render(w_line, True, TEXT_PRIMARY if idx == 0 else TEXT_MUTED)
                screen.blit(w_surf, (c_rect.x + 10, wy))
                wy += 15
        else:
            pygame.draw.rect(screen, BTN_BORDER, c_rect, 1, border_radius=8)
            empty_s = sub_font.render(f"#{idx + 1} — No further moves", True, TEXT_MUTED)
            screen.blit(empty_s, (c_rect.x + 10, c_rect.y + 12))

        y += card_h + gap

    # --- CARD 4: YOUR MOVE REVIEW ---
    r_rect = pygame.Rect(x, y, w, card_h)
    pygame.draw.rect(screen, pygame.Color("#222524"), r_rect, border_radius=8)

    if move_review:
        badge_col = pygame.Color(move_review["color"])
        pygame.draw.rect(screen, badge_col, r_rect, 2, border_radius=8)

        v_txt = move_review["verdict"]
        v_w = max(72, eval_font.size(v_txt)[0] + 14)
        v_pill = pygame.Rect(r_rect.x + 10, r_rect.y + 7, v_w, 20)
        pygame.draw.rect(screen, badge_col, v_pill, border_radius=5)
        v_surf = eval_font.render(v_txt, True, pygame.Color("#121212"))
        screen.blit(v_surf, v_surf.get_rect(center=v_pill.center))

        h_surf = eval_font.render(move_review["headline"], True, TEXT_PRIMARY)
        screen.blit(h_surf, (v_pill.right + 8, r_rect.y + 8))

        d_wrapped = wrap_text(move_review["detail"], why_font, w - 20)
        dy = r_rect.y + 32
        for d_line in d_wrapped[:max(1, (card_h - 35) // 15)]:
            d_surf = why_font.render(d_line, True, TEXT_PRIMARY)
            screen.blit(d_surf, (r_rect.x + 10, dy))
            dy += 15
    else:
        pygame.draw.rect(screen, ACCENT_GOLD, r_rect, 1, border_radius=8)
        t_surf = eval_font.render("YOUR MOVE REVIEW", True, ACCENT_GOLD)
        screen.blit(t_surf, (r_rect.x + 10, r_rect.y + 10))
        p_wrapped = wrap_text("Play any move for White or Black! Grandpa Cobra will explain if it was best or why another move was stronger.", why_font, w - 20)
        py = r_rect.y + 32
        for p_line in p_wrapped[:3]:
            p_surf = why_font.render(p_line, True, TEXT_MUTED)
            screen.blit(p_surf, (r_rect.x + 10, py))
            py += 16

# --- Main Application Loop ---
def main():
    pygame.init()
    screen = pygame.display.set_mode((INITIAL_WIDTH, INITIAL_HEIGHT), pygame.RESIZABLE)
    pygame.display.set_caption("Cobra Chess")
    clock = pygame.time.Clock()

    load_raw_images()

    state = "SPLASH"
    splash_start = time.time()

    player_color = chess.WHITE
    active_card = MENU_CARDS[5]
    board = chess.Board()
    sq_selected = ()
    player_clicks = []
    hint_move = None
    resigned = False
    is_fullscreen = False
    top_lines = []
    move_review = None
    status_note = ""
    click_lock_until = 0.0

    def refresh_analysis():
        """Runs Multi-PV engine analysis ONLY when inside Grandpa Cobra mode."""
        nonlocal top_lines, hint_move
        if active_card["mode"] != "analysis" or board.is_game_over():
            top_lines = []
            hint_move = None
            return
        top_lines = get_top_lines(board, max_depth=3, num_lines=3, time_limit=0.65, use_quiescence=True)
        hint_move = top_lines[0][1][0] if top_lines else None

    def start_session(card, chosen_color=None):
        nonlocal active_card, player_color, board, sq_selected, player_clicks
        nonlocal hint_move, resigned, state, status_note, move_review, top_lines, click_lock_until

        if chosen_color is not None:
            player_color = chosen_color
        active_card = card

        # Fresh empty game board (0 moves played)
        board = chess.Board()
        sq_selected = ()
        player_clicks = []
        hint_move = None
        resigned = False
        move_review = None
        top_lines = []
        status_note = ""
        state = "GAME"

        pygame.event.clear()
        click_lock_until = time.time() + 0.35

        refresh_analysis()

    running = True
    while running:
        now = time.time()
        win_w, win_h = screen.get_size()
        mouse_pos = pygame.mouse.get_pos()

        # --- STATE 1: SPLASH SCREEN (2 Seconds) ---
        if state == "SPLASH":
            elapsed = now - splash_start
            draw_splash(screen, elapsed, now)
            pygame.display.flip()

            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    running = False
                elif e.type in (pygame.MOUSEBUTTONDOWN, pygame.KEYDOWN):
                    state = "MENU"
                    pygame.event.clear()

            if elapsed >= 2.0:
                state = "MENU"
                pygame.event.clear()
            clock.tick(MAX_FPS)
            continue

        # --- STATE 2: MAIN MENU ---
        if state == "MENU":
            card_rects, white_btn, black_btn = draw_menu(screen, mouse_pos, now, player_color)
            pygame.display.flip()

            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    running = False
                elif e.type == pygame.KEYDOWN and e.key == pygame.K_F11:
                    is_fullscreen = not is_fullscreen
                    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN) if is_fullscreen else pygame.display.set_mode((INITIAL_WIDTH, INITIAL_HEIGHT), pygame.RESIZABLE)
                elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                    if white_btn.collidepoint(e.pos):
                        player_color = chess.WHITE
                    elif black_btn.collidepoint(e.pos):
                        player_color = chess.BLACK
                    else:
                        for rect, card in card_rects:
                            if rect.collidepoint(e.pos):
                                start_session(card, player_color)
                                break

            clock.tick(MAX_FPS)
            continue

        # --- STATE 3: ACTIVE GAME / GRANDPA COBRA ---
        is_analysis = (active_card["mode"] == "analysis")
        flipped = (player_color == chess.BLACK)
        show_lines_panel = is_analysis

        ctrl_w = max(210, int(win_w * 0.19)) if show_lines_panel else max(240, int(win_w * 0.28))
        lines_w = max(340, int(win_w * 0.33)) if show_lines_panel else 0

        avail_board_w = win_w - ctrl_w - lines_w
        sq_size = max(24, min(win_h, avail_board_w) // 8)
        board_px = sq_size * 8
        board_x = max(0, (avail_board_w - board_px) // 2)
        board_y = max(0, (win_h - board_px) // 2)

        ctrl_x = avail_board_w
        ctrl_rect = pygame.Rect(ctrl_x, 0, ctrl_w, win_h)

        btn_font   = pygame.font.SysFont("Arial", max(12, int(board_px * 0.025)), bold=True)
        coord_font = pygame.font.SysFont("Arial", max(10, int(sq_size * 0.21)), bold=True)

        btn_w = int(ctrl_w * 0.85)
        btn_h = max(32, int(win_h * 0.06))
        btn_x = ctrl_x + (ctrl_w - btn_w) // 2

        side_y = int(win_h * 0.22)
        side_h = max(30, int(win_h * 0.052))
        half_btn_w = (btn_w - 6) // 2
        btn_side_w = pygame.Rect(btn_x, side_y, half_btn_w, side_h)
        btn_side_b = pygame.Rect(btn_x + half_btn_w + 6, side_y, half_btn_w, side_h)

        btn_menu   = pygame.Rect(btn_x, int(win_h * 0.31), btn_w, btn_h)
        btn_undo   = pygame.Rect(btn_x, int(win_h * 0.39), btn_w, btn_h)
        btn_reset  = pygame.Rect(btn_x, int(win_h * 0.47), btn_w, btn_h)
        btn_resign = pygame.Rect(btn_x, int(win_h * 0.55), btn_w, btn_h)
        btn_full   = pygame.Rect(btn_x, int(win_h * 0.63), btn_w, btn_h)

        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                running = False

            elif e.type == pygame.KEYDOWN:
                if e.key == pygame.K_F11:
                    is_fullscreen = not is_fullscreen
                    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN) if is_fullscreen else pygame.display.set_mode((INITIAL_WIDTH, INITIAL_HEIGHT), pygame.RESIZABLE)

            elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                if now < click_lock_until:
                    continue

                pos = e.pos

                if btn_side_w.collidepoint(pos) and player_color != chess.WHITE:
                    start_session(active_card, chess.WHITE)
                    continue
                elif btn_side_b.collidepoint(pos) and player_color != chess.BLACK:
                    start_session(active_card, chess.BLACK)
                    continue

                elif btn_menu.collidepoint(pos):
                    state = "MENU"
                    pygame.event.clear()
                    continue

                elif btn_undo.collidepoint(pos) and not resigned:
                    if is_analysis:
                        if board.move_stack:
                            board.pop()
                    else:
                        if len(board.move_stack) >= 2:
                            board.pop()
                            board.pop()
                        elif len(board.move_stack) == 1 and board.turn != player_color:
                            board.pop()
                    sq_selected = ()
                    player_clicks = []
                    move_review = None
                    refresh_analysis()

                elif btn_reset.collidepoint(pos):
                    start_session(active_card, player_color)
                    continue

                elif btn_resign.collidepoint(pos) and not is_analysis and not board.is_game_over():
                    resigned = True
                    sq_selected = ()
                    player_clicks = []

                elif btn_full.collidepoint(pos):
                    is_fullscreen = not is_fullscreen
                    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN) if is_fullscreen else pygame.display.set_mode((INITIAL_WIDTH, INITIAL_HEIGHT), pygame.RESIZABLE)

                elif board_x <= pos[0] < board_x + board_px and board_y <= pos[1] < board_y + board_px:
                    can_move = is_analysis or (board.turn == player_color)
                    if can_move and not board.is_game_over() and not resigned:
                        col = (pos[0] - board_x) // sq_size
                        row = (pos[1] - board_y) // sq_size

                        if sq_selected == (row, col):
                            sq_selected = ()
                            player_clicks = []
                        else:
                            sq_selected = (row, col)
                            player_clicks.append(sq_selected)

                        if len(player_clicks) == 2:
                            f1 = (7 - player_clicks[0][1]) if flipped else player_clicks[0][1]
                            r1 = player_clicks[0][0] if flipped else (7 - player_clicks[0][0])
                            f2 = (7 - player_clicks[1][1]) if flipped else player_clicks[1][1]
                            r2 = player_clicks[1][0] if flipped else (7 - player_clicks[1][0])

                            start_sq = chess.square(f1, r1)
                            end_sq   = chess.square(f2, r2)
                            move = chess.Move(start_sq, end_sq)

                            piece = board.piece_at(start_sq)
                            if piece and piece.piece_type == chess.PAWN:
                                if (piece.color == chess.WHITE and chess.square_rank(end_sq) == 7) or \
                                   (piece.color == chess.BLACK and chess.square_rank(end_sq) == 0):
                                    move = chess.Move(start_sq, end_sq, promotion=chess.QUEEN)

                            if move in board.legal_moves:
                                if is_analysis:
                                    move_review = evaluate_user_move(board, move, top_lines)
                                board.push(move)
                                sq_selected = ()
                                player_clicks = []
                                refresh_analysis()
                            else:
                                player_clicks = [sq_selected]

        # --- Render Frame ---
        screen.fill(BG_DARK)
        draw_board(
            screen, board, board_x, board_y, sq_size, sq_selected,
            hint_move if is_analysis else None,
            hint_move if is_analysis else None,
            coord_font, flipped
        )

        pygame.draw.rect(screen, PANEL_BG, ctrl_rect)
        accent = pygame.Color(active_card["color"])

        draw_snake_mascot(screen, active_card["mascot"], ctrl_x + ctrl_w // 2, int(win_h * 0.075), scale=0.70, t=now, excited=False)

        mode_font = fit_font(active_card["name"], max(14, int(win_h * 0.026)), 11, ctrl_w - 20, bold=True)
        sub_font  = pygame.font.SysFont("Arial", max(11, int(win_h * 0.018)), bold=True)

        title_s = mode_font.render(active_card["name"], True, accent)
        screen.blit(title_s, title_s.get_rect(center=(ctrl_x + ctrl_w // 2, int(win_h * 0.148))))

        role_txt = "Play Both Sides" if is_analysis else f"{active_card['elo']} ELO • You: {'White' if player_color == chess.WHITE else 'Black'}"
        tag_s = sub_font.render(role_txt, True, TEXT_MUTED)
        screen.blit(tag_s, tag_s.get_rect(center=(ctrl_x + ctrl_w // 2, int(win_h * 0.182))))

        draw_button(screen, btn_side_w, "Play White", sub_font, hover=btn_side_w.collidepoint(mouse_pos), active=(player_color == chess.WHITE))
        draw_button(screen, btn_side_b, "Play Black", sub_font, hover=btn_side_b.collidepoint(mouse_pos), active=(player_color == chess.BLACK))

        draw_button(screen, btn_menu,  "← Main Menu",     btn_font, hover=btn_menu.collidepoint(mouse_pos))
        draw_button(screen, btn_undo,  "Undo Move",       btn_font, hover=btn_undo.collidepoint(mouse_pos))
        draw_button(screen, btn_reset, "New Game",        btn_font, hover=btn_reset.collidepoint(mouse_pos))

        res_label = "Analysis Mode" if is_analysis else "Resign"
        draw_button(screen, btn_resign, res_label,        btn_font, hover=btn_resign.collidepoint(mouse_pos), disabled=is_analysis)

        full_label = "Exit Fullscreen" if is_fullscreen else "Fullscreen (F11)"
        draw_button(screen, btn_full,  full_label,        btn_font, hover=btn_full.collidepoint(mouse_pos))

        status_text = status_note
        if resigned:
            you_str = "White" if player_color == chess.WHITE else "Black"
            status_text = f"{you_str} Resigned!"
        elif board.is_checkmate():
            winner = "Black" if board.turn == chess.WHITE else "White"
            status_text = f"Checkmate! {winner} wins"
        elif board.is_stalemate():
            status_text = "Draw • Stalemate"
        elif board.is_insufficient_material():
            status_text = "Draw • Insufficient Material"
        elif board.is_check():
            status_text = "CHECK!"

        if status_text:
            st_font = fit_font(status_text, max(12, int(win_h * 0.02)), 10, ctrl_w - 16, bold=True)
            st_s = st_font.render(status_text, True, ACCENT_GOLD)
            screen.blit(st_s, st_s.get_rect(center=(ctrl_x + ctrl_w // 2, int(win_h * 0.78))))

        if show_lines_panel:
            lines_rect = pygame.Rect(ctrl_x + ctrl_w, 0, lines_w, win_h)
            draw_engine_lines_panel(screen, lines_rect, board, top_lines, move_review)

        pygame.display.flip()

        # --- Bot AI Turn Execution ---
        bot_color = not player_color
        if not is_analysis and board.turn == bot_color and not board.is_game_over() and not resigned:
            status_note = f"{active_card['name']} thinking..."
            st_s = sub_font.render(status_note, True, ACCENT_CYAN)
            pygame.draw.rect(screen, PANEL_BG, pygame.Rect(ctrl_x + 8, int(win_h * 0.75), ctrl_w - 16, 34))
            screen.blit(st_s, st_s.get_rect(center=(ctrl_x + ctrl_w // 2, int(win_h * 0.78))))
            pygame.display.flip()

            ai_move = get_bot_move(board, elo=active_card["elo"])
            if ai_move:
                board.push(ai_move)
            status_note = ""

        clock.tick(MAX_FPS)

    pygame.quit()

if __name__ == "__main__":
    main()

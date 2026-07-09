# ╔══════════════════════════════════════════════════════════════════╗
# ║                        IgricaSah.py                             ║
# ║              Šahovska igra — pygame + python-chess               ║
# ╚══════════════════════════════════════════════════════════════════╝
import pygame
import chess
import os
import sys
import random
import math

pygame.init()
pygame.mixer.pre_init(44100, -16, 2, 512)
pygame.mixer.init()

# ─── Konstante ────────────────────────────────────────────────────────────────
BOARD_SIZE   = 640
SIDE_WIDTH   = 240
WIDTH        = BOARD_SIZE + SIDE_WIDTH
HEIGHT       = 640
SQUARE_SIZE  = BOARD_SIZE // 8
CAPTURE_SIZE = 34
CAP_MARGIN   = 5

# ─── Paleta boja ─────────────────────────────────────────────────────────────
SQ_LIGHT         = (240, 217, 181)
SQ_DARK          = (181, 136,  99)

HL_MOVE          = ( 97, 172, 255, 110)
HL_ATTACK        = (220,  60,  60, 140)
HL_CASTLE        = (255, 210,  50, 120)
HL_LAST          = (130, 100, 210, 105)
HL_SELECTED      = (255, 255, 100, 140)
HL_PUZZLE_HINT   = ( 40, 210, 120, 140)

BG_DEEP          = ( 12,  11,  14)
BG_SIDEBAR       = ( 19,  18,  22)
PANEL_BG         = ( 30,  29,  35)
GOLD             = (200, 165,  80)
GOLD_LIGHT       = (230, 200, 120)
GOLD_DIM         = (130, 105,  45)
TEXT_PRI         = (235, 228, 215)
TEXT_SEC         = (155, 148, 138)
ALERT_RED        = (220,  80,  80)
SUCCESS_GREEN    = ( 70, 200, 130)

BTN_NORMAL       = ( 38,  36,  44)
BTN_HOVER        = ( 58,  55,  68)
BTN_GOLD_BG      = ( 48,  43,  28)
BTN_GOLD_HOVER   = ( 68,  61,  36)

# ─── Fontovi ──────────────────────────────────────────────────────────────────
def _font(size, bold=False):
    for name in ['georgia', 'palatino linotype', 'palatino', 'garamond',
                 'book antiqua', 'times new roman', 'serif']:
        f = pygame.font.SysFont(name, size, bold=bold)
        if f:
            return f
    return pygame.font.Font(None, size)

def _ui_font(size, bold=False):
    for name in ['segoe ui', 'calibri', 'trebuchet ms', 'verdana', 'arial']:
        f = pygame.font.SysFont(name, size, bold=bold)
        if f:
            return f
    return pygame.font.Font(None, size)

TITLE_FONT  = _font(52, bold=True)
HEADING     = _font(20, bold=True)
BODY        = _ui_font(18)
SMALL       = _ui_font(15)

# ─── Audio sistem ─────────────────────────────────────────────────────────────
class AudioManager:
    """
    Struktura foldera:
      music/            — background muzika (.mp3/.ogg/.wav, loop)
      music/sfx/        — sound efekti:
                          move.wav, capture.wav, check.wav, win.wav, button.wav
    """
    MUSIC_DIR = "music"
    SFX_DIR   = os.path.join("music", "sfx")
    SFX_NAMES = ["move", "capture", "check", "win", "button"]

    def __init__(self):
        self.music_muted = False
        self.sfx_muted   = False
        self._sfx        = {}
        self._has_music  = False
        self._load()

    def _load(self):
        # Background muzika — prvi fajl u music/ folderu
        if os.path.isdir(self.MUSIC_DIR):
            for fn in sorted(os.listdir(self.MUSIC_DIR)):
                full = os.path.join(self.MUSIC_DIR, fn)
                if fn.lower().endswith(('.mp3', '.ogg', '.wav')) and os.path.isfile(full):
                    try:
                        pygame.mixer.music.load(full)
                        pygame.mixer.music.set_volume(0.35)
                        self._has_music = True
                    except Exception as e:
                        print(f"[Audio] Muzika nije učitana: {e}")
                    break

        # SFX
        if os.path.isdir(self.SFX_DIR):
            for name in self.SFX_NAMES:
                for ext in ('.wav', '.ogg', '.mp3'):
                    path = os.path.join(self.SFX_DIR, name + ext)
                    if os.path.exists(path):
                        try:
                            self._sfx[name] = pygame.mixer.Sound(path)
                            self._sfx[name].set_volume(0.6)
                        except Exception as e:
                            print(f"[Audio] SFX '{name}' nije učitan: {e}")
                        break

    def start_music(self):
        if self._has_music and not self.music_muted:
            if not pygame.mixer.music.get_busy():
                pygame.mixer.music.play(-1)

    def play_sfx(self, name):
        if not self.sfx_muted:
            sfx = self._sfx.get(name)
            if sfx:
                sfx.play()

    def set_music_mute(self, muted):
        self.music_muted = muted
        if muted:
            pygame.mixer.music.pause()
        elif self._has_music:
            pygame.mixer.music.unpause()

    def set_sfx_mute(self, muted):
        self.sfx_muted = muted

    def mute_all(self, muted):
        self.set_music_mute(muted)
        self.set_sfx_mute(muted)

    @property
    def all_muted(self):
        return self.music_muted and self.sfx_muted

# ─── Puzzle definicije ────────────────────────────────────────────────────────
PUZZLES = [
    {"fen": "r1bqkb1r/pppp1ppp/2n2n2/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R w KQkq - 4 4",
     "moves": ["f3g5"], "description": "Napadni crnog konja!", "difficulty": "Lako"},
    {"fen": "r1b1kb1r/ppppqppp/2n2n2/4p3/2B1P3/2N2N2/PPPP1PPP/R1BQK2R w KQkq - 6 5",
     "moves": ["c4f7"], "description": "Zrtvuj lovca za mat napad!", "difficulty": "Srednje"},
    {"fen": "4k3/8/8/8/8/8/4P3/4K3 w - - 0 1",
     "moves": ["e2e4"], "description": "Gurni pesaka napred!", "difficulty": "Lako"},
    {"fen": "r3k2r/ppp2ppp/2n1bn2/3pp1B1/3PP3/2N2N2/PPP2PPP/R3K2R w KQkq - 0 8",
     "moves": ["e1g1"], "description": "Rokada je siguran potez!", "difficulty": "Lako"},
    {"fen": "6k1/5ppp/8/8/8/8/5PPP/4R1K1 w - - 0 1",
     "moves": ["e1e8"], "description": "Topom na osmoj liniji!", "difficulty": "Srednje"},
    {"fen": "3qk3/8/8/8/8/8/8/3QK3 w - - 0 1",
     "moves": ["d1d8"], "description": "Dama pravi sah-mat!", "difficulty": "Lako"},
    {"fen": "r2qkb1r/pp1bpppp/2np1n2/8/3NP3/2N1B3/PPP2PPP/R2QKB1R w KQkq - 3 7",
     "moves": ["d4f5"], "description": "Konj skace na dobru poziciju!", "difficulty": "Srednje"},
    {"fen": "k7/8/1K6/8/8/8/8/7R w - - 0 1",
     "moves": ["h1h8"], "description": "Top pravi sah-mat!", "difficulty": "Lako"},
]

# ─── Globali ──────────────────────────────────────────────────────────────────
screen = None
audio  = None
PIECE_IMAGES = {}

# ─── Slike ───────────────────────────────────────────────────────────────────
def load_images():
    for piece in ['wP','wR','wN','wB','wQ','wK','bP','bR','bN','bB','bQ','bK']:
        path = os.path.join("images", f"{piece}.png")
        img  = pygame.image.load(path)
        PIECE_IMAGES[piece] = pygame.transform.smoothscale(img, (SQUARE_SIZE, SQUARE_SIZE))

# ─── Tabla ───────────────────────────────────────────────────────────────────
def draw_board():
    for row in range(8):
        for col in range(8):
            color = SQ_LIGHT if (row + col) % 2 == 0 else SQ_DARK
            pygame.draw.rect(screen, color,
                (col * SQUARE_SIZE, row * SQUARE_SIZE, SQUARE_SIZE, SQUARE_SIZE))
    for i in range(8):
        c = SQ_DARK if i % 2 == 0 else SQ_LIGHT
        lbl = SMALL.render(chr(ord('a') + i), True, c)
        screen.blit(lbl, (i*SQUARE_SIZE + SQUARE_SIZE - lbl.get_width() - 3,
                          HEIGHT - lbl.get_height() - 2))
        num = SMALL.render(str(8 - i), True, SQ_LIGHT if i % 2 == 0 else SQ_DARK)
        screen.blit(num, (2, i * SQUARE_SIZE + 2))

def draw_pieces(board):
    for square in chess.SQUARES:
        piece = board.piece_at(square)
        if piece:
            key = ('w' if piece.color == chess.WHITE else 'b') + piece.symbol().upper()
            row = 7 - (square // 8)
            col = square % 8
            screen.blit(PIECE_IMAGES[key],
                (col * SQUARE_SIZE, row * SQUARE_SIZE, SQUARE_SIZE, SQUARE_SIZE))

def alpha_blit(color, rect):
    s = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
    s.fill(color)
    screen.blit(s, (rect.x, rect.y))

def highlight_moves(board, square):
    for move in board.legal_moves:
        if move.from_square != square:
            continue
        to_sq = move.to_square
        row, col = 7 - (to_sq // 8), to_sq % 8
        rect = pygame.Rect(col*SQUARE_SIZE, row*SQUARE_SIZE, SQUARE_SIZE, SQUARE_SIZE)
        if board.is_castling(move):
            alpha_blit(HL_CASTLE, rect)
        elif board.piece_at(to_sq) and board.piece_at(to_sq).color != board.turn:
            alpha_blit(HL_ATTACK, rect)
        else:
            alpha_blit(HL_MOVE, rect)

def highlight_squares(squares, color):
    for sq in squares:
        row, col = 7 - (sq // 8), sq % 8
        alpha_blit(color, pygame.Rect(col*SQUARE_SIZE, row*SQUARE_SIZE, SQUARE_SIZE, SQUARE_SIZE))

# ─── AI ───────────────────────────────────────────────────────────────────────
PIECE_VALUES = {chess.PAWN:100, chess.KNIGHT:320, chess.BISHOP:330,
                chess.ROOK:500, chess.QUEEN:900, chess.KING:0}

def evaluate_board(board):
    s = 0
    for pt, v in PIECE_VALUES.items():
        s += len(board.pieces(pt, chess.WHITE)) * v
        s -= len(board.pieces(pt, chess.BLACK)) * v
    return s

def _minimax(board, depth, alpha, beta, maximizing):
    if depth == 0 or board.is_game_over():
        return evaluate_board(board)
    moves = list(board.legal_moves)
    if maximizing:
        best = -99999
        for m in moves:
            board.push(m)
            best = max(best, _minimax(board, depth-1, alpha, beta, False))
            board.pop()
            alpha = max(alpha, best)
            if beta <= alpha:
                break
        return best
    else:
        best = 99999
        for m in moves:
            board.push(m)
            best = min(best, _minimax(board, depth-1, alpha, beta, True))
            board.pop()
            beta = min(beta, best)
            if beta <= alpha:
                break
        return best

def _record_capture(board, move, cap_w, cap_b):
    target = board.piece_at(move.to_square)
    if target:
        key = ('w' if target.color == chess.WHITE else 'b') + target.symbol().upper()
        (cap_w if target.color == chess.WHITE else cap_b).append(key)
        return True
    elif board.is_en_passant(move):
        ep_sq = chess.square(chess.square_file(move.to_square),
                             chess.square_rank(move.from_square))
        ep_p = board.piece_at(ep_sq)
        if ep_p:
            key = ('w' if ep_p.color == chess.WHITE else 'b') + ep_p.symbol().upper()
            (cap_w if ep_p.color == chess.WHITE else cap_b).append(key)
            return True
    return False

def play_computer_move(board, cap_w, cap_b, difficulty):
    legal = list(board.legal_moves)
    if not legal:
        return 0, None, False
    if difficulty == 1:
        move = random.choice(legal)
    elif difficulty == 2:
        captures = [m for m in legal if board.piece_at(m.to_square)]
        move = random.choice(captures) if captures else random.choice(legal)
    else:
        best_score, best_moves = 99999, []
        for m in legal:
            board.push(m)
            score = _minimax(board, 2, -99999, 99999, True)
            board.pop()
            if score < best_score:
                best_score, best_moves = score, [m]
            elif score == best_score:
                best_moves.append(m)
        move = random.choice(best_moves)

    captured = _record_capture(board, move, cap_w, cap_b)
    board.push(move)
    return 1, move, captured

# ─── UI Helperi ───────────────────────────────────────────────────────────────
def draw_panel(x, y, w, h, color=PANEL_BG, radius=8):
    pygame.draw.rect(screen, color, (x, y, w, h), border_radius=radius)

def draw_divider(y, margin=10):
    pygame.draw.line(screen, GOLD_DIM,
                     (BOARD_SIZE + margin, y), (WIDTH - margin, y), 1)

def draw_btn(text, x, y, w, h, mouse_pos, clicked,
             gold=False, active=True):
    rect  = pygame.Rect(x, y, w, h)
    hover = rect.collidepoint(mouse_pos) and active
    if not active:
        bg, brd, tc = (28,27,33), (50,48,58), (80,78,88)
    elif gold:
        bg  = BTN_GOLD_HOVER if hover else BTN_GOLD_BG
        brd = GOLD           if hover else GOLD_DIM
        tc  = GOLD_LIGHT     if hover else GOLD
    else:
        bg  = BTN_HOVER if hover else BTN_NORMAL
        brd = (80,78,95) if hover else (52,50,62)
        tc  = TEXT_PRI
    pygame.draw.rect(screen, bg,  rect, border_radius=7)
    pygame.draw.rect(screen, brd, rect, width=1, border_radius=7)
    lbl = BODY.render(text, True, tc)
    screen.blit(lbl, (x + (w - lbl.get_width()) // 2,
                      y + (h - lbl.get_height()) // 2))
    return hover and clicked

def draw_audio_bar(y, mouse_pos, clicked):
    """
    Tri toggle dugmeta: Muzika / Zvuk / Sve
    Vraća akciju stringa ili None.
    """
    sx  = BOARD_SIZE + 10
    bw  = (SIDE_WIDTH - 30) // 3
    bh  = 28
    gap = 5
    labels = [
        ("♪ Muzika", "mute_music", audio.music_muted),
        ("★ Efekti",  "mute_sfx",   audio.sfx_muted),
        ("✕ Sve",    "mute_all",   audio.all_muted),
    ]
    action = None
    for i, (txt, act, muted) in enumerate(labels):
        bx   = sx + i * (bw + gap)
        rect = pygame.Rect(bx, y, bw, bh)
        hover = rect.collidepoint(mouse_pos)
        bg  = (55,30,30)   if muted else (BTN_HOVER if hover else BTN_NORMAL)
        brd = (160,60,60)  if muted else (GOLD      if hover else GOLD_DIM)
        tc  = (200,100,100)if muted else (TEXT_PRI  if hover else TEXT_SEC)
        pygame.draw.rect(screen, bg,  rect, border_radius=5)
        pygame.draw.rect(screen, brd, rect, width=1, border_radius=5)
        lbl = SMALL.render(txt, True, tc)
        screen.blit(lbl, (bx + (bw - lbl.get_width()) // 2,
                          y  + (bh - lbl.get_height()) // 2))
        if hover and clicked:
            action = act
    return action

def _apply_audio(action):
    if action == "mute_music":
        audio.set_music_mute(not audio.music_muted)
    elif action == "mute_sfx":
        audio.set_sfx_mute(not audio.sfx_muted)
    elif action == "mute_all":
        audio.mute_all(not audio.all_muted)

# ─── Sidebar igre ─────────────────────────────────────────────────────────────
def draw_sidebar_game(board, mouse_pos, clicked, game_over,
                      move_count, cap_w, cap_b, difficulty_text):
    pygame.draw.rect(screen, BG_SIDEBAR, (BOARD_SIZE, 0, SIDE_WIDTH, HEIGHT))
    pygame.draw.line(screen, GOLD_DIM, (BOARD_SIZE, 0), (BOARD_SIZE, HEIGHT), 2)

    sx = BOARD_SIZE + 12
    sw = SIDE_WIDTH - 24
    action = None

    # Naslov panela
    draw_panel(BOARD_SIZE + 8, 8, SIDE_WIDTH - 16, 50, PANEL_BG, radius=9)
    t = HEADING.render("SAHOVSKA IGRA", True, GOLD)
    screen.blit(t, (sx + (sw - t.get_width()) // 2, 12))
    sub = SMALL.render("v2.0", True, GOLD_DIM)
    screen.blit(sub, (sx + (sw - sub.get_width()) // 2, 34))
    draw_divider(62)

    # Status
    if not game_over:
        draw_panel(sx, 68, sw, 60, PANEL_BG, radius=7)
        if board.is_check():
            chk = HEADING.render("! SAH !", True, ALERT_RED)
            screen.blit(chk, (sx + (sw - chk.get_width()) // 2, 70))
            ty = 90
        else:
            ty = 76
        sym  = "Beli" if board.turn == chess.WHITE else "Crni"
        col_dot = (230, 230, 230) if board.turn == chess.WHITE else (60, 60, 60)
        pygame.draw.circle(screen, col_dot, (sx + 14, ty + 8), 7)
        pygame.draw.circle(screen, GOLD_DIM, (sx + 14, ty + 8), 7, 1)
        tl = BODY.render(f"  {sym} je na potezu", True, TEXT_PRI)
        screen.blit(tl, (sx + 8, ty))
        ml = SMALL.render(f"Potez: {move_count}", True, TEXT_SEC)
        screen.blit(ml, (sx + 8, ty + 24))
        if difficulty_text:
            dl = SMALL.render(f"AI: {difficulty_text}", True, GOLD_DIM)
            screen.blit(dl, (sx + sw - dl.get_width() - 4, ty + 24))

    draw_divider(134)

    # Dugmad
    by = 140
    if not game_over:
        if draw_btn("Predaj",       sx, by,      sw, 30, mouse_pos, clicked):
            action = "resign"
        if draw_btn("Nova partija", sx, by + 36, sw, 30, mouse_pos, clicked, gold=True):
            action = "reset"
        if draw_btn("Glavni meni",  sx, by + 72, sw, 30, mouse_pos, clicked):
            action = "menu"
    else:
        if draw_btn("Nova partija", sx, by,      sw, 34, mouse_pos, clicked, gold=True):
            action = "reset"
        if draw_btn("Glavni meni",  sx, by + 42, sw, 30, mouse_pos, clicked):
            action = "menu"

    draw_divider(252)

    # Uhvacene figure
    _draw_captures(sx, sw, cap_w, cap_b, 258)

    # Audio bar
    draw_divider(HEIGHT - 46)
    aud = draw_audio_bar(HEIGHT - 38, mouse_pos, clicked)
    if aud:
        action = aud

    return action

# ─── Sidebar puzzla ───────────────────────────────────────────────────────────
def draw_sidebar_puzzle(puzzle, move_count, solved, failed,
                        hint_used, mouse_pos, clicked):
    pygame.draw.rect(screen, BG_SIDEBAR, (BOARD_SIZE, 0, SIDE_WIDTH, HEIGHT))
    pygame.draw.line(screen, GOLD_DIM, (BOARD_SIZE, 0), (BOARD_SIZE, HEIGHT), 2)

    sx = BOARD_SIZE + 12
    sw = SIDE_WIDTH - 24
    action = None

    # Naslov
    draw_panel(BOARD_SIZE + 8, 8, SIDE_WIDTH - 16, 50, PANEL_BG, radius=9)
    t = HEADING.render("PUZZLE MOD", True, GOLD)
    screen.blit(t, (sx + (sw - t.get_width()) // 2, 12))
    d = SMALL.render(puzzle["difficulty"], True, TEXT_SEC)
    screen.blit(d, (sx + (sw - d.get_width()) // 2, 34))
    draw_divider(62)

    # Opis
    draw_panel(sx, 68, sw, 66, PANEL_BG, radius=7)
    words = puzzle["description"].split()
    line, lines = "", []
    for w in words:
        test = (line + " " + w).strip()
        if BODY.size(test)[0] < sw - 14:
            line = test
        else:
            lines.append(line); line = w
    if line:
        lines.append(line)
    for i, ln in enumerate(lines[:3]):
        lbl = BODY.render(ln, True, TEXT_PRI)
        screen.blit(lbl, (sx + 7, 75 + i * 22))
    ml = SMALL.render(f"Pokusaji: {move_count}", True, TEXT_SEC)
    screen.blit(ml, (sx + 7, 122))

    draw_divider(140)

    # Status
    if solved:
        draw_panel(sx, 146, sw, 36, (18, 52, 32), radius=7)
        pygame.draw.rect(screen, SUCCESS_GREEN, (sx, 146, sw, 36), width=1, border_radius=7)
        ok = HEADING.render("Tacno! Bravo!", True, SUCCESS_GREEN)
        screen.blit(ok, (sx + (sw - ok.get_width()) // 2, 155))
    elif failed:
        draw_panel(sx, 146, sw, 36, (52, 18, 18), radius=7)
        pygame.draw.rect(screen, ALERT_RED, (sx, 146, sw, 36), width=1, border_radius=7)
        err = HEADING.render("Pogresno!", True, ALERT_RED)
        screen.blit(err, (sx + (sw - err.get_width()) // 2, 155))
    else:
        info = SMALL.render("Odigraj najbolji potez!", True, TEXT_SEC)
        screen.blit(info, (sx + (sw - info.get_width()) // 2, 152))

    draw_divider(190)

    # Dugmad
    by = 196
    if draw_btn("Hint",           sx, by,       sw, 30, mouse_pos, clicked,
                gold=True, active=not hint_used and not solved and not failed):
        action = "hint"
    if draw_btn("Resetuj",        sx, by + 36,  sw, 30, mouse_pos, clicked):
        action = "reset_puzzle"
    if draw_btn("Sledeci puzzle", sx, by + 72,  sw, 30, mouse_pos, clicked, gold=True):
        action = "next_puzzle"
    if draw_btn("Glavni meni",    sx, by + 108, sw, 30, mouse_pos, clicked):
        action = "menu"

    # Uhvacene figure (kompaktno)
    draw_divider(HEIGHT - 46)
    aud = draw_audio_bar(HEIGHT - 38, mouse_pos, clicked)
    if aud:
        action = aud

    return action

def _draw_captures(sx, sw, cap_w, cap_b, y):
    wl = SMALL.render("Bele uhvacene:", True, TEXT_SEC)
    screen.blit(wl, (sx, y))
    y += 18
    for i, key in enumerate(cap_w[:15]):
        img = pygame.transform.smoothscale(PIECE_IMAGES[key], (CAPTURE_SIZE, CAPTURE_SIZE))
        col_i, row_i = i % 6, i // 6
        screen.blit(img, (sx + col_i*(CAPTURE_SIZE+CAP_MARGIN), y + row_i*(CAPTURE_SIZE+2)))
    y += 44 + 14
    bl = SMALL.render("Crne uhvacene:", True, TEXT_SEC)
    screen.blit(bl, (sx, y))
    y += 18
    for i, key in enumerate(cap_b[:15]):
        img = pygame.transform.smoothscale(PIECE_IMAGES[key], (CAPTURE_SIZE, CAPTURE_SIZE))
        col_i, row_i = i % 6, i // 6
        screen.blit(img, (sx + col_i*(CAPTURE_SIZE+CAP_MARGIN), y + row_i*(CAPTURE_SIZE+2)))

# ─── Promocija ────────────────────────────────────────────────────────────────
def choose_promotion(color):
    keys  = ['wQ','wR','wB','wN'] if color == chess.WHITE else ['bQ','bR','bB','bN']
    types = [chess.QUEEN, chess.ROOK, chess.BISHOP, chess.KNIGHT]
    names = ['Dama','Top','Lovac','Konj']
    bw    = WIDTH // 4
    bh    = SQUARE_SIZE + 68
    ytop  = (HEIGHT - bh) // 2

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            elif event.type == pygame.MOUSEBUTTONDOWN:
                mx, my = pygame.mouse.get_pos()
                if ytop <= my <= ytop + bh:
                    idx = mx // bw
                    if 0 <= idx < 4:
                        audio.play_sfx("button")
                        return types[idx]

        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 185))
        screen.blit(overlay, (0, 0))

        frame = pygame.Rect(16, ytop - 56, WIDTH - 32, bh + 76)
        pygame.draw.rect(screen, PANEL_BG, frame, border_radius=12)
        pygame.draw.rect(screen, GOLD_DIM, frame, width=2, border_radius=12)

        prompt = HEADING.render("Izaberi figuru za promociju:", True, GOLD)
        screen.blit(prompt, ((WIDTH - prompt.get_width()) // 2, ytop - 42))

        mx2, my2 = pygame.mouse.get_pos()
        for i, key in enumerate(keys):
            bx   = i * bw + 8
            rect = pygame.Rect(bx, ytop, bw - 16, bh)
            hover = rect.collidepoint(mx2, my2)
            bg  = BTN_GOLD_HOVER if hover else BTN_GOLD_BG
            brd = GOLD           if hover else GOLD_DIM
            pygame.draw.rect(screen, bg,  rect, border_radius=8)
            pygame.draw.rect(screen, brd, rect, width=1, border_radius=8)
            img = pygame.transform.smoothscale(PIECE_IMAGES[key], (SQUARE_SIZE, SQUARE_SIZE))
            screen.blit(img, (bx + (bw - 16 - SQUARE_SIZE) // 2, ytop + 8))
            lbl = BODY.render(names[i], True, GOLD_LIGHT if hover else TEXT_SEC)
            screen.blit(lbl, (bx + (bw - 16 - lbl.get_width()) // 2, ytop + SQUARE_SIZE + 16))
        pygame.display.flip()

# ─── Rezultat igre ────────────────────────────────────────────────────────────
def show_game_result(text):
    overlay = pygame.Surface((BOARD_SIZE, 86), pygame.SRCALPHA)
    overlay.fill((10, 10, 14, 215))
    screen.blit(overlay, (0, HEIGHT // 2 - 43))
    pygame.draw.line(screen, GOLD, (16, HEIGHT//2-43), (BOARD_SIZE-16, HEIGHT//2-43), 1)
    pygame.draw.line(screen, GOLD, (16, HEIGHT//2+43), (BOARD_SIZE-16, HEIGHT//2+43), 1)
    lbl = HEADING.render(text, True, GOLD_LIGHT)
    screen.blit(lbl, ((BOARD_SIZE - lbl.get_width()) // 2,
                      HEIGHT // 2 - lbl.get_height() // 2))

# ─── Pozadina menija ──────────────────────────────────────────────────────────
def _menu_bg(tick):
    screen.fill(BG_DEEP)
    sq = 72
    for row in range(HEIGHT // sq + 1):
        for col in range(WIDTH // sq + 1):
            if (row + col) % 2 == 0:
                s = pygame.Surface((sq, sq), pygame.SRCALPHA)
                s.fill((255, 255, 255, 7))
                screen.blit(s, (col * sq, row * sq))
    # Dekorativne figure u pozadini
    deco = [('wK',80,340),('wQ',210,455),('bK',560,190),
            ('bR',700,375),('wB',385,508)]
    for key, bx, by in deco:
        img = pygame.transform.smoothscale(PIECE_IMAGES[key], (74, 74))
        img.set_alpha(22)
        offset = int(math.sin(tick * 0.035 + bx * 0.012) * 7)
        screen.blit(img, (bx, by + offset))

# ─── Glavni meni ──────────────────────────────────────────────────────────────
def show_main_menu():
    tick = 0
    while True:
        mouse_pos = pygame.mouse.get_pos()
        click = False
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if event.type == pygame.MOUSEBUTTONDOWN:
                click = True
                audio.play_sfx("button")

        _menu_bg(tick)
        tick += 1

        # ── Naslov ──────────────────────────────────────────────────────────
        title = TITLE_FONT.render("SAHOVSKA IGRA", True, GOLD)
        screen.blit(title, ((WIDTH - title.get_width()) // 2, 52))

        # Zlatne dekorativne linije oko naslova
        lx = (WIDTH - title.get_width()) // 2 - 20
        rx = lx + title.get_width() + 40
        pygame.draw.line(screen, GOLD_DIM, (lx, 116), (rx, 116), 1)
        pygame.draw.line(screen, GOLD_DIM, (lx, 120), (rx, 120), 1)

        sub = SMALL.render("Klasicna igra  *  Dva igraca  *  AI  *  Puzzle", True, GOLD_DIM)
        screen.blit(sub, ((WIDTH - sub.get_width()) // 2, 128))

        # ── Glavna dugmad ────────────────────────────────────────────────────
        cx  = (WIDTH - 310) // 2
        y0  = 165
        gap = 64

        if draw_btn("Protiv drugog igraca",    cx, y0,         310, 52, mouse_pos, click, gold=True):
            return "pvp"
        if draw_btn("Protiv racunara",         cx, y0 + gap,   310, 52, mouse_pos, click, gold=True):
            return "vs_ai"
        if draw_btn("Puzzle mod",              cx, y0+gap*2,   310, 52, mouse_pos, click, gold=True):
            return "puzzle"

        # Tanka linija separator
        pygame.draw.line(screen, GOLD_DIM,
                         (cx, y0 + gap*3 + 8), (cx + 310, y0 + gap*3 + 8), 1)

        if draw_btn("Izlaz", cx, y0+gap*3+16, 310, 40, mouse_pos, click):
            pygame.quit(); sys.exit()

        # ── Audio sekcija ────────────────────────────────────────────────────
        aud_label_y = HEIGHT - 70
        pygame.draw.line(screen, GOLD_DIM,
                         (cx, aud_label_y - 6), (cx + 310, aud_label_y - 6), 1)
        al = SMALL.render("Kontrola zvuka:", True, GOLD_DIM)
        screen.blit(al, ((WIDTH - al.get_width()) // 2, aud_label_y))

        bw  = 100
        bh  = 28
        bgap = 5
        total = 3 * bw + 2 * bgap
        bx0  = (WIDTH - total) // 2
        aud_y = aud_label_y + 20
        labels_m = [
            ("Muzika",  "mute_music", audio.music_muted),
            ("Efekti",   "mute_sfx",   audio.sfx_muted),
            ("Sve",     "mute_all",   audio.all_muted),
        ]
        for i, (txt, act, muted) in enumerate(labels_m):
            bx   = bx0 + i * (bw + bgap)
            rect = pygame.Rect(bx, aud_y, bw, bh)
            hover = rect.collidepoint(mouse_pos)
            bg  = (55,30,30)    if muted else (BTN_HOVER if hover else BTN_NORMAL)
            brd = (160,60,60)   if muted else (GOLD      if hover else GOLD_DIM)
            tc  = (200,100,100) if muted else (TEXT_PRI  if hover else TEXT_SEC)
            pygame.draw.rect(screen, bg,  rect, border_radius=5)
            pygame.draw.rect(screen, brd, rect, width=1, border_radius=5)
            icon = "X " if muted else ""
            lbl_s = SMALL.render(icon + txt, True, tc)
            screen.blit(lbl_s, (bx + (bw - lbl_s.get_width()) // 2,
                                 aud_y + (bh - lbl_s.get_height()) // 2))
            if hover and click:
                _apply_audio(act)

        pygame.display.flip()
        pygame.time.Clock().tick(60)

# ─── Meni težine ──────────────────────────────────────────────────────────────
def show_difficulty_menu():
    while True:
        mouse_pos = pygame.mouse.get_pos()
        click = False
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if event.type == pygame.MOUSEBUTTONDOWN:
                click = True
                audio.play_sfx("button")

        _menu_bg(0)

        title = TITLE_FONT.render("Nivo tezine", True, GOLD)
        screen.blit(title, ((WIDTH - title.get_width()) // 2, 52))
        pygame.draw.line(screen, GOLD_DIM,
                         ((WIDTH - 360) // 2, 116), ((WIDTH + 360) // 2, 116), 1)

        descs = [
            ("Pocetnicki", "Nasumicni potezi — idealno za pocetnike"),
            ("Srednji",    "Preferira hvatanje figura"),
            ("Tezak",      "Minimax algoritam — misli unapred"),
        ]
        cx = (WIDTH - 340) // 2
        y0 = 138
        chosen = None
        for i, (name, desc) in enumerate(descs):
            by    = y0 + i * 96
            panel = pygame.Rect(cx, by, 340, 82)
            hover = panel.collidepoint(mouse_pos)
            brd   = GOLD if hover else GOLD_DIM
            bg    = BTN_GOLD_HOVER if hover else PANEL_BG
            pygame.draw.rect(screen, bg,  panel, border_radius=10)
            pygame.draw.rect(screen, brd, panel, width=1, border_radius=10)

            n_lbl = HEADING.render(name, True, GOLD_LIGHT if hover else GOLD)
            screen.blit(n_lbl, (cx + 14, by + 12))
            d_lbl = SMALL.render(desc, True, TEXT_PRI if hover else TEXT_SEC)
            screen.blit(d_lbl, (cx + 14, by + 38))

            if hover and click:
                chosen = i + 1

        if chosen:
            return chosen

        if draw_btn("Nazad", cx, y0 + 3*96 + 6, 160, 36, mouse_pos, click):
            return None

        pygame.display.flip()
        pygame.time.Clock().tick(60)

# ─── Pomocne ─────────────────────────────────────────────────────────────────
def get_square_under_mouse(pos):
    x, y = pos
    if x >= BOARD_SIZE or y < 0 or y >= HEIGHT:
        return None
    col, row = x // SQUARE_SIZE, 7 - (y // SQUARE_SIZE)
    if 0 <= col < 8 and 0 <= row < 8:
        return chess.square(col, row)
    return None

# ─── Petlja igre ──────────────────────────────────────────────────────────────
def game_loop(game_mode, difficulty=None):
    diff_text = {1:"Pocetnicki", 2:"Srednji", 3:"Tezak"}.get(difficulty, "")
    board = chess.Board()
    selected_sq = None
    game_over = False
    winner_text = ""
    move_count = 0
    cap_w, cap_b = [], []
    last_move = None
    clock = pygame.time.Clock()
    audio.start_music()

    while True:
        mouse_pos = pygame.mouse.get_pos()
        click = False
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if event.type == pygame.MOUSEBUTTONDOWN:
                click = True

        draw_board()
        if last_move:
            highlight_squares([last_move.from_square, last_move.to_square], HL_LAST)
        if selected_sq is not None and not game_over:
            highlight_squares([selected_sq], HL_SELECTED)
            highlight_moves(board, selected_sq)
        draw_pieces(board)

        action = draw_sidebar_game(board, mouse_pos, click, game_over,
                                   move_count, cap_w, cap_b, diff_text)

        if action in ("mute_music", "mute_sfx", "mute_all"):
            _apply_audio(action); action = None

        if action == "resign" and not game_over:
            game_over = True
            winner_text = ("Beli pobedio — Crni se predao" if board.turn == chess.BLACK
                           else "Crni pobedio — Beli se predao")
            audio.play_sfx("win")
        elif action == "reset":
            return "reset"
        elif action == "menu":
            return "menu"

        if not game_over:
            if board.is_checkmate():
                game_over = True
                winner_text = ("Crni pobedio — Sah-Mat" if board.turn == chess.WHITE
                               else "Beli pobedio — Sah-Mat")
                audio.play_sfx("win")
            elif board.is_stalemate():
                game_over = True; winner_text = "Remi — Pat"
            elif board.is_insufficient_material():
                game_over = True; winner_text = "Remi — Nedovoljno materijala"
            elif board.is_seventyfive_moves():
                game_over = True; winner_text = "Remi — 75 poteza pravilo"
            elif board.is_fivefold_repetition():
                game_over = True; winner_text = "Remi — Ponavljanje pozicije"

        if game_over:
            show_game_result(winner_text)

        elif click:
            sq = get_square_under_mouse(mouse_pos)
            if sq is not None:
                if selected_sq is None:
                    piece = board.piece_at(sq)
                    if piece and piece.color == board.turn:
                        selected_sq = sq
                        audio.play_sfx("button")
                else:
                    piece = board.piece_at(selected_sq)
                    move = chess.Move(selected_sq, sq)

                    # Ispravna promocija — proveravamo ODREDISTE
                    if (piece and piece.piece_type == chess.PAWN
                            and chess.square_rank(sq) in (0, 7)):
                        test = chess.Move(selected_sq, sq, promotion=chess.QUEEN)
                        if test in board.legal_moves:
                            chosen = choose_promotion(board.turn)
                            move = chess.Move(selected_sq, sq, promotion=chosen)

                    if move in board.legal_moves:
                        captured = _record_capture(board, move, cap_w, cap_b)
                        board.push(move)
                        last_move = move
                        move_count += 1
                        selected_sq = None
                        if board.is_check():
                            audio.play_sfx("check")
                        elif captured:
                            audio.play_sfx("capture")
                        else:
                            audio.play_sfx("move")
                    else:
                        new_p = board.piece_at(sq)
                        selected_sq = (sq if new_p and new_p.color == board.turn else None)

        if not game_over and game_mode == "vs_ai" and board.turn == chess.BLACK:
            pygame.display.flip()
            pygame.time.wait(320)
            inc, mv, captured = play_computer_move(board, cap_w, cap_b, difficulty)
            move_count += inc
            if mv:
                last_move = mv
                if board.is_check():
                    audio.play_sfx("check")
                elif captured:
                    audio.play_sfx("capture")
                else:
                    audio.play_sfx("move")

        pygame.display.flip()
        clock.tick(60)

# ─── Puzzle petlja ────────────────────────────────────────────────────────────
def puzzle_loop(puzzle_index=0):
    puzzle   = PUZZLES[puzzle_index % len(PUZZLES)]
    board    = chess.Board(puzzle["fen"])
    expected = [chess.Move.from_uci(m) for m in puzzle["moves"]]
    move_idx = 0
    selected_sq = None
    solved = failed = hint_used = False
    hint_sq = None
    move_count = 0
    last_move = None
    clock = pygame.time.Clock()
    audio.start_music()

    while True:
        mouse_pos = pygame.mouse.get_pos()
        click = False
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if event.type == pygame.MOUSEBUTTONDOWN:
                click = True

        draw_board()
        if last_move:
            highlight_squares([last_move.from_square, last_move.to_square], HL_LAST)
        if hint_sq is not None:
            highlight_squares([hint_sq], HL_PUZZLE_HINT)
        if selected_sq is not None and not solved and not failed:
            highlight_squares([selected_sq], HL_SELECTED)
            highlight_moves(board, selected_sq)
        draw_pieces(board)

        action = draw_sidebar_puzzle(puzzle, move_count, solved, failed,
                                     hint_used, mouse_pos, click)

        if action in ("mute_music", "mute_sfx", "mute_all"):
            _apply_audio(action); action = None

        if action == "hint" and not hint_used and not solved and not failed:
            hint_used = True
            if move_idx < len(expected):
                hint_sq = expected[move_idx].from_square
        elif action == "reset_puzzle":
            return ("puzzle", puzzle_index)
        elif action == "next_puzzle":
            return ("puzzle", puzzle_index + 1)
        elif action == "menu":
            return ("menu", 0)

        if click and not solved and not failed:
            sq = get_square_under_mouse(mouse_pos)
            if sq is not None:
                if selected_sq is None:
                    piece = board.piece_at(sq)
                    if piece and piece.color == board.turn:
                        selected_sq = sq
                else:
                    piece = board.piece_at(selected_sq)
                    move = chess.Move(selected_sq, sq)
                    if (piece and piece.piece_type == chess.PAWN
                            and chess.square_rank(sq) in (0, 7)):
                        test = chess.Move(selected_sq, sq, promotion=chess.QUEEN)
                        if test in board.legal_moves:
                            chosen = choose_promotion(board.turn)
                            move = chess.Move(selected_sq, sq, promotion=chosen)

                    if move in board.legal_moves:
                        if move_idx < len(expected) and move == expected[move_idx]:
                            board.push(move)
                            last_move = move; move_count += 1; move_idx += 1
                            hint_sq = None
                            if move_idx >= len(expected):
                                solved = True; audio.play_sfx("win")
                            else:
                                audio.play_sfx("move")
                        else:
                            board.push(move)
                            last_move = move; move_count += 1
                            failed = True; audio.play_sfx("check")
                    else:
                        new_p = board.piece_at(sq)
                        if new_p and new_p.color == board.turn:
                            selected_sq = sq; continue
                    selected_sq = None

        pygame.display.flip()
        clock.tick(60)

# ─── Main ─────────────────────────────────────────────────────────────────────
def main():
    global screen, audio
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Sahovska igra")
    load_images()
    audio = AudioManager()
    audio.start_music()

    next_action  = "menu"
    puzzle_index = 0

    while True:
        if next_action == "menu":
            choice = show_main_menu()
            if choice == "pvp":
                next_action = game_loop("pvp")
            elif choice == "vs_ai":
                diff = show_difficulty_menu()
                next_action = "menu" if diff is None else game_loop("vs_ai", difficulty=diff)
            elif choice == "puzzle":
                next_action, puzzle_index = puzzle_loop(puzzle_index)
        elif next_action == "puzzle":
            next_action, puzzle_index = puzzle_loop(puzzle_index)
        else:
            next_action = "menu"

if __name__ == "__main__":
    main()

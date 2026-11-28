import chess
import math
import random
import time

# --- Piece Base Values (Centipawns) ---
PIECE_VALUES = {
    chess.PAWN: 100,
    chess.KNIGHT: 320,
    chess.BISHOP: 330,
    chess.ROOK: 500,
    chess.QUEEN: 900,
    chess.KING: 20000
}

PIECE_NAMES = {
    chess.PAWN: "pawn",
    chess.KNIGHT: "knight",
    chess.BISHOP: "bishop",
    chess.ROOK: "rook",
    chess.QUEEN: "queen",
    chess.KING: "king"
}

# --- Piece-Square Tables (White Perspective, Rank 8 to Rank 1) ---
PAWN_PST = [
     0,  0,  0,  0,  0,  0,  0,  0,
    50, 50, 50, 50, 50, 50, 50, 50,
    10, 10, 20, 30, 30, 20, 10, 10,
     5,  5, 10, 25, 25, 10,  5,  5,
     0,  0,  0, 20, 20,  0,  0,  0,
     5, -5,-10,  0,  0,-10, -5,  5,
     5, 10, 10,-20,-20, 10, 10,  5,
     0,  0,  0,  0,  0,  0,  0,  0
]

KNIGHT_PST = [
    -50,-40,-30,-30,-30,-30,-40,-50,
    -40,-20,  0,  0,  0,  0,-20,-40,
    -30,  0, 10, 15, 15, 10,  0,-30,
    -30,  5, 15, 20, 20, 15,  5,-30,
    -30,  0, 15, 20, 20, 15,  0,-30,
    -30,  5, 10, 15, 15, 10,  5,-30,
    -40,-20,  0,  5,  5,  0,-20,-40,
    -50,-40,-30,-30,-30,-30,-40,-50
]

BISHOP_PST = [
    -20,-10,-10,-10,-10,-10,-10,-20,
    -10,  0,  0,  0,  0,  0,  0,-10,
    -10,  0,  5, 10, 10,  5,  0,-10,
    -10,  5,  5, 10, 10,  5,  5,-10,
    -10,  0, 10, 10, 10, 10,  0,-10,
    -10, 10, 10, 10, 10, 10, 10,-10,
    -10,  5,  0,  0,  0,  0,  5,-10,
    -20,-10,-10,-10,-10,-10,-10,-20
]

ROOK_PST = [
      0,  0,  0,  0,  0,  0,  0,  0,
      5, 10, 10, 10, 10, 10, 10,  5,
     -5,  0,  0,  0,  0,  0,  0, -5,
     -5,  0,  0,  0,  0,  0,  0, -5,
     -5,  0,  0,  0,  0,  0,  0, -5,
     -5,  0,  0,  0,  0,  0,  0, -5,
     -5,  0,  0,  0,  0,  0,  0, -5,
      0,  0,  0,  5,  5,  0,  0,  0
]

QUEEN_PST = [
    -20,-10,-10, -5, -5,-10,-10,-20,
    -10,  0,  0,  0,  0,  0,  0,-10,
    -10,  0,  5,  5,  5,  5,  0,-10,
     -5,  0,  5,  5,  5,  5,  0, -5,
      0,  0,  5,  5,  5,  5,  0, -5,
    -10,  5,  5,  5,  5,  5,  0,-10,
    -10,  0,  5,  0,  0,  0,  0,-10,
    -20,-10,-10, -5, -5,-10,-10,-20
]

KING_MID_PST = [
    -30,-40,-40,-50,-50,-40,-40,-30,
    -30,-40,-40,-50,-50,-40,-40,-30,
    -30,-40,-40,-50,-50,-40,-40,-30,
    -30,-40,-40,-50,-50,-40,-40,-30,
    -20,-30,-30,-40,-40,-30,-30,-20,
    -10,-20,-20,-20,-20,-20,-20,-10,
     20, 20,  0,  0,  0,  0, 20, 20,
     20, 30, 10,  0,  0, 10, 30, 20
]

KING_END_PST = [
    -50,-40,-30,-20,-20,-30,-40,-50,
    -30,-20,-10,  0,  0,-10,-20,-30,
    -30,-10, 20, 30, 30, 20,-10,-30,
    -30,-10, 30, 40, 40, 30,-10,-30,
    -30,-10, 30, 40, 40, 30,-10,-30,
    -30,-10, 20, 30, 30, 20,-10,-30,
    -30,-30,  0,  0,  0,  0,-30,-30,
    -50,-30,-30,-30,-30,-30,-30,-50
]

PST_MAP = {
    chess.PAWN: PAWN_PST,
    chess.KNIGHT: KNIGHT_PST,
    chess.BISHOP: BISHOP_PST,
    chess.ROOK: ROOK_PST,
    chess.QUEEN: QUEEN_PST,
}

CENTER_SQUARES = {chess.D4, chess.E4, chess.D5, chess.E5}
EXTENDED_CENTER = {
    chess.C3, chess.D3, chess.E3, chess.F3,
    chess.C4, chess.D4, chess.E4, chess.F4,
    chess.C5, chess.D5, chess.E5, chess.F5,
    chess.C6, chess.D6, chess.E6, chess.F6
}

class SearchTimeout(Exception):
    pass

def safe_san(board, move):
    """Safely formats a move in SAN without ever raising an unhandled exception."""
    try:
        return board.san(move)
    except Exception:
        return move.uci()

def evaluate_board(board):
    """Static board evaluation in centipawns (+ = White advantage, - = Black advantage)."""
    if board.is_checkmate():
        return -99999 if board.turn == chess.WHITE else 99999
    if board.is_stalemate() or board.is_insufficient_material() or board.can_claim_threefold_repetition():
        return 0

    score = 0
    total_material = 0

    for sq in chess.SQUARES:
        piece = board.piece_at(sq)
        if not piece:
            continue

        val = PIECE_VALUES[piece.piece_type]
        if piece.piece_type != chess.KING:
            total_material += val

        rank = chess.square_rank(sq)
        file = chess.square_file(sq)
        pst_idx = (7 - rank) * 8 + file if piece.color == chess.WHITE else rank * 8 + file

        if piece.piece_type in PST_MAP:
            pos_bonus = PST_MAP[piece.piece_type][pst_idx]
        else:
            is_endgame = total_material < 2600
            pos_bonus = KING_END_PST[pst_idx] if is_endgame else KING_MID_PST[pst_idx]

        if piece.color == chess.WHITE:
            score += val + pos_bonus
        else:
            score -= (val + pos_bonus)

    return score

def order_moves(board, moves):
    """Orders captures and promotions first to maximize Alpha-Beta pruning speed."""
    def move_score(move):
        s = 0
        if board.is_capture(move):
            victim = board.piece_at(move.to_square)
            attacker = board.piece_at(move.from_square)
            v_val = PIECE_VALUES[victim.piece_type] if victim else 100
            a_val = PIECE_VALUES[attacker.piece_type] if attacker else 100
            s += 10 * v_val - a_val
        if move.promotion:
            s += PIECE_VALUES[move.promotion]
        return s

    return sorted(moves, key=move_score, reverse=True)

def quiescence(board, alpha, beta, is_maximizing, q_depth=3, start_time=0.0, time_limit=1.0):
    """Searches capture sequences at leaf nodes without leaking pushed moves on timeout."""
    if time_limit and (time.time() - start_time > time_limit):
        raise SearchTimeout()

    stand_pat = evaluate_board(board)
    if q_depth == 0:
        return stand_pat

    if is_maximizing:
        if stand_pat >= beta:
            return beta
        if stand_pat > alpha:
            alpha = stand_pat

        capture_moves = order_moves(board, [m for m in board.legal_moves if board.is_capture(m)])
        for move in capture_moves:
            board.push(move)
            try:
                score = quiescence(board, alpha, beta, False, q_depth - 1, start_time, time_limit)
            finally:
                board.pop()
            if score >= beta:
                return beta
            if score > alpha:
                alpha = score
        return alpha
    else:
        if stand_pat <= alpha:
            return alpha
        if stand_pat < beta:
            beta = stand_pat

        capture_moves = order_moves(board, [m for m in board.legal_moves if board.is_capture(m)])
        for move in capture_moves:
            board.push(move)
            try:
                score = quiescence(board, alpha, beta, True, q_depth - 1, start_time, time_limit)
            finally:
                board.pop()
            if score <= alpha:
                return alpha
            if score < beta:
                beta = score
        return beta

def alpha_beta_pv(board, depth, alpha, beta, is_maximizing, use_quiescence, start_time, time_limit):
    """Alpha-Beta search guaranteed to pop every pushed move even when SearchTimeout triggers."""
    if time.time() - start_time > time_limit:
        raise SearchTimeout()

    if board.is_checkmate():
        return (-99999 - depth if is_maximizing else 99999 + depth), []
    if board.is_stalemate() or board.is_insufficient_material() or board.can_claim_threefold_repetition():
        return 0, []

    if depth == 0:
        if use_quiescence:
            return quiescence(board, alpha, beta, is_maximizing, 3, start_time, time_limit), []
        return evaluate_board(board), []

    moves = order_moves(board, list(board.legal_moves))
    best_pv = []

    if is_maximizing:
        max_eval = -math.inf
        for move in moves:
            board.push(move)
            try:
                eval_score, child_pv = alpha_beta_pv(
                    board, depth - 1, alpha, beta, False, use_quiescence, start_time, time_limit
                )
            finally:
                board.pop()

            if eval_score > max_eval:
                max_eval = eval_score
                best_pv = [move] + child_pv
            alpha = max(alpha, eval_score)
            if beta <= alpha:
                break
        return max_eval, best_pv
    else:
        min_eval = math.inf
        for move in moves:
            board.push(move)
            try:
                eval_score, child_pv = alpha_beta_pv(
                    board, depth - 1, alpha, beta, True, use_quiescence, start_time, time_limit
                )
            finally:
                board.pop()

            if eval_score < min_eval:
                min_eval = eval_score
                best_pv = [move] + child_pv
            beta = min(beta, eval_score)
            if beta <= alpha:
                break
        return min_eval, best_pv

def get_top_lines(board, max_depth=3, num_lines=3, time_limit=0.75, use_quiescence=True):
    """
    Searches on an isolated board copy so the caller's game board is NEVER mutated.
    Returns [(score_cp, [move1, move2, ...]), ...] sorted best-first for the active side.
    """
    if board.is_game_over():
        return []

    search_board = board.copy()
    is_maximizing = (search_board.turn == chess.WHITE)
    legal_moves = order_moves(search_board, list(search_board.legal_moves))
    if not legal_moves:
        return []

    start_time = time.time()
    best_results = []

    for depth in range(1, max_depth + 1):
        current_results = []
        try:
            for move in legal_moves:
                search_board.push(move)
                try:
                    score, child_pv = alpha_beta_pv(
                        search_board, depth - 1, -math.inf, math.inf, not is_maximizing,
                        use_quiescence, start_time, time_limit
                    )
                finally:
                    search_board.pop()
                current_results.append((score, [move] + child_pv))

            current_results.sort(key=lambda x: x[0], reverse=is_maximizing)
            best_results = current_results
            legal_moves = [item[1][0] for item in best_results]

            if best_results and abs(best_results[0][0]) > 90000:
                break
        except SearchTimeout:
            break

    return best_results[:num_lines]

def get_bot_move(board, elo=1200):
    """Selects a move calibrated to the requested Elo rating (400, 800, 1200, 1800, 2400)."""
    legal_moves = list(board.legal_moves)
    if not legal_moves:
        return None

    elo_profiles = {
        400:  (1, False, 340, 5, 0.25),
        800:  (2, False, 130, 3, 0.40),
        1200: (2, False,  45, 2, 0.55),
        1800: (3, True,   12, 1, 1.00),
        2400: (4, True,    0, 1, 1.60),
    }

    depth, use_q, noise, top_k, t_limit = elo_profiles.get(elo, (3, True, 12, 1, 1.0))
    lines = get_top_lines(board, max_depth=depth, num_lines=max(5, top_k), time_limit=t_limit, use_quiescence=use_q)

    if not lines:
        return random.choice(legal_moves)

    if noise > 0:
        is_white = (board.turn == chess.WHITE)
        noisy_candidates = []
        for score, pv in lines[:top_k]:
            jitter = random.randint(-noise, noise)
            noisy_candidates.append((score + jitter, pv[0]))
        noisy_candidates.sort(key=lambda x: x[0], reverse=is_white)
        return noisy_candidates[0][1]

    return lines[0][1][0]

def format_eval(score_cp):
    """Formats centipawn score into readable chess evaluation string (+1.45, -0.80, #3)."""
    if abs(score_cp) > 90000:
        plies_to_mate = max(1, 100000 - abs(score_cp))
        moves_to_mate = (plies_to_mate + 1) // 2
        prefix = "#" if score_cp > 0 else "-#"
        return f"{prefix}{moves_to_mate}"
    val = score_cp / 100.0
    return f"{val:+.2f}"

def explain_move(board, move):
    """Generates a clear chess explanation describing why a given move is strong."""
    mover_color = board.turn
    opp_color = not mover_color
    piece = board.piece_at(move.from_square)
    if not piece or move not in board.legal_moves:
        return "Improves piece coordination."

    piece_name = PIECE_NAMES[piece.piece_type]
    is_cap = board.is_capture(move)
    is_ep = board.is_en_passant(move)
    is_castle = board.is_castling(move)
    was_attacked = board.is_attacked_by(opp_color, move.from_square)

    captured_piece = None
    if is_cap:
        captured_piece = chess.Piece(chess.PAWN, opp_color) if is_ep else board.piece_at(move.to_square)

    b_after = board.copy()
    b_after.push(move)

    if b_after.is_checkmate():
        return "Delivers immediate checkmate!"

    reasons = []

    if move.promotion:
        promo_name = PIECE_NAMES[move.promotion]
        reasons.append(f"promotes pawn to {promo_name}")

    if is_castle:
        reasons.append("tucks the king to safety and activates the rook")

    if is_cap and captured_piece:
        cap_name = PIECE_NAMES[captured_piece.piece_type]
        defended_after = b_after.is_attacked_by(opp_color, move.to_square)
        if not defended_after:
            reasons.append(f"captures an undefended {cap_name}")
        elif PIECE_VALUES[captured_piece.piece_type] > PIECE_VALUES[piece.piece_type]:
            reasons.append(f"wins material ({cap_name} for {piece_name})")
        else:
            reasons.append(f"trades {piece_name} for {cap_name} to simplify")

    if b_after.is_check():
        reasons.append("forces the opponent's king into check")

    now_safe = not b_after.is_attacked_by(opp_color, move.to_square)
    if was_attacked and now_safe and not is_cap:
        reasons.append(f"rescues the threatened {piece_name} from capture")

    if not reasons:
        attacked_targets = []
        for sq in b_after.attacks(move.to_square):
            target = b_after.piece_at(sq)
            if target and target.color == opp_color and target.piece_type != chess.KING:
                if PIECE_VALUES[target.piece_type] > PIECE_VALUES[piece.piece_type] or not b_after.is_attacked_by(opp_color, sq):
                    attacked_targets.append(PIECE_NAMES[target.piece_type])
        if attacked_targets:
            reasons.append(f"pressures opponent's {attacked_targets[0]}")

    if not reasons:
        from_rank = chess.square_rank(move.from_square)
        back_rank = 0 if mover_color == chess.WHITE else 7
        if piece.piece_type in (chess.KNIGHT, chess.BISHOP) and from_rank == back_rank:
            if move.to_square in EXTENDED_CENTER:
                reasons.append(f"develops {piece_name} toward the center")
            else:
                reasons.append(f"activates {piece_name} off the back rank")
        elif piece.piece_type == chess.PAWN and move.to_square in CENTER_SQUARES:
            reasons.append("claims central space and opens diagonal lines")
        elif piece.piece_type == chess.ROOK and (b_after.is_check() or chess.square_file(move.to_square) in (3, 4)):
            reasons.append("places rook on a central file")
        elif move.to_square in CENTER_SQUARES:
            reasons.append(f"centralizes {piece_name} for maximum board influence")
        else:
            reasons.append(f"improves {piece_name} coordination and restricts counterplay")

    text = ", and ".join(reasons[:2])
    return text[0].upper() + text[1:] + "."

def evaluate_user_move(prev_board, user_move, prev_top_lines):
    """
    Compares the user's played move against Grandpa Cobra's top recommendations
    and explains why it was best or why another move was stronger.
    """
    user_san = safe_san(prev_board, user_move)
    is_white = (prev_board.turn == chess.WHITE)

    if not prev_top_lines:
        return {
            "verdict": "MOVE PLAYED",
            "color": "#29B6F6",
            "headline": f"You played {user_san}",
            "detail": "Position evaluated."
        }

    best_score, best_pv = prev_top_lines[0]
    best_move = best_pv[0]
    best_san = safe_san(prev_board, best_move)
    best_why = explain_move(prev_board, best_move).rstrip(".")

    if user_move == best_move:
        return {
            "verdict": "BEST MOVE",
            "color": "#00E676",
            "headline": f"{user_san} ({format_eval(best_score)}) — #1 Best!",
            "detail": f"Grandpa Cobra approves! {user_san} is the strongest move: {best_why.lower()}."
        }

    matched_line = next(((sc, pv) for sc, pv in prev_top_lines[1:] if pv and pv[0] == user_move), None)
    if matched_line:
        u_score, _ = matched_line
        cp_loss = (best_score - u_score) if is_white else (u_score - best_score)
        if cp_loss <= 35:
            return {
                "verdict": "EXCELLENT",
                "color": "#00E5FF",
                "headline": f"{user_san} ({format_eval(u_score)}) vs {best_san} ({format_eval(best_score)})",
                "detail": f"Very close to best! {best_san} was slightly stronger because it {best_why.lower()}."
            }

    after_b = prev_board.copy()
    after_b.push(user_move)

    if after_b.is_checkmate():
        return {
            "verdict": "CHECKMATE",
            "color": "#00E676",
            "headline": f"{user_san}# — Checkmate!",
            "detail": "Brilliant finish! You delivered checkmate."
        }

    reply_lines = get_top_lines(after_b, max_depth=3, num_lines=1, time_limit=0.45, use_quiescence=True)
    if reply_lines:
        u_score, reply_pv = reply_lines[0]
        opp_move = reply_pv[0]
        opp_san = safe_san(after_b, opp_move)
        opp_why = explain_move(after_b, opp_move).rstrip(".")
    else:
        u_score = evaluate_board(after_b)
        opp_san = ""
        opp_why = ""

    cp_loss = (best_score - u_score) if is_white else (u_score - best_score)

    if cp_loss <= 45:
        verdict, col = "GOOD MOVE", "#66BB6A"
    elif cp_loss <= 130:
        verdict, col = "INACCURACY", "#FFD54F"
    elif cp_loss <= 280:
        verdict, col = "MISTAKE", "#FFA726"
    else:
        verdict, col = "BLUNDER", "#FF5252"

    if opp_san:
        detail = (
            f"Not best because it allows {opp_san} ({opp_why.lower()}), "
            f"shifting eval from {format_eval(best_score)} to {format_eval(u_score)}. "
            f"{best_san} was best as it {best_why.lower()}."
        )
    else:
        detail = (
            f"Shifts eval from {format_eval(best_score)} to {format_eval(u_score)}. "
            f"{best_san} was stronger because it {best_why.lower()}."
        )

    return {
        "verdict": verdict,
        "color": col,
        "headline": f"Your move: {user_san} ({format_eval(u_score)})",
        "detail": detail
    }

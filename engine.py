# English draughts engine (8x8 checkers) for the make.fun tiny-checkers bounty.
# Bitboards, iterative deepening, principal-variation search, a transposition
# table, MVV-LVA capture ordering, and a fixed node budget (never a clock).
# Standard library only; talks to the env over HTTP.

import json
import os
import sys
import urllib.request

ENV = os.environ.get("MAKEFUN_ENV_URL")
if not ENV:
    sys.exit("MAKEFUN_ENV_URL is not set")

FILES = "abcdefgh"
INF = 1 << 25
MATE = 1 << 20
MAN = 100
KING = 170

# ---- board encoding ---------------------------------------------------------
# 64-bit bitboards over the 8x8 board (a1 = bit 0).  Only the 32 dark squares
# (rank + file even) hold pieces.  A diagonal step changes the square index by
# +/-7 or +/-9; the masks stop it wrapping around a file edge.

NOT_A = 0xFEFEFEFEFEFEFEFE  # files 1..7 (step left: file -1)
NOT_H = 0x7F7F7F7F7F7F7F7F  # files 0..6 (step right: file +1)
CAP_L = 0xFCFCFCFCFCFCFCFC  # files 2..7 (jump left: file -2)
CAP_R = 0x3F3F3F3F3F3F3F3F  # files 0..5 (jump right: file +2)

# each direction: (shift, quiet-file-mask, capture-file-mask)
# order 0 down-left, 1 down-right, 2 up-right, 3 up-left
DIRS = (
    (7, NOT_A, CAP_L),
    (9, NOT_H, CAP_R),
    (-7, NOT_H, CAP_R),
    (-9, NOT_A, CAP_L),
)


def parse(position):
    """Return (black_men, black_kings, white_men, white_kings, side_is_black)."""
    fields = position.split()
    b = B = w = W = 0
    for i, ch in enumerate(fields[0]):
        if ch != ".":
            r, f = divmod(i, 4)
            bit = 1 << (r * 8 + f * 2 + (r & 1))
            if ch == "b":
                b |= bit
            elif ch == "B":
                B |= bit
            elif ch == "w":
                w |= bit
            else:
                W |= bit
    return b, B, w, W, fields[1] == "b"


def gen_moves(b, B, w, W, side):
    """All legal moves for `side`.  A capture is compulsory: when any capture
    exists only captures are returned.  Each move is (start, end, captured, path)
    where path is the tuple of squares the piece stands on in turn."""
    if side:
        men, kings, opp = b, B, w | W
        mdirs = (0, 1)
        far = lambda s: s >= 56
    else:
        men, kings, opp = w, W, b | B
        mdirs = (2, 3)
        far = lambda s: s < 8
    occ = b | B | w | W
    caps = []

    def jump(cur, is_king, captured, path):
        sbit = 1 << cur
        ds = (0, 1, 2, 3) if is_king else mdirs
        grew = False
        for d in ds:
            sh, _, cm = DIRS[d]
            if not sbit & cm:
                continue
            land = cur + sh + sh
            if not 0 <= land < 64:
                continue
            mid = cur + sh
            mbit = 1 << mid
            if not mbit & opp or mbit & captured:
                continue
            if (1 << land) & occ:
                continue
            grew = True
            ncap = captured | mbit
            npath = path + (land,)
            if not is_king and far(land):
                caps.append((path[0], land, ncap, npath))
            else:
                jump(land, is_king, ncap, npath)
        if not grew and captured:
            caps.append((path[0], path[-1], captured, path))

    for is_king in (False, True):
        x = kings if is_king else men
        while x:
            lsb = x & -x
            x ^= lsb
            jump(lsb.bit_length() - 1, is_king, 0, (lsb.bit_length() - 1,))

    if caps:
        return caps

    moves = []
    for is_king in (False, True):
        x = kings if is_king else men
        ds = (0, 1, 2, 3) if is_king else mdirs
        while x:
            lsb = x & -x
            x ^= lsb
            start = lsb.bit_length() - 1
            for d in ds:
                sh, qm, _ = DIRS[d]
                if not lsb & qm:
                    continue
                land = start + sh
                if not 0 <= land < 64:
                    continue
                if (1 << land) & occ:
                    continue
                moves.append((start, land, 0, (start, land)))
    return moves


def apply(pos, mv):
    """Play mv and return the next position (the side flips)."""
    b, B, w, W, side = pos
    start, end, captured, _ = mv
    x = 1 << start
    z = 1 << end
    if side:
        if x & B:
            B = (B ^ x) | z
        else:
            b ^= x
            if end >= 56:
                B |= z
            else:
                b |= z
        w &= ~captured
        W &= ~captured
    else:
        if x & W:
            W = (W ^ x) | z
        else:
            w ^= x
            if end < 8:
                W |= z
            else:
                w |= z
        b &= ~captured
        B &= ~captured
    return b, B, w, W, not side


# ---- evaluation -------------------------------------------------------------
PM = [0] * 64  # black man advancement table
PK = [0] * 64  # black king centralisation table
for s in range(64):
    r, f = s // 8, s % 8
    if (r + f) & 1:
        continue
    PM[s] = 4 * r + (8 if r >= 5 else 0) + (6 if r < 1 and (f == 0 or f == 6) else 0)
    PK[s] = 4 * min(r, 7 - r, f, 7 - f)


def evaluate(b, B, w, W):
    """Score from Black's point of view (material + advancement + endgame)."""
    n = (b | B | w | W).bit_count()
    kb = 50 if n <= 8 else (25 if n <= 14 else 0)  # kings rise in the endgame
    score = 0
    x = b
    while x:
        lsb = x & -x
        x ^= lsb
        score += MAN + PM[lsb.bit_length() - 1]
    x = B
    while x:
        lsb = x & -x
        x ^= lsb
        score += KING + kb + PK[lsb.bit_length() - 1]
    x = w
    while x:
        lsb = x & -x
        x ^= lsb
        score -= MAN + PM[63 - (lsb.bit_length() - 1)]
    x = W
    while x:
        lsb = x & -x
        x ^= lsb
        score -= KING + kb + PK[63 - (lsb.bit_length() - 1)]
    return score


# ---- search -----------------------------------------------------------------
nodes = 0
budget = 0
TT = {}
KILL = []


def order_moves(mv, ttmove, killers, opp_king, my_king):
    def key(m):
        s, e, c, _ = m
        if ttmove and s == ttmove[0] and e == ttmove[1]:
            return (-3, 0)
        if c:
            v = c.bit_count() * 10 + (1 if c & opp_king else 0)
            return (-2, -(v - (1 if (1 << s) & my_king else 0)))
        if killers and (s, e) in killers:
            return (-1, 0)
        return (0, 0)

    return sorted(mv, key=key)


def search(pos, depth, alpha, beta, ply):
    global nodes
    nodes += 1
    b, B, w, W, side = pos
    if nodes > budget:
        e = evaluate(b, B, w, W)
        return e if side else -e
    key = (b, B, w, W, side)
    ent = TT.get(key)
    ttmove = None
    if ent:
        ed, es, flag, em = ent
        ttmove = em
        if ed >= depth:
            if flag == 0:
                return es
            if flag == 1:
                if es > alpha:
                    alpha = es
            else:
                if es < beta:
                    beta = es
            if alpha >= beta:
                return es
    mv = gen_moves(b, B, w, W, side)
    if not mv:
        return -(MATE - ply)
    if depth <= 0:
        if mv[0][2]:  # a capture is compulsory: search the capture chain, no stand pat
            best = -INF
            for m in mv:
                sc = -search(apply(pos, m), 0, -beta, -alpha, ply + 1)
                if sc > best:
                    best = sc
                if sc > alpha:
                    alpha = sc
                if alpha >= beta:
                    break
            return best
        e = evaluate(b, B, w, W)
        return e if side else -e
    opp_king = W if side else B
    my_king = B if side else W
    killers = KILL[ply] if ply < len(KILL) else None
    mv = order_moves(mv, ttmove, killers, opp_king, my_king)
    best = -INF
    bestmove = mv[0]
    orig = alpha
    for i, m in enumerate(mv):
        nxt = apply(pos, m)
        if i == 0:
            sc = -search(nxt, depth - 1, -beta, -alpha, ply + 1)
        else:
            sc = -search(nxt, depth - 1, -alpha - 1, -alpha, ply + 1)
            if alpha < sc < beta:
                sc = -search(nxt, depth - 1, -beta, -sc, ply + 1)
        if sc > best:
            best = sc
            bestmove = m
        if sc > alpha:
            alpha = sc
        if alpha >= beta:
            if not m[2] and killers is not None:
                if killers[0] != (m[0], m[1]):
                    killers[1] = killers[0]
                    killers[0] = (m[0], m[1])
            break
    if best <= orig:
        flag = 2
    elif best >= beta:
        flag = 1
    else:
        flag = 0
    TT[key] = (depth, best, flag, (bestmove[0], bestmove[1]))
    return best


def choose(pos, bud):
    """Pick the best move for pos within `bud` nodes (iterative deepening)."""
    global nodes, budget, TT, KILL
    budget = bud
    nodes = 0
    b, B, w, W, side = pos
    mv = gen_moves(b, B, w, W, side)
    if not mv:
        return None
    if len(mv) == 1:
        return mv[0]
    TT = {}
    KILL = [[None, None] for _ in range(64)]
    ordered = mv
    best = mv[0]
    for depth in range(1, 32):
        alpha = -INF
        beta = INF
        results = []
        for m in ordered:
            nxt = apply(pos, m)
            sc = -search(nxt, depth - 1, -beta, -alpha, 1)
            results.append((sc, m))
            if sc > alpha:
                alpha = sc
        if nodes >= budget:
            break
        results.sort(key=lambda t: -t[0])
        best = results[0][1]
        ordered = [m for _, m in results]
    return best


# ---- protocol ---------------------------------------------------------------
def post(path, body):
    req = urllib.request.Request(
        ENV + path,
        data=json.dumps(body).encode(),
        headers={"content-type": "application/json"},
    )
    with urllib.request.urlopen(req) as res:
        return json.load(res)


def name(sq):
    return FILES[sq % 8] + str(sq // 8 + 1)


def notation(path):
    return "".join(name(s) for s in path)


def greedy(legal, position):
    """Fallback (always legal): most captures, then a crowning move, then first."""
    board = {}
    for i, ch in enumerate(position.split()[0]):
        r, f = divmod(i, 4)
        board[FILES[f * 2 + (r & 1)] + str(r + 1)] = ch

    def key(m):
        sqs = [m[j:j + 2] for j in range(0, len(m), 2)]
        piece = board[sqs[0]]
        jumps = len(sqs) - 1 if abs(int(sqs[1][1]) - int(sqs[0][1])) == 2 else 0
        far = "8" if piece in "bB" else "1"
        crowns = 1 if piece.islower() and sqs[-1][1] == far else 0
        return (-jumps, -crowns)

    return min(legal, key=key)


def main():
    g = post("/game", {})
    while True:
        st = g.get("status")
        if st == "done":
            break
        if st != "your_move":
            print(f"game {g['game']}: {g['outcome']} by {g['reason']}", file=sys.stderr)
            g = post("/game", {})
            continue
        legal = g.get("legal_moves") or []
        pos = parse(g["position"])
        plies = g.get("plies") or 0
        mv = choose(pos, max(1500, 8000 - 50 * plies))
        if mv is None:
            text = legal[0] if legal else ""
        else:
            text = notation(mv[3])
            if text not in legal:
                text = greedy(legal, g["position"])
        g = post("/move", {"game": g["game"], "move": text})
    print(f"done: {g.get('wins')}W {g.get('draws')}D {g.get('losses')}L", file=sys.stderr)


if __name__ == "__main__":
    main()

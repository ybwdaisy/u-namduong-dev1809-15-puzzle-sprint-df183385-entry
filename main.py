#!/usr/bin/env python3
"""15-Puzzle Sprint -- optimal solver.

Reads the boards from /input/<id>.in (the only file in /input) and writes
one optimal move string per board, in input order, to /output/<id>.out.
Moves are the capital letters U, D, L, R naming the way the blank moves.
A board that is already solved gets an empty line.

Method: IDA* with Manhattan distance plus linear conflicts. Both parts of
the heuristic are maintained incrementally along the search path: the
Manhattan sum by a table lookup per move, the linear-conflict count by
recomputing only the rows/columns the move touches (memoised on the line's
contents). The search is fully deterministic -- no randomness, no time
cutoffs -- so repeated runs write byte-identical output.
"""

import os
import sys

# ---------------------------------------------------------------- tables
# MD[t * 16 + p]: Manhattan distance of tile t from board position p.
MD = [0] * 256
GROW = [0] * 16  # goal row of tile t (t = 0 unused)
GCOL = [0] * 16  # goal column of tile t (t = 0 unused)
for _t in range(1, 16):
    GROW[_t] = (_t - 1) // 4
    GCOL[_t] = (_t - 1) % 4
    _gr = GROW[_t]
    _gc = GCOL[_t]
    _base = _t * 16
    for _p in range(16):
        MD[_base + _p] = abs(_p // 4 - _gr) + abs(_p % 4 - _gc)

# MOVES[z]: for blank at position z, each legal move as
# (new blank position, move letter, reverse letter, is_vertical).
MOVES = []
for _z in range(16):
    _r, _c = _z // 4, _z % 4
    _m = []
    if _r > 0:
        _m.append((_z - 4, 'U', 'D', True))
    if _r < 3:
        _m.append((_z + 4, 'D', 'U', True))
    if _c > 0:
        _m.append((_z - 1, 'L', 'R', False))
    if _c < 3:
        _m.append((_z + 1, 'R', 'L', False))
    MOVES.append(tuple(_m))

# ------------------------------------------------------- linear conflicts
# A linear conflict is a pair of tiles in one row (resp. column) that both
# belong to that row (resp. column) but appear in the opposite order of
# their goal columns (resp. rows). Each conflict adds 2 to the heuristic.
# Row/column conflict counts are memoised on the line's contents.

_row_lc_cache = {}
_col_lc_cache = {}


def _row_lc(b, r):
    p = r * 4
    key = b[p] | (b[p + 1] << 4) | (b[p + 2] << 8) | (b[p + 3] << 12) | (r << 16)
    c = _row_lc_cache.get(key)
    if c is not None:
        return c
    c = 0
    t = b[p]
    v0 = GCOL[t] if t and GROW[t] == r else -1
    t = b[p + 1]
    v1 = GCOL[t] if t and GROW[t] == r else -1
    t = b[p + 2]
    v2 = GCOL[t] if t and GROW[t] == r else -1
    t = b[p + 3]
    v3 = GCOL[t] if t and GROW[t] == r else -1
    if v0 >= 0:
        if v1 >= 0 and v0 > v1:
            c += 1
        if v2 >= 0 and v0 > v2:
            c += 1
        if v3 >= 0 and v0 > v3:
            c += 1
    if v1 >= 0:
        if v2 >= 0 and v1 > v2:
            c += 1
        if v3 >= 0 and v1 > v3:
            c += 1
    if v2 >= 0 and v3 >= 0 and v2 > v3:
        c += 1
    _row_lc_cache[key] = c
    return c


def _col_lc(b, c):
    key = b[c] | (b[c + 4] << 4) | (b[c + 8] << 8) | (b[c + 12] << 12) | (c << 16)
    n = _col_lc_cache.get(key)
    if n is not None:
        return n
    n = 0
    t = b[c]
    v0 = GROW[t] if t and GCOL[t] == c else -1
    t = b[c + 4]
    v1 = GROW[t] if t and GCOL[t] == c else -1
    t = b[c + 8]
    v2 = GROW[t] if t and GCOL[t] == c else -1
    t = b[c + 12]
    v3 = GROW[t] if t and GCOL[t] == c else -1
    if v0 >= 0:
        if v1 >= 0 and v0 > v1:
            n += 1
        if v2 >= 0 and v0 > v2:
            n += 1
        if v3 >= 0 and v0 > v3:
            n += 1
    if v1 >= 0:
        if v2 >= 0 and v1 > v2:
            n += 1
        if v3 >= 0 and v1 > v3:
            n += 1
    if v2 >= 0 and v3 >= 0 and v2 > v3:
        n += 1
    _col_lc_cache[key] = n
    return n


def _total_lc(b):
    return (_row_lc(b, 0) + _row_lc(b, 1) + _row_lc(b, 2) + _row_lc(b, 3)
            + _col_lc(b, 0) + _col_lc(b, 1) + _col_lc(b, 2) + _col_lc(b, 3))


# ------------------------------------------------- incremental LC deltas
# The search below keeps the conflict count up to date with deltas instead
# of recomputing whole lines: when tile t moves, only the pairs involving
# t in the lines it touches can change. Each delta is computed on the
# pre-move board (t still at `leave`, the blank at `enter`); `enter` or
# `leave` is -1 when the line is not entered / left.
ROW_POS = [(4 * r, 4 * r + 1, 4 * r + 2, 4 * r + 3) for r in range(4)]
COL_POS = [(c, c + 4, c + 8, c + 12) for c in range(4)]


def _row_delta(b, r, t, enter, leave):
    if GROW[t] != r:
        return 0
    gt = GCOL[t]
    d = 0
    for p in ROW_POS[r]:
        if p == enter or p == leave:
            continue
        u = b[p]
        if u and GROW[u] == r:
            gu = GCOL[u]
            if enter >= 0:
                if p < enter and gu > gt:
                    d += 1
                elif p > enter and gu < gt:
                    d += 1
            if leave >= 0:
                if p < leave and gu > gt:
                    d -= 1
                elif p > leave and gu < gt:
                    d -= 1
    return d


def _col_delta(b, c, t, enter, leave):
    if GCOL[t] != c:
        return 0
    gt = GROW[t]
    d = 0
    for p in COL_POS[c]:
        if p == enter or p == leave:
            continue
        u = b[p]
        if u and GCOL[u] == c:
            gu = GROW[u]
            if enter >= 0:
                if p < enter and gu > gt:
                    d += 1
                elif p > enter and gu < gt:
                    d += 1
            if leave >= 0:
                if p < leave and gu > gt:
                    d -= 1
                elif p > leave and gu < gt:
                    d -= 1
    return d


# ---------------------------------------------------------------- solver
def solve_board(board):
    """Return a shortest move string solving board (a 16-tuple of ints)."""
    b = list(board)
    z = b.index(0)
    h = 0
    for p in range(16):
        t = b[p]
        if t:
            h += MD[t * 16 + p]
    if h == 0:
        return ''
    lc = _total_lc(b)
    bound = h + 2 * lc
    path = []
    row_lc = _row_lc
    col_lc = _col_lc
    row_delta = _row_delta
    col_delta = _col_delta
    moves = MOVES
    md = MD

    def search(g, bound, h, lc, z, prev_rev):
        f = g + h + (lc << 1)
        if f > bound:
            return f
        if h == 0:
            return -1
        nxt = 1 << 30
        rz = z >> 2
        cz = z & 3
        # Evaluate every child first (heuristic deltas are needed anyway),
        # then recurse best-first: trying the most promising move first
        # prunes the IDA* tree substantially.
        cands = []
        for nz, ch, rev, vert in moves[z]:
            if ch == prev_rev:
                continue
            t = b[nz]
            nh = h + md[t * 16 + z] - md[t * 16 + nz]
            if vert:
                dlc = (row_delta(b, rz, t, z, -1)
                       + row_delta(b, nz >> 2, t, -1, nz)
                       + col_delta(b, cz, t, z, nz))
            else:
                dlc = (col_delta(b, cz, t, z, -1)
                       + col_delta(b, nz & 3, t, -1, nz)
                       + row_delta(b, rz, t, z, nz))
            nlc = lc + dlc
            cands.append((nh + (nlc << 1), nz, ch, rev, nh, nlc))
        cands.sort()
        for cf, nz, ch, rev, nh, nlc in cands:
            t = b[nz]
            b[z] = t
            b[nz] = 0
            r = search(g + 1, bound, nh, nlc, nz, rev)
            b[z] = 0
            b[nz] = t
            if r == -1:
                path.append(ch)
                return -1
            if r < nxt:
                nxt = r
        return nxt

    while True:
        r = search(0, bound, h, lc, z, '')
        if r == -1:
            path.reverse()
            return ''.join(path)
        if r > 100:
            # Unreachable for solvable boards (optimal length <= 30);
            # a guard against looping forever on a bug.
            raise RuntimeError('IDA* bound exceeded 100')
        bound = r


_cache = {}


def solve_cached(board):
    r = _cache.get(board)
    if r is None:
        r = solve_board(board)
        _cache[board] = r
    return r


# -------------------------------------------------------------------- io
def parse(text):
    boards = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        nums = [int(x) for x in line.split()]
        if len(nums) != 16:
            raise ValueError('bad board line: %r' % line)
        boards.append(tuple(nums))
    return boards


def main():
    # The kit's process driver (grade-local --driver process) stands in for
    # the /input and /output mounts with MAKEFUN_INPUT_DIR /
    # MAKEFUN_OUTPUT_DIR; the server's docker sandbox mounts the real
    # directories and leaves those variables unset.
    in_dir = os.environ.get('MAKEFUN_INPUT_DIR') or None
    out_dir = os.environ.get('MAKEFUN_OUTPUT_DIR') or None
    if in_dir is None and os.path.isdir('/input'):
        in_dir, out_dir = '/input', '/output'
    elif in_dir is None and os.path.isdir('input'):
        in_dir, out_dir = 'input', 'output'
    if in_dir is None:
        # Local debugging fallback only: stdin -> stdout.
        boards = parse(sys.stdin.read())
        out = '\n'.join(solve_cached(bd) for bd in boards)
        if boards:
            out += '\n'
        sys.stdout.write(out)
        return
    names = sorted(n for n in os.listdir(in_dir)
                   if os.path.isfile(os.path.join(in_dir, n)))
    in_path = os.path.join(in_dir, names[0])
    stem = os.path.splitext(names[0])[0]
    os.makedirs(out_dir, exist_ok=True)
    with open(in_path, 'r') as fh:
        text = fh.read()
    boards = parse(text)
    lines = [solve_cached(bd) for bd in boards]
    with open(os.path.join(out_dir, stem + '.out'), 'w') as fh:
        fh.write('\n'.join(lines))
        if lines:
            fh.write('\n')


if __name__ == '__main__':
    main()

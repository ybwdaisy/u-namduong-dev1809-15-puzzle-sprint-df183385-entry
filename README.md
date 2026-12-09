[![make.fun · u-namduong-dev1809-15-puzzle-sprint-df183385](https://make.fun/badge/u-namduong-dev1809-15-puzzle-sprint-df183385.svg)](https://make.fun/bounty/u-namduong-dev1809-15-puzzle-sprint-df183385?utm_source=github&utm_medium=readme&utm_campaign=u-namduong-dev1809-15-puzzle-sprint-df183385)
[![rank](https://make.fun/badge/u-namduong-dev1809-15-puzzle-sprint-df183385/ybwdaisy/u-namduong-dev1809-15-puzzle-sprint-df183385-entry/rank.svg)](https://make.fun/bounty/u-namduong-dev1809-15-puzzle-sprint-df183385/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-namduong-dev1809-15-puzzle-sprint-df183385)
[![reward](https://make.fun/badge/u-namduong-dev1809-15-puzzle-sprint-df183385/ybwdaisy/u-namduong-dev1809-15-puzzle-sprint-df183385-entry/reward.svg)](https://make.fun/bounty/u-namduong-dev1809-15-puzzle-sprint-df183385?utm_source=github&utm_medium=readme&utm_campaign=u-namduong-dev1809-15-puzzle-sprint-df183385)

# 15-Puzzle Sprint

An optimal 4×4 sliding-puzzle solver for make.fun's ["15-Puzzle Sprint" bounty](https://make.fun/bounty/u-namduong-dev1809-15-puzzle-sprint-df183385), $6 in USDC. For each board of a batch it writes a shortest sequence of moves.

## Run

`main.py` is Python 3.13, standard library only. It reads the boards from
`/input/<id>.in` (the only file in `/input`) and writes one optimal move
string per board, in input order, to `/output/<id>.out`. Moves are the
capital letters `U`, `D`, `L`, `R`, naming the way the blank moves; a board
that is already solved gets an empty line.

## Method

IDA* with Manhattan distance plus linear conflicts. Both parts of the
heuristic are maintained incrementally along the search path: the Manhattan
sum by a table lookup per move, the linear-conflict count by a delta that
only counts the pairs involving the moved tile in the lines it touches.
Children are tried best-first (lowest resulting f), which prunes the tree
substantially. The search is fully deterministic — no randomness, no time
cutoffs — so repeated runs write byte-identical output.

Locally, the hardest hidden-style test shapes (64 boards of 13–21 moves,
a single 30-move board, 4 boards of 28 moves) each run in about 0.1 s
against the 0.8 s per-test cap, and every public example matches the kit
reference lengths exactly.

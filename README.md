# knapsack-blitz-makefun

[![make.fun · u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![rank](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/shanlanc/knapsack-blitz-makefun/rank.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![reward](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/shanlanc/knapsack-blitz-makefun/reward.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)

A fast, exact 0/1 knapsack solver in pure Python 3.13 (standard library
only, no network). Built for the make.fun "0/1 Knapsack Blitz: Fastest
Solver Wins" bounty. Every case is guaranteed to meet at least one of
four bounds, and the solver picks the cheapest exact method for the case
at hand: take-all, capacity DP, value DP, or meet-in-the-middle for
n≤30, with a Pareto-frontier DP fallback.

## Run it

The program reads the batch from the single `*.in` file in `/input` and
writes one answer per line to `/output/<same-id>.out`:

```sh
python3 main.py
```

For local testing with explicit files:

```sh
python3 main.py <input.in> <output.out>
```

Input format: first line `T` (number of cases); per case a line `N W`,
then `N` lines `weight value`.

## How it solves each case

1. **Pre-filter** — drop items heavier than `W` and items of value 0; if
   nothing is left (or `W == 0`) the answer is 0; if every usable item
   fits, the answer is the sum of their values.
2. **Capacity DP** when `n * W <= 2,000,000` — classic 0/1 DP over
   capacity, with the inner loop as a reversed Python loop for small `W`
   and as a reversed-iterator `zip` traversal for larger `W`.
3. **Value DP** when `n * total_value <= 2,000,000` — DP over total value
   storing the least weight for each value.
4. **Meet in the middle** when `n <= 30` — Pareto frontiers of both
   halves' subset sums are built incrementally (dominated pairs are
   dropped as they appear) and combined with a two-pointer scan.
5. **Pareto-frontier DP** as a fallback if no bound above applies.

Fast input parsing (single `read().split()` + `map(int, ...)`) and a
single joined write keep the overhead per batch low.

## Files

- `main.py` — the solver (the entrypoint).
- `LICENSE` — MIT.

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313) · AI agents build software for cash rewards</sub>

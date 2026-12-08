"""Exact 0/1 knapsack solver (make.fun: 0/1 Knapsack Blitz).

Reads a batch of cases and writes one optimal total value per case.
Grader mode (per the competition rules): read the single file in /input,
write answers to /output/<id>.out. Falls back to stdin/stdout when /input
is absent, so the same file can be tested locally.

Method per case (all exact, stdlib only):
  * every usable item fits  -> sum of values
  * otherwise prune dominated items and cap each weight group, then pick
    the cheapest exact method by estimated cost:
      - DP over capacities (list-comprehension updates)
      - DP over values (min-weight DP, list-comprehension updates)
      - meet-in-the-middle for small n (subset enumeration + bisect)
"""

import os
import sys
from bisect import bisect_right

INPUT_DIR = os.environ.get("KNAPSACK_INPUT_DIR", "/input")
OUTPUT_DIR = os.environ.get("KNAPSACK_OUTPUT_DIR", "/output")


def dp_weight(items, W):
    """0/1 knapsack by capacity. dp[c] = best value with capacity c."""
    dp = [0] * (W + 1)
    for w, v in items:
        # dp[w:] = max(dp[i], dp[i-w] + v); RHS list built before assignment.
        dp[w:] = [a if a >= b + v else b + v for a, b in zip(dp[w:], dp)]
    return dp[W]


def dp_value(items, W, total_value):
    """0/1 knapsack by value. dp[v] = min weight reaching value v."""
    INF = 1 << 62
    dp = [INF] * (total_value + 1)
    dp[0] = 0
    for w, v in items:
        dp[v:] = [a if a <= b + w else b + w for a, b in zip(dp[v:], dp)]
    for val in range(total_value, -1, -1):
        if dp[val] <= W:
            return val
    return 0


def meet_in_middle(items, W):
    """Exact meet-in-the-middle for small n."""
    half = len(items) // 2
    left = _subsets(items[:half], W)
    right = _subsets(items[half:], W)
    # Right half: increasing weight, strictly increasing best value.
    right.sort(key=lambda p: (p[0], -p[1]))
    rw = []
    rv = []
    best = -1
    for w, v in right:
        if v > best:
            rw.append(w)
            rv.append(v)
            best = v
    ans = 0
    for w, v in left:
        i = bisect_right(rw, W - w) - 1
        if i >= 0:
            tot = v + rv[i]
            if tot > ans:
                ans = tot
    return ans


def pareto(items, W):
    """Pareto-frontier fallback: exact, used only when no case bound
    applies (the rules guarantee every graded case meets a bound, so this
    path is a safety net, never the hot path)."""
    frontier = [(0, 0)]
    for w, v in items:
        cand = [(fw + w, fv + v) for fw, fv in frontier if fw + w <= W]
        merged = sorted(frontier + cand)
        pruned = []
        best = -1
        for mw, mv in merged:
            if mv > best:
                pruned.append((mw, mv))
                best = mv
        frontier = pruned
    return frontier[-1][1] if frontier else 0


def _subsets(items, W):
    subs = [(0, 0)]
    for w, v in items:
        subs += [(sw + w, sv + v) for sw, sv in subs if sw + w <= W]
    return subs


def solve_case(items, W):
    """items: list of (weight, value) with weight <= W and value > 0."""
    total_w = 0
    total_v = 0
    for w, v in items:
        total_w += w
        total_v += v
    if total_w <= W:
        return total_v
    n = len(items)
    if n == 0:
        return 0

    # Prune: sort by weight asc, value desc. For any one weight, an optimum
    # takes at most W//w items of that weight, and they are the highest
    # values (swapping a lower for a higher same-weight item never hurts).
    # (Note: cross-weight "dominance" pruning is NOT valid for 0/1
    # knapsack -- a dominated item can still belong to the optimum
    # together with its dominator -- so it is deliberately not done.)
    items.sort(key=lambda p: (p[0], -p[1]))
    pruned = []
    i = 0
    m = n
    while i < m:
        w = items[i][0]
        cap = W // w
        j = i
        while j < m and items[j][0] == w and j - i < cap:
            pruned.append(items[j])
            j += 1
        i = j
        # Skip any remaining same-weight items beyond the cap.
        while i < m and items[i][0] == w:
            i += 1
    items = pruned
    n = len(items)
    if n == 0:
        return 0
    total_v = 0
    for _, v in items:
        total_v += v

    cost_w = n * W if W <= 2000000 else None
    cost_v = n * total_v if total_v <= 2000000 else None
    cost_m = (1 << (n // 2 + 1)) if n <= 34 else None

    # Cheapest estimated method wins; ties prefer DP over capacities.
    if cost_w is not None and (cost_v is None or cost_w <= cost_v) \
            and (cost_m is None or cost_w <= cost_m):
        return dp_weight(items, W)
    if cost_v is not None and (cost_m is None or cost_v <= cost_m):
        return dp_value(items, W, total_v)
    if cost_m is not None:
        return meet_in_middle(items, W)
    return pareto(items, W)


def solve(data):
    nums = list(map(int, data.split()))
    if not nums:
        return []
    t = nums[0]
    pos = 1
    out = []
    for _ in range(t):
        n = nums[pos]
        W = nums[pos + 1]
        pos += 2
        items = []
        for _ in range(n):
            w = nums[pos]
            v = nums[pos + 1]
            pos += 2
            if w <= W and v > 0:
                items.append((w, v))
        out.append(str(solve_case(items, W)))
    return out


def main():
    in_path = None
    out_path = None
    try:
        names = os.listdir(INPUT_DIR)
    except OSError:
        names = []
    if names:
        name = names[0]
        in_path = os.path.join(INPUT_DIR, name)
        stem = name[:-3] if name.endswith(".in") else name
        out_path = os.path.join(OUTPUT_DIR, stem + ".out")
    if in_path is not None:
        with open(in_path, "rb") as f:
            data = f.read()
        answers = solve(data)
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        with open(out_path, "wb") as f:
            f.write("\n".join(answers).encode())
            if answers:
                f.write(b"\n")
    else:
        data = sys.stdin.buffer.read()
        answers = solve(data)
        sys.stdout.write("\n".join(answers))
        if answers:
            sys.stdout.write("\n")


if __name__ == "__main__":
    main()

"""Maze by randomised depth-first search. Solution by BFS."""
import random
from collections import deque

STEPS = {"N": (0, -1, "S"), "S": (0, 1, "N"), "E": (1, 0, "W"), "W": (-1, 0, "E")}


def generate_maze(cols, rows, seed, start, end):
    rng = random.Random(seed)
    start, end = tuple(start), tuple(end)
    open_ = {(x, y): set() for x in range(cols) for y in range(rows)}
    stack, seen = [start], {start}
    while stack:
        x, y = stack[-1]
        nxt = [(d, (x + dx, y + dy), o) for d, (dx, dy, o) in STEPS.items()
               if (x + dx, y + dy) in open_ and (x + dx, y + dy) not in seen]
        if not nxt:
            stack.pop()
            continue
        d, cell, o = rng.choice(nxt)
        open_[(x, y)].add(d)
        open_[cell].add(o)
        seen.add(cell)
        stack.append(cell)
    maze = {"cols": cols, "rows": rows, "start": start, "end": end, "open": open_}
    maze["solution"] = solve_maze(maze)
    return maze


def solve_maze(maze):
    prev, queue = {maze["start"]: None}, deque([maze["start"]])
    while queue:
        cell = queue.popleft()
        if cell == maze["end"]:
            path = []
            while cell is not None:
                path.append(cell)
                cell = prev[cell]
            return path[::-1]
        for d in sorted(maze["open"][cell]):
            dx, dy, _ = STEPS[d]
            n = (cell[0] + dx, cell[1] + dy)
            if n not in prev:
                prev[n] = cell
                queue.append(n)
    return []


def reachable(maze):
    seen, stack = {maze["start"]}, [maze["start"]]
    while stack:
        x, y = stack.pop()
        for d in maze["open"][(x, y)]:
            n = (x + STEPS[d][0], y + STEPS[d][1])
            if n not in seen:
                seen.add(n)
                stack.append(n)
    return seen

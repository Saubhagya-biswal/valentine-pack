"""Word search: words go only left-to-right or top-to-bottom."""
import random

FILL = "ABCDEGHIKLMNOPRTUY"
BLOCKED = ("ASS BUM BUTT COCK CUM DAMN DICK DIE DUMB FAG FAT FUC GAY GOD GUN HATE HELL HOE KILL "
           "NAZI PEE PIG PISS POO RAPE SEX SHIT SLUT STD SUCK TIT UGLY WEED WTF CRAP DEAD ANUS ARSE").split()


def blocked_for(words):
    """Blocked words, except those hiding inside a target itself (DOG read backwards)."""
    own = " ".join(list(words) + [w[::-1] for w in words])
    return [b for b in BLOCKED if b not in own]


ALL_DIRS = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)]


def find_all(grid, word):
    n, hits = len(grid), []
    for y in range(n):
        for x in range(n):
            for dx, dy in ALL_DIRS:
                cells = [(x + dx * i, y + dy * i) for i in range(len(word))]
                if all(0 <= a < n and 0 <= b < n and grid[b][a] == word[i] for i, (a, b) in enumerate(cells)):
                    hits.append(cells)
    return hits


def generate_word_search(words, size, seed):
    rng = random.Random(seed)
    blocked = blocked_for(words)
    for _ in range(5000):
        grid, placed, ok = [[None] * size for _ in range(size)], {}, True
        for w in sorted(words, key=len, reverse=True):
            spots = []
            for dx, dy in ((1, 0), (0, 1)):
                for y in range(size - dy * (len(w) - 1)):
                    for x in range(size - dx * (len(w) - 1)):
                        cells = [(x + dx * i, y + dy * i) for i in range(len(w))]
                        if all(grid[b][a] in (None, w[i]) for i, (a, b) in enumerate(cells)):
                            spots.append(cells)
            if not spots:
                ok = False
                break
            cells = rng.choice(spots)
            for i, (a, b) in enumerate(cells):
                grid[b][a] = w[i]
            placed[w] = cells
        # want a mix of across and down
        if not ok or len({c[1][0] - c[0][0] for c in placed.values()}) < 2:
            continue
        grid = [[c or rng.choice(FILL) for c in row] for row in grid]
        if any(len(find_all(grid, w)) != 1 for w in words):
            continue
        if any(find_all(grid, b) for b in blocked):
            continue
        return {"grid": grid, "words": list(words), "solution": placed}
    raise RuntimeError("Could not build a word search for these words")

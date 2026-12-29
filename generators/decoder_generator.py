"""Symbol-to-letter code. The printed key is shuffled so it gives nothing away."""
import random


def generate_decoder(answer, symbols, decoys, seed):
    rng = random.Random(seed)
    letters = list(dict.fromkeys(answer.replace(" ", "")))
    extra = [c for c in decoys if c not in letters]
    pool = letters + extra
    if len(pool) > len(symbols):
        raise ValueError("Not enough symbols for this answer")
    syms = list(symbols[:len(pool)])
    rng.shuffle(syms)
    to_symbol = dict(zip(pool, syms))
    key = sorted(((s, c) for c, s in to_symbol.items()), key=lambda t: t[1])
    code = [None if c == " " else to_symbol[c] for c in answer]
    return {"answer": answer, "key": key, "code": code}


def decode(puzzle):
    """Solve it the way a child would: only the printed key and the code."""
    lookup = dict(puzzle["key"])
    return "".join(" " if s is None else lookup[s] for s in puzzle["code"])

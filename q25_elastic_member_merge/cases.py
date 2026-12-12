# -*- coding: utf-8 -*-
"""弹性成员更新语料：每轮切分、成员数与到达顺序都由种子决定。"""
import random
import struct

BENCH = dict(seed=5201, dim=8192, rounds=6, shards=8)
PUBLIC = [
    dict(seed=41, dim=64, rounds=3, shards=3),
    dict(seed=42, dim=256, rounds=5, shards=4),
    dict(seed=43, dim=512, rounds=7, shards=6),
]
HIDDEN = dict(seed=9301, dim=8192, rounds=6, shards=8)


def _payload(vals):
    return struct.pack("<%df" % len(vals), *vals)


def build(seed, dim, rounds, shards, chunk=97):
    rnd = random.Random(seed)
    updates = []
    for r in range(rounds):
        nsh = shards + (r % 3) - 1
        if nsh < 1:
            nsh = 1
        cuts = [0]
        for _ in range(nsh - 1):
            cuts.append(cuts[-1] + rnd.randrange(1, max(2, dim // nsh)))
        cuts.append(dim)
        cuts.sort()
        for m in range(nsh):
            lo = cuts[m]
            hi = cuts[m + 1]
            if hi <= lo:
                continue
            span = hi - lo
            step = 1 if rnd.random() < 0.7 else rnd.choice((2, 3))
            cnt = (span + step - 1) // step
            base = 1.0 + (m * 0.5) + (r * 0.125)
            vals = [base + ((j * 13 + m * 7 + r) % 97) * 0.5 for j in range(cnt)]
            updates.append((r, m, lo, step, cnt, _payload(vals)))
    if not updates:
        return [], dim
    rnd.shuffle(updates)
    return updates, dim


def initial(dim, seed):
    rnd = random.Random(seed ^ 0x5A5A)
    return [rnd.uniform(-2.0, 2.0) for _ in range(dim)]


def public_cases():
    out = []
    for spec in PUBLIC:
        updates, dim = build(spec["seed"], spec["dim"], spec["rounds"], spec["shards"])
        out.append(dict(updates=updates, dim=dim, init=initial(dim, spec["seed"])))
    return out


def hidden_case():
    spec = HIDDEN
    updates, dim = build(spec["seed"], spec["dim"], spec["rounds"], spec["shards"])
    return updates, dim, initial(dim, spec["seed"])


def empty_case():
    return [], 32, initial(32, 7)


def illegal_samples():
    good = _payload([1.0, 2.0, 3.0, 4.0])
    other = _payload([5.0, 6.0, 7.0, 8.0])
    return [
        dict(updates=[(0, 0, 30, 1, 4, good)], dim=32),
        dict(updates=[(0, 0, 0, 1, 4, good), (0, 1, 2, 1, 4, other)], dim=32),
        dict(updates=[(0, 0, 0, 1, 4, good[:12])], dim=32),
        dict(updates=[(-1, 0, 0, 1, 4, good)], dim=32),
        dict(updates=[(0, 0, 0, 1, 4, good), (0, 0, 8, 1, 4, other)], dim=32),
        dict(updates=[(0, 0, 0, 0, 4, good)], dim=32),
    ]

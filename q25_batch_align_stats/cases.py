# -*- coding: utf-8 -*-
"""批统计语料：取值量级跨八个数量级，分批方式由种子或指定粒度决定。"""
import random
import struct

BENCH = dict(seed=6101, total=240000, batch=373)
PUBLIC = [
    dict(seed=51, total=600, batch=7),
    dict(seed=52, total=4000, batch=61),
    dict(seed=53, total=20000, batch=257),
]
HIDDEN = dict(seed=9501, total=240000, batch=373)


def values(seed, total):
    rnd = random.Random(seed)
    out = []
    for _ in range(total):
        mag = 10.0 ** rnd.uniform(-4.0, 8.0)
        if rnd.random() < 0.5:
            mag = -mag
        out.append(mag)
    return out


def pack(vals):
    out = []
    i = 0
    n = len(vals)
    while i < n:
        j = min(n, i + 4096)
        out.append((j - i, struct.pack("<%df" % (j - i), *vals[i:j])))
        i = j
    return out


def batch_of(vals, size, seed):
    """按固定粒度的倍数重排分批，分批方式与取值序列无关。"""
    rnd = random.Random(seed ^ 0x71B3)
    recs = []
    i = 0
    n = len(vals)
    while i < n:
        step = size * rnd.randrange(1, 4)
        j = min(n, i + step)
        recs.append((j - i, struct.pack("<%df" % (j - i), *vals[i:j])))
        i = j
    return recs


def build(seed, total, batch):
    vals = values(seed, total)
    return batch_of(vals, batch, seed), total


def splittings(seed, total):
    """同一段样本的三种分批方式。"""
    vals = values(seed, total)
    return [batch_of(vals, 7, seed), batch_of(vals, 256, seed + 1),
            [(total, struct.pack("<%df" % total, *vals))]]


def public_cases():
    out = []
    for spec in PUBLIC:
        chunks, total = build(spec["seed"], spec["total"], spec["batch"])
        out.append(dict(chunks=chunks, total=total))
    return out


def hidden_case():
    spec = HIDDEN
    return build(spec["seed"], spec["total"], spec["batch"])


def _pack_frac(vals):
    return struct.pack("<%df" % len(vals), *vals)


def illegal_samples():
    good = _pack_frac([1.0, 2.0, 3.0])
    return [
        dict(chunks=[(3, good[:-4])]),
        dict(chunks=[(2, good)]),
        dict(chunks=[(-1, good)]),
        dict(chunks=[(3, _pack_frac([1.0, float("nan"), 3.0]))]),
        dict(chunks=[(3, _pack_frac([1.0, float("inf"), 3.0]))]),
        dict(chunks=[(3, _pack_frac([1.0, 2.0, -float("inf")]))]),
        dict(chunks=[("3", good)]),
    ]

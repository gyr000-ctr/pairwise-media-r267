# -*- coding: utf-8 -*-
"""取值流语料：取值跨度、段长与切块边界都由种子决定。"""
import random
import struct

BENCH = dict(seed=7101, records=24000, chunk=977)
PUBLIC = [
    dict(seed=71, records=80, chunk=5, span=16),
    dict(seed=72, records=900, chunk=61, span=1000),
    dict(seed=73, records=4000, chunk=512, span=1000000),
]
HIDDEN = dict(seed=9601, records=24000, chunk=977, span=100000000)

NBINS = 48


def build(seed, records, chunk, span):
    rnd = random.Random(seed)
    data = bytearray()
    left = records
    while left > 0:
        cnt = min(left, rnd.randrange(1, 400))
        left -= cnt
        vals = [rnd.randrange(-span, span + 1) for _ in range(cnt)]
        payload = struct.pack("<%dq" % cnt, *vals)
        data += struct.pack("<I", cnt)
        data += payload
        data.append(sum(payload) & 0xFF)
    rnd2 = random.Random(seed ^ 0x3C6D)
    chunks = []
    i = 0
    n = len(data)
    while i < n:
        step = rnd2.randrange(1, chunk + 1)
        chunks.append(bytes(data[i:i + step]))
        i += step
    chunks.append(b"")
    return chunks, records


def flat_case():
    """全部记录取值相同。"""
    payload = struct.pack("<8q", *([7] * 8))
    data = struct.pack("<I", 8) + payload + bytes([sum(payload) & 0xFF])
    return [data], 8


def public_cases():
    out = []
    for spec in PUBLIC:
        chunks, records = build(spec["seed"], spec["records"], spec["chunk"], spec["span"])
        out.append(dict(chunks=chunks, records=records))
    return out


def hidden_case():
    spec = HIDDEN
    return build(spec["seed"], spec["records"], spec["chunk"], spec["span"])


def illegal_samples():
    good = struct.pack("<2q", 3, 4)
    ok = struct.pack("<I", 2) + good + bytes([sum(good) & 0xFF])
    zero = struct.pack("<I", 0)
    bad = struct.pack("<I", 2) + good + bytes([(sum(good) + 1) & 0xFF])
    short = struct.pack("<I", 3) + good + bytes([sum(good) & 0xFF])
    tail = ok + b"\x01\x02"
    return [
        dict(chunks=[short], nbins=4, edges=5, counts=4),
        dict(chunks=[zero], nbins=4, edges=5, counts=4),
        dict(chunks=[tail], nbins=4, edges=5, counts=4),
        dict(chunks=[bad], nbins=4, edges=5, counts=4),
        dict(chunks=[ok], nbins=0, edges=1, counts=1),
        dict(chunks=[ok], nbins=8, edges=5, counts=4),
        dict(chunks=[ok], nbins=8, edges=20, counts=4),
    ]

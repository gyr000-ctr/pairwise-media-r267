# -*- coding: utf-8 -*-
"""位打包帧流语料：帧宽、样本数与切块边界都由种子决定。"""
import random

BENCH = dict(seed=8101, frames=2400, chunk=977)
PUBLIC = [
    dict(seed=31, frames=40, chunk=5),
    dict(seed=32, frames=300, chunk=61),
    dict(seed=33, frames=700, chunk=512),
]
HIDDEN = dict(seed=9701, frames=2400, chunk=977)

WIDTHS = (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 16, 17, 24, 31, 32)


def frames_bytes(seed, frames):
    rnd = random.Random(seed)
    body = bytearray()
    total = 0
    for _ in range(frames):
        width = WIDTHS[rnd.randrange(len(WIDTHS))]
        count = rnd.randrange(1, 400)
        flags = 1 if rnd.random() < 0.5 else 0
        acc = 0
        nb = 0
        payload = bytearray()
        for _ in range(count):
            acc = (acc << width) | rnd.getrandbits(width)
            nb += width
            while nb >= 8:
                nb -= 8
                payload.append((acc >> nb) & 0xFF)
                if nb:
                    acc &= (1 << nb) - 1
                else:
                    acc = 0
        if nb:
            payload.append((acc << (8 - nb)) & 0xFF)
        body.append(flags)
        body.append(width)
        body.append(count & 0xFF)
        body.append(count >> 8)
        body += payload
        if flags & 1:
            body.append(sum(payload) & 0xFF)
        total += count
    return bytes(body), total


def split(data, seed, size):
    rnd = random.Random(seed ^ 0x2F17)
    chunks = []
    i = 0
    n = len(data)
    while i < n:
        step = rnd.randrange(1, size + 1)
        chunks.append(data[i:i + step])
        i += step
    chunks.append(b"")
    return chunks


def build(seed, frames, chunk):
    data, total = frames_bytes(seed, frames)
    return split(data, seed, chunk), frames, total


def plain_case():
    """空输入与单帧退化语料。"""
    return [b""], 0, 0


def public_cases():
    out = []
    for spec in PUBLIC:
        chunks, frames, total = build(spec["seed"], spec["frames"], spec["chunk"])
        out.append(dict(chunks=chunks, frames=frames, total=total))
    return out


def hidden_case():
    spec = HIDDEN
    return build(spec["seed"], spec["frames"], spec["chunk"])


def illegal_samples():
    return [
        dict(chunks=[b"\x03\x08\x01\x00\x41\x00"], cap=4, vcap=8),
        dict(chunks=[b"\x00\x00\x01\x00"], cap=4, vcap=8),
        dict(chunks=[b"\x00\x21\x01\x00" + b"\x00" * 5], cap=4, vcap=8),
        dict(chunks=[b"\x00\x08\x00\x00"], cap=4, vcap=8),
        dict(chunks=[b"\x00\x08\x04\x00\x01\x02"], cap=4, vcap=8),
        dict(chunks=[b"\x00\x03\x01\x00\x07"], cap=4, vcap=8),
        dict(chunks=[b"\x01\x08\x01\x00\x41\x00"], cap=4, vcap=8),
        dict(chunks=[b"\x00\x08"], cap=4, vcap=8),
        dict(chunks=[b"\x00\x08\x04\x00\x01\x02\x03\x04", b"\x05"], cap=0, vcap=8),
        dict(chunks=[b"\x00\x08\x04\x00\x01\x02\x03\x04"], cap=4, vcap=2),
    ]

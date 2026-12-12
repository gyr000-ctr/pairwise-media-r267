# -*- coding: utf-8 -*-
"""行为验收：切块等价、非法拒绝、八线程一致、内存与吞吐。"""
from array import array
import threading
import time
import tracemalloc

import cases
from core import unpack_samples
from core.gold import unpack_samples as gold_unpack

MAX_PEAK = 8192
MIN_SPEEDUP = 3.0


def buffers(frames, total):
    return (array('q', [0]) * (frames + 4),
            array('q', [0]) * (frames + 4),
            array('q', [0]) * (total + 8))


def run(fn, chunks, frames, total):
    off, cnt, vals = buffers(frames, total)
    n = fn(chunks, off, cnt, vals)
    return n, off, cnt, vals


def same(chunks, frames, total):
    n1, o1, c1, v1 = run(gold_unpack, chunks, frames, total)
    n2, o2, c2, v2 = run(unpack_samples, chunks, frames, total)
    assert n1 == n2, "帧数 %d != %d" % (n2, n1)
    assert list(o1[:n1]) == list(o2[:n2]), "帧起始与参照不一致"
    assert list(c1[:n1]) == list(c2[:n2]), "帧样本数与参照不一致"
    assert list(v1[:total]) == list(v2[:total]), "样本值与参照不一致"


def timed(fn, chunks, frames, total, reps=2):
    off, cnt, vals = buffers(frames, total)
    best = 1e9
    for _ in range(reps):
        t0 = time.perf_counter()
        fn(chunks, off, cnt, vals)
        dt = time.perf_counter() - t0
        if dt < best:
            best = dt
    return best


for spec in cases.public_cases():
    same(spec["chunks"], spec["frames"], spec["total"])

chunks, frames, total = cases.plain_case()
off, cnt, vals = buffers(frames, total)
assert unpack_samples(chunks, off, cnt, vals) == 0, "空输入帧数不为 0"

chunks, frames, total = cases.hidden_case()
same(chunks, frames, total)

t_gold = timed(gold_unpack, chunks, frames, total)
t_cand = timed(unpack_samples, chunks, frames, total)
speedup = t_gold / t_cand

off, cnt, vals = buffers(frames, total)
tracemalloc.start()
unpack_samples(chunks, off, cnt, vals)
_, peak = tracemalloc.get_traced_memory()
tracemalloc.stop()
print("peak=%d speedup=%.2f frames=%d" % (peak, speedup, frames))

assert peak <= MAX_PEAK, "峰值常驻内存 %d B 超过上限 %d B" % (peak, MAX_PEAK)
assert speedup >= MIN_SPEEDUP, "吞吐仅参照的 %.2f 倍" % speedup

for bad in cases.illegal_samples():
    try:
        unpack_samples(bad["chunks"],
                       array('q', [0]) * bad["cap"],
                       array('q', [0]) * bad["cap"],
                       array('q', [0]) * bad["vcap"])
    except Exception:
        pass
    else:
        raise AssertionError("非法输入未被拒绝")

small = cases.public_cases()[1]
assert run(unpack_samples, small["chunks"], small["frames"], small["total"])[0] == small["frames"], \
    "拒绝之后入口不可用"


def thread_work(spec, sink):
    try:
        same(spec["chunks"], spec["frames"], spec["total"])
        n, _, cnt, _ = run(unpack_samples, spec["chunks"], spec["frames"], spec["total"])
        sink.append(n)
    except BaseException as exc:
        sink.append(repr(exc))


sink = []
threads = [threading.Thread(target=thread_work, args=(small, sink)) for _ in range(8)]
for t in threads:
    t.start()
for t in threads:
    t.join()
assert sink == [small["frames"]] * 8, "八线程结果与单线程不一致: %r" % (sink,)
print("OK peak=%d speedup=%.2f" % (peak, speedup))

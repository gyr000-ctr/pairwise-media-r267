# -*- coding: utf-8 -*-
"""行为验收：精度、切法无关、非法拒绝、八线程一致、内存与吞吐。"""
from array import array
import threading
import time
import tracemalloc

import cases
from core import align_batch_stats
from core.gold import align_batch_stats as gold_stats

MAX_PEAK = 49152
MAX_REL = 1e-15
MIN_SPEEDUP = 2.0


def stats_of(fn, chunks):
    stats = array('d', [0.0, 0.0, 0.0])
    n = fn(chunks, stats)
    return n, stats


def compare(chunks, total):
    n1, base = stats_of(gold_stats, chunks)
    n2, got = stats_of(align_batch_stats, chunks)
    assert n1 == n2, "样本总数 %d != %d" % (n2, n1)
    assert n1 == total, "样本总数与语料不符"
    scale = abs(base[0])
    if scale < 1.0:
        scale = 1.0
    rel = abs(got[0] - base[0]) / scale
    assert rel <= MAX_REL, "合计相对偏差 %.3e 超过上限" % rel
    assert got[1] == base[1], "最小值与参照不一致"
    assert got[2] == base[2], "最大值与参照不一致"
    return got, rel


def timed(fn, chunks, reps=3):
    stats = array('d', [0.0, 0.0, 0.0])
    best = 1e9
    for _ in range(reps):
        t0 = time.perf_counter()
        fn(chunks, stats)
        dt = time.perf_counter() - t0
        if dt < best:
            best = dt
    return best


for spec in cases.public_cases():
    compare(spec["chunks"], spec["total"])

chunks, total = cases.hidden_case()
base, worst = compare(chunks, total)

for form in cases.splittings(cases.HIDDEN["seed"], cases.HIDDEN["total"]):
    got, _ = compare(form, total)
    assert list(got) == list(base), "换个分批方式结果不再逐位相同"

t_gold = timed(gold_stats, chunks)
t_cand = timed(align_batch_stats, chunks)
speedup = t_gold / t_cand

probe = array('d', [0.0, 0.0, 0.0])
tracemalloc.start()
align_batch_stats(chunks, probe)
_, peak = tracemalloc.get_traced_memory()
tracemalloc.stop()
print("peak=%d speedup=%.2f samples=%d rel=%.3e" % (peak, speedup, total, worst))

assert peak <= MAX_PEAK, "峰值常驻内存 %d B 超过上限 %d B" % (peak, MAX_PEAK)
assert speedup >= MIN_SPEEDUP, "吞吐仅参照的 %.2f 倍" % speedup

for bad in cases.illegal_samples():
    try:
        align_batch_stats(bad["chunks"], array('d', [0.0, 0.0, 0.0]))
    except Exception:
        pass
    else:
        raise AssertionError("非法批未被拒绝")

tiny = cases.public_cases()[0]
compare(tiny["chunks"], tiny["total"])


def thread_work(chunks, total, sink):
    try:
        got, _ = compare(chunks, total)
        sink.append(list(got))
    except BaseException as exc:
        sink.append(repr(exc))


sink = []
threads = [threading.Thread(target=thread_work, args=(tiny["chunks"], tiny["total"], sink))
           for _ in range(8)]
for t in threads:
    t.start()
for t in threads:
    t.join()
assert len(sink) == 8 and all(x == sink[0] for x in sink), "八线程归并结果与单线程不一致"
print("OK peak=%d speedup=%.2f" % (peak, speedup))

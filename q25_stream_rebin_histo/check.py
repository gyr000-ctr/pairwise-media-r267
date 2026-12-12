# -*- coding: utf-8 -*-
"""行为验收：逐桶一致、非法拒绝、八线程一致、内存与吞吐。"""
from array import array
import threading
import time
import tracemalloc

import cases
from core import rebin_histogram
from core.gold import rebin_histogram as gold_histo

NBINS = cases.NBINS
MAX_PEAK = 32768
MIN_SPEEDUP = 4.0


def run(fn, chunks, nbins=NBINS, ecap=None, ccap=None):
    if ecap is None:
        ecap = nbins + 1
    if ccap is None:
        ccap = nbins
    edges = array('q', [0]) * ecap
    counts = array('q', [0]) * ccap
    n = fn(chunks, nbins, edges, counts)
    return n, edges, counts


def same(chunks, records):
    n1, e1, c1 = run(gold_histo, chunks)
    n2, e2, c2 = run(rebin_histogram, chunks)
    assert n1 == n2 == records, "记录数 %d / %d != %d" % (n2, n1, records)
    assert list(e1) == list(e2), "桶边界与参照不一致"
    assert list(c1) == list(c2), "每桶计数与参照不一致"
    assert sum(c2) == records, "桶计数总和不等于记录数"


def timed(fn, chunks, reps=3):
    edges = array('q', [0]) * (NBINS + 1)
    counts = array('q', [0]) * NBINS
    best = 1e9
    for _ in range(reps):
        t0 = time.perf_counter()
        fn(chunks, NBINS, edges, counts)
        dt = time.perf_counter() - t0
        if dt < best:
            best = dt
    return best


for spec in cases.public_cases():
    same(spec["chunks"], spec["records"])

chunks, records = cases.flat_case()
same(chunks, records)
n3, _, c3 = run(rebin_histogram, chunks)
assert c3[0] == records and sum(c3) == records, "全同取值的计数不落第 0 桶"

chunks, records = cases.hidden_case()
same(chunks, records)

t_gold = timed(gold_histo, chunks)
t_cand = timed(rebin_histogram, chunks)
speedup = t_gold / t_cand

probe_e = array('q', [0]) * (NBINS + 1)
probe_c = array('q', [0]) * NBINS
tracemalloc.start()
rebin_histogram(chunks, NBINS, probe_e, probe_c)
_, peak = tracemalloc.get_traced_memory()
tracemalloc.stop()
print("peak=%d speedup=%.2f records=%d" % (peak, speedup, records))

assert peak <= MAX_PEAK, "峰值常驻内存 %d B 超过上限 %d B" % (peak, MAX_PEAK)
assert speedup >= MIN_SPEEDUP, "吞吐仅参照的 %.2f 倍" % speedup

for bad in cases.illegal_samples():
    try:
        run(rebin_histogram, bad["chunks"], bad["nbins"], bad["edges"], bad["counts"])
    except Exception:
        pass
    else:
        raise AssertionError("非法段未被拒绝")

small = cases.public_cases()[0]
same(small["chunks"], small["records"])


def thread_work(chunks, records, sink):
    try:
        n, _e, c = run(rebin_histogram, chunks)
        sink.append((n, tuple(c)))
    except BaseException as exc:
        sink.append(repr(exc))


sink = []
threads = [threading.Thread(target=thread_work, args=(small["chunks"], small["records"], sink))
           for _ in range(8)]
for t in threads:
    t.start()
for t in threads:
    t.join()
assert len(sink) == 8 and all(x == sink[0] for x in sink), "八线程统计与单线程不一致"
print("OK peak=%d speedup=%.2f" % (peak, speedup))

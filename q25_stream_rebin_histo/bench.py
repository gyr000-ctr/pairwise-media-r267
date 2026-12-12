# -*- coding: utf-8 -*-
"""打印桶计数一致性、耗时、加速比与峰值内存。"""
from array import array
import time
import tracemalloc

import cases
from core import rebin_histogram
from core.gold import rebin_histogram as gold_histo

NBINS = cases.NBINS


def measure(fn, chunks, records, reps=3):
    edges = array('q', [0]) * (NBINS + 1)
    counts = array('q', [0]) * NBINS
    best = 1e9
    n = 0
    for _ in range(reps):
        t0 = time.perf_counter()
        n = fn(chunks, NBINS, edges, counts)
        dt = time.perf_counter() - t0
        if dt < best:
            best = dt
    return best, n, edges, counts


def main():
    chunks, records = cases.hidden_case()
    try:
        t_cand, n, edges, counts = measure(rebin_histogram, chunks, records)
    except NotImplementedError:
        print("stub: rebin_histogram 尚未实现")
        return
    t_gold, _, geb, gcn = measure(gold_histo, chunks, records)
    probe_e = array('q', [0]) * (NBINS + 1)
    probe_c = array('q', [0]) * NBINS
    tracemalloc.start()
    rebin_histogram(chunks, NBINS, probe_e, probe_c)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    print("records      : %d" % n)
    print("bytes        : %d" % sum(len(c) for c in chunks))
    print("edges[0..4]  : %r" % (list(edges[:5]),))
    print("counts sum   : %d" % sum(counts))
    print("edges match  : %s" % (list(edges) == list(geb)))
    print("counts match : %s" % (list(counts) == list(gcn)))
    print("peak_scratch : %d B" % peak)
    print("candidate    : %.0f record/s" % (n / t_cand))
    print("reference    : %.0f record/s" % (n / t_gold))
    print("speedup      : %.2fx" % (t_gold / t_cand))


main()

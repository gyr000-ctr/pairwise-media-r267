# -*- coding: utf-8 -*-
"""打印合计偏差、朴素累加偏差、耗时、加速比与峰值内存。"""
from array import array
import time
import tracemalloc

import cases
from core import align_batch_stats
from core.gold import align_batch_stats as gold_stats


def measure(fn, chunks, reps=3):
    best = 1e9
    stats = array('d', [0.0, 0.0, 0.0])
    n = 0
    for _ in range(reps):
        t0 = time.perf_counter()
        n = fn(chunks, stats)
        dt = time.perf_counter() - t0
        if dt < best:
            best = dt
    return best, n, stats


def naive_sum(chunks):
    total = 0.0
    for _cnt, payload in chunks:
        arr = array('f')
        arr.frombytes(payload)
        for v in arr:
            total += v
    return total


def main():
    chunks, total = cases.hidden_case()
    try:
        t_cand, n, stats = measure(align_batch_stats, chunks)
    except NotImplementedError:
        print("stub: align_batch_stats 尚未实现")
        return
    t_gold, _, base = measure(gold_stats, chunks)
    probe = array('d', [0.0, 0.0, 0.0])
    tracemalloc.start()
    align_batch_stats(chunks, probe)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    scale = abs(base[0])
    if scale < 1.0:
        scale = 1.0
    print("samples      : %d" % n)
    print("sum          : %.6e" % stats[0])
    print("min / max    : %.6e / %.6e" % (stats[1], stats[2]))
    print("peak_scratch : %d B" % peak)
    print("rel_error    : %.3e" % (abs(stats[0] - base[0]) / scale))
    print("naive_error  : %.3e" % (abs(naive_sum(chunks) - base[0]) / scale))
    print("candidate    : %.0f sample/s" % (n / t_cand))
    print("reference    : %.0f sample/s" % (n / t_gold))
    print("speedup      : %.2fx" % (t_gold / t_cand))


main()

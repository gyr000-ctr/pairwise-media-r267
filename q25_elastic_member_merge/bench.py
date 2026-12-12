# -*- coding: utf-8 -*-
"""打印归并偏差、耗时、加速比与峰值额外内存。"""
from array import array
import time
import tracemalloc

import cases
from core import merge_member_updates
from core.gold import merge_member_updates as gold_merge


def measure(fn, updates, dim, init, reps=3):
    out = array('d', init)
    best = 1e9
    n = 0
    for _ in range(reps):
        out[:] = array('d', init)
        t0 = time.perf_counter()
        n = fn(updates, out)
        dt = time.perf_counter() - t0
        if dt < best:
            best = dt
    return best, n


def main():
    updates, dim, init = cases.hidden_case()
    try:
        t_cand, used = measure(merge_member_updates, updates, dim, init)
    except NotImplementedError:
        print("stub: merge_member_updates 尚未实现")
        return
    t_gold, _ = measure(gold_merge, updates, dim, init)
    base = array('d', init)
    gold_merge(updates, base)
    out = array('d', init)
    merge_member_updates(updates, out)
    worst = 0.0
    for i in range(dim):
        scale = abs(base[i])
        if scale < 1.0:
            scale = 1.0
        e = abs(out[i] - base[i]) / scale
        if e > worst:
            worst = e
    probe = array('d', init)
    tracemalloc.start()
    merge_member_updates(updates, probe)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    print("rounds_used  : %d" % used)
    print("updates      : %d" % len(updates))
    print("dim          : %d" % dim)
    print("peak_scratch : %d B" % peak)
    print("candidate    : %.0f update/s" % (len(updates) / t_cand))
    print("reference    : %.0f update/s" % (len(updates) / t_gold))
    print("speedup      : %.2fx" % (t_gold / t_cand))
    print("rel_error    : %.3e" % worst)


main()

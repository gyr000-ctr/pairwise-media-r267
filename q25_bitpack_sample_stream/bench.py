# -*- coding: utf-8 -*-
"""打印吞吐、加速比与峰值内存。"""
from array import array
import time
import tracemalloc

import cases
from core import unpack_samples
from core.gold import unpack_samples as gold_unpack


def measure(fn, chunks, frames, total, reps=3):
    off = array('q', [0]) * (frames + 4)
    cnt = array('q', [0]) * (frames + 4)
    vals = array('q', [0]) * (total + 8)
    best = 1e9
    n = 0
    for _ in range(reps):
        t0 = time.perf_counter()
        n = fn(chunks, off, cnt, vals)
        dt = time.perf_counter() - t0
        if dt < best:
            best = dt
    return best, n


def main():
    spec = cases.hidden_case()
    chunks, frames, total = spec
    try:
        t_cand, n = measure(unpack_samples, chunks, frames, total)
    except NotImplementedError:
        print("stub: unpack_samples 尚未实现")
        return
    t_gold, _ = measure(gold_unpack, chunks, frames, total)
    off = array('q', [0]) * (frames + 4)
    cnt = array('q', [0]) * (frames + 4)
    vals = array('q', [0]) * (total + 8)
    tracemalloc.start()
    unpack_samples(chunks, off, cnt, vals)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    print("frames       : %d" % n)
    print("bytes        : %d" % sum(len(c) for c in chunks))
    print("samples      : %d" % total)
    print("peak_scratch : %d B" % peak)
    print("candidate    : %.0f frame/s" % (n / t_cand))
    print("reference    : %.0f frame/s" % (n / t_gold))
    print("speedup      : %.2fx" % (t_gold / t_cand))


main()

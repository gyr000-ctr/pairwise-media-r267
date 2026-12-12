# -*- coding: utf-8 -*-
"""行为验收：顺序无关、精度、非法拒绝、八线程一致、内存与吞吐。"""
from array import array
import threading
import time
import tracemalloc

import cases
from core import merge_member_updates
from core.gold import merge_member_updates as gold_merge

MAX_PEAK = 65536
MAX_REL = 1e-12


def compare(updates, dim, init):
    base = array('d', init)
    n1 = gold_merge(updates, base)
    out = array('d', init)
    n2 = merge_member_updates(updates, out)
    assert n1 == n2, "参与归并的轮次数 %d != %d" % (n2, n1)
    worst = 0.0
    for i in range(dim):
        scale = abs(base[i])
        if scale < 1.0:
            scale = 1.0
        e = abs(out[i] - base[i]) / scale
        if e > worst:
            worst = e
    assert worst <= MAX_REL, "相对偏差 %.3e 超过上限" % worst
    return out, worst


def timed(fn, updates, dim, init, reps=2):
    out = array('d', init)
    best = 1e9
    for _ in range(reps):
        out[:] = array('d', init)
        t0 = time.perf_counter()
        fn(updates, out)
        dt = time.perf_counter() - t0
        if dt < best:
            best = dt
    return best


for spec in cases.public_cases():
    compare(spec["updates"], spec["dim"], spec["init"])

updates, dim, init = cases.empty_case()
out, _ = compare(updates, dim, init)
assert list(out) == list(array('d', init)), "空更新集合改动了参数"

updates, dim, init = cases.hidden_case()
base, worst = compare(updates, dim, init)

# 到达顺序无关：逆序再比一次
rev = list(updates)
rev.reverse()
back, _ = compare(rev, dim, init)
assert list(back) == list(base), "逆序到达的结果与正序不一致"

t_gold = timed(gold_merge, updates, dim, init)
t_cand = timed(merge_member_updates, updates, dim, init)
speedup = t_gold / t_cand

probe = array('d', init)
tracemalloc.start()
merge_member_updates(updates, probe)
_, peak = tracemalloc.get_traced_memory()
tracemalloc.stop()
print("peak=%d speedup=%.2f dim=%d updates=%d" % (peak, speedup, dim, len(updates)))

assert peak <= MAX_PEAK, "峰值常驻内存 %d B 超过上限 %d B" % (peak, MAX_PEAK)
assert speedup >= 3.0, "吞吐仅参照的 %.2f 倍" % speedup

for bad in cases.illegal_samples():
    try:
        merge_member_updates(bad["updates"], array('d', init[:bad["dim"]]))
    except Exception:
        pass
    else:
        raise AssertionError("非法更新未被拒绝")

small = cases.public_cases()[1]
compare(small["updates"], small["dim"], small["init"])


def thread_work(spec, sink):
    try:
        out, _ = compare(spec["updates"], spec["dim"], spec["init"])
        sink.append(sum(out))
    except BaseException as exc:
        sink.append(repr(exc))


sink = []
threads = [threading.Thread(target=thread_work, args=(small, sink)) for _ in range(8)]
for t in threads:
    t.start()
for t in threads:
    t.join()
assert len(set(map(str, sink))) == 1 and isinstance(sink[0], float), \
    "八线程归并结果与单线程不一致: %r" % (sink,)
print("OK peak=%d speedup=%.2f dim=%d" % (peak, speedup, dim))

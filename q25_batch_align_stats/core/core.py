# -*- coding: utf-8 -*-
"""批统计归并组件（桩）。

输入是一批接一批的样本：每一批是一个二元组
    (count, payload)
count 为这一批的样本个数（非负整数），payload 为 count 个 float32 小端样本，占 4*count 字节。

同一段样本会被上游按任意粒度重新分批、按任意字节数切块，批的划分方式与顺序不影响归并结果。

调用方预分配 out_stats：out_stats[0] 写全部样本的合计，out_stats[1] 写最小值，
out_stats[2] 写最大值；返回样本总数。样本总数为 0 时三项都写 0。

以下视为非法输入并拒绝，且拒绝之后组件仍可继续使用：批不是二元组、count 为负、
payload 字节数与 count 不符、payload 里出现 NaN 或正负无穷、out_stats 长度不足三项。
"""


def align_batch_stats(chunks, out_stats):
    """把分批到达的样本归并成合计、最小值与最大值。

    chunks    -- [(count, payload)]，分批方式任意
    out_stats -- 预分配的 float64 三元数组
    返回样本总数；输入非法时拒绝。
    """
    raise NotImplementedError

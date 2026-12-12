# -*- coding: utf-8 -*-
"""弹性成员的分片归并组件（桩）。

一次归并的输入是若干条更新，每条更新是
    (round, member, start, step, count, payload)
round 为轮次号（非负整数）、member 为成员号（非负整数）、start 为起始下标（非负整数）、
step 为该成员在下标上的步长（正整数）、count 为本条更新覆盖的样本个数（正整数）、
payload 为 count 个 float32 小端样本，占 4*count 字节。第 k 个样本落在下标
start + k*step 上，必须落在参数空间 [0, dim) 内，dim 等于 out_params 的长度。

归并规则：只取轮次号最大的一轮及其之前两轮参与归并，更旧的轮次整条丢弃；同一轮里同一个
成员号只允许出现一次；同一轮里两个不同成员不允许覆盖同一个下标。参与归并的样本按轮次从新到旧
叠加进 out_params（累加，不覆盖），未参与归并的下标保持原值。结果与到达顺序无关。

返回参与归并的轮次数量。以下视为非法输入并拒绝，且拒绝之后组件仍可继续使用：下标越出参数空间、
同一轮两个成员覆盖同一下标、同一轮同一个成员重复提交、payload 字节数与 count 不符、round /
member / start 为负、step 小于 1、count 小于 1。
"""


def merge_member_updates(updates, out_params):
    """把弹性成员的分片更新归并进调用方预分配的 float64 参数数组。

    updates    -- [(round, member, start, step, count, payload)]，到达顺序任意
    out_params -- 预分配的 float64 数组，长度即参数空间大小；归并结果累加在其上
    返回参与归并的轮次数量；输入非法时拒绝。
    """
    raise NotImplementedError

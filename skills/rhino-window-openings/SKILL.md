---
name: rhino-window-openings
description: 按楼面、窗台、窗顶与既有墙体复核窗洞。
---

# 窗与洞口

## 输入与范围

区分随层高变化、定窗高与原样保留三种规则，核实块镜像和真实洞深。

## 操作

调用 scripts/window_levels.py 的 calculate(rows, sill, head_drop)。每行提供 base 和 upper。relative 以上层楼面减下挂量，fixed-size 用 height，preserve 读取 bottom 和 top。

## 核对与交付

核对每窗底顶、净高、两侧墙垛、过梁及窗下墙。单独检查保留窗是否越过新楼层边界。

在工作副本中执行。记录所用单位、参数来源与未核项。只交付本次授权的内容，公开示例使用虚构数据。

## 配套脚本

- [window_levels.py](scripts/window_levels.py)

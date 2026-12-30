---
name: rhino-window-openings
description: 按楼面、窗台、窗顶与既有墙体复核窗洞。
---

# 窗与洞口

## OOP 工作流 2.0 试行

Window.limits 按楼面取绝对标高，NativeBuilder.window 只平移一次。固定尺寸或保留现状可用 WindowRule.calculate。先检查宿主墙范围，再检查窗与相邻门的交叠。

联用时保留仓库根目录的 archi_core 和 skills，先读根目录 WORKFLOW.md。单独安装时沿用下方流程，缺少接口时标待核。

## 输入与范围

区分随层高变化、定窗高与原样保留三种规则，核实块镜像和真实洞深。

## 操作

调用 scripts/window_levels.py 的 calculate(rows, sill, head_drop)。每行提供 base 和 upper。relative 以上层楼面减下挂量，fixed-size 用 height，preserve 读取 bottom 和 top。

## 核对与交付

核对每窗底顶、净高、两侧墙垛、过梁及窗下墙。单独检查保留窗是否越过新楼层边界。

在工作副本中执行。记录所用单位、参数来源与未核项。只交付本次授权的内容，公开示例使用虚构数据。

## 配套脚本

- [window_levels.py](scripts/window_levels.py)

## 2.0 Beta 3

整库使用时先读根目录 BETA3.md。层高变更按连续标高栈传播，隔离不同建筑；图纸变更按同图框、同构件角色编译。未绑定的复杂楼梯及缺失图框列入复核。应用前锁定修改范围，按增删记录与保留对象签名回读验收。

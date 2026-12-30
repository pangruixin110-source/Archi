---
name: rhino-operation
description: 协调 Rhino 文档、图层、构件任务和交付检查。
---

# Rhino 建模总控

## OOP 工作流 2.0 试行

Beta 2 更新历史模型先读 WORKFLOW.md 的历史模型局部更新章节。用 mixed 模式盘点，再用 patch 按原 GUID 白名单更新副本。新建项目固定命名空间，禁止用全量重建代替旧文件局部更新。

用 Project → Building → Group 收集各层带唯一键的构件。先做 inventory()，按影响范围生成新文件，再用 ModelChecker.compare 检查增删和差量。旧版模型与本轮输出分开。

联用时保留仓库根目录的 archi_core 和 skills，先读根目录 WORKFLOW.md。单独安装时沿用下方流程，缺少接口时标待核。

## 输入与范围

确认目标文档、单位、公差、版本和授权修改范围。保存只读基线，记录可见性、锁定层、视图及已有定义。

## 操作

先校正图纸，再建立骨架和墙洞，最后添加门窗及附属构件。按楼层、构件和来源编号。用 scripts/rhino_geometry.py 在 RhinoCommon 中检查矩形、投影与挤出。批量运行前先试一个典型单元。

## 核对与交付

另存并回读对象、块变换、封闭性和重复几何。对变更区之外的对象比对位置与尺寸。留存顶视、透视和局部检查图，恢复临时显示状态。

在工作副本中执行。记录所用单位、参数来源与未核项。只交付本次授权的内容，公开示例使用虚构数据。

## 配套脚本

- [ceiling_plan.py](scripts/ceiling_plan.py)
- [rhino_geometry.py](scripts/rhino_geometry.py)
- [wall_shells.py](scripts/wall_shells.py)

## 2.0 Beta 3

整库使用时先读根目录 BETA3.md。层高变更按连续标高栈传播，隔离不同建筑；图纸变更按同图框、同构件角色编译。未绑定的复杂楼梯及缺失图框列入复核。应用前锁定修改范围，按增删记录与保留对象签名回读验收。

## 2.0 Beta 4

层高调整先读根目录 BETA4.md。先对齐实际板面与梯段顶点，建立 GUID 依赖图，分开处理上层平移、跨层构件与独立平台。使用 link_native 在副本提交，独立回读后比较踏面、接缝、阻挡及保护范围。推断约束单列，禁止把试验尺寸作为其他项目默认值。

## Beta 5 层高联动

遇到层高调整，按 [Beta 5 流程](../../BETA5.md) 核对候选梯跑、板洞、墙柱接触和固定截面，回读后再报告残差。

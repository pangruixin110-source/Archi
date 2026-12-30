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

## Beta 14 层高联动

仅首层双跑尝试三跑或四跑，其余楼层保持原梯型。扩洞先检查上层保护区。

按 [统一流程](../../BETA14.md) 冻结梯跑和平台，在编译前声明全部变更。用原件副本回读，分别报告局部结果、整体结果与缺测。

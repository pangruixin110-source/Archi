---
name: rhino-cad-review-beta
description: 试验性对照配准后的源图和模型切线，输出缺失与多余线段。
---

# CAD 图模审查

## 输入与范围

统一切面、剖切方向、单位和原点，将线段按构件角色分类。用控制点排除整体错位。

## 操作

输入 source、model 和 tolerance_mm。每条线包含 id、role、points。运行 python scripts/overlay.py input.json report.json overlay.svg，同角色双向做容差带差集。

## 核对与交付

橙色标源图缺失段，紫色标模型多出段。逐处排查门窗符号、投影与遮挡差异。二维重合不能证明上下标高正确。

在工作副本中执行。记录所用单位、参数来源与未核项。只交付本次授权的内容，公开示例使用虚构数据。

## 配套脚本

- [overlay.py](scripts/overlay.py)

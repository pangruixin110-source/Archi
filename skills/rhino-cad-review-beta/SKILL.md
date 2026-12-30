---
name: rhino-cad-review-beta
description: 试验性对照配准后的源图和模型切线，输出缺失与多余线段。
---

# CAD 图模审查

## OOP 工作流 2.0 试行

用 Overlay.compare 按角色对比源线与模型切线。用 ModelChecker.compare 查投影差和 Z 差。不同来源曲线先记录离散精度，不能将面积接近当作图模一致。

联用时保留仓库根目录的 archi_core 和 skills，先读根目录 WORKFLOW.md。单独安装时沿用下方流程，缺少接口时标待核。

## 输入与范围

统一切面、剖切方向、单位和原点，将线段按构件角色分类。用控制点排除整体错位。

## 操作

输入 source、model 和 tolerance_mm。每条线包含 id、role、points。运行 python scripts/overlay.py input.json report.json overlay.svg，同角色双向做容差带差集。

## 核对与交付

橙色标源图缺失段，紫色标模型多出段。逐处排查门窗符号、投影与遮挡差异。二维重合不能证明上下标高正确。

在工作副本中执行。记录所用单位、参数来源与未核项。只交付本次授权的内容，公开示例使用虚构数据。

## 配套脚本

- [overlay.py](scripts/overlay.py)

## 2.0 Beta 3

整库使用时先读根目录 BETA3.md。层高变更按连续标高栈传播，隔离不同建筑；图纸变更按同图框、同构件角色编译。未绑定的复杂楼梯及缺失图框列入复核。应用前锁定修改范围，按增删记录与保留对象签名回读验收。

## 2.0 Beta 4

层高调整先读根目录 BETA4.md。先对齐实际板面与梯段顶点，建立 GUID 依赖图，分开处理上层平移、跨层构件与独立平台。使用 link_native 在副本提交，独立回读后比较踏面、接缝、阻挡及保护范围。推断约束单列，禁止把试验尺寸作为其他项目默认值。

---
name: rhino-cad-preprocess
description: 对齐墙、门、窗区域，保留受保护点并输出逐项改动。
---

# CAD 联合预处理

## OOP 工作流 2.0 试行

CADReader 读取已转换的 LibreDWG Web JSON。登记单位、图框、块路径与保护点。遇不支持的变换停止该项。preprocess 只在阈值明确时使用，保存原轮廓与调整记录。

联用时保留仓库根目录的 archi_core 和 skills，先读根目录 WORKFLOW.md。单独安装时沿用下方流程，缺少接口时标待核。

## 输入与范围

将输入配准为毫米制的 wall、window、door 多边形，保留原图。圆弧另存解析曲线，并保护采样节点。

## 操作

脚本 scripts/preprocess_regions.py 的 preprocess 接收 regions、格网相位 phase 和 protected_points。仅在明确采用其位移、角度、比例三项阈值时使用。先聚合近邻端点，再校正近正交边并联合检查。

## 核对与交付

比对改动前后区域总量、重叠、缝隙和洞口。无法同时满足三项限制时列为人工复核，保留原节点及原因。

在工作副本中执行。记录所用单位、参数来源与未核项。只交付本次授权的内容，公开示例使用虚构数据。

## 配套脚本

- [preprocess_regions.py](scripts/preprocess_regions.py)

## 2.0 Beta 3

整库使用时先读根目录 BETA3.md。层高变更按连续标高栈传播，隔离不同建筑；图纸变更按同图框、同构件角色编译。未绑定的复杂楼梯及缺失图框列入复核。应用前锁定修改范围，按增删记录与保留对象签名回读验收。

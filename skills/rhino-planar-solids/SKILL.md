---
name: rhino-planar-solids
description: 构建直边带孔平面实体与分段壳体，排查接合和裸边。
---

# 平面实体

## 输入与范围

输入闭合且无自交的外环和洞环，统一法向与单位。先将远离原点的轮廓移至局部坐标，并保留逆变换。

## 操作

等截面优先直挤。变截面用 scripts/plan_stages.py 计算分段封盖，在 Rhino 内用 scripts/planar_solids.py 构建。共享边先按全部节点拆分，再接合。

## 核对与交付

检查实体方向、非流形边、期望体积与洞内空柱。失败时定位具体高度带，禁止以扩大容差掩盖错边。

在工作副本中执行。记录所用单位、参数来源与未核项。只交付本次授权的内容，公开示例使用虚构数据。

## 配套脚本

- [plan_stages.py](scripts/plan_stages.py)
- [planar_solids.py](scripts/planar_solids.py)

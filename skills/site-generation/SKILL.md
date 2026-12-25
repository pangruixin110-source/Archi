---
name: site-generation
description: 从边界和地形数据生成米制场地，配准建筑与周围体量。
---

# 场地生成

## 输入与范围

核实坐标系、长度单位、北向、场地零点和高程基准。保留局部原点与变换矩阵，使用分散的控制点验证逆变换。缺失高度标待核。

## 操作

将局部平面写入 JSON，units 取 local_m，features 各含二维 Polygon 或 MultiPolygon 及 properties 中的 name、layer、base、height。用 python scripts/mass.py input.json site.3dm 生成闭合挤出体。保留内环与地形分层。

## 核对与交付

在副本中替换旧校园部分，保留周边。分别回读校园和完整场地，比较控制点及分层轮廓。按 scripts/check.py 的图层约定复核路面、地形和边界，记录最大偏差。

在工作副本中执行。记录所用单位、参数来源与未核项。只交付本次授权的内容，公开示例使用虚构数据。

## 配套脚本

- [check.py](scripts/check.py)
- [mass.py](scripts/mass.py)

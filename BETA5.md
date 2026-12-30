# Rhino 2.0.0 Beta 5 ｜ 层高变更复核

沿用 [Beta 4](BETA4.md) 的依赖图与 GUID 替换流程。用毫米制副本，先核对基准层、联动范围和不可移动对象。真实项目的候选梯跑、平台、构件对应与洞边界由项目适配脚本提供。禁止在候选不足时强制缩放。

1. 用 archi_core.coordination.propose 在候选布局中调用 choose_rises 分配级数。明确传入最大级高、最小踏宽。无解时停止并补充候选。
2. 用 cut_plan 从楼板平面扣除净空不足的梯段、平台区域及穿板柱轮廓，复核薄片与边界。平面运算需要 Shapely。
3. 用 wall_stop 校正墙顶。用 RhinoCommon 对圆柱做精确差集，保留柱连续性。回读实体，重测截面及朝上射线，用 clearance_report 检查漏测梯核和低值。
4. 在 Rhino Python 3 中用 archi_core.fabricate 的 flight、pad、unified、deck 和 rounded_rail 重建梯段、平台、板与固定截面扶手。检查闭合性、端截面、平台厚度及 GUID。竖向端厚与斜板法向厚度需分开验证。

本包提供函数与技能路由。学府三小项目参数、执行脚本及实测数据随独立证据包提供。新开洞的结构、临边防护、交通流线及项目适用标准需另行审核。

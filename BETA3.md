# Rhino 2.0 Beta 3 使用说明

Python 3.12 安装 requirements.txt。运行 python verify.py、python smoke.py、python -m unittest discover -s tests。RhinoCommon 模块只在 Rhino Python 3 内调用。保留整个包。项目脚本与真实数据单独管理。

## 连续楼层联动

dependencies.propagate(levels, target, height, members, spans, max_rise) 接收自下而上连续的 Storey 列表、目标层键、新层高及按楼层索引的构件。返回新楼层和不可变构件副本。窗台跟本层、窗顶跟上层、门高固定、板跟本层；跨层柱用 spans[(楼层,柱键)] 指定末层。完整直跑楼梯保持踏步数和各级比例，扶手跟随。不同栋、独立标高栈分别处理。max_rise 由项目给定，未给定时不判规范。member_schedule 只对已绑定历史柱和楼梯生成 GUID 变更表，review 需人工补约束。复杂曲梯、半层、未绑定构件不自动改实体。

retarget_plan 接收分层墙体计划，重算绝对标高、局部高度带、封盖、体积。只适用固定门高、相对窗台与上层梁底的项目。变更后发生高度带倒序或未绑定标高即停止。柱、楼梯排程与墙体计划须由项目写入器落实。

## 图纸与构件差异

运行 python -m archi_core.batch manifest.json result.json。结果路径须不存在。清单示例见 manifest.example.json。cad、plans 可单独使用，stress 为可选压力测试。路径相对清单。图框文件为对象数组，每项含 role、floor、origin 和 max，后两者为毫米 XY 坐标。按包围框中心归框，按原点平移，须提前核验方向和比例。DXF 须为毫米；递归展开 INSERT 并按弦高离散，忽略方向，保留重复数量。缺失图框、非曲线及无法归框项须复核。原始线段差异不可直接用于删模。

plans 文件按层键存储 z、height、wall_top、window_sill、window_head、window_axes、doors、components。轴线为两个 XY 端点。每组墙含 index、origin 三维平移、component.levels 和 component.caps；高度带含 z0、z1、polygons，封盖含 z、polygons。多边形为 outer 和 holes 点列。详见 tests/test_beta3.py。图纸到语义墙域的转换需项目适配器，不能凭原始线条猜测设计意图。

revision.plan_update 比较同楼层高度带的全局轮廓、轴线及标高，输出保留、移除、新建和开口差量。轴线端点为量化网格整数，乘 axis_grid_mm 还原。dispatch 调用适配器 build_wall(floor,row,plan) 构建变化墙组，再调用 commit(changes,build,after) 一次处理删除、写入、门窗配合和保护校验。相同输入不提交。仅有标注变化不能触发几何删除。项目必须提供合适的转换和提交实现。示例容差仅供测试。

## 全档回归

Rhino Python 调用 regression.benchmark(paths,reference,candidate)，paths 为名称至路径的映射，另两个参数为名称。类别按图层、楼层、角色和几何类型分组。比较图块定义名与变换矩阵、其他几何 CRC，保留重复计数。verify_delta 校验写入清单和许可图层。CRC 差异必须另查形状，CRC 一致也不能替代几何验收。回读后还需核对属性、共享定义、图层、洞口与图纸。单体同类替换继续用 patch3dm.patch。时间按实际阶段分别记录，未接入模型调用计量。

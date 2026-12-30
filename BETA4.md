# 2.0.0 Beta 4｜实体联动

保留整库。离线环境执行 python -m unittest discover -s tests，Rhino 9 Python 3 只需加载 archi_core.link_native 与 archi_core.linkage 中的原生接口。项目层名、图纸、墙域与设计约束由独立项目适配器提供。

1. 以只读 File3dm 提取 GUID 字符串到记录的映射。每条包含 l 图层全路径、u 用户字典、b 两个三维边界角、definition 定义成员标志。图块须递归乘实例矩阵。楼梯另取 steps 真实顶点 Z 集。stack_from_slabs 按楼板实测顶面提取连续基准，同层分离时先拆分运动场或独立平台。stair_constraints 按梯核聚合各跑，逐级对照顶点，禁止拿级数标签直接判通过。
2. 为每栋建立有序楼层标高字典。compile_graph(records, stacks, target, upper, delta, bindings) 生成父节点、顺序和受影响工作集。每个绑定含 stack、floor、mode、reason；可附 assembly 组名、depends 父 GUID。shift 跟随所属层；span 在 anchors 两个原标高之间重算竖向比例；part 随底边移动、保持厚度；metadata 只改属性；rebuild 由适配器重建。定义成员和未绑定对象保持。拒绝环、未知节点、倒置、重名和歧义。不同楼层命名体系分开调用。
3. 通过 dependencies.retarget_plan 更新墙域高度带，调用项目墙体生成器。match_bays 按平面边界候选匹配，重复候选需补充关联信息。原门洞、不同窗台、分层墙不能用整墙等比缩放。扶手与踏步使用不同锚点。span 会改变竖向断面与厚度；设计要求固定截面或重分级时须另建精确扫掠和踏步。
4. Rhino Python 3 调用 link_native.apply_graph(source, destination, graph, replacements, update)。replacements 仅含 rebuild 对应 GUID 与 RhinoCommon 几何。回调 update(attributes, job, delta) 维护项目标签。默认 update_levels 仅处理已列出的字段。沿用 patch3dm 一对一、同图层同类型、临时写入与独立回读保护。目标路径必须新建。禁止覆盖原件。
5. 用 RhinoDoc.OpenHeadless 复开副本。check_motion 校验变更前后实测边界，rebuild 默认底不动、顶随层；section_contacts 以实切闭环核对板柱和墙板。另核查实体有效性、梯级顶面、洞口穿透、踏面上方遮挡、图块原型、外立面连接以及保护对象。碰撞与净空应按实际用途复核；抽样无法代替全场景干涉检查。

项目回放资料独立交付。仅用通用包不能自动确定无标注立面的附着关系、楼梯特殊用途或跨专业设计规则。示例与反例见 tests/test_beta4.py。

# Rhino 建模与审查工作流 2.0 · 试行

## 快速验证

在仓库根目录、独立 Python 3.12 环境中运行。完整保留目录结构。项目资料和模型存放在仓库之外。

```sh
python -m pip install -r requirements.txt
python verify.py
python smoke.py
python -m unittest discover -s tests -v
python -m archi_core.example demo-v1
```

最后一步生成 before.3dm、after.3dm 和 comparison.json，目录已存在时停止。示例直墙窗台抬高 200 mm，预期墙体材料增量为 0.072 m³。分段键用于同拓扑对照，切分顺序变化时应按源构件汇总并重核映射。

## 一次修改的输入与输出

1. 锁定版本。记录源图、旧模型、当版指令、哈希、单位、图层和允许修改的对象。区分改前参考模型与同图已交付模型。只从前者继承未变对象，后者用于独立对比。
2. 解析来源字典。项目规则先做数据递归，按项目、栋、层、构件定位适用值，区分硬限制与允许调整量。保留规范、任务书、设计和偏好各自来源。米制数据进入本内核前只转换一次。archi_core 只接受已解析参数，未自动装载项目私有字典。
3. 预处理。原图先查单位、图框、块和控制点。CADReader 接收 libredwg-web 0.9.12 的 JSON 子集，不直接读 DWG。仅支持 XY 轻量多段线与纯平移单插入块。非零凸度按弦高离散。记录未采用图元、解析警告、隐式闭合及误差。门窗墙联合校正与楼板独立提取分别处理。
4. 组装对象。Project → Building → Group → 构件。Storey 持有绝对标高，Group 可代表层或子组。构件按稳定键关联。按空间依赖递归生成投影，调整只对允许字段另存差量，重验依赖构件。原有方案排布算法仍由 architecture-core 负责。禁止从成果反求未知设计参数。
5. 两条路径。离线 ModelBuilder 输出竖向直线轮廓挤出体，校验新文件键、轮廓、洞数和上下标高。变截面先传递 JSON 计划，在 Rhino Python 内使用 NativeBuilder，沿用 RhinoCommon 核心并检查空柱、封口、方向和体积。已带绝对 Z 的计划不可再加楼层标高。
6. 校核。ModelChecker.compare 输入为同键的 Prism 字典，报告增删、投影面积差、对称差面积、内环数差、离散边界距离和上下标高差。任意旧 Brep 需先按项目定义提取闭环，禁止只比较包围盒。Overlay 对齐 CAD 与切线。按源图精度和项目容差复核，不设置默认合格阈值。
7. 交付。记录保护范围、对象数量、未比对项、运行环境与失败。离线写入、Rhino 重新打开和浏览器漫游分开签认。原件不覆盖，文件路径、校名、身份和模型不得混入公开代码包。

## 接口边界

见 archi_core/example.py 和 tests/test_objects.py。墙体支持局部直墙矩形洞，Door 表示洞而非门扇。Stair 仅含直跑实心台阶，Railing 输出单侧控制线。Ceiling 输出条带计划。DormUnit 处理镜像和平移。原生曲梯、门扇、扶手实体和特殊节点仍按专项技能处理。没有原生环境时不得标记为实机通过。

## 2.0.0 Beta 2 · 历史模型局部更新

- 离线 ModelBuilder.read(path) 在检测到非挤出对象时返回 MixedModel。按 by_id[str(guid)] 访问原始对象，document 保有图层与图块定义。历史文件建议显式用 mode="mixed"，尤其是全挤出但重名、匿名、斜向或非折线轮廓的文件。mode="prisms" 强制执行旧版严格检查。ModelChecker.compare 只接受 Prism 字典。
- 新文件用 ModelBuilder(namespace="项目唯一编号").write(parts, path)。同一命名空间与完整构件键派生同一 UUIDv5。变换项目时更换命名空间。切分拓扑变化时须先复核键映射。旧模型更新不可重新派发 ID。
- 在 Rhino Python 3 中使用下列接口。传入独立目标路径和明确的 GUID 字符串白名单。edit 只收到目标几何与属性副本，原文件不覆盖。禁止直接编辑共享图块定义。由调用方验证几何语义、闭合、净空、单位和关联数据。

```python
from archi_core.patch3dm import patch

def edit(work):
    geometry, attributes = work[target_guid]
    work[target_guid] = (replacement, attributes)

result = patch(source, destination, [target_guid], edit)
```

只支持毫米、同类型同图层的一对一替换，输出 Rhino 8 格式。临时文件回读后比对全部对象 ID、几何 CRC、部分属性、图层路径和图块成员关系。目标目录需支持硬链接。文件内表顺序、扩展插件数据和所有材质细节不在保真承诺内。发生校验错误时不发布目标。不要在不可信的回调中执行外部代码。

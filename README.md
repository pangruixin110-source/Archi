# Archi · Rhino 2.0.0 Beta 15 RC2

> **最新测试版 · Rhino 2.0.0 Beta 15 RC2**
> [下载安装包](https://github.com/pangruixin110-source/Archi/releases/download/archi-v2.0.0-beta.15.rc.2/Archi-Rhino-2.0.0-beta.15.rc.2.zip) · [安装与校验](https://github.com/pangruixin110-source/Archi/releases/tag/archi-v2.0.0-beta.15.rc.2) · [更新日志](https://github.com/pangruixin110-source/Archi/blob/archi-v2.0.0-beta.15.rc.2/CHANGELOG.md)
>
> 包含 18 个技能，覆盖建筑方案、Rhino 构件建模和图模复核。请下载上方 ZIP，完整解压后进入 Archi 目录。使用共享对象库时请保留根目录和技能之间的相对路径。

### 从 CAD 到 Rhino 的建模案例

[![小学建筑模型轴测图，包含教学楼、运动场和宿舍](https://raw.githubusercontent.com/pangruixin110-source/Rhino-Skills/main/tour/campus.jpg)](https://github.com/pangruixin110-source/Rhino-Skills)

[查看图纸、模型与建模过程](https://github.com/pangruixin110-source/Rhino-Skills) · [下载离线漫游](https://raw.githubusercontent.com/pangruixin110-source/Rhino-Skills/main/tour/campus.html)

该案例展示既有项目的建模过程。RC2 已做离线测试，尚未在 Rhino 8 桌面端重建该项目。

[Beta 15 全梯等高筛查](BETA15.md)

[Beta 14 首层平台净空](BETA14.md)

[Beta 13 首层双跑转换与受限扩洞](BETA13.md)

[Beta 12 梯间组合搜索](BETA12.md)

[Beta 11 通行与专项复核](BETA11.md)

[Beta 10 构件与依赖图](BETA10.md)

[Beta 9 公差与专项验证](BETA9.md)

[Beta 8 通行与节点联动](BETA8.md)

[Beta 7 梯间重构与结构接口](BETA7.md)

[Beta 6 空间求解与回读](BETA6.md)

[Beta 5 层高联动与复核](BETA5.md)


[Beta 4 实体联动](BETA4.md)

[Beta 3 使用说明](BETA3.md) · [批处理清单](manifest.example.json)
建筑方案、Rhino 构件和图模审查的通用技能集。共 18 个技能，另附 [递归排布核心](architecture-core/README.md)。示例完全虚构，所有尺寸与检查阈值只适用于相应示例或明确选择的算法。

## 使用

[Rhino 对象建模流程 2.0 试行](WORKFLOW.md) 覆盖 14 个建模与审查技能。保留整库后可运行 `python -m archi_core.example demo-v1`。

将所需的 skills 子目录复制到支持 SKILL.md 的工具中。保留目录结构，按条目说明选择可选脚本。使用 Python 3.12 安装 requirements.txt 中的依赖，执行 python smoke.py。依赖 RhinoCommon 的脚本需要 Rhino 的 Python 3 环境。漫游模板另需 Node.js。

> **CAD 建模建议**　使用 CAD 图纸建模前，建议将楼板轮廓线、墙体、门、窗、疏散楼梯、景观台阶、运动场地等分别放在命名清晰的图层中，宿舍标准层等重复单元可单独编组，方便批量建模和后续修改。

本仓库只提供通用方法。模型、图纸、地理坐标、项目字典、内部连接配置与交付记录由使用者在仓库外管理。

## 建筑方案设计

- [校园场地分析](skills/campus-site-analysis/SKILL.md)　比较校园边界、出入口、运动场与可建面域，识别退界和流线冲突。

- [场地生成](skills/site-generation/SKILL.md)　从边界和地形数据生成米制场地，配准建筑与周围体量。

- [功能与体量](skills/program-to-massing/SKILL.md)　按独立约束字典拆分功能，回溯试排房间，输出 Rhino 体量与面积核对表。

- [方案图册](skills/architecture-layout/SKILL.md)　制作逐层轴网平面、局部对照、功能面积表与场地轴测，核对模型和图面。

## Rhino 建筑构件

- [吊顶](skills/rhino-ceilings/SKILL.md)　按外边界、内洞和方向计算吊顶条带及收边。

- [柱](skills/rhino-columns/SKILL.md)　从柱截面及标高生成直柱或跨层柱，处理局部层高变化。

- [门](skills/rhino-doors/SKILL.md)　从墙洞、门表和开启线生成门框门扇，复核开向及净空。

- [楼板](skills/rhino-floor-slabs/SKILL.md)　生成分区楼板并处理板洞、降板、升板和楼梯连接。

- [梯段栏杆](skills/rhino-stair-railings/SKILL.md)　沿梯段、平台及景观台阶定位扶手、竖杆与转折。

- [楼梯](skills/rhino-stairs/SKILL.md)　按楼层与平台标高构造室内梯、短梯或景观台阶。

- [墙体](skills/rhino-walls/SKILL.md)　从校正后平面区域建立墙实体，分段处理门窗洞口和补墙。

- [窗与洞口](skills/rhino-window-openings/SKILL.md)　按楼面、窗台、窗顶与既有墙体复核窗洞。

## Rhino 建模与图纸审查

- [Rhino 建模总控](skills/rhino-operation/SKILL.md)　协调 Rhino 文档、图层、构件任务和交付检查。

- [平面实体](skills/rhino-planar-solids/SKILL.md)　构建直边带孔平面实体与分段壳体，排查接合和裸边。

- [CAD 联合预处理](skills/rhino-cad-preprocess/SKILL.md)　对齐墙、门、窗区域，保留受保护点并输出逐项改动。

- [CAD 图模审查](skills/rhino-cad-review-beta/SKILL.md)　试验性对照配准后的源图和模型切线，输出缺失与多余线段。

- [宿舍建模](skills/rhino-dormitory-modeling/SKILL.md)　管理标准单元、镜像房间、双面走道、端部例外与架空层。

- [校园漫游](skills/rhino-campus-tour/SKILL.md)　把 Rhino 模型转成支持鸟瞰、揭顶与步行的离线 Three.js 展示。

## Git 版本与单项恢复

[技能清单](skills.txt) · [更新日志](CHANGELOG.md)

在 `skills/` 中原位修改。每个技能使用固定路径，新增或迁移时同步更新根目录 skills.txt 和索引。日常改动用独立提交记录，先运行 `python3 verify.py` 并检查差异，重大更新记入日志并创建带注释的版本标签。首个仓库基线为 `archi-v1.0.0`，各技能保留自己的版本号。后续发布不新增带日期的源码目录或压缩包。

先提取历史版本到独立文件，核对依赖、配置和差异后再恢复需要的文件。示例从仓库根目录运行，输出路径请选未使用的文件名。

~~~sh
git fetch origin --tags
git log -- "skills/rhino-walls"
git archive --format=zip -o ../rhino-walls-baseline.zip "archi-v1.0.0:skills/rhino-walls"
~~~

仅恢复单个文件时，先确认工作区干净。在新分支执行以下命令，审阅差异、验证后提交，避免回退整个仓库。

~~~sh
git switch -c restore-rhino-walls
git restore --source=archi-v1.0.0 -- "skills/rhino-walls/SKILL.md"
git diff -- "skills/rhino-walls/SKILL.md"
python3 verify.py
~~~

共享脚本与同目录子技能可能相互依赖，恢复时同步核查。验证脚本检查入口及 Python 语法，具体功能另按技能测试。

## 许可证

本项目采用 [MIT 许可证](LICENSE)。分发副本或实质性部分时，请保留版权及许可声明。第三方依赖遵循各自的许可证。

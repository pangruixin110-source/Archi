# Beta 10 层高联动

保留 model.Stair 和 Railing 的直跑接口。多跑使用 archi_core.assembly，输入为毫米。项目模型、GUID、标高栈、墙体预制件及验收样本清单由独立适配器提供。通用包不附私有项目。

1. 盘点原件及图框并锁定源文件摘要。按板面标高建立独立栈。先拟合净空、梯宽、洞口和平台，再用 Stair.resolve(profile, base, height, **settings) 冻结梯段。profile 包含 legs 和 landings。用同一对象生成 payload、rails 和 rules。轴距估值与实体净宽分别记录。
2. 将平移、跨层、镜像、平台、重建及元数据请求一次交给 Change.compile。指定 anchor_shifts 时，两端位移用层高增量的倍数表示。图编译后禁止增加任务。link_native.apply_graph 只提交白名单副本。
3. 重新打开成品，比较 GUID、图层、块定义、未变签名、板洞、墙柱切片、踏步、扶手端距、接缝、净空、通行体、上下层衔接及支承。Evidence.coverage 对照独立清单，按下端、上端三切片、楼层和探点检查完整性。缺测停止。Assessment.result 分开输出局部、整体和未知项。
4. 试验前固定公差、候选范围、必要样本与回退条件。结构、消防、人数和开门条件需独立证据。不得把试验尺寸或分析假设外推到其他项目。历史说明见 BETA3.md 至 BETA9.md。

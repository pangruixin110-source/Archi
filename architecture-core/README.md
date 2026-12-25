# 递归排布核心 1.3

在此目录运行 python -m unittest test_core。使用 from architecture import Architecture as A 导入。

1. 用 A.resolve(tree, *keys) 按键查询独立字典。调用者先筛选适用版本、条件和口径。不要用净使用面积冒充投影面积。
2. 用 A.arrange(tree, region, specs) 先合并同口径的投影限制，再按排回溯。规格和可变标志见 test_core.py。返回几何、剩余面、变化与搜索统计。硬冲突和预算用尽分别处理。
3. 人工改模使用 A.inspect(path, levels) 回读米制几何。levels 为楼层编号到楼面标高的映射。可用 level_map 按楼栋区分，辅助线返回空映射。用 A.diff 和 A.protect 比较对象和授权范围，另以精确轮廓核验局部变化。对象采样无法证明曲面相同。
4. A.booklet 核对 PDF 版本和轴号。A.record 在本地新建校核记录。路径、模型标识和收件信息可能敏感，请勿把运行记录提交到公开仓库。

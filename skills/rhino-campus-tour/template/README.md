# 本地离线漫游

在 Rhino 的 Python 3 环境为 export_mesh.py 提供 SOURCE、OUTPUT 和 CONFIG。SOURCE 是已清理的毫米制 3dm 副本，OUTPUT 指向模板目录的新文件 campus.bin。不要导入私有标注和嵌套块。所有图层号与视点都需自行配置。

以下为虚构场景。origin 是平面偏移量。target、pin、start、look 和 bounds 为源坐标系毫米值。bounds 两点转换到网页坐标后按最小、最大值排列。span_m 使用米。

```python
CONFIG = dict(origin=[0,0], floors=[0], walls=[1], upper=[2],
              target=[0,0,1500], pin=[0,0,3100], start=[0,2500,1600],
              look=[0,0,1600], span_m=12,
              bounds=[[-6000,6000,0],[6000,-6000,5000]])
```

在模板副本安装 package.json 的依赖，运行 npm run build。用支持 WebGL 2 和 DecompressionStream 的浏览器打开 tour.html。修改输入后请在新目录重新构建。

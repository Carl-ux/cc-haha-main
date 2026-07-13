# NX PRT 曲线几何导出说明

这份说明用于把维达 `J26003.prt` 补成“纯 skill 在 FreeCAD 中重建”所需的数据。

## 现在为什么缺 sketch / curve 几何

当前 `<nx-export-dir>/J26003_model_history.json` 已经有 feature tree、operation 顺序、参数、依赖和 profile 引用，例如 `tag:38926` 是 `Line`，`tag:76643` 是 `Arc`。

但这些只是 NX 对象引用，不是几何本体。真正能让 FreeCAD 画出草图的内容应该是：

- `Line`: start point、end point。
- `Arc/Circle`: center、radius、start/end angle、所在平面或法向。
- `Spline`: degree、poles、knots、weights，或者可接受的采样点。
- 每个 section/sketch 的曲线成员顺序和闭合关系。
- revolve axis、extrude direction、sketch plane / local coordinate system。

之前的导出更像“操作日志 + 引用表”，没有继续对这些 curve object 调 `StartPoint`、`EndPoint`、`CenterPoint`、`Radius` 或 NX UF curve query。所以 planner 知道“下一步是 revolve/extrude”，却不知道具体该在 FreeCAD 里画哪条线、哪段圆弧。

STEP/STP 也不能替代这一步。STEP 给的是最终 B-Rep 面、边、壳、实体，适合做最终参考、拓扑校验和 fallback；它通常不保留 NX 原生 feature sketch 的可编辑构造历史。因此仅导入 STEP 不是纯 skill 重建。

## 需要从 PRT 导出的文件

第一步可以在 Siemens NX 中运行项目内的 NXOpen journal：

```text
<phyclaw-root>/tools/nx_export/export_prt_curve_geometry.py
```

建议输出文件名：

```text
J26003_curve_geometry.json
```

建议最终放回当前数据目录：

```text
<nx-export-dir>/J26003_curve_geometry.json
```

## 在 NX 中运行

方式一：先打开 `J26003.prt`，再从 NX 的 NXOpen / Journal 执行入口运行脚本，传入：

```text
--out D:\CAD\code\nx_batch_export\prt_files\J26003_curve_geometry.json
```

方式二：不预先打开零件，直接传入 PRT：

```text
--prt D:\CAD\code\nx_batch_export\prt_files\J26003.prt --out D:\CAD\code\nx_batch_export\prt_files\J26003_curve_geometry.json
```

这个脚本必须在 NX 自带的 NXOpen Python 环境里运行；普通 macOS/Linux/Windows Python 不能直接读取 `.prt` 的内部 feature 和 curve 对象。

## 导出 JSON 会包含什么

顶层结构大致如下：

```json
{
  "schema_version": "1.0",
  "export_schema": "nx_prt_curve_geometry_export",
  "source_part": {
    "full_path": "D:\\CAD\\code\\nx_batch_export\\prt_files\\J26003.prt"
  },
  "curves_by_tag": {
    "38926": {
      "ref": {"tag": 38926, "type": "Line"},
      "geometry": {
        "start_point": {"x": 0.0, "y": 0.0, "z": 0.0},
        "end_point": {"x": 1.0, "y": 0.0, "z": 0.0}
      }
    }
  },
  "sketches": [],
  "feature_profiles": []
}
```

`feature_profiles` 是后续最关键的连接层：它把某个 NX feature 的 section/profile 曲线成员映射回 `curves_by_tag`，这样 converter 才能把 `op_f0001_REVOLVED_0` 这种 operation 解析成“先画这些线/弧，再旋转”的 FreeCAD skill 参数。

## 放回项目后的转换

把 `J26003_curve_geometry.json` 放到：

```text
<nx-export-dir>/
```

然后重新运行：

```bash
python engine/convert_nx_history_to_freecad_dataset.py <nx-export-dir>
```

converter 会把 `*_curve_geometry.json` 作为 profile geometry asset 纳入数据集。到这一步，数据层就具备了让 resolver 生成真实 FreeCAD sketch/extrude/revolve skill 参数的输入。

## 对“纯 skill 生成”的判断

当前已经支持：

- 强关联 planner：按 `op_key` 学习 `op_f0001_REVOLVED_0 -> skill_freecad_revolve_profile` 这类精确步骤。
- 弱化 planner：按 `revolve/extrude/subtract/chamfer/...` 这些 operation family 学习阶段式策略。
- STEP 参考：用于最终几何对照和 B-Rep fallback。

当前还不等于完整纯 skill 几何重建，因为缺 profile curve geometry。拿到 PRT 导出的 `J26003_curve_geometry.json` 后，下一步才是把 replay skill 从“记录节点”升级为“根据曲线几何实际创建 Sketch/Wire/Face，再 extrude/revolve/cut”的执行 skill。

## 最低验收标准

导出的 `J26003_curve_geometry.json` 至少应满足：

- `summary.curve_count > 0`。
- `feature_profiles_with_curves` 覆盖主要 `revolve` 和 `extrude` feature。
- `curves_by_tag` 里主要 `Line` 有端点，主要 `Arc` 有圆心/半径/角度或 UF query 结果。
- `warnings` 可以存在，但不应该所有 curve 都只有 ref 而没有几何。

如果导出后 `feature_profiles_with_curves = 0`，通常说明 NXOpen builder 的 section 没取出来，需要针对当前 NX 版本补充 section API 读取路径。

## 第二步：完整 rebuild package 导出

`J26003_curve_geometry.json` 已经能补上 line/arc 的点、圆心和半径，但它仍然不足以完全还原这次看到的 J26003：FreeCAD 侧还缺 section 的 loop/region 顺序、revolve axis 的方向、extrude/cut 的选择对象、布尔 target/tool body、以及 chamfer/blend/hole 依赖的边面拓扑。

因此现在新增一个更完整的 NXOpen journal：

```text
<phyclaw-root>/tools/nx_export/export_prt_rebuild_package.py
```

建议输出文件名：

```text
J26003_rebuild_package.json
```

在 NX 中打开 `J26003.prt` 后运行：

```text
--out D:\CAD\code\nx_batch_export\prt_files\J26003_rebuild_package.json
```

或者不预先打开零件，直接传入 PRT：

```text
--prt D:\CAD\code\nx_batch_export\prt_files\J26003.prt --out D:\CAD\code\nx_batch_export\prt_files\J26003_rebuild_package.json
```

如果导出的 JSON 太大，可以先限制 body 拓扑数量：

```text
--prt D:\CAD\code\nx_batch_export\prt_files\J26003.prt --out D:\CAD\code\nx_batch_export\prt_files\J26003_rebuild_package.json --max-faces-per-body 800 --max-edges-per-body 1600
```

把导出的文件放回：

```text
<nx-export-dir>/J26003_rebuild_package.json
```

再重新运行：

```bash
python engine/convert_nx_history_to_freecad_dataset.py <nx-export-dir>
```

converter 会自动识别 `*_rebuild_package.json`，并在 replay/template/workflow 中记录为 `rebuild_package_export`。后续 FreeCAD resolver 应优先消费这个 rebuild package 里的 section loop、axis/direction、collector selection、body/face/edge topology，再退回 curve geometry 和 STEP reference。

新的 rebuild package 顶层大致包含：

```json
{
  "export_schema": "nx_prt_rebuild_package",
  "curves_by_tag": {},
  "sketches": [],
  "features": [
    {
      "feature": {"feature_type": "EXTRUDE"},
      "sections": [],
      "axes_directions": {},
      "collectors": {},
      "selection_refs": {},
      "builder_introspection": {}
    }
  ],
  "bodies": []
}
```

验收时重点看：

- `summary.features_with_sections` 是否覆盖主要 `REVOLVED` 和 `EXTRUDE`。
- `features[].sections[].inferred_loop_components.components[].closed` 是否有闭合 loop。
- `summary.features_with_axes_or_directions` 是否覆盖 revolve/extrude/cylinder。
- `summary.features_with_collectors` 和 `bodies[].faces/edges` 是否给 cut/chamfer/blend/hole 提供了选择拓扑。
- `warnings` 可以存在，但不应所有 builder 都打不开。

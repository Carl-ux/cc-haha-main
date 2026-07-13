# J26003 参数化 Skill 与旧版 Planner-Model-Skills 流程

## 当前入口

- 参数化 FreeCAD skill: `skills/NX/skill_build_j26003_approximation.py`
- 旧版 policy resolver: `engine/j26003_tool_policy.py`
- 训练样例目录: `data/training/j26003_policy_variants`
- 直接 workflow: `data/training/nx_freecad/j26003_approximate_completion_workflow.json`

## 已参数化结构

| 参数族 | 代表参数 | 用途 |
|---|---|---|
| 主体尺寸 | `block_length`, `block_depth`, `block_height`, `block_bottom_z` | 控制主模具块尺寸和位置 |
| 正面小孔 | `front_small_hole_count`, `front_small_hole_rows`, `front_small_hole_radius`, `front_small_hole_pitch` | 控制正面小孔阵列 |
| 正面大孔/沉孔 | `front_large_hole_count`, `front_large_hole_radius`, `front_large_counterbore_radius`, `front_large_holes_json` | 控制大孔数量、半径和自定义位置 |
| 侧孔 | `side_hole_count_per_side`, `side_hole_radius`, `side_hole_z_offsets`, `side_hole_sides_json` | 控制左右侧孔 |
| 顶面贴面 | `top_plate_rows`, `top_plate_cols`, `top_plate_screw_rows`, `top_plate_screw_cols` | 控制顶面贴面和螺钉孔 |
| 底面结构 | `bottom_panel_rows`, `bottom_panel_cols`, `bottom_long_rail_count` | 控制底部面板和滑槽 |
| 下方模芯 | `core_scale`, `core_axis_z`, `core_origin_x`, `spline_rib_count` | 控制模芯比例、位置和花键肋数量 |
| 开关项 | `front_window_enabled`, `right_slot_enabled`, `core_enabled`, `guide_lines_enabled` | 控制局部结构是否生成 |

## 直接生成

```bash
cd <phyclaw-root>
python scripts/skill_build_j26003_approximation.py \
  --doc-name J26003_Param_Test \
  --name-prefix J26003Param \
  --clear-document true \
  --front-small-hole-count 3 \
  --top-plate-cols 3 \
  --side-hole-count-per-side 1 \
  --core-scale 0.85 \
  --screenshot-path <output-dir>/j26003_param_test_view.png \
  --fcstd-path <output-dir>/J26003_Param_Test.FCStd
```

## 导出 J26003 SFT 记录

```bash
cd <phyclaw-root>
python engine/export_cad_tool_policy_dataset.py \
  --input data/training/j26003_policy_variants \
  --task-types j26003 \
  --output outputs/j26003_policy_sft.jsonl
```

## 训练旧版 planner model

```bash
cd <phyclaw-root>
python train_cad_tool_policy_sft.py \
  --dataset outputs/j26003_policy_sft.jsonl \
  --output-dir outputs/j26003_tool_policy_sft \
  --epochs 3 \
  --batch-size 2
```

## 推理并执行

Oracle 参数解析执行，不加载模型：

```bash
cd <phyclaw-root>
python infer_cad_tool_policy.py \
  --task-type j26003 \
  --task "请重建维达 J26003，把正面小孔数量改为3个每排，顶面贴面改成2x3，侧孔每侧1个，模芯缩放0.85" \
  --execution-policy oracle \
  --skip-model
```

加载训练后的模型：

```bash
cd <phyclaw-root>
python infer_cad_tool_policy.py \
  --task-type j26003 \
  --task "请重建维达 J26003，把正面小孔数量改为3个每排" \
  --load-trainable-state outputs/j26003_tool_policy_sft/trainable_state.pt \
  --execution-policy oracle_on_mismatch
```

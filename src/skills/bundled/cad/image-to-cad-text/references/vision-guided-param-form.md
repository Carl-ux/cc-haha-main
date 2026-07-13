# 视觉引导的参数化 CAD 表单落地方案

## 1. 结论

这是一个比较合理、也更适合第一阶段落地的思路：

```text
用户上传图片
  -> 视觉模型识别类型和可见结构
  -> 系统匹配模板和参数解算器
  -> 前端展示必要参数表单
  -> 用户填写或确认默认值
  -> resolver 补全工程参数
  -> skill planner 生成 CAD 操作
  -> FreeCAD 执行
```

它比“图片直接生成 CAD”更稳，因为图片通常不能唯一确定真实毫米尺寸。系统应该让图像负责结构，让用户或模板负责尺寸，让参数解算器负责工程补全。

可以把这个产品形态叫做：

```text
视觉引导的参数化 CAD 表单
Vision-guided Parametric CAD Form
```

## 2. 为什么合理

CAD 建模和普通图像生成不一样。图片里能看见结构，但很多工程参数不可见。

例如用户上传一张四格餐盒图片：

- 可以看出它是餐盒模具。
- 可以看出是圆角矩形。
- 可以看出是 `2x2` 四格。
- 可以看出有分隔筋和外沿。

但如果图片没有尺寸标注，不能可靠知道：

- 长度是不是 `245mm`。
- 宽度是不是 `180mm`。
- 高度是不是 `45mm`。
- 壁厚是不是 `10mm`。
- 圆角是不是 `18mm`。

所以直接做：

```text
image -> full CAD params -> skill_plan
```

风险很高。更合理的是：

```text
image -> type + visible structure
user/template -> absolute dimensions
resolver -> complete CAD params
```

这也更符合工程软件的交互习惯：CAD 用户通常愿意确认关键尺寸。

## 3. 推荐产品流程

### 3.1 上传图片

用户上传图片：

```json
{
  "image_path": "uploads/lunchbox_2x2.png"
}
```

前端只需要显示上传预览，并提示：

```text
正在识别模型类型和可见结构...
```

### 3.2 视觉识别

后端调用视觉模型或视觉 adapter。

输入：

```json
{
  "image_path": "uploads/lunchbox_2x2.png"
}
```

输出：

```json
{
  "task_type": "lunchbox_mold",
  "category_label": "多格餐盒模具",
  "shape": "rounded_rectangle",
  "rows": 2,
  "cols": 2,
  "has_divider_ribs": true,
  "has_rounded_corners": true,
  "dimension_annotations": [],
  "absolute_scale": "unknown",
  "confidence": {
    "task_type": 0.92,
    "layout": 0.88
  }
}
```

视觉模型只输出“看见了什么”，不直接输出完整 CAD 参数。

### 3.3 模板和 resolver 匹配

系统根据 `task_type` 和结构信息匹配模板：

```json
{
  "task_type": "lunchbox_mold",
  "template_id": "eco_multi_compartment_mold_b4g",
  "resolver": "lunchbox_mold_resolver"
}
```

模板提供默认参数：

```json
{
  "length": 245,
  "width": 180,
  "height": 45,
  "rows": 2,
  "cols": 2,
  "wall": 10,
  "R_out": 18,
  "R_in": 8
}
```

### 3.4 前端生成参数表单

后端返回参数表单 schema，前端根据 schema 自动渲染表单。

餐盒第一版表单可以分三层。

必填参数：

```json
[
  {
    "name": "length",
    "label": "长度",
    "unit": "mm",
    "type": "number",
    "default": 245,
    "required": true,
    "source": "template_default"
  },
  {
    "name": "width",
    "label": "宽度",
    "unit": "mm",
    "type": "number",
    "default": 180,
    "required": true,
    "source": "template_default"
  },
  {
    "name": "height",
    "label": "高度",
    "unit": "mm",
    "type": "number",
    "default": 45,
    "required": true,
    "source": "template_default"
  }
]
```

结构参数：

```json
[
  {
    "name": "rows",
    "label": "行数",
    "type": "integer",
    "default": 2,
    "source": "vision"
  },
  {
    "name": "cols",
    "label": "列数",
    "type": "integer",
    "default": 2,
    "source": "vision"
  }
]
```

高级参数：

```json
[
  {
    "name": "wall",
    "label": "壁厚",
    "unit": "mm",
    "type": "number",
    "default": 10,
    "source": "template_default"
  },
  {
    "name": "R_out",
    "label": "外圆角",
    "unit": "mm",
    "type": "number",
    "default": 18,
    "source": "template_default"
  },
  {
    "name": "R_in",
    "label": "内圆角",
    "unit": "mm",
    "type": "number",
    "default": 8,
    "source": "template_default"
  }
]
```

前端展示建议：

```text
识别结果
类型：多格餐盒模具
结构：2 行 x 2 列
外形：圆角矩形

关键尺寸
[长度] 245 mm
[宽度] 180 mm
[高度] 45 mm

结构参数
[行数] 2
[列数] 2

高级参数
[壁厚] 10 mm
[外圆角] 18 mm
[内圆角] 8 mm

[使用默认模板尺寸] [确认并生成]
```

## 4. 默认值和用户确认

推荐交互策略：

```text
默认值可以预填，但用户必须确认。
```

也就是说，系统可以自动填入模板默认值，但前端需要让用户点：

```text
使用默认模板尺寸
```

或手动编辑后点：

```text
确认并生成
```

这样做的好处是避免用户误以为系统已经从图片里精确量出了尺寸。

参数来源建议这样记录：

```json
{
  "length": "user_confirmed_default",
  "width": "user_confirmed_default",
  "height": "user_confirmed_default",
  "rows": "vision",
  "cols": "vision",
  "wall": "template_default",
  "R_out": "template_default",
  "R_in": "template_default"
}
```

如果用户手动改成 `260x190x50`：

```json
{
  "length": "user_input",
  "width": "user_input",
  "height": "user_input",
  "rows": "vision",
  "cols": "vision",
  "wall": "template_default"
}
```

## 5. 后端接口建议

### 5.1 识别接口

```text
POST /api/vision/analyze
```

输入：

```json
{
  "image_path": "uploads/lunchbox_2x2.png"
}
```

输出：

```json
{
  "visual_spec": {
    "task_type": "lunchbox_mold",
    "shape": "rounded_rectangle",
    "rows": 2,
    "cols": 2,
    "absolute_scale": "unknown"
  },
  "matched_template": {
    "template_id": "eco_multi_compartment_mold_b4g",
    "name": "B-4G 多格快餐盒模具"
  },
  "form_schema": {
    "required_fields": [],
    "structure_fields": [],
    "advanced_fields": []
  }
}
```

### 5.2 参数确认接口

```text
POST /api/cad/resolve
```

输入：

```json
{
  "task_type": "lunchbox_mold",
  "template_id": "eco_multi_compartment_mold_b4g",
  "visual_spec": {
    "shape": "rounded_rectangle",
    "rows": 2,
    "cols": 2
  },
  "user_params": {
    "length": 245,
    "width": 180,
    "height": 45,
    "rows": 2,
    "cols": 2
  },
  "use_template_defaults": true
}
```

输出：

```json
{
  "param_spec": {
    "length": 245,
    "width": 180,
    "height": 45,
    "rows": 2,
    "cols": 2,
    "wall": 10,
    "R_out": 18,
    "R_in": 8
  },
  "derived_spec": {
    "mold_block_L": 285,
    "mold_block_W": 220,
    "mold_block_H": 55,
    "cell_L": 107.5,
    "cell_W": 75
  },
  "param_sources": {
    "length": "user_confirmed_default",
    "width": "user_confirmed_default",
    "height": "user_confirmed_default",
    "rows": "vision",
    "cols": "vision",
    "wall": "template_default",
    "R_out": "template_default",
    "R_in": "template_default"
  },
  "validation": {
    "status": "ok",
    "warnings": []
  }
}
```

### 5.3 生成接口

```text
POST /api/cad/build
```

输入：

```json
{
  "task_type": "lunchbox_mold",
  "param_spec": {},
  "derived_spec": {}
}
```

输出：

```json
{
  "skill_plan": [],
  "freecad_job_id": "job_lunchbox_001",
  "status": "queued"
}
```

## 6. 参数解算器在这里的位置

参数解算器不直接面对用户，也不直接看图片。它接收已经整理好的结构和参数：

```text
visual_spec + user_params + template_defaults
```

然后输出：

```text
param_spec + derived_spec + validation
```

餐盒 resolver 的最小职责：

- 合并 `length/width/height/rows/cols`。
- 补 `wall/R_out/R_in/guide_hole_R`。
- 计算 `cell_L/cell_W/mold_block_L/mold_block_W/mold_block_H`。
- 检查参数是否合法。
- 为 planner 提供稳定输入。

它不应该做：

- 图像识别。
- 自然语言理解。
- FreeCAD 执行。

## 7. 失败和人工确认

这个产品形态可以自然处理不确定性。

### 7.1 类型识别不确定

如果视觉模型置信度低：

```json
{
  "task_type": "lunchbox_mold",
  "confidence": 0.52
}
```

前端显示：

```text
可能是：多格餐盒模具 / 托盘模具 / 圆碗模具
请选择模型类型。
```

用户选择后再展示对应表单。

### 7.2 结构识别不确定

如果行列不确定：

```json
{
  "rows": 2,
  "cols": 3,
  "confidence": 0.61
}
```

前端将 `rows/cols` 显示为可编辑字段，并提示：

```text
系统识别为 2 行 x 3 列，请确认。
```

### 7.3 参数非法

如果 resolver 发现尺寸和结构冲突：

```json
{
  "validation": {
    "status": "invalid_param_range",
    "reason": "cell_W is too small after applying wall thickness"
  }
}
```

前端提示：

```text
当前宽度和壁厚无法生成 2 行结构，请增大宽度、减少行数或减小壁厚。
```

## 8. 对落地和科研的价值

落地价值：

- 用户理解成本低：先识别，再确认参数。
- 风险低：不让模型硬猜不可见尺寸。
- 失败可恢复：识别错了可以人工改表单。
- 易扩展：每个新模型类型只需要新增模板和 resolver schema。

科研价值：

- 可以清楚区分视觉可见参数和工程默认参数。
- 可以评估 `image -> visual_spec` 的准确率。
- 可以评估 `resolver -> CAD` 的执行成功率。
- 可以和端到端 `image -> skill_plan` 做对照。

推荐论文或报告里的主张：

```text
对 CAD 任务，视觉模型不应被要求还原不可见绝对尺寸。
视觉引导的参数化表单可以把图像结构识别、用户尺寸确认和工程参数解算分离，从而提升可解释性、可控性和执行成功率。
```

## 9. 第一版实现范围

第一版建议只做餐盒模具：

- 支持 `lunchbox_mold` 类型识别。
- 支持圆角矩形。
- 支持 `rows x cols` 分格。
- 支持长宽高表单。
- 支持模板默认尺寸。
- 支持 `lunchbox_mold_resolver` 输出 `param_spec/derived_spec`。
- 支持生成固定 7 步 skill plan。

暂时不做：

- 复杂自由形状。
- 真实 OCR 尺寸标注识别。
- 多模板自动混合。
- 端到端直接出 skill plan。

先把这个闭环跑通，再扩展到圆碗、杯模、托盘、J26003 等类别。

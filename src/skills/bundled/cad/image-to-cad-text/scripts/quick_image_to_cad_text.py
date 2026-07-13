#!/usr/bin/env python3
"""Quick image -> CAD text validation sidecar.

This script is intentionally independent from the existing text-to-skill flow.
It takes one image, asks an OpenAI-compatible VLM for detailed visual JSON, then
builds the next natural-language input text for the current CAD pipeline.
"""

from __future__ import annotations

import argparse
import base64
import datetime as _dt
import json
import mimetypes
import os
import socket
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


SCRIPT_DIR = Path(__file__).resolve().parent
PLAN_ROOT = SCRIPT_DIR.parent
DEFAULT_PROJECT_ROOT = PLAN_ROOT.parent
PROJECT_ROOT = Path(os.environ.get("PHYCLAW_PROJECT_ROOT", DEFAULT_PROJECT_ROOT)).expanduser().resolve()

SUPPORTED_TASK_TYPES = {
    "bearing",
    "press_machine",
    "sprocket_shaft",
    "mold_machine",
    "linear_manifold",
    "cooling_tower",
    "j26003",
}
UNSUPPORTED = "unsupported"
SCHEMA_VERSION = "quick_vision_to_cad_text_v1"

DEFAULT_PARAM_PATCHES: dict[str, dict[str, Any]] = {
    "bearing": {"R_out": 12.0, "R_in": 5.0, "T": 7.0, "N_balls": 8},
    "press_machine": {
        "plate_L": 120.0,
        "plate_W": 100.0,
        "plate_H": 16.0,
        "pillar_H": 160.0,
        "spring_pitch": 8.0,
        "spring_turns": 6,
    },
    "sprocket_shaft": {
        "shaft_L": 120.0,
        "sprocket_thickness": 12.0,
        "shoulder_L": 28.0,
        "sprocket_z": 24,
        "spline_N": 8,
    },
    "mold_machine": {
        "L": 260.0,
        "W": 160.0,
        "top_H": 12.0,
        "core_H": 70.0,
        "base_H": 18.0,
        "top_rows": 3,
        "top_cols": 8,
        "nozzle_count": 8,
        "guide_post_count": 2,
        "side_fastener_rows": 2,
        "side_fastener_cols": 10,
    },
    "linear_manifold": {
        "L": 260.0,
        "beam_D": 38.0,
        "beam_H": 28.0,
        "stand_H": 36.0,
        "station_count": 10,
        "pin_R": 3.4,
        "pin_L": 40.0,
        "support_drop": 12.0,
        "fastener_rows": 2,
    },
    "cooling_tower": {
        "L": 260.0,
        "W": 170.0,
        "H": 220.0,
        "fan_count": 2,
        "louver_rows": 8,
        "panel_cols": 3,
        "coil_rows": 5,
        "spray_branches": 4,
    },
    "j26003": {
        "build_scope": "core_only",
        "spline_rib_count": 8,
        "top_plate_rows": 2,
        "top_plate_cols": 2,
        "top_plate_screw_rows": 2,
        "top_plate_screw_cols": 2,
        "front_small_hole_count": 7,
        "front_small_hole_rows": 2,
        "side_hole_count_per_side": 2,
        "core_instance_count": 1,
    },
}


SYSTEM_PROMPT = """你是一个工业 CAD 视觉信息抽取器。你的任务不是直接生成 FreeCAD skill，而是把一张零件或装配体图片转换成后续 text-to-skill 流程能消费的标准工程文本。

必须只输出一个 JSON 对象，不要 Markdown，不要解释。JSON 字段必须包含：
- detected_category: 你看到的自由文本类别，例如"轴承"、"链轮轴"、"模具设备"。
- matched_task_type: 只能是 bearing、press_machine、sprocket_shaft、mold_machine、linear_manifold、cooling_tower、j26003、unsupported 之一。
- visual_spec: 一个对象，记录图片中可见的结构事实，例如孔/阵列/轴段/板件/弹簧/导柱/风机/接头/花键/螺钉等数量和布局。
- candidate_task_types: 数组，每项包含 task_type 和 confidence，记录最像哪些已支持模板。
- param_patch: 一个对象，只写你能从图片可靠看出或合理按模板默认补齐的高层参数；不要写完整 CAD 参数表。
- generic_cad_spec: 一个对象。即使 matched_task_type 是 unsupported，也要尽量记录可复用的通用几何结构，例如板、孔、翻边、轴段、阵列、孔布局、缺失尺寸。
- estimated_ratios: 一个对象。对 unsupported 也要估计可见结构的大致比例，例如主板长宽比、翻边宽度相对主板宽度、孔半径相对主板宽度、孔的大致布局；这些是比例估计，不是尺寸标注。
- missing_info: 一个字符串数组，列出图片无法可靠确定但 CAD 生成需要的尺寸或参数。
- confidence: 0 到 1 之间的数字。

通用原则：
1. 图像只负责结构和可见数量；没有尺寸标注时，不要声称图像看出了绝对毫米尺寸。
2. 为了快速打通 CAD 流程，如果没有尺寸标注，可以在 param_patch 中使用模板默认工程尺寸，但必须在 missing_info 里说明"无尺寸标注，使用模板默认尺寸"。
3. 如果物体不属于已支持的 7 类，不要硬匹配，matched_task_type 用 unsupported，并在 visual_spec 中尽量记录观察到的通用结构。
4. 不要依赖你自己生成最终 canonical_text；脚本会根据 matched_task_type 和 param_patch 再生成下一步输入文本。
5. 对 unsupported 对象，仍然要认真填写 generic_cad_spec 和 estimated_ratios，因为脚本会据此生成一段通用自然语言 CAD 描述。

param_patch 允许字段：
- bearing: R_out, R_in, T, N_balls
- press_machine: plate_L, plate_W, plate_H, pillar_H, spring_pitch, spring_turns
- sprocket_shaft: shaft_L, sprocket_thickness, shoulder_L, shaft_R, shoulder_R, sprocket_z, spline_N, spline_L
- mold_machine: L, W, top_H, core_H, base_H, top_rows, top_cols, nozzle_count, guide_post_count, side_fastener_rows, side_fastener_cols
- linear_manifold: L, beam_D, beam_H, stand_H, station_count, pin_R, pin_L, support_drop, fastener_rows
- cooling_tower: L, W, H, fan_count, louver_rows, panel_cols, coil_rows, spray_branches
- j26003: build_scope, spline_rib_count, top_plate_rows, top_plate_cols, top_plate_screw_rows, top_plate_screw_cols, front_small_hole_count, front_small_hole_rows, side_hole_count_per_side, core_instance_count
"""


USER_TEXT = """请分析这张图片，抽取通用 CAD 结构信息，并在可能时映射到已支持的 CAD task_type。

输出要求：
- 只能输出 JSON 对象。
- matched_task_type 必须严格使用允许枚举。
- 先输出详细 visual_spec、candidate_task_types、param_patch 和 generic_cad_spec。
- 对 unsupported 对象也要输出 estimated_ratios，帮助脚本估计默认尺寸。
- 不要把主要工作放在 canonical_text 上；最终下一步输入文本由脚本生成。
- 如果使用模板默认尺寸，请在 missing_info 中写清楚。
"""


REPAIR_SYSTEM_PROMPT = """你是 JSON 修复器。你的任务是把上游视觉模型输出的非 JSON 文本整理成严格 JSON 对象。

只输出 JSON 对象，不要 Markdown，不要解释。字段必须包含：
- detected_category
- matched_task_type: bearing、press_machine、sprocket_shaft、mold_machine、linear_manifold、cooling_tower、j26003、unsupported 之一
- visual_spec
- candidate_task_types
- param_patch
- generic_cad_spec
- estimated_ratios
- missing_info
- confidence

如果原文没有足够信息映射到支持类别，使用 matched_task_type="unsupported"，但仍尽量从原文提取 generic_cad_spec 和 estimated_ratios。
"""


COMPACT_SYSTEM_PROMPT = """只输出严格 JSON 对象，不要 Markdown，不要解释。你是 CAD 图片结构抽取器。优先短、准、可解析。"""


COMPACT_USER_TEXT = """分析图片并输出 JSON。字段：
detected_category: 字符串。
matched_task_type: bearing/press_machine/sprocket_shaft/mold_machine/linear_manifold/cooling_tower/j26003/unsupported。
visual_spec: 可见结构事实，包含整体形状、板/轴/孔/翻边/阵列/导柱/弹簧/风机等数量和布局。
candidate_task_types: [{"task_type": "...", "confidence": 0-1}]。
param_patch: 若匹配 7 类，只填可见或模板默认的高层参数。
generic_cad_spec: 若 unsupported，详细描述通用几何结构，例如板件、翻边、孔、轴段、阵列、凸台。
estimated_ratios: 若 unsupported，估计比例和默认尺寸建议，例如 default_plate_L_mm、main_plate_aspect_ratio、flange_count、flange_width_to_plate_width、hole_count、hole_layout、hole_radius_to_plate_width。
missing_info: 图片无法确定的尺寸/参数数组。
confidence: 0-1。
无尺寸标注时不要声称看出了绝对尺寸；可给默认尺寸建议并在 missing_info 说明。
"""


GENERIC_TEXT_SYSTEM_PROMPT = """你是 CAD 需求文本整理 agent。你会收到上游视觉模型抽取的 JSON。

只输出严格 JSON 对象，不要 Markdown，不要解释。字段必须包含：
- canonical_text: 一句中文 CAD 生成需求文本，可以描述任意未知零件，不受已有 7 类模板限制。
- estimated_parameters: 对象，列出你从 JSON 中使用或推导的关键参数。
- assumptions: 字符串数组，列出默认尺度、比例推导、不可见尺寸等假设。
- missing_info: 字符串数组，列出仍需用户确认的参数。
- confidence: 0 到 1 的数字。

规则：
1. 不要为了匹配模板而改写零件类别。若是 unsupported，就按通用零件描述。
2. 没有尺寸标注时，只固定一个参考尺度，默认主板/主体最长可见基准边为 120mm；其余尺寸优先从 estimated_ratios 的比例推导。
3. 若 JSON 给了归一化孔位、阵列、比例、数量、孔/槽/倒角/折弯/角部释放等结构信息，要尽量写入 canonical_text。
4. 不要声称图像提供了真实毫米尺寸；使用"约"或在 assumptions 中说明估计来源。
5. canonical_text 要尽量信息密集：包含零件类型、主体形状、主要尺寸估计、特征数量、布局、归一化位置、可见对称性/非对称性，以及关键缺失参数。
6. canonical_text 必须是后续 CAD agent 可以读懂的自然语言需求，不要输出 parser 名、JSON 字段名或解释性段落。
"""


def utc_now_id() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def image_to_data_url(path: Path) -> str:
    mime, _ = mimetypes.guess_type(str(path))
    if not mime:
        mime = "image/png"
    data = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{data}"


def chat_completions_url(base_url: str) -> str:
    base = base_url.rstrip("/")
    if base.endswith("/chat/completions"):
        return base
    return f"{base}/chat/completions"


def post_chat_completion(
    *,
    payload: dict[str, Any],
    api_key: str,
    base_url: str,
    timeout: float,
    error_prefix: str,
) -> tuple[dict[str, Any], str]:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        chat_completions_url(base_url),
        data=body,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        error_body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"{error_prefix} HTTP {exc.code}: {error_body}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"{error_prefix} request failed: {exc}") from exc

    response_json = json.loads(raw)
    return response_json, extract_message_text(response_json)


def call_vlm(
    *,
    image_path: Path,
    api_key: str,
    base_url: str,
    model: str,
    temperature: float,
    max_tokens: int,
    timeout: float,
) -> tuple[dict[str, Any], str]:
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": USER_TEXT},
                    {"type": "image_url", "image_url": {"url": image_to_data_url(image_path)}},
                ],
            },
        ],
        "temperature": temperature,
        "max_tokens": max_tokens,
        "response_format": {"type": "json_object"},
    }
    return post_chat_completion(
        payload=payload,
        api_key=api_key,
        base_url=base_url,
        timeout=timeout,
        error_prefix="VLM",
    )


def call_vlm_compact(
    *,
    image_path: Path,
    api_key: str,
    base_url: str,
    model: str,
    temperature: float,
    max_tokens: int,
    timeout: float,
) -> tuple[dict[str, Any], str]:
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": COMPACT_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": COMPACT_USER_TEXT},
                    {"type": "image_url", "image_url": {"url": image_to_data_url(image_path)}},
                ],
            },
        ],
        "temperature": temperature,
        "max_tokens": max_tokens,
        "response_format": {"type": "json_object"},
    }
    return post_chat_completion(
        payload=payload,
        api_key=api_key,
        base_url=base_url,
        timeout=timeout,
        error_prefix="VLM compact retry",
    )


def call_json_repair(
    *,
    raw_text: str,
    api_key: str,
    base_url: str,
    model: str,
    temperature: float,
    max_tokens: int,
    timeout: float,
) -> tuple[dict[str, Any], str]:
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": REPAIR_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    "请把下面的视觉识别输出整理成指定 JSON。如果原文无法映射到支持 task_type，"
                    "就输出 unsupported，同时保留可见结构和缺失参数。\n\n"
                    f"原文：\n{raw_text}"
                ),
            },
        ],
        "temperature": temperature,
        "max_tokens": max_tokens,
        "response_format": {"type": "json_object"},
    }
    return post_chat_completion(
        payload=payload,
        api_key=api_key,
        base_url=base_url,
        timeout=timeout,
        error_prefix="VLM repair",
    )


def call_generic_text_agent(
    *,
    vlm_payload: dict[str, Any],
    api_key: str,
    base_url: str,
    model: str,
    temperature: float,
    max_tokens: int,
    timeout: float,
) -> tuple[dict[str, Any], str]:
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": GENERIC_TEXT_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    "请读取下面的视觉 JSON，生成一条可交给后续 CAD 流程的中文自然语言需求文本。\n"
                    "如果没有绝对尺寸，只使用一个 120mm 的参考尺度，并按 JSON 中比例推导其它尺寸。\n\n"
                    f"视觉 JSON：\n{json.dumps(vlm_payload, ensure_ascii=False, indent=2)}"
                ),
            },
        ],
        "temperature": temperature,
        "max_tokens": max_tokens,
        "response_format": {"type": "json_object"},
    }
    return post_chat_completion(
        payload=payload,
        api_key=api_key,
        base_url=base_url,
        timeout=timeout,
        error_prefix="generic text agent",
    )


def first_choice_finish_reason(response_json: dict[str, Any]) -> str:
    choices = response_json.get("choices")
    if not isinstance(choices, list) or not choices:
        return ""
    first = choices[0]
    if not isinstance(first, dict):
        return ""
    return str(first.get("finish_reason") or "")


def should_retry_compact(raw_response: dict[str, Any], raw_text: str) -> bool:
    if not raw_text.strip():
        return True
    return first_choice_finish_reason(raw_response) == "length"


def extract_message_text(response_json: dict[str, Any]) -> str:
    choices = response_json.get("choices")
    if not isinstance(choices, list) or not choices:
        raise RuntimeError("VLM response has no choices")
    first = choices[0]
    message = first.get("message") if isinstance(first, dict) else None
    if not isinstance(message, dict):
        raise RuntimeError("VLM response choice has no message")
    content = message.get("content")
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        chunks: list[str] = []
        for item in content:
            if isinstance(item, dict) and isinstance(item.get("text"), str):
                chunks.append(item["text"])
        return "\n".join(chunks).strip()
    return ""


def extract_json_object(text: str) -> dict[str, Any]:
    stripped = text.strip()
    candidates = [stripped]
    if "```" in stripped:
        fence_parts = stripped.split("```")
        for index, part in enumerate(fence_parts):
            if index % 2 != 1:
                continue
            lines = part.splitlines()
            if lines and lines[0].strip().lower() in {"json", "javascript", "js"}:
                lines = lines[1:]
            candidates.append("\n".join(lines).strip())

    for candidate in candidates:
        try:
            parsed = json.loads(candidate)
        except json.JSONDecodeError:
            continue
        if isinstance(parsed, dict):
            return parsed

    decoder = json.JSONDecoder()
    for candidate in candidates:
        for index, char in enumerate(candidate):
            if char != "{":
                continue
            try:
                parsed, _ = decoder.raw_decode(candidate[index:])
            except json.JSONDecodeError:
                continue
            if isinstance(parsed, dict):
                return parsed
    raise ValueError("Could not parse a JSON object from VLM text")


def load_mock_response(raw_or_path: str) -> tuple[dict[str, Any], str]:
    stripped = raw_or_path.strip()
    if stripped.startswith("{"):
        text = stripped
    else:
        candidate = Path(raw_or_path)
        try:
            is_file = candidate.exists()
        except OSError:
            is_file = False
        text = candidate.read_text(encoding="utf-8") if is_file else raw_or_path

    try:
        payload = extract_json_object(text)
        if "result" in payload and "matched_task_type" not in payload and isinstance(payload["result"], dict):
            payload = payload["result"]
        content = json.dumps(payload, ensure_ascii=False)
    except ValueError:
        content = text
    return {"choices": [{"message": {"content": content}, "finish_reason": "stop"}]}, content


def normalize_vlm_result(payload: dict[str, Any], generic_text_payload: dict[str, Any] | None = None) -> dict[str, Any]:
    matched = str(payload.get("matched_task_type") or UNSUPPORTED).strip().lower()
    if matched not in SUPPORTED_TASK_TYPES and matched != UNSUPPORTED:
        matched = UNSUPPORTED

    missing = payload.get("missing_info")
    if isinstance(missing, str):
        missing_info = [missing]
    elif isinstance(missing, list):
        missing_info = [str(item) for item in missing]
    else:
        missing_info = []
    if matched == UNSUPPORTED and generic_text_payload:
        agent_missing = generic_text_payload.get("missing_info")
        if isinstance(agent_missing, str):
            missing_info.append(agent_missing)
        elif isinstance(agent_missing, list):
            missing_info.extend(str(item) for item in agent_missing)
        missing_info = list(dict.fromkeys(item for item in missing_info if item))

    visual_spec = payload.get("visual_spec")
    if not isinstance(visual_spec, dict):
        visual_spec = {"raw_visual_spec": visual_spec} if visual_spec is not None else {}
    generic_cad_spec = payload.get("generic_cad_spec")
    if not isinstance(generic_cad_spec, dict):
        generic_cad_spec = {}
    estimated_ratios = payload.get("estimated_ratios")
    if not isinstance(estimated_ratios, dict):
        estimated_ratios = {}
    param_patch = payload.get("param_patch")
    if not isinstance(param_patch, dict):
        param_patch = {}

    confidence_raw = payload.get("confidence", 0.0)
    try:
        confidence = max(0.0, min(1.0, float(confidence_raw)))
    except (TypeError, ValueError):
        confidence = 0.0

    vlm_canonical_text = str(payload.get("canonical_text") or "").strip()
    if matched == UNSUPPORTED and generic_text_payload:
        agent_text = str(generic_text_payload.get("canonical_text") or "").strip()
        if agent_text:
            canonical_text = agent_text
            canonical_source = "generic_text_agent"
            completed_param_patch = {}
            script_reasoning = [
                "matched_task_type is unsupported.",
                "Used a second-stage text agent to summarize the detailed visual JSON into natural-language CAD text.",
                "This text is not executable by the current 7 task policies until a matching policy is added.",
            ]
        else:
            canonical_text, canonical_source, script_reasoning, completed_param_patch = build_canonical_text(
                matched_task_type=matched,
                param_patch=param_patch,
                visual_spec=visual_spec,
                generic_cad_spec=generic_cad_spec,
                estimated_ratios=estimated_ratios,
                fallback_text=vlm_canonical_text,
            )
    else:
        canonical_text, canonical_source, script_reasoning, completed_param_patch = build_canonical_text(
            matched_task_type=matched,
            param_patch=param_patch,
            visual_spec=visual_spec,
            generic_cad_spec=generic_cad_spec,
            estimated_ratios=estimated_ratios,
            fallback_text=vlm_canonical_text,
        )

    return {
        "detected_category": str(payload.get("detected_category") or "").strip(),
        "matched_task_type": matched,
        "candidate_task_types": normalize_candidate_task_types(payload.get("candidate_task_types")),
        "visual_spec": visual_spec,
        "generic_cad_spec": generic_cad_spec,
        "estimated_ratios": estimated_ratios,
        "param_patch": param_patch,
        "completed_param_patch": completed_param_patch,
        "missing_info": missing_info,
        "canonical_text": canonical_text,
        "is_executable_by_current_planner": matched != UNSUPPORTED and canonical_source != "generic_text_builder",
        "canonical_text_source": canonical_source,
        "script_reasoning": script_reasoning,
        "vlm_canonical_text": vlm_canonical_text,
        "generic_text_agent": generic_text_payload or {},
        "confidence": confidence,
    }


def normalize_candidate_task_types(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    items: list[dict[str, Any]] = []
    for raw in value:
        if isinstance(raw, str):
            task_type = raw.strip().lower()
            confidence = None
        elif isinstance(raw, dict):
            task_type = str(raw.get("task_type") or raw.get("matched_task_type") or "").strip().lower()
            confidence = raw.get("confidence")
        else:
            continue
        if task_type not in SUPPORTED_TASK_TYPES and task_type != UNSUPPORTED:
            continue
        item: dict[str, Any] = {"task_type": task_type}
        if confidence is not None:
            try:
                item["confidence"] = max(0.0, min(1.0, float(confidence)))
            except (TypeError, ValueError):
                pass
        items.append(item)
    return items


def build_canonical_text(
    *,
    matched_task_type: str,
    param_patch: dict[str, Any],
    visual_spec: dict[str, Any],
    generic_cad_spec: dict[str, Any],
    estimated_ratios: dict[str, Any],
    fallback_text: str,
) -> tuple[str, str, list[str], dict[str, Any]]:
    if matched_task_type == UNSUPPORTED:
        text, reasoning = build_generic_text_from_spec(
            visual_spec=visual_spec,
            generic_cad_spec=generic_cad_spec,
            estimated_ratios=estimated_ratios,
        )
        return text, "generic_text_builder", reasoning, {}

    defaults = DEFAULT_PARAM_PATCHES.get(matched_task_type)
    if not defaults:
        return fallback_text, "vlm_fallback", ["No script builder exists; used VLM fallback text."], {}

    completed = dict(defaults)
    used_keys: list[str] = []
    for key, value in param_patch.items():
        if key in completed and value not in {None, ""}:
            completed[key] = value
            used_keys.append(key)
    try:
        text = canonical_text_from_patch(matched_task_type, completed)
    except Exception as exc:
        return fallback_text, "vlm_fallback_after_builder_error", [f"Script builder failed: {exc}"], completed

    reasoning = [
        f"Matched supported task_type `{matched_task_type}`.",
        "Built canonical_text deterministically from param_patch plus template defaults.",
    ]
    if used_keys:
        reasoning.append("Used VLM param_patch keys: " + ", ".join(sorted(used_keys)) + ".")
    defaulted = sorted(key for key in defaults if key not in used_keys)
    if defaulted:
        reasoning.append("Defaulted keys: " + ", ".join(defaulted) + ".")
    return text, "script_builder", reasoning, completed


def canonical_text_from_patch(task_type: str, params: dict[str, Any]) -> str:
    if task_type == "bearing":
        return (
            "生成一个深沟球轴承，"
            f"外圈半径{fmt(params['R_out'])}mm，内圈半径{fmt(params['R_in'])}mm，"
            f"厚度{fmt(params['T'])}mm，滚珠数{fmt_int(params['N_balls'])}个。"
        )
    if task_type == "press_machine":
        return (
            "生成三层压片机装配体，"
            f"板尺寸 {fmt(params['plate_L'])}x{fmt(params['plate_W'])}x{fmt(params['plate_H'])}mm，"
            f"导柱高度{fmt(params['pillar_H'])}mm，"
            f"弹簧节距{fmt(params['spring_pitch'])}mm，圈数{fmt_int(params['spring_turns'])}。"
        )
    if task_type == "sprocket_shaft":
        return (
            "生成链轮花键轴，"
            f"主轴长{fmt(params['shaft_L'])}mm，链轮厚度{fmt(params['sprocket_thickness'])}mm，"
            f"阶梯段长{fmt(params['shoulder_L'])}mm，"
            f"链轮齿数{fmt_int(params.get('sprocket_z', 24))}，"
            f"花键齿数{fmt_int(params.get('spline_N', 8))}。"
        )
    if task_type == "mold_machine":
        return (
            "生成一台分层模具机，"
            f"整体长{fmt(params['L'])}mm，宽{fmt(params['W'])}mm，"
            f"顶板厚度{fmt(params['top_H'])}mm，主体高度{fmt(params['core_H'])}mm，"
            f"底座高度{fmt(params['base_H'])}mm，"
            f"顶板孔阵列{fmt_int(params['top_rows'])}x{fmt_int(params['top_cols'])}，"
            f"喷嘴数量{fmt_int(params['nozzle_count'])}，导柱数量{fmt_int(params['guide_post_count'])}。"
        )
    if task_type == "linear_manifold":
        return (
            "生成架空线性接头 manifold 模块，"
            f"主梁长度{fmt(params['L'])}mm，主梁深度{fmt(params['beam_D'])}mm，"
            f"主梁高度{fmt(params['beam_H'])}mm，支架高度{fmt(params['stand_H'])}mm，"
            f"接头数量{fmt_int(params['station_count'])}，"
            f"接头半径{fmt(params['pin_R'])}mm，接头长度{fmt(params['pin_L'])}mm，"
            f"承托下沉{fmt(params.get('support_drop', 12.0))}mm，"
            f"紧固件行数{fmt_int(params.get('fastener_rows', 2))}。"
        )
    if task_type == "cooling_tower":
        return (
            "生成一台冷却塔装配体，"
            f"整体尺寸{fmt(params['L'])}x{fmt(params['W'])}x{fmt(params['H'])}mm，"
            f"顶部风机数量{fmt_int(params['fan_count'])}，"
            f"百叶行数{fmt_int(params['louver_rows'])}，"
            f"面板列数{fmt_int(params['panel_cols'])}，"
            f"盘管行数{fmt_int(params['coil_rows'])}，"
            f"喷淋支管数{fmt_int(params['spray_branches'])}。"
        )
    if task_type == "j26003":
        scope = str(params.get("build_scope") or "full").strip()
        if scope == "core_only":
            prefix = "生成 J26003 下方模芯，build_scope=core_only"
        else:
            prefix = "生成 J26003 模具，build_scope=full"
        parts = [prefix, f"花键肋数量{fmt_int(params.get('spline_rib_count', 8))}"]
        if scope != "core_only":
            parts.extend(
                [
                    f"正面小孔每排{fmt_int(params.get('front_small_hole_count', 7))}个",
                    f"正面小孔{fmt_int(params.get('front_small_hole_rows', 2))}排",
                    f"顶面贴面{fmt_int(params.get('top_plate_rows', 2))}x{fmt_int(params.get('top_plate_cols', 2))}",
                    f"侧面每侧{fmt_int(params.get('side_hole_count_per_side', 2))}个孔",
                ]
            )
        return "，".join(parts) + "。"
    raise ValueError(f"No canonical text builder for {task_type}")


def build_generic_text_from_spec(
    *,
    visual_spec: dict[str, Any],
    generic_cad_spec: dict[str, Any],
    estimated_ratios: dict[str, Any],
) -> tuple[str, list[str]]:
    object_type = str(
        generic_cad_spec.get("component_type")
        or generic_cad_spec.get("object_type")
        or generic_cad_spec.get("part_type")
        or get_nested(generic_cad_spec, ("base_geometry", "primary_solid"))
        or visual_spec.get("overall_shape")
        or visual_spec.get("overall_form")
        or "generic_cad_part"
    ).lower()
    if any(token in object_type for token in ("sheet", "plate", "flange", "钣金", "板", "翻边")):
        return build_generic_sheet_metal_text(visual_spec, generic_cad_spec, estimated_ratios)

    features = generic_cad_spec.get("features")
    if isinstance(features, list) and features:
        feature_text = "，".join(text for item in features if (text := describe_feature(item)))
    else:
        feature_text = "包含图片中可见的主要结构特征"
    text = f"生成一个通用 CAD 零件，{feature_text}。图像无明确尺寸标注，使用模板默认尺寸并保留后续参数确认。"
    return text, [
        "matched_task_type is unsupported.",
        "Generated a generic natural-language CAD description from generic_cad_spec.",
        "This text is not executable by the current 7 task policies until a matching policy is added.",
    ]


def build_generic_sheet_metal_text(
    visual_spec: dict[str, Any],
    generic_cad_spec: dict[str, Any],
    estimated_ratios: dict[str, Any],
) -> tuple[str, list[str]]:
    reference_size = float_value(
        first_present(
            estimated_ratios,
            "reference_size_mm",
            "default_reference_size_mm",
            "default_plate_L_mm",
            "default_panel_longest_side_mm",
        ),
        120.0,
    )
    aspect = positive_float(
        first_present(
            estimated_ratios,
            "main_plate_aspect_ratio",
            "plate_aspect_ratio",
            "central_panel_length_to_width",
            "main_panel_length_to_width",
            "panel_length_to_width",
        ),
        1.0,
    )
    if aspect >= 1.0:
        plate_l = float_value(estimated_ratios.get("default_plate_L_mm"), reference_size)
        plate_w = float_value(estimated_ratios.get("default_plate_W_mm"), plate_l / aspect)
    else:
        plate_w = float_value(estimated_ratios.get("default_plate_W_mm"), reference_size)
        plate_l = float_value(estimated_ratios.get("default_plate_L_mm"), plate_w * aspect)
    plate_t = float_value(estimated_ratios.get("default_plate_T_mm"), 4.0)
    flange_count = detect_flange_count(visual_spec, generic_cad_spec, estimated_ratios)
    flange_ratio = positive_float(
        first_present(
            estimated_ratios,
            "flange_width_to_plate_width",
            "flange_width_to_panel_width",
            "flange_width_to_central_panel_width",
            "flange_width_to_main_panel_width",
            "flange_width_ratio",
        ),
        0.24,
    )
    flange_w = float_value(estimated_ratios.get("default_flange_W_mm"), plate_w * flange_ratio)
    hole_count = detect_hole_count(visual_spec, generic_cad_spec, estimated_ratios)
    hole_radius_ratio = positive_float(
        first_present(
            estimated_ratios,
            "hole_radius_to_plate_width",
            "hole_radius_to_panel_width",
            "hole_radius_to_central_panel_width",
            "hole_radius_to_main_panel_width",
            "hole_radius_ratio",
        ),
        0.08,
    )
    hole_diameter_ratio = positive_float(
        first_present(
            estimated_ratios,
            "hole_diameter_to_plate_width",
            "hole_diameter_to_panel_width",
            "hole_diameter_to_central_panel_width",
            "hole_diameter_to_main_panel_width",
            "hole_diameter_ratio",
        ),
        0.0,
    )
    if hole_diameter_ratio > 0:
        hole_radius_ratio = hole_diameter_ratio / 2.0
    hole_r = float_value(estimated_ratios.get("default_hole_R_mm"), plate_w * hole_radius_ratio)
    hole_layout = detect_hole_layout(visual_spec, generic_cad_spec, estimated_ratios)
    hole_positions_text = format_hole_positions(estimated_ratios)
    bend_count = detect_bend_line_count(visual_spec, generic_cad_spec, estimated_ratios)
    bend_text = f"，可见{bend_count}条折弯/分界线" if bend_count else ""
    corner_text = describe_corner_condition(visual_spec, generic_cad_spec)
    body_note = describe_sheet_body_note(visual_spec, generic_cad_spec)
    missing_text = summarize_missing_for_text(visual_spec, generic_cad_spec)

    text = (
        f"生成一个{body_note}，"
        f"主板长度{fmt(plate_l)}mm，宽度{fmt(plate_w)}mm，厚度{fmt(plate_t)}mm，"
        f"翻边数量{flange_count}，翻边宽度{fmt(flange_w)}mm，"
        f"包含{hole_count}个{hole_layout}圆孔，孔半径{fmt(hole_r)}mm"
        f"{hole_positions_text}{bend_text}{corner_text}{missing_text}。"
    )
    return text, [
        "matched_task_type is unsupported.",
        "Detected a sheet-metal/plate-like generic CAD spec.",
        f"Used a single reference scale of {fmt(reference_size)}mm, then derived plate/flange/hole sizes from estimated image ratios when available.",
        "Generated a natural-language CAD description for a future generic sheet_metal_plate policy.",
        "This text is not executable by the current 7 task policies until that policy is added.",
    ]


def describe_feature(item: Any) -> str:
    if isinstance(item, str):
        return item
    if not isinstance(item, dict):
        return ""
    feature_type = item.get("type") or item.get("shape") or item.get("name")
    count = item.get("count")
    if feature_type and count is not None:
        return f"{count}个{feature_type}"
    if feature_type:
        return str(feature_type)
    return ""


def detect_hole_count(visual_spec: dict[str, Any], generic_cad_spec: dict[str, Any], estimated_ratios: dict[str, Any]) -> int:
    explicit = estimated_ratios.get("hole_count")
    if explicit is not None:
        return int_value(explicit, 3)
    for source in (
        visual_spec.get("holes"),
        generic_cad_spec.get("holes"),
        generic_cad_spec.get("hole_features"),
    ):
        if isinstance(source, dict):
            for key in ("total_count", "count", "hole_count"):
                if source.get(key) is not None:
                    return int_value(source[key], 3)
        if isinstance(source, list) and source:
            total = 0
            for item in source:
                if isinstance(item, dict) and item.get("count") is not None:
                    total += int_value(item["count"], 0)
            if total > 0:
                return total
    return 3


def detect_flange_count(
    visual_spec: dict[str, Any],
    generic_cad_spec: dict[str, Any],
    estimated_ratios: dict[str, Any],
) -> int:
    explicit = estimated_ratios.get("flange_count")
    if explicit is not None:
        return int_value(explicit, 4)
    for source in (visual_spec, generic_cad_spec):
        for key in ("flange_count", "side_flange_count"):
            if isinstance(source, dict) and source.get(key) is not None:
                return int_value(source[key], 4)
        for key in ("flanges_or_side_panels", "flanges_or_side_tabs", "flanges_or_tabs", "flanges", "side_panels", "edge_flanges"):
            nested = source.get(key) if isinstance(source, dict) else None
            if isinstance(nested, dict) and nested.get("count") is not None:
                return int_value(nested["count"], 4)
            if isinstance(nested, list) and nested:
                return len(nested)
    plates = generic_cad_spec.get("plates")
    if isinstance(plates, list):
        for plate in plates:
            if not isinstance(plate, dict) or plate.get("count") is None:
                continue
            label = " ".join(str(plate.get(key) or "") for key in ("name", "type", "role", "description")).lower()
            if any(token in label for token in ("flange", "edge", "side", "翻边", "边板")):
                return int_value(plate["count"], 4)
    return 4


def detect_hole_layout(visual_spec: dict[str, Any], generic_cad_spec: dict[str, Any], estimated_ratios: dict[str, Any]) -> str:
    raw = (
        estimated_ratios.get("hole_layout")
        or estimated_ratios.get("hole_array")
        or get_nested(visual_spec, ("holes", "layout"))
        or get_nested(generic_cad_spec, ("holes", "layout"))
        or get_nested(generic_cad_spec, ("arrays", "hole_array"))
        or ""
    )
    text = str(raw)
    low = text.lower()
    if "三角" in text or "triangular" in low:
        return "三角形分布"
    if "阵列" in text or "array" in low:
        return "阵列分布"
    if "圆周" in text or "radial" in low:
        return "圆周分布"
    return "非规则分布"


def detect_bend_line_count(
    visual_spec: dict[str, Any],
    generic_cad_spec: dict[str, Any],
    estimated_ratios: dict[str, Any],
) -> int:
    explicit = first_present(estimated_ratios, "bend_line_count", "fold_line_count")
    if explicit is not None:
        return int_value(explicit, 0)
    for value in (
        get_nested(visual_spec, ("bend_lines", "count")),
        get_nested(generic_cad_spec, ("bend_features", "bend_line_count")),
        get_nested(generic_cad_spec, ("edges_and_joints", "fold_or_seam_lines")),
    ):
        if value is not None:
            return int_value(value, 0)
    return 0


def describe_corner_condition(visual_spec: dict[str, Any], generic_cad_spec: dict[str, Any]) -> str:
    raw = (
        get_nested(visual_spec, ("flanges_or_side_tabs", "corner_condition"))
        or get_nested(visual_spec, ("flanges_or_tabs", "corner_condition"))
        or get_nested(generic_cad_spec, ("bend_features", "corner_relief"))
    )
    if not raw:
        return ""
    return f"，角部状态为{str(raw)}"


def describe_sheet_body_note(visual_spec: dict[str, Any], generic_cad_spec: dict[str, Any]) -> str:
    raw = (
        generic_cad_spec.get("part_type")
        or generic_cad_spec.get("component_type")
        or get_nested(generic_cad_spec, ("base_geometry", "primary_solid"))
        or visual_spec.get("overall_form")
        or visual_spec.get("overall_shape")
    )
    text = str(raw or "").lower()
    if any(token in text for token in ("sheet", "metal", "flanged", "钣金", "翻边", "折边")):
        return "带四周翻边的矩形钣金板件"
    if "plate" in text or "板" in text:
        return "带四周翻边的矩形板件"
    return "通用矩形板状零件"


def summarize_missing_for_text(visual_spec: dict[str, Any], generic_cad_spec: dict[str, Any]) -> str:
    missing = generic_cad_spec.get("missing_dimensions")
    if missing is True:
        missing_items = [
            "真实长宽",
            "板厚",
            "翻边高度/宽度",
            "折弯角度",
            "折弯半径",
            "孔径",
            "孔中心坐标",
        ]
    elif isinstance(missing, list):
        missing_items = [translate_missing_item(str(item)) for item in missing if item]
    else:
        missing_items = []
    if not missing_items:
        visible_thickness = str(visual_spec.get("visible_thickness") or "")
        if "未" in visible_thickness or "unknown" in visible_thickness.lower():
            missing_items = ["真实板厚"]
    if not missing_items:
        return ""
    return "；未见尺寸标注，仍需确认" + "、".join(missing_items[:8])


def translate_missing_item(text: str) -> str:
    mapping = {
        "main panel length and width": "主板实际长宽",
        "sheet thickness": "板厚",
        "flange width or flange height": "翻边宽度/高度",
        "bend angle": "折弯角度",
        "bend radius": "折弯半径",
        "corner relief gap size": "角部释放槽/间隙尺寸",
        "hole diameter": "孔径",
        "exact hole center coordinates": "孔中心精确坐标",
    }
    lowered = text.strip().lower()
    return mapping.get(lowered, text)


def format_hole_positions(estimated_ratios: dict[str, Any]) -> str:
    positions = estimated_ratios.get("hole_centers_normalized_on_central_panel")
    if not isinstance(positions, list) or not positions:
        positions = estimated_ratios.get("hole_layout_normalized_on_main_panel")
    if not isinstance(positions, list) or not positions:
        positions = estimated_ratios.get("hole_centers_normalized")
    if not isinstance(positions, list) or not positions:
        return ""

    chunks: list[str] = []
    for item in positions:
        if not isinstance(item, dict):
            continue
        x = first_present(item, "x_from_left", "x", "u")
        y = first_present(item, "y_from_bottom", "y", "v")
        if x is None or y is None:
            continue
        try:
            chunks.append(f"({float(x):.2f},{float(y):.2f})")
        except (TypeError, ValueError):
            continue
    if not chunks:
        return ""
    return "，孔中心归一化位置约为" + "、".join(chunks)


def get_nested(data: dict[str, Any], path: tuple[str, ...]) -> Any:
    current: Any = data
    for key in path:
        if not isinstance(current, dict):
            return None
        current = current.get(key)
    return current


def first_int(data: dict[str, Any], *, keys: tuple[str, ...], fallback: int) -> int:
    if not isinstance(data, dict):
        return fallback
    for key in keys:
        value = data.get(key)
        if value is not None:
            return int_value(value, fallback)
    for value in data.values():
        if isinstance(value, dict):
            found = first_int(value, keys=keys, fallback=-1)
            if found >= 0:
                return found
    return fallback


def first_present(data: dict[str, Any], *keys: str) -> Any:
    if not isinstance(data, dict):
        return None
    for key in keys:
        value = data.get(key)
        if value is not None and value != "":
            return value
    return None


def positive_float(value: Any, default: float) -> float:
    number = float_value(value, default)
    if number <= 0:
        return float(default)
    return number


def float_value(value: Any, default: float) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return float(default)


def int_value(value: Any, default: int) -> int:
    try:
        return int(round(float(value)))
    except (TypeError, ValueError):
        return int(default)


def fmt(value: Any) -> str:
    number = float(value)
    if abs(number - round(number)) < 1e-9:
        return str(int(round(number)))
    return f"{number:.3f}".rstrip("0").rstrip(".")


def fmt_int(value: Any) -> int:
    return int(round(float(value)))


def validate_canonical_text(result: dict[str, Any]) -> dict[str, Any]:
    task_type = result["matched_task_type"]
    canonical_text = result["canonical_text"]
    if task_type == UNSUPPORTED:
        if canonical_text:
            return {
                "ok": False,
                "status": "generic_text_only",
                "error": "Generated generic natural-language CAD text, but no current downstream policy can execute this task type.",
            }
        return {
            "ok": False,
            "status": "unsupported",
            "error": "VLM did not map the image to a supported downstream task type.",
        }
    if not canonical_text:
        return {"ok": False, "status": "empty_canonical_text", "error": "No canonical_text was generated."}
    if not (PROJECT_ROOT / "infer_cad_tool_policy.py").exists():
        return {
            "ok": False,
            "status": "project_root_missing_policy",
            "error": f"infer_cad_tool_policy.py was not found under project root: {PROJECT_ROOT}",
        }

    if str(PROJECT_ROOT) not in sys.path:
        sys.path.insert(0, str(PROJECT_ROOT))
    from infer_cad_tool_policy import TASK_POLICIES

    policy = TASK_POLICIES.get(task_type)
    if policy is None:
        return {"ok": False, "status": "unknown_task_type", "error": f"Unsupported task type: {task_type}"}
    try:
        params = policy.parse_params(canonical_text)
        derived = policy.compute_derived(params)
        operations = policy.build_operations(params)
    except Exception as exc:
        return {"ok": False, "status": "parse_failed", "error": str(exc)}
    return {
        "ok": True,
        "status": "validated",
        "task_type": task_type,
        "param_spec": params,
        "derived_spec": derived,
        "operation_count": len(operations),
    }


def freecad_server_online(host: str, port: int, timeout: float = 0.35) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def run_downstream(
    *,
    task_type: str,
    canonical_text: str,
    log_file: Path,
    freecad: bool,
    freecad_host: str,
    freecad_port: int,
    timeout: float,
) -> dict[str, Any]:
    if freecad and not freecad_server_online(freecad_host, freecad_port):
        return {
            "requested": True,
            "executed": False,
            "ok": False,
            "error": f"FreeCAD macro server is not reachable at {freecad_host}:{freecad_port}",
        }

    cmd = [
        sys.executable,
        str(PROJECT_ROOT / "infer_cad_tool_policy.py"),
        "--task-type",
        task_type,
        "--task",
        canonical_text,
        "--execution-policy",
        "oracle",
        "--skip-model",
        "--max-steps",
        "0",
        "--log-file",
        str(log_file),
    ]
    if not freecad:
        cmd.insert(-2, "--dry-run")

    result = subprocess.run(
        cmd,
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=timeout,
        check=False,
    )
    return {
        "requested": True,
        "executed": True,
        "ok": result.returncode == 0,
        "mode": "freecad" if freecad else "dry_run",
        "command": cmd,
        "returncode": result.returncode,
        "log_file": str(log_file),
        "stdout_tail": tail_text(result.stdout),
        "stderr_tail": tail_text(result.stderr),
    }


def tail_text(text: str, max_chars: int = 6000) -> str:
    if len(text) <= max_chars:
        return text
    return text[-max_chars:]


def default_output_path(image_path: Path) -> Path:
    safe_stem = "".join(char if char.isalnum() or char in {"-", "_"} else "_" for char in image_path.stem)
    return PROJECT_ROOT / "outputs" / "vision_quick" / f"{safe_stem}_{utc_now_id()}.json"


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def build_error_output(
    *,
    image_path: Path,
    response_source: str,
    base_url: str,
    model: str,
    raw_text: str,
    raw_response: dict[str, Any],
    retry_info: dict[str, Any],
    repair_info: dict[str, Any] | None,
    error: str,
) -> dict[str, Any]:
    result = {
        "detected_category": "",
        "matched_task_type": UNSUPPORTED,
        "candidate_task_types": [],
        "visual_spec": {},
        "generic_cad_spec": {},
        "estimated_ratios": {},
        "param_patch": {},
        "completed_param_patch": {},
        "missing_info": [error],
        "canonical_text": "",
        "is_executable_by_current_planner": False,
        "canonical_text_source": "vlm_json_parse_failed",
        "script_reasoning": ["VLM output could not be parsed as JSON; no next-step text generated."],
        "vlm_canonical_text": "",
        "confidence": 0.0,
    }
    return {
        "schema_version": SCHEMA_VERSION,
        "created_at_utc": _dt.datetime.now(_dt.timezone.utc).isoformat(),
        "image_path": str(image_path),
        "next_step_input_text": "",
        "generation_flow": {
            "stage_1": "VLM extracts detailed visual JSON: visual_spec, candidate_task_types, param_patch, generic_cad_spec.",
            "stage_2": "Script builds next_step_input_text from matched_task_type and param_patch.",
            "canonical_text_source": "vlm_json_parse_failed",
            "script_reasoning": result["script_reasoning"],
        },
        "vlm": {
            "source": response_source,
            "base_url": base_url,
            "model": model,
            "raw_text": raw_text,
            "raw_response": raw_response,
            "retry": retry_info,
            "repair": repair_info or {"attempted": False},
        },
        "result": result,
        "validation": {"ok": False, "status": "vlm_json_parse_failed", "error": error},
        "downstream": {"requested": False, "executed": False},
    }


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Quick universal image-to-CAD-text validation sidecar.")
    parser.add_argument("--image", required=True, help="Input image path.")
    parser.add_argument("--out", default="", help="Output JSON path. Defaults to outputs/vision_quick/<image>_<time>.json")
    parser.add_argument(
        "--project-root",
        default=os.environ.get("PHYCLAW_PROJECT_ROOT", ""),
        help="Optional Phyclaw project root containing infer_cad_tool_policy.py for validation/downstream runs.",
    )
    parser.add_argument("--run-downstream", action="store_true", help="Run infer_cad_tool_policy.py after parser validation.")
    parser.add_argument("--freecad", action="store_true", help="Run downstream with real FreeCAD execution instead of dry-run.")
    parser.add_argument("--freecad-host", default="127.0.0.1")
    parser.add_argument("--freecad-port", type=int, default=10430)
    parser.add_argument("--api-key", default=os.environ.get("VISION_VLM_API_KEY", ""))
    parser.add_argument("--base-url", default=os.environ.get("VISION_VLM_BASE_URL", "https://api.openai.com/v1"))
    parser.add_argument("--model", default=os.environ.get("VISION_VLM_MODEL", ""))
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--max-tokens", type=int, default=4096)
    parser.add_argument("--vlm-timeout", type=float, default=90.0)
    parser.add_argument(
        "--skip-generic-text-agent",
        action="store_true",
        help="For unsupported images, skip the second-stage VLM agent and use deterministic script fallback only.",
    )
    parser.add_argument("--downstream-timeout", type=float, default=600.0)
    parser.add_argument(
        "--mock-response-json",
        default="",
        help="Offline test hook: raw JSON string or path to a JSON file shaped like the VLM payload.",
    )
    return parser


def main() -> int:
    global PROJECT_ROOT
    args = build_arg_parser().parse_args()
    if args.project_root:
        PROJECT_ROOT = Path(args.project_root).expanduser().resolve()
    image_path = Path(args.image).expanduser().resolve()
    if not image_path.exists():
        raise SystemExit(f"Image not found: {image_path}")
    if not image_path.is_file():
        raise SystemExit(f"Image path is not a file: {image_path}")

    out_path = Path(args.out).expanduser().resolve() if args.out else default_output_path(image_path)
    response_source = "mock" if args.mock_response_json else "vlm"

    if args.mock_response_json:
        raw_response, raw_text = load_mock_response(args.mock_response_json)
    else:
        if not args.api_key:
            raise SystemExit("Missing VISION_VLM_API_KEY. Set it or pass --api-key.")
        if not args.model:
            raise SystemExit("Missing VISION_VLM_MODEL. Set it or pass --model.")
        raw_response, raw_text = call_vlm(
            image_path=image_path,
            api_key=args.api_key,
            base_url=args.base_url,
            model=args.model,
            temperature=args.temperature,
            max_tokens=args.max_tokens,
            timeout=args.vlm_timeout,
        )

    retry_info: dict[str, Any] = {"attempted": False}
    if not args.mock_response_json and should_retry_compact(raw_response, raw_text):
        initial_response = raw_response
        initial_text = raw_text
        initial_finish_reason = first_choice_finish_reason(initial_response)
        try:
            retry_response, retry_text = call_vlm_compact(
                image_path=image_path,
                api_key=args.api_key,
                base_url=args.base_url,
                model=args.model,
                temperature=args.temperature,
                max_tokens=max(args.max_tokens, 4096),
                timeout=args.vlm_timeout,
            )
            retry_info = {
                "attempted": True,
                "ok": True,
                "reason": "initial_empty_or_length",
                "initial_finish_reason": initial_finish_reason,
                "raw_text_before_retry": initial_text,
                "initial_response": initial_response,
                "retry_text": retry_text,
                "retry_response": retry_response,
            }
            raw_response, raw_text = retry_response, retry_text
        except Exception as retry_exc:
            retry_info = {
                "attempted": True,
                "ok": False,
                "reason": "initial_empty_or_length",
                "initial_finish_reason": initial_finish_reason,
                "raw_text_before_retry": initial_text,
                "initial_response": initial_response,
                "retry_error": str(retry_exc),
            }

    repair_info: dict[str, Any] | None = None
    try:
        vlm_payload = extract_json_object(raw_text)
    except Exception as exc:
        if not args.mock_response_json and args.api_key and args.model and raw_text.strip():
            try:
                repair_response, repair_text = call_json_repair(
                    raw_text=raw_text,
                    api_key=args.api_key,
                    base_url=args.base_url,
                    model=args.model,
                    temperature=0.0,
                    max_tokens=max(args.max_tokens, 4096),
                    timeout=args.vlm_timeout,
                )
                vlm_payload = extract_json_object(repair_text)
                repair_info = {
                    "attempted": True,
                    "ok": True,
                    "raw_text_before_repair": raw_text,
                    "repair_text": repair_text,
                    "repair_response": repair_response,
                    "initial_error": str(exc),
                }
                raw_text = repair_text
            except Exception as repair_exc:
                repair_info = {
                    "attempted": True,
                    "ok": False,
                    "raw_text_before_repair": raw_text,
                    "initial_error": str(exc),
                    "repair_error": str(repair_exc),
                }
        if repair_info is None or not repair_info.get("ok"):
            error = f"Could not parse VLM JSON: {exc}"
            if repair_info and repair_info.get("repair_error"):
                error += f"; repair failed: {repair_info['repair_error']}"
            raw_response_with_details = dict(raw_response)
            raw_response_with_details["_retry"] = retry_info
            if repair_info:
                raw_response_with_details["_repair"] = repair_info
            output = build_error_output(
                image_path=image_path,
                response_source=response_source,
                base_url=args.base_url,
                model=args.model,
                raw_text=raw_text,
                raw_response=raw_response_with_details,
                retry_info=retry_info,
                repair_info=repair_info,
                error=error,
            )
            write_json(out_path, output)
            print(f"output: {out_path}")
            print("matched_task_type: unsupported")
            print("validation: vlm_json_parse_failed ok=False")
            print("error: Could not parse a JSON object from VLM text; raw_text was saved in the JSON output.")
            return 1

    matched_for_agent = str(vlm_payload.get("matched_task_type") or UNSUPPORTED).strip().lower()
    if matched_for_agent not in SUPPORTED_TASK_TYPES:
        matched_for_agent = UNSUPPORTED
    generic_text_agent_info: dict[str, Any] = {"attempted": False}
    generic_text_payload: dict[str, Any] | None = None
    if (
        matched_for_agent == UNSUPPORTED
        and not args.mock_response_json
        and not args.skip_generic_text_agent
        and args.api_key
        and args.model
    ):
        try:
            agent_response, agent_text = call_generic_text_agent(
                vlm_payload=vlm_payload,
                api_key=args.api_key,
                base_url=args.base_url,
                model=args.model,
                temperature=0.0,
                max_tokens=max(args.max_tokens, 4096),
                timeout=args.vlm_timeout,
            )
            generic_text_payload = extract_json_object(agent_text)
            generic_text_agent_info = {
                "attempted": True,
                "ok": True,
                "raw_text": agent_text,
                "raw_response": agent_response,
                "payload": generic_text_payload,
            }
        except Exception as agent_exc:
            generic_text_agent_info = {
                "attempted": True,
                "ok": False,
                "error": str(agent_exc),
            }

    result = normalize_vlm_result(vlm_payload, generic_text_payload=generic_text_payload)
    validation = validate_canonical_text(result)

    downstream = {"requested": bool(args.run_downstream or args.freecad), "executed": False}
    if args.run_downstream or args.freecad:
        if validation.get("ok"):
            downstream_log = out_path.with_name(f"{out_path.stem}_trajectory.json")
            downstream = run_downstream(
                task_type=result["matched_task_type"],
                canonical_text=result["canonical_text"],
                log_file=downstream_log,
                freecad=bool(args.freecad),
                freecad_host=args.freecad_host,
                freecad_port=args.freecad_port,
                timeout=args.downstream_timeout,
            )
        else:
            if validation.get("status") == "generic_text_only":
                error = "Generic text was generated, but no current downstream policy can execute this unsupported task type."
            else:
                error = "Parser validation did not pass; downstream execution skipped."
            downstream = {"requested": True, "executed": False, "ok": False, "error": error}

    output = {
        "schema_version": SCHEMA_VERSION,
        "created_at_utc": _dt.datetime.now(_dt.timezone.utc).isoformat(),
        "image_path": str(image_path),
        "next_step_input_text": result["canonical_text"],
        "generation_flow": {
            "stage_1": "VLM extracts detailed visual JSON: visual_spec, candidate_task_types, param_patch, generic_cad_spec.",
            "stage_2": "Script builds next_step_input_text from matched_task_type and param_patch.",
            "canonical_text_source": result.get("canonical_text_source"),
            "script_reasoning": result.get("script_reasoning", []),
        },
        "vlm": {
            "source": response_source,
            "base_url": args.base_url,
            "model": args.model,
            "raw_text": raw_text,
            "raw_response": raw_response,
            "retry": retry_info,
            "repair": repair_info or {"attempted": False},
            "generic_text_agent": generic_text_agent_info,
        },
        "result": result,
        "validation": validation,
        "downstream": downstream,
    }
    write_json(out_path, output)

    print(f"output: {out_path}")
    print(f"matched_task_type: {result['matched_task_type']}")
    if result["canonical_text"]:
        print(f"canonical_text: {result['canonical_text']}")
    print(f"validation: {validation.get('status')} ok={validation.get('ok')}")
    if downstream.get("requested"):
        print(f"downstream: executed={downstream.get('executed')} ok={downstream.get('ok')}")

    if downstream.get("requested") and not downstream.get("ok"):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

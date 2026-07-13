#!/usr/bin/env python3
"""Validate a build-freecad-primitives JSON command plan.

This script does not connect to FreeCAD and does not execute modeling commands.
It checks a command plan against references/primitive-command-manifest.json and
prints normalized shell commands that can be executed from the skill root.
"""

from __future__ import annotations

import argparse
import json
import shlex
import sys
from pathlib import Path
from typing import Any


SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_MANIFEST = SCRIPT_DIR.parent / "references" / "primitive-command-manifest.json"


class PlanError(Exception):
    pass


def load_json(path: str) -> Any:
    if path == "-":
        return json.load(sys.stdin)
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def load_manifest(path: Path) -> dict[str, Any]:
    with open(path, "r", encoding="utf-8") as handle:
        manifest = json.load(handle)
    commands = manifest.get("commands")
    if not isinstance(commands, dict):
        raise PlanError("manifest missing object field: commands")
    return manifest


def normalize_arg(value: Any, arg_def: dict[str, Any]) -> Any:
    expected = arg_def.get("type")
    name = arg_def.get("name", "<unknown>")

    if expected == "float":
        if isinstance(value, bool):
            raise PlanError(f"{name} must be float, got bool")
        try:
            return float(value)
        except (TypeError, ValueError) as exc:
            raise PlanError(f"{name} must be float") from exc

    if expected == "int":
        if isinstance(value, bool):
            raise PlanError(f"{name} must be int, got bool")
        if isinstance(value, int):
            return value
        if isinstance(value, str):
            try:
                parsed = int(value)
            except ValueError as exc:
                raise PlanError(f"{name} must be int") from exc
            if str(parsed) == value or value.strip() == str(parsed):
                return parsed
        raise PlanError(f"{name} must be int")

    if expected == "bool":
        if isinstance(value, bool):
            return value
        if isinstance(value, str) and value.lower() in {"true", "false"}:
            return value.lower() == "true"
        raise PlanError(f"{name} must be bool")

    if expected == "json":
        if isinstance(value, str):
            return value
        return json.dumps(value, separators=(",", ":"))

    if expected == "string":
        if value is None:
            raise PlanError(f"{name} must be string")
        return str(value)

    raise PlanError(f"{name} has unsupported manifest type: {expected}")


def validate_choice(value: Any, arg_def: dict[str, Any]) -> None:
    choices = arg_def.get("choices")
    if choices is not None and value not in choices:
        name = arg_def.get("name", "<unknown>")
        expected = ", ".join(str(choice) for choice in choices)
        raise PlanError(f"{name} must be one of: {expected}")


def validate_command(
    command: dict[str, Any],
    command_index: int,
    command_defs: dict[str, Any],
    known_objects: set[str],
) -> str:
    script = command.get("script")
    if not isinstance(script, str):
        raise PlanError(f"commands[{command_index}].script must be a string")
    if script not in command_defs:
        raise PlanError(f"commands[{command_index}] uses unknown script: {script}")

    raw_args = command.get("args", {})
    if not isinstance(raw_args, dict):
        raise PlanError(f"commands[{command_index}].args must be an object")

    command_def = command_defs[script]
    arg_defs = command_def.get("args", [])
    arg_defs_by_name = {
        arg_def["name"]: arg_def
        for arg_def in arg_defs
        if isinstance(arg_def, dict) and isinstance(arg_def.get("name"), str)
    }

    unknown_args = sorted(set(raw_args) - set(arg_defs_by_name))
    if unknown_args:
        joined = ", ".join(unknown_args)
        raise PlanError(f"{script} has unknown args: {joined}")

    effective_args: dict[str, Any] = {}
    for arg_def in arg_defs:
        name = arg_def["name"]
        if name in raw_args:
            value = raw_args[name]
        elif arg_def.get("required"):
            raise PlanError(f"{script} missing required arg: {name}")
        else:
            value = arg_def.get("default")

        if value is None:
            effective_args[name] = None
            continue

        normalized = normalize_arg(value, arg_def)
        validate_choice(normalized, arg_def)
        effective_args[name] = normalized

    for dep_arg in command_def.get("depends_on_args", []):
        dep_value = effective_args.get(dep_arg)
        if dep_value is None:
            raise PlanError(f"{script} dependency arg has no value: {dep_arg}")
        dep_name = str(dep_value)
        if dep_name not in known_objects:
            raise PlanError(
                f"{script} references unknown object via {dep_arg}: {dep_name}",
            )

    create_arg = command_def.get("creates_arg")
    if create_arg:
        created_value = effective_args.get(create_arg)
        if created_value is None:
            raise PlanError(f"{script} creates_arg has no value: {create_arg}")
        known_objects.add(str(created_value))

    return build_shell_command(script, arg_defs, effective_args)


def build_shell_command(
    script: str,
    arg_defs: list[dict[str, Any]],
    effective_args: dict[str, Any],
) -> str:
    parts = ["python3", script]
    for arg_def in arg_defs:
        name = arg_def["name"]
        value = effective_args.get(name)
        if value is None:
            continue
        if arg_def.get("type") == "bool":
            if value:
                parts.append(f"--{name}")
            continue
        parts.append(f"--{name}")
        parts.append(shlex.quote(format_value(value)))
    return " ".join(parts)


def format_value(value: Any) -> str:
    if isinstance(value, float):
        if value.is_integer():
            return str(int(value))
        return repr(value)
    return str(value)


def validate_plan(plan: dict[str, Any], manifest: dict[str, Any]) -> list[str]:
    commands = plan.get("commands")
    if not isinstance(commands, list):
        raise PlanError("plan must contain a commands array")

    existing_objects = plan.get("existing_objects", [])
    if not isinstance(existing_objects, list) or not all(
        isinstance(item, str) for item in existing_objects
    ):
        raise PlanError("existing_objects must be an array of strings")

    known_objects = set(existing_objects)
    command_defs = manifest["commands"]
    shell_commands = []
    for index, command in enumerate(commands):
        if not isinstance(command, dict):
            raise PlanError(f"commands[{index}] must be an object")
        shell_commands.append(
            validate_command(command, index, command_defs, known_objects),
        )
    return shell_commands


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate a primitive command plan without running FreeCAD.",
    )
    parser.add_argument(
        "--plan",
        default="-",
        help="Path to command plan JSON, or '-' for stdin.",
    )
    parser.add_argument(
        "--manifest",
        default=str(DEFAULT_MANIFEST),
        help="Path to primitive-command-manifest.json.",
    )
    args = parser.parse_args()

    try:
        plan = load_json(args.plan)
        if not isinstance(plan, dict):
            raise PlanError("plan root must be an object")
        manifest = load_manifest(Path(args.manifest))
        commands = validate_plan(plan, manifest)
    except (OSError, json.JSONDecodeError, PlanError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    for command in commands:
        print(command)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

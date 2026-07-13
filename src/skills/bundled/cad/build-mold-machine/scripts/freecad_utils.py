from __future__ import annotations

import socket
from typing import Any


def send_to_freecad(code: str) -> str:
    try:
        client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        client.connect(("127.0.0.1", 10430))
        client.send(code.encode("utf-8"))
        response = client.recv(4096).decode("utf-8")
        client.close()
        return response
    except Exception as exc:
        return f"Error: 无法连接至 FreeCAD 宏服务器。错误信息: {exc}"


def py_string(value: Any) -> str:
    return repr(str(value))


def bool_literal(value: bool) -> str:
    return "True" if value else "False"


def print_result(result: str, success_message: str) -> None:
    if "Success" in result or result.strip() == "":
        print(success_message)
    else:
        print(f"【执行失败】: {result.strip()}")

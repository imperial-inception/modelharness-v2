"""Verification tests for the open-source Cameo MCP Push Bridge (`integrations/cameo_mcp_push.py`)."""

from __future__ import annotations

import json
import threading
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import pytest

from integrations.cameo_mcp_push import push_sysml_to_cameo_mcp

REPO_ROOT = Path(__file__).resolve().parent.parent
PILOT1_SYSML = REPO_ROOT / "tests" / "golden" / "pilot1_fmc_cas.sysml"
BROKEN_MH03 = REPO_ROOT / "tests" / "broken_models" / "broken_mh03_backwards_conjugation.sysml"


class _MockCameoMCPServer(ThreadingHTTPServer):
    allow_reuse_address = True

    def __init__(self, tools: list[dict[str, Any]]) -> None:
        self.mock_tools = tools
        self.called_tools: list[tuple[str, dict[str, Any]]] = []
        super().__init__(("127.0.0.1", 0), _MockMCPHandler)


class _MockMCPHandler(BaseHTTPRequestHandler):
    server: _MockCameoMCPServer

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return

    def do_POST(self) -> None:  # noqa: N802
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length).decode("utf-8"))
        method = body.get("method")
        req_id = body.get("id")

        if method == "initialize":
            result: Any = {"protocolVersion": "2025-03-26", "serverInfo": {"name": "mock-cameo-mcp", "version": "1.0"}}
        elif method == "notifications/initialized":
            self.send_response(HTTPStatus.ACCEPTED)
            self.end_headers()
            return
        elif method == "tools/list":
            result = {"tools": self.server.mock_tools}
        elif method == "tools/call":
            p = body.get("params", {})
            tname = p["name"]
            targs = p.get("arguments", {})
            self.server.called_tools.append((tname, targs))
            result = {"content": [{"type": "text", "text": f"OK:{tname}"}]}
        else:
            result = {}

        resp_bytes = json.dumps({"jsonrpc": "2.0", "id": req_id, "result": result}).encode("utf-8")
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(resp_bytes)))
        self.send_header("Mcp-Session-Id", "mock-session-1")
        self.end_headers()
        self.wfile.write(resp_bytes)


def test_cameo_mcp_push_sysml2_textual_import_and_validation_gate() -> None:
    # 1. Refuses broken MH-03 model before touching Cameo
    with pytest.raises(ValueError, match="Refusing to push invalid model"):
        push_sysml_to_cameo_mcp(BROKEN_MH03, offline_plan=True)

    # 2. Mock `millserd/Cameo-mcp-full` exposing a SysML v2 textual import tool
    srv = _MockCameoMCPServer(
        tools=[
            {
                "name": "sysml2_import_text",
                "description": "Import SysML v2 textual notation into open Cameo 2026x project.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "sysml_text": {"type": "string"},
                        "target_package": {"type": "string"},
                    },
                },
            }
        ]
    )
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        res = push_sysml_to_cameo_mcp(
            PILOT1_SYSML,
            mcp_url=f"http://127.0.0.1:{port}/mcp",
            target_package="DESE_TestCases",
            mode="auto",
            execute=True,
        )
        assert res["ok"] is True and res["executed"] is True
        assert res["plan"]["mode"] == "sysml2_textual"
        assert len(srv.called_tools) == 1
        tname, targs = srv.called_tools[0]
        assert tname == "sysml2_import_text"
        assert targs["target_package"] == "DESE_TestCases"
        assert "package Pilot1_FMC_CAS" in targs["sysml_text"]
    finally:
        srv.shutdown()
        srv.server_close()


def test_cameo_mcp_push_sysml1_element_projection_fallback() -> None:
    # Mock `ajhcs/cameo-mcp-bridge` (SysML v1 element + relationship tools only)
    srv = _MockCameoMCPServer(
        tools=[
            {"name": "cameo_create_element", "description": "Create SysML v1 element", "inputSchema": {"type": "object", "properties": {}}},
            {"name": "cameo_create_relationship", "description": "Create SysML v1 relationship", "inputSchema": {"type": "object", "properties": {}}},
        ]
    )
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        res = push_sysml_to_cameo_mcp(
            PILOT1_SYSML,
            mcp_url=f"http://127.0.0.1:{port}/mcp",
            target_package="DESE_SysMLv1_Project",
            mode="auto",
            execute=True,
        )
        assert res["ok"] is True
        assert res["plan"]["mode"] == "sysml1_elements"
        # Should create packages, requirements, blocks, conjugated ports, test cases, satisfy, verify, derive
        called_names = [name for name, _ in srv.called_tools]
        assert "cameo_create_element" in called_names
        assert "cameo_create_relationship" in called_names
        assert any(args.get("stereotype") == "testCase" for _, args in srv.called_tools)
        assert any(args.get("isConjugated") is True for _, args in srv.called_tools)
    finally:
        srv.shutdown()
        srv.server_close()

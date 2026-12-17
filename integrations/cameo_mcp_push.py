"""ModelHarness v2.1 — Open-Source Cameo / CATIA Magic MCP Push Bridge (`integrations/cameo_mcp_push.py`).

Pushes any validated ModelHarness `.sysml` model / test case (e.g., into a DESE Cameo project)
over standard Model Context Protocol (MCP) JSON-RPC 2.0 Streamable HTTP — compatible with:
  - `millserd/Cameo-mcp-full` (default `http://127.0.0.1:18740/mcp`, SysML v2 + SysML v1)
  - `ajhcs/cameo-mcp-bridge` (HTTP MCP bridge, SysML v1 element & requirement creation)
  - Any MCP-compliant Cameo / CATIA Magic server exposing `tools/list` + `tools/call`.

Safety Guardrails:
  1. Always parses via real Open-MBEE `sysml-sdk` (`core/parser_adapter.py`, zero regex).
  2. Always runs Layer 4 validation (`MH-01`..`MH-14`) BEFORE pushing; refuses broken models unless `--force`.
  3. Safe dry-run by default; pass `--execute` to actually invoke write tools on the open Cameo project.
  4. Zero new third-party dependencies (uses Python stdlib `urllib.request` + `json`).
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal, Sequence

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from core.pack_loader import PackRegistry
from core.parser_adapter import LoadedModel, load_sysml_model
from validation.rules import ValidationProfile, ValidationReport, validate_loaded_model

DEFAULT_CAMEO_MCP_URL = "http://127.0.0.1:18740/mcp"


class MCPClientError(RuntimeError):
    """Raised on MCP transport, handshake, or JSON-RPC error responses."""


class StreamableHTTPMCPClient:
    """Minimal pure-stdlib MCP JSON-RPC 2.0 Streamable HTTP client (supports JSON and SSE responses)."""

    def __init__(
        self,
        url: str = DEFAULT_CAMEO_MCP_URL,
        *,
        bearer_token: str = "",
        timeout: float = 30.0,
    ) -> None:
        self.url = url.rstrip("/")
        self.bearer_token = bearer_token.strip()
        self.timeout = timeout
        self.session_id: str | None = None
        self._req_id = 0

    def _headers(self) -> dict[str, str]:
        hdrs = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        }
        if self.bearer_token:
            hdrs["Authorization"] = f"Bearer {self.bearer_token}"
        if self.session_id:
            hdrs["Mcp-Session-Id"] = self.session_id
        return hdrs

    def _decode_response(self, raw: bytes, content_type: str) -> dict[str, Any]:
        text = raw.decode("utf-8", errors="replace").strip()
        if not text:
            return {}
        if "text/event-stream" in content_type.lower() or text.startswith("event:") or text.startswith("data:"):
            # Extract last JSON-RPC data frame from SSE stream
            last_obj: dict[str, Any] = {}
            for line in text.splitlines():
                if line.startswith("data:"):
                    payload = line[5:].strip()
                    if payload:
                        try:
                            last_obj = json.loads(payload)
                        except json.JSONDecodeError:
                            continue
            return last_obj
        return json.loads(text)

    def _rpc(self, method: str, params: dict[str, Any] | None = None, *, is_notification: bool = False) -> dict[str, Any]:
        body: dict[str, Any] = {"jsonrpc": "2.0", "method": method}
        if not is_notification:
            self._req_id += 1
            body["id"] = self._req_id
        if params is not None:
            body["params"] = params

        req = urllib.request.Request(
            self.url,
            data=json.dumps(body).encode("utf-8"),
            headers=self._headers(),
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                sid = resp.headers.get("Mcp-Session-Id") or resp.headers.get("mcp-session-id")
                if sid:
                    self.session_id = sid
                ctype = resp.headers.get("Content-Type", "")
                parsed = self._decode_response(resp.read(), ctype)
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode("utf-8", errors="replace")[:400]
            raise MCPClientError(f"MCP HTTP {exc.code} on {method} ({self.url}): {err_body}") from exc
        except urllib.error.URLError as exc:
            raise MCPClientError(
                f"Cannot reach Cameo MCP server at {self.url}: {exc.reason}. "
                "Ensure CATIA Magic / Cameo is open with the MCP plugin active (e.g., MCP > MCP Server Status)."
            ) from exc

        if "error" in parsed and parsed["error"]:
            raise MCPClientError(f"MCP JSON-RPC error on {method}: {parsed['error']}")
        return parsed.get("result", parsed)

    def initialize(self) -> dict[str, Any]:
        res = self._rpc(
            "initialize",
            {
                "protocolVersion": "2025-03-26",
                "capabilities": {},
                "clientInfo": {"name": "ModelHarness-Cameo-Push", "version": "2.1.0"},
            },
        )
        try:
            self._rpc("notifications/initialized", {}, is_notification=True)
        except MCPClientError:
            pass
        return res

    def list_tools(self) -> list[dict[str, Any]]:
        res = self._rpc("tools/list", {})
        tools = res.get("tools", [])
        return list(tools) if isinstance(tools, list) else []

    def call_tool(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        return self._rpc("tools/call", {"name": name, "arguments": arguments})


@dataclass(frozen=True)
class PushStep:
    step_index: int
    action: str
    tool_name: str
    arguments: dict[str, Any]
    description: str


@dataclass
class PushPlan:
    model_path: str
    package_name: str
    mode: Literal["sysml2_textual", "sysml1_elements"]
    target_package: str
    validation_passed: bool
    validation_errors: list[str] = field(default_factory=list)
    discovered_tool_count: int = 0
    steps: list[PushStep] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "model_path": self.model_path,
            "package_name": self.package_name,
            "mode": self.mode,
            "target_package": self.target_package,
            "validation_passed": self.validation_passed,
            "validation_errors": self.validation_errors,
            "discovered_tool_count": self.discovered_tool_count,
            "warnings": self.warnings,
            "step_count": len(self.steps),
            "steps": [
                {
                    "step_index": s.step_index,
                    "action": s.action,
                    "tool_name": s.tool_name,
                    "description": s.description,
                    "arguments": s.arguments,
                }
                for s in self.steps
            ],
        }


def _short(qname: str | None) -> str:
    if not qname:
        return ""
    return qname.split(".")[-1].split("::")[-1]


def _pick_tool(tools: Sequence[dict[str, Any]], include_any: Sequence[str], require_all: Sequence[str] = ()) -> dict[str, Any] | None:
    """Find the best matching MCP tool from `tools/list` by name/description keywords."""
    for t in tools:
        name = str(t.get("name") or "").lower()
        desc = str(t.get("description") or "").lower()
        blob = f"{name} {desc}"
        if all(r.lower() in blob for r in require_all) and any(inc.lower() in name for inc in include_any):
            return t
    for t in tools:
        name = str(t.get("name") or "").lower()
        desc = str(t.get("description") or "").lower()
        blob = f"{name} {desc}"
        if all(r.lower() in blob for r in require_all) and any(inc.lower() in blob for inc in include_any):
            return t
    return None


def _match_arg_name(tool: dict[str, Any] | None, candidates: Sequence[str], default: str) -> str:
    props = (tool or {}).get("inputSchema", {}).get("properties", {}) if isinstance(tool, dict) else {}
    if isinstance(props, dict):
        lower_map = {k.lower(): k for k in props.keys()}
        for cand in candidates:
            if cand.lower() in lower_map:
                return lower_map[cand.lower()]
    return default


def build_push_plan(
    loaded: LoadedModel,
    report: ValidationReport,
    sysml_text: str,
    *,
    tools: Sequence[dict[str, Any]] = (),
    mode: Literal["auto", "sysml2", "sysml1"] = "auto",
    target_package: str = "DESE_Imported_TestCases",
    tool_override: str | None = None,
) -> PushPlan:
    """Compile a validated `LoadedModel` AST into an ordered MCP tool-call plan for Cameo."""
    pkg_name = report.target_packages[0] if report.target_packages else loaded.source_path.stem
    val_errs = [f"[{f.rule_id}] {f.element}: {f.message}" for f in report.errors]

    # Discover whether the connected Cameo MCP server supports direct SysML v2 textual import
    v2_import_tool = (
        next((t for t in tools if t.get("name") == tool_override), None)
        if tool_override
        else _pick_tool(
            tools,
            include_any=("import_text", "import_sysml", "parse_text", "import_textual", "load_text", "import"),
            require_all=("sysml",),
        )
    )
    if v2_import_tool is None and tool_override is None:
        v2_import_tool = _pick_tool(tools, include_any=("v2_import", "sysml2_import", "import_kerml"))

    use_sysml2 = mode == "sysml2" or (mode == "auto" and (v2_import_tool is not None or not tools))

    if use_sysml2:
        tname = tool_override or (str(v2_import_tool.get("name")) if v2_import_tool else "sysml2_import_text")
        text_key = _match_arg_name(v2_import_tool, ("text", "sysml_text", "content", "source", "code", "textual_notation"), "text")
        pkg_key = _match_arg_name(v2_import_tool, ("target_package", "package_name", "parent_package", "parent_id", "owner"), "target_package")
        args: dict[str, Any] = {text_key: sysml_text}
        if target_package:
            args[pkg_key] = target_package
        # Include `dryRun: false` / `allowWrite: true` only if the tool's schema explicitly declares them
        schema_props = (v2_import_tool or {}).get("inputSchema", {}).get("properties", {})
        if isinstance(schema_props, dict):
            if "dryRun" in schema_props:
                args["dryRun"] = False
            if "allowWrite" in schema_props:
                args["allowWrite"] = True

        warnings: list[str] = []
        if not tools:
            warnings.append("Offline plan generated without live `tools/list`; verify exact tool name with `--discover`.")
        return PushPlan(
            model_path=str(loaded.source_path),
            package_name=pkg_name,
            mode="sysml2_textual",
            target_package=target_package,
            validation_passed=report.passed,
            validation_errors=val_errs,
            discovered_tool_count=len(tools),
            warnings=warnings,
            steps=[
                PushStep(
                    step_index=1,
                    action="import_sysml2_package",
                    tool_name=tname,
                    arguments=args,
                    description=(
                        f"Import validated SysML v2 package '{pkg_name}' "
                        f"({len(loaded.requirements)} reqs, {len([p for p in loaded.parts if not p.is_definition])} parts, "
                        f"{len(loaded.flows)} flows, {len(loaded.verifies)} V&V cases) into '{target_package}'"
                    ),
                )
            ],
        )

    # SysML v1 element-by-element projection (for classic DESE Cameo SysML v1 projects!)
    create_el_tool = _pick_tool(tools, include_any=("create_element", "cameo_create_element", "add_element"))
    create_rel_tool = _pick_tool(tools, include_any=("create_relationship", "cameo_create_relationship", "create_link", "add_relationship"))
    el_tool_name = str(create_el_tool["name"]) if create_el_tool else "cameo_create_element"
    rel_tool_name = str(create_rel_tool["name"]) if create_rel_tool else "cameo_create_relationship"

    steps: list[PushStep] = []
    idx = 0

    def _add(action: str, tool: str, arguments: dict[str, Any], desc: str) -> None:
        nonlocal idx
        idx += 1
        steps.append(PushStep(step_index=idx, action=action, tool_name=tool, arguments=arguments, description=desc))

    # 1. Target Root Package & Sub-Packages
    _add(
        "create_package",
        el_tool_name,
        {"type": "Package", "name": pkg_name, "parent": target_package},
        f"Create root package '{pkg_name}' under '{target_package}'",
    )
    for sub_pkg in ("Requirements", "Logical", "Physical", "Verification"):
        _add(
            "create_package",
            el_tool_name,
            {"type": "Package", "name": sub_pkg, "parent": f"{target_package}::{pkg_name}"},
            f"Create sub-package '{sub_pkg}'",
        )

    # 2. Requirements
    req_parent = f"{target_package}::{pkg_name}::Requirements"
    for r in sorted(loaded.requirements, key=lambda x: x.req_id):
        _add(
            "create_requirement",
            el_tool_name,
            {
                "type": "Requirement",
                "stereotype": "Requirement",
                "name": r.name,
                "id": r.req_id,
                "text": r.doc_text,
                "parent": req_parent,
            },
            f"Insert Requirement '{r.req_id}' ({r.name})",
        )

    # 3. Physical Blocks + Ports (preserving conjugation!)
    phys_parent = f"{target_package}::{pkg_name}::Physical"
    containers = {loaded.context_container_name, loaded.logical_container_name}
    part_defs = sorted([p for p in loaded.parts if p.is_definition and p.name], key=lambda p: p.name)
    ports_by_owner: dict[str, list[Any]] = {}
    for po in loaded.ports:
        ports_by_owner.setdefault(_short(po.owner_qname), []).append(po)

    for pd in part_defs:
        _add(
            "create_block",
            el_tool_name,
            {"type": "Class", "stereotype": "Block", "name": pd.name, "parent": phys_parent},
            f"Insert SysML Block '{pd.name}'",
        )
        for po in ports_by_owner.get(pd.name, []):
            _add(
                "create_port",
                el_tool_name,
                {
                    "type": "Port",
                    "stereotype": "ProxyPort",
                    "name": po.name,
                    "portType": po.base_port_def_name or po.port_def_name or "",
                    "isConjugated": bool(po.is_conjugated),
                    "parent": f"{phys_parent}::{pd.name}",
                },
                f"Insert {'~Conjugated ' if po.is_conjugated else ''}Port '{pd.name}.{po.name}'",
            )

    # 4. Verification Test Cases & Relationships (`DeriveReqt`, `Satisfy`, `Verify`)
    ver_parent = f"{target_package}::{pkg_name}::Verification"
    for v in sorted(loaded.verifies, key=lambda x: x.verifier_qname):
        vname = _short(v.verifier_qname)
        req_obj = loaded.req_by_qname.get(v.requirement_qname)
        rid = req_obj.req_id if req_obj else _short(v.requirement_qname)
        _add(
            "create_test_case",
            el_tool_name,
            {
                "type": "Activity",
                "stereotype": "testCase",
                "name": vname,
                "documentation": f"IADT Method: {v.method or 'Test'} | DAL: {v.dal or '-'} | Verifies: {rid}",
                "parent": ver_parent,
            },
            f"Insert Verification TestCase '{vname}' [{v.method or 'Test'}]",
        )
        _add(
            "create_verify",
            rel_tool_name,
            {
                "type": "Verify",
                "source": f"{ver_parent}::{vname}",
                "target": f"{req_parent}::{req_obj.name if req_obj else rid}",
            },
            f"Link «verify» {vname} -> {rid}",
        )

    for s in loaded.satisfies:
        req_obj = loaded.req_by_qname.get(s.requirement_qname)
        sat_part = _short(s.satisfying_qname)
        if req_obj and sat_part and sat_part not in containers:
            _add(
                "create_satisfy",
                rel_tool_name,
                {
                    "type": "Satisfy",
                    "source": f"{phys_parent}::{sat_part}",
                    "target": f"{req_parent}::{req_obj.name}",
                },
                f"Link «satisfy» {sat_part} -> {req_obj.req_id}",
            )

    for d in loaded.derivations:
        child = loaded.req_by_qname.get(d.derived_qname)
        parent = loaded.req_by_qname.get(d.original_qname)
        if child and parent:
            _add(
                "create_derive",
                rel_tool_name,
                {
                    "type": "DeriveReqt",
                    "source": f"{req_parent}::{child.name}",
                    "target": f"{req_parent}::{parent.name}",
                },
                f"Link «deriveReqt» {child.req_id} -> {parent.req_id}",
            )

    return PushPlan(
        model_path=str(loaded.source_path),
        package_name=pkg_name,
        mode="sysml1_elements",
        target_package=target_package,
        validation_passed=report.passed,
        validation_errors=val_errs,
        discovered_tool_count=len(tools),
        steps=steps,
    )


def execute_push_plan(client: StreamableHTTPMCPClient, plan: PushPlan) -> list[dict[str, Any]]:
    """Execute every step of `plan` against the live Cameo MCP server and collect receipts."""
    receipts: list[dict[str, Any]] = []
    for step in plan.steps:
        res = client.call_tool(step.tool_name, step.arguments)
        receipts.append(
            {
                "step_index": step.step_index,
                "action": step.action,
                "tool_name": step.tool_name,
                "description": step.description,
                "result": res,
            }
        )
    return receipts


def push_sysml_to_cameo_mcp(
    model_path: Path,
    *,
    mcp_url: str = DEFAULT_CAMEO_MCP_URL,
    bearer_token: str = "",
    target_package: str = "DESE_Imported_TestCases",
    mode: Literal["auto", "sysml2", "sysml1"] = "auto",
    profile: ValidationProfile = "general",
    pack_id: str | None = None,
    reqs_csv: Path | None = None,
    tool_override: str | None = None,
    execute: bool = False,
    offline_plan: bool = False,
    force: bool = False,
) -> dict[str, Any]:
    """Validate `model_path` with `sysml-sdk`, build an MCP push plan, and optionally execute it."""
    if not model_path.is_file():
        raise FileNotFoundError(f"SysML v2 model file not found: {model_path}")

    raw_sysml = model_path.read_text(encoding="utf-8")
    is_bundled = "_bundled.sysml" in model_path.name.lower() or (
        "package AvionicsLibrary" in raw_sysml and "package TraceabilityLibrary" in raw_sysml
    )
    pack = PackRegistry.load(pack_id) if pack_id else None
    extra_libs = list(pack.extra_library_files) if (pack is not None and not is_bundled) else None

    with load_sysml_model(
        model_path,
        include_workspace_libraries=not is_bundled,
        extra_library_files=extra_libs,
    ) as loaded:
        report = validate_loaded_model(loaded, profile=profile, reqs_csv_path=reqs_csv, pack=pack)
        if not report.passed and not force:
            errs = "; ".join(f"[{f.rule_id}] {f.message}" for f in report.errors)
            raise ValueError(
                f"Refusing to push invalid model '{model_path.name}' into Cameo ({len(report.errors)} error(s)): {errs}. "
                "Fix diagnostics first or pass --force to override."
            )

        tools: list[dict[str, Any]] = []
        client: StreamableHTTPMCPClient | None = None
        if not offline_plan:
            client = StreamableHTTPMCPClient(url=mcp_url, bearer_token=bearer_token)
            client.initialize()
            tools = client.list_tools()

        plan = build_push_plan(
            loaded,
            report,
            raw_sysml,
            tools=tools,
            mode=mode,
            target_package=target_package,
            tool_override=tool_override,
        )

    receipts: list[dict[str, Any]] = []
    if execute:
        if client is None:
            raise ValueError("Cannot combine --execute with --offline-plan.")
        receipts = execute_push_plan(client, plan)

    return {
        "ok": True,
        "executed": execute,
        "mcp_url": mcp_url,
        "plan": plan.to_dict(),
        "receipts": receipts,
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="cameo-mcp-push",
        description="Push a validated ModelHarness SysML v2 test case into an open CATIA Magic / Cameo project via MCP.",
    )
    parser.add_argument("model_file", type=Path, nargs="?", help="Path to validated .sysml file (e.g., outputs/pilot3_ccs/..._bundled.sysml).")
    parser.add_argument("--mcp-url", default=DEFAULT_CAMEO_MCP_URL, help=f"Cameo MCP HTTP endpoint (default: {DEFAULT_CAMEO_MCP_URL}).")
    parser.add_argument("--token", default="", help="Optional Bearer token if enabled in Cameo MCP Server Status.")
    parser.add_argument("--target-package", default="DESE_Imported_TestCases", help="Target package name in your Cameo project.")
    parser.add_argument("--mode", choices=("auto", "sysml2", "sysml1"), default="auto", help="Insertion mode: auto-detect, sysml2 textual import, or sysml1 element-by-element.")
    parser.add_argument("--profile", choices=("general", "strict"), default="general", help="Pre-push Layer 4 validation profile.")
    parser.add_argument("--pack", default=None, help="Optional Governance Pack ID (e.g., structured_slot_profile).")
    parser.add_argument("--reqs", type=Path, default=None, help="Optional source CSV/ReqIF for strict Suspect Link verification.")
    parser.add_argument("--tool", default=None, help="Optional exact MCP tool name override.")
    parser.add_argument("--discover", action="store_true", help="List available tools from the running Cameo MCP server and exit.")
    parser.add_argument("--offline-plan", action="store_true", help="Build dry-run push plan locally without contacting the MCP server.")
    parser.add_argument("--execute", action="store_true", help="Actually execute write tool calls against the open Cameo project (default is dry-run).")
    parser.add_argument("--force", action="store_true", help="Allow pushing even if Layer 4 validation reports errors.")
    parser.add_argument("--out-plan", type=Path, default=None, help="Optional path to save the push plan/receipts JSON.")
    args = parser.parse_args(argv)

    if args.discover:
        client = StreamableHTTPMCPClient(url=args.mcp_url, bearer_token=args.token)
        info = client.initialize()
        tools = client.list_tools()
        print(json.dumps({"server": info, "tool_count": len(tools), "tools": tools}, indent=2))
        return 0

    if args.model_file is None:
        parser.error("Provide `model_file` (or use `--discover` to inspect the running Cameo MCP server).")

    try:
        result = push_sysml_to_cameo_mcp(
            args.model_file,
            mcp_url=args.mcp_url,
            bearer_token=args.token,
            target_package=args.target_package,
            mode=args.mode,
            profile=args.profile,
            pack_id=args.pack,
            reqs_csv=args.reqs,
            tool_override=args.tool,
            execute=args.execute,
            offline_plan=args.offline_plan,
            force=args.force,
        )
    except (FileNotFoundError, ValueError, MCPClientError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    if args.out_plan:
        args.out_plan.parent.mkdir(parents=True, exist_ok=True)
        args.out_plan.write_text(json.dumps(result, indent=2), encoding="utf-8")

    plan = result["plan"]
    status = "EXECUTED" if args.execute else "DRY-RUN PLAN"
    print(f"# ModelHarness Cameo MCP Push — {status}")
    print(f"- **Model:** `{plan['package_name']}` ({plan['mode']} mode -> `{plan['target_package']}`)")
    print(f"- **Pre-Push Validation:** {'PASS' if plan['validation_passed'] else 'FORCED WITH ERRORS'}")
    print(f"- **MCP Endpoint:** `{args.mcp_url}` ({plan['discovered_tool_count']} tools discovered)")
    print(f"- **Planned Steps:** {plan['step_count']}")
    for s in plan["steps"][:15]:
        print(f"  {s['step_index']}. `{s['tool_name']}` — {s['description']}")
    if plan["step_count"] > 15:
        print(f"  ... (+{plan['step_count'] - 15} more steps)")
    if args.out_plan:
        print(f"- **Saved Plan/Receipts JSON:** `{args.out_plan}`")
    if not args.execute:
        print("\n(Dry-run only — add `--execute` to insert into your open Cameo project.)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

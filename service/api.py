"""ModelHarness v2.1 — Stateless Service Facade & Hardened Stdlib HTTP REST API (`MH-SYS-11`, `SA-1`, `SA-3`).

Uses ONLY Python >= 3.12 standard library (`http.server.ThreadingHTTPServer`, `json`, `tempfile`)
on top of the shared deterministic ModelHarness core:
- Loopback-bound by default (`127.0.0.1:8080`).
- Hard `10 MB` request body limit (`413 Payload Too Large`, `SA-3`).
- Every Rust `sysml-sdk` parse/edit runs inside a 16 MB worker thread with deterministic
  `LoadedModel.close()` C-heap session cleanup (`SA-1`).
- Exposes:
    - `GET  /api/v1/health`
    - `GET  /api/v1/packs`
    - `POST /api/v1/screen`
    - `POST /api/v1/compile`
    - `POST /api/v1/audit`
    - `POST /api/v1/diff`
    - `POST /api/v1/blast-radius`
"""

from __future__ import annotations

import base64
import json
import mimetypes
import tempfile
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Literal

from core.assembler import assemble_signed_baseline
from core.baseline_merger import merge_baseline_with_delta
from core.emitter import (
    emit_and_hash,
    emit_partitioned_packages,
    write_canonical_utf8_lf,
)
from core.pack_loader import (
    STANDARD_SE_GATES,
    PackRegistry,
    PackValidationError,
    ProjectionMode,
)
from core.parser_adapter import load_sysml_model
from core.schemas import BaselineSignatureError, RequirementRow, SignedBaseline
from pipeline.quality_gate import (
    detect_column_mapping,
    load_requirements_csv_text,
    load_requirements_excel,
    load_requirements_file,
    screen_batch,
)
from pipeline.reqif_loader import (
    ReqIFParseError,
    ReqIFSecurityError,
    load_requirements_reqif_text,
)
from service.studio_ops import (
    REPO_ROOT,
    build_binary_report,
    inspect_target_model,
    list_presets_catalog,
    load_preset_workspace,
    run_extract_api,
    run_rag_preview_api,
    run_what_if_ecr,
    scan_watch_directory,
    seal_and_compile_studio,
)
from validation.blast_radius import compute_blast_radius
from validation.reports import build_icd_rows, build_rtm_rows
from validation.rules import ValidationProfile, validate_loaded_model
from validation.semantic_diff import diff_loaded_models
from validation.svg_views import (
    render_interconnection_ibd_svg,
    render_requirement_linkage_svg,
    render_se_vee_closure_svg,
)

MAX_HTTP_BODY_BYTES = 10 * 1024 * 1024  # 10 MB hard DoS guard (`SA-3`)


class PayloadTooLargeError(ValueError):
    """Raised when an HTTP request exceeds `MAX_HTTP_BODY_BYTES`."""


class ModelHarnessService:
    """Stateless, thread-safe Python service facade for CLI, Streamlit Workbench, and HTTP REST clients."""

    def __init__(self, packs_root: Path | None = None) -> None:
        self.packs_root = packs_root

    def _load_pack(self, pack_id: str | None):
        pid = (pack_id or "ears_incose_default").strip()
        if self.packs_root is not None:
            return PackRegistry.load(pid, packs_root=self.packs_root)
        return PackRegistry.load(pid)

    def list_packs(self) -> list[dict[str, Any]]:
        packs = (
            PackRegistry.discover(packs_root=self.packs_root)
            if self.packs_root is not None
            else PackRegistry.discover()
        )
        items: list[dict[str, Any]] = []
        for p in packs:
            items.append(
                {
                    "pack_id": p.pack_id,
                    "name": p.name,
                    "version": p.version,
                    "description": p.description,
                    "pack_sha256": p.pack_sha256,
                    "default_projection_mode": p.ontology.projection_mode,
                    "categories": [c.category_id for c in p.categories],
                    "slots": [s.slot_id for s in p.slots],
                    "hierarchy_levels": list(p.hierarchy.levels),
                    "conservation_laws": dict(p.hierarchy.conservation_laws),
                    "gates": [
                        {"code": g.gate_code, "title": g.full_name, "vee_phase": g.vee_position}
                        for g in (p.review_gates or STANDARD_SE_GATES)
                    ],
                }
            )
        return items

    def screen(
        self,
        *,
        rows: list[dict[str, Any]] | None = None,
        csv_text: str | None = None,
        reqif_xml: str | None = None,
        pack_id: str = "ears_incose_default",
        slot_profile: Literal["standard", "strict"] = "standard",
    ) -> dict[str, Any]:
        pack = self._load_pack(pack_id)
        req_rows: list[RequirementRow] = []
        if reqif_xml is not None:
            req_rows.extend(load_requirements_reqif_text(reqif_xml))
        if csv_text is not None:
            req_rows.extend(load_requirements_csv_text(csv_text))
        if rows is not None:
            for item in rows:
                if isinstance(item, RequirementRow):
                    req_rows.append(item)
                else:
                    req_rows.append(RequirementRow.model_validate_json(json.dumps(item)))
        if not req_rows:
            raise ValueError("Provide at least one requirement via 'rows', 'csv_text', or 'reqif_xml'.")

        passed, quarantined = screen_batch(req_rows, pack=pack, slot_profile=slot_profile)
        return {
            "ok": True,
            "pack_id": pack.pack_id,
            "pack_sha256": pack.pack_sha256,
            "slot_profile": slot_profile,
            "total": len(req_rows),
            "passed_count": len(passed),
            "quarantined_count": len(quarantined),
            "passed": [r.model_dump(mode="json") for r in passed],
            "quarantined": [r.model_dump(mode="json") for r in quarantined],
        }

    def compile(
        self,
        *,
        signed_baseline: dict[str, Any] | str | SignedBaseline,
        pack_id: str | None = None,
        projection_mode: ProjectionMode | None = None,
        bundle_libraries: bool = False,
        baseline_sysml_text: str | None = None,
        partition_by_owner: bool = False,
        validation_profile: ValidationProfile = "strict",
    ) -> dict[str, Any]:
        if isinstance(signed_baseline, SignedBaseline):
            bl = signed_baseline
        elif isinstance(signed_baseline, str):
            bl = SignedBaseline.model_validate_json(signed_baseline)
        else:
            bl = SignedBaseline.model_validate_json(json.dumps(signed_baseline))

        eff_pack_id = pack_id or bl.pack_id or "ears_incose_default"
        use_legacy_default = (
            eff_pack_id == "ears_incose_default"
            and pack_id is None
            and not bl.pack_sha256
            and baseline_sysml_text is None
            and projection_mode is None
        )
        pack = None if use_legacy_default else self._load_pack(eff_pack_id)

        with tempfile.TemporaryDirectory(prefix="mh_svc_compile_") as td:
            td_path = Path(td)
            if baseline_sysml_text is not None:
                base_file = td_path / "existing_baseline.sysml"
                # Write raw text preserving CRLF if supplied so merger exercises exact byte path
                base_file.write_bytes(baseline_sysml_text.encode("utf-8"))
                asm = merge_baseline_with_delta(base_file, bl, pack=pack)
            else:
                asm = assemble_signed_baseline(bl, pack=pack)

            sysml_text, sha256_hex = emit_and_hash(
                asm.graph,
                bundle_libraries=bundle_libraries,
                pack=pack,
                projection_mode=projection_mode,
            )
            out_file = write_canonical_utf8_lf(td_path / f"{asm.graph.package_name}.sysml", sysml_text)

            extra_libs = list(pack.extra_library_files) if pack is not None else None
            with load_sysml_model(
                out_file,
                include_workspace_libraries=not bundle_libraries,
                extra_library_files=None if bundle_libraries else extra_libs,
            ) as loaded:
                val_report = validate_loaded_model(loaded, profile=validation_profile, pack=pack)
                vee_svg = render_se_vee_closure_svg(loaded, val_report)
                ibd_svg = render_interconnection_ibd_svg(loaded, val_report)

            partitions = (
                emit_partitioned_packages(asm.graph, pack=pack, projection_mode=projection_mode)
                if partition_by_owner
                else {}
            )

        return {
            "ok": val_report.passed,
            "package_name": asm.graph.package_name,
            "pack_id": eff_pack_id,
            "projection_mode": projection_mode or (pack.ontology.projection_mode if pack else "vanilla"),
            "sha256": sha256_hex,
            "sysml_text": sysml_text,
            "partitions": partitions,
            "unmapped_patterns": [u.model_dump(mode="json") for u in asm.unmapped_patterns],
            "validation": val_report.to_dict(),
            "svgs": {
                "se_vee_closure": vee_svg,
                "interconnection_ibd": ibd_svg,
            },
        }

    def audit(
        self,
        *,
        sysml_text: str,
        profile: ValidationProfile = "general",
        pack_id: str | None = None,
        reqs_csv_text: str | None = None,
        reqif_xml: str | None = None,
        focus_req_id: str | None = None,
    ) -> dict[str, Any]:
        if not sysml_text.strip():
            raise ValueError("'sysml_text' must not be empty.")
        pack = self._load_pack(pack_id) if pack_id else None
        extra_libs = list(pack.extra_library_files) if pack is not None else None

        with tempfile.TemporaryDirectory(prefix="mh_svc_audit_") as td:
            td_path = Path(td)
            model_file = write_canonical_utf8_lf(td_path / "audit_target.sysml", sysml_text)
            reqs_path: Path | None = None
            if reqif_xml is not None:
                assert_rows = load_requirements_reqif_text(reqif_xml)
                reqs_path = td_path / "source.reqif"
                reqs_path.write_text(reqif_xml, encoding="utf-8")
                _ = assert_rows
            elif reqs_csv_text is not None:
                reqs_path = td_path / "source.csv"
                reqs_path.write_text(reqs_csv_text, encoding="utf-8")

            with load_sysml_model(model_file, extra_library_files=extra_libs) as loaded:
                report = validate_loaded_model(
                    loaded,
                    profile=profile,
                    reqs_csv_path=reqs_path,
                    pack=pack,
                )
                rtm = build_rtm_rows(loaded, report, reqs_csv_path=reqs_path)
                icd = build_icd_rows(loaded, report)
                vee_svg = render_se_vee_closure_svg(loaded, report)
                req_svg = render_requirement_linkage_svg(loaded, req_id=focus_req_id)
                ibd_svg = render_interconnection_ibd_svg(loaded, report)

        return {
            "ok": report.passed,
            "validation": report.to_dict(),
            "rtm_rows": rtm,
            "icd_rows": icd,
            "svgs": {
                "se_vee_closure": vee_svg,
                "requirement_linkage": req_svg,
                "interconnection_ibd": ibd_svg,
            },
        }

    def diff(self, *, old_sysml_text: str, new_sysml_text: str) -> dict[str, Any]:
        if not old_sysml_text.strip() or not new_sysml_text.strip():
            raise ValueError("Both 'old_sysml_text' and 'new_sysml_text' are required.")
        with tempfile.TemporaryDirectory(prefix="mh_svc_diff_") as td:
            td_path = Path(td)
            old_f = write_canonical_utf8_lf(td_path / "old.sysml", old_sysml_text)
            new_f = write_canonical_utf8_lf(td_path / "new.sysml", new_sysml_text)
            with (
                load_sysml_model(old_f) as old_m,
                load_sysml_model(new_f) as new_m,
            ):
                rep = diff_loaded_models(old_m, new_m)
        return {"ok": not rep.load_errors, "diff": rep.to_dict()}

    def blast_radius(
        self,
        *,
        sysml_text: str,
        changed_req_ids: list[str] | None = None,
        old_sysml_text: str | None = None,
    ) -> dict[str, Any]:
        if not sysml_text.strip():
            raise ValueError("'sysml_text' must not be empty.")
        with tempfile.TemporaryDirectory(prefix="mh_svc_blast_") as td:
            td_path = Path(td)
            new_f = write_canonical_utf8_lf(td_path / "target.sysml", sysml_text)
            diff_rep = None
            with load_sysml_model(new_f) as new_m:
                if old_sysml_text and old_sysml_text.strip():
                    old_f = write_canonical_utf8_lf(td_path / "old.sysml", old_sysml_text)
                    with load_sysml_model(old_f) as old_m:
                        diff_rep = diff_loaded_models(old_m, new_m)
                blast = compute_blast_radius(new_m, changed_req_ids or [], diff=diff_rep)
        return {"ok": True, "blast_radius": blast.to_dict()}

    def parse_and_screen_file(
        self,
        *,
        filename: str,
        content_base64: str | None = None,
        content_text: str | None = None,
        pack_id: str = "ears_incose_default",
        slot_profile: Literal["standard", "strict"] = "standard",
    ) -> dict[str, Any]:
        """Parse uploaded `.csv`, `.xlsx`, `.reqif`, or `.reqifz`, detect column aliases, and screen at SRR."""
        import csv as _csv
        import io as _io

        from openpyxl import load_workbook

        pack = self._load_pack(pack_id)
        uname = filename.lower()
        col_map: dict[str, str] = {}
        raw_bytes = base64.b64decode(content_base64) if content_base64 else (content_text or "").encode("utf-8")

        with tempfile.TemporaryDirectory(prefix="mh_parse_") as td:
            td_path = Path(td)
            if uname.endswith((".xlsx", ".xlsm")):
                xf = td_path / "upload.xlsx"
                xf.write_bytes(raw_bytes)
                wb = load_workbook(xf, read_only=True, data_only=True)
                first_row = next(wb.active.iter_rows(min_row=1, max_row=1, values_only=True), ())
                col_map = detect_column_mapping([str(h or "") for h in first_row])
                req_rows = load_requirements_excel(xf)
            elif uname.endswith(".reqif"):
                req_rows = load_requirements_reqif_text(raw_bytes.decode("utf-8-sig"))
                col_map = {"source": "OMG ReqIF 1.2 XML"}
            elif uname.endswith(".reqifz"):
                rf = td_path / "upload.reqifz"
                rf.write_bytes(raw_bytes)
                req_rows = load_requirements_file(rf)
                col_map = {"source": "OMG ReqIFZ Archive"}
            else:
                txt = raw_bytes.decode("utf-8-sig")
                first_line = txt.splitlines()[0] if txt.splitlines() else ""
                hdrs = next(_csv.reader(_io.StringIO(first_line)), [])
                col_map = detect_column_mapping(hdrs)
                req_rows = load_requirements_csv_text(txt)

        passed, quarantined = screen_batch(req_rows, pack=pack, slot_profile=slot_profile)
        return {
            "ok": True,
            "filename": filename,
            "pack_id": pack.pack_id,
            "column_mapping": col_map,
            "raw_rows": [r.model_dump(mode="json") for r in req_rows],
            "screening": {
                "total": len(req_rows),
                "passed_count": len(passed),
                "quarantined_count": len(quarantined),
                "passed": [r.model_dump(mode="json") for r in passed],
                "quarantined": [r.model_dump(mode="json") for r in quarantined],
            },
        }


class ModelHarnessHTTPServer(ThreadingHTTPServer):
    """Loopback-default `ThreadingHTTPServer` carrying a stateless `ModelHarnessService`."""

    allow_reuse_address = True

    def __init__(
        self,
        server_address: tuple[str, int],
        service: ModelHarnessService | None = None,
        max_body_bytes: int = MAX_HTTP_BODY_BYTES,
    ) -> None:
        self.service = service or ModelHarnessService()
        self.max_body_bytes = max_body_bytes
        super().__init__(server_address, _ModelHarnessRequestHandler)


class _ModelHarnessRequestHandler(BaseHTTPRequestHandler):
    server: ModelHarnessHTTPServer

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return  # Quiet structured server (no noisy stderr spam during tests/CI)

    def _send_cors_headers(self) -> None:
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self._send_cors_headers()
        self.end_headers()
        self.wfile.write(body)

    def _send_binary(self, payload: bytes, content_type: str, filename: str) -> None:
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.send_header("X-Content-Type-Options", "nosniff")
        self._send_cors_headers()
        self.end_headers()
        self.wfile.write(payload)

    def _try_serve_spa(self, path: str) -> bool:
        dist_dir = (REPO_ROOT / "frontend" / "dist").resolve()
        index_html = dist_dir / "index.html"
        if not index_html.is_file():
            return False
        rel = path.lstrip("/") or "index.html"
        candidate = (dist_dir / rel).resolve()
        if not str(candidate).startswith(str(dist_dir)) or not candidate.is_file():
            candidate = index_html
        ctype, _ = mimetypes.guess_type(str(candidate))
        data = candidate.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", ctype or "application/octet-stream")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(data)
        return True

    def do_OPTIONS(self) -> None:  # noqa: N802
        self.send_response(HTTPStatus.NO_CONTENT)
        self._send_cors_headers()
        self.end_headers()

    def _read_json_body(self) -> dict[str, Any]:
        raw_len = self.headers.get("Content-Length")
        if raw_len is None:
            raise ValueError("Missing Content-Length header.")
        content_len = int(raw_len)
        if content_len < 0:
            raise ValueError("Invalid negative Content-Length.")
        if content_len > self.server.max_body_bytes:
            raise PayloadTooLargeError(
                f"Request payload ({content_len} bytes) exceeds {self.server.max_body_bytes}-byte limit."
            )
        raw_bytes = self.rfile.read(content_len) if content_len > 0 else b"{}"
        data = json.loads(raw_bytes.decode("utf-8"))
        if not isinstance(data, dict):
            raise ValueError("JSON request body must be an object.")
        return data

    def do_GET(self) -> None:  # noqa: N802
        path = self.path.split("?", 1)[0].rstrip("/")
        try:
            if path == "/api/v1/health":
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "ok": True,
                        "service": "ModelHarness v2.1",
                        "max_body_bytes": self.server.max_body_bytes,
                    },
                )
            elif path == "/api/v1/packs":
                self._send_json(
                    HTTPStatus.OK,
                    {"ok": True, "packs": self.server.service.list_packs()},
                )
            elif path == "/api/v1/presets":
                self._send_json(HTTPStatus.OK, list_presets_catalog(packs_root=self.server.service.packs_root))
            elif not path.startswith("/api/") and self._try_serve_spa(path):
                return
            else:
                self._send_json(
                    HTTPStatus.NOT_FOUND,
                    {"ok": False, "error": "NOT_FOUND", "message": f"Unknown endpoint: {self.path}"},
                )
        except Exception as exc:  # noqa: BLE001
            self._handle_exception(exc)

    def do_POST(self) -> None:  # noqa: N802
        path = self.path.split("?", 1)[0].rstrip("/")
        try:
            data = self._read_json_body()
            svc = self.server.service
            if path == "/api/v1/screen":
                res = svc.screen(
                    rows=data.get("rows"),
                    csv_text=data.get("csv_text"),
                    reqif_xml=data.get("reqif_xml"),
                    pack_id=str(data.get("pack_id") or "ears_incose_default"),
                    slot_profile="strict" if data.get("slot_profile") == "strict" else "standard",
                )
                self._send_json(HTTPStatus.OK, res)
            elif path == "/api/v1/compile":
                if "signed_baseline" not in data:
                    raise ValueError("Missing required field 'signed_baseline'.")
                res = svc.compile(
                    signed_baseline=data["signed_baseline"],
                    pack_id=data.get("pack_id"),
                    projection_mode=data.get("projection_mode"),
                    bundle_libraries=bool(data.get("bundle_libraries", False)),
                    baseline_sysml_text=data.get("baseline_sysml_text"),
                    partition_by_owner=bool(data.get("partition_by_owner", False)),
                    validation_profile="general" if data.get("validation_profile") == "general" else "strict",
                )
                self._send_json(HTTPStatus.OK, res)
            elif path == "/api/v1/audit":
                res = svc.audit(
                    sysml_text=str(data.get("sysml_text") or ""),
                    profile="strict" if data.get("profile") == "strict" else "general",
                    pack_id=data.get("pack_id"),
                    reqs_csv_text=data.get("reqs_csv_text"),
                    reqif_xml=data.get("reqif_xml"),
                    focus_req_id=data.get("focus_req_id"),
                )
                self._send_json(HTTPStatus.OK, res)
            elif path == "/api/v1/diff":
                res = svc.diff(
                    old_sysml_text=str(data.get("old_sysml_text") or ""),
                    new_sysml_text=str(data.get("new_sysml_text") or ""),
                )
                self._send_json(HTTPStatus.OK, res)
            elif path == "/api/v1/blast-radius":
                res = svc.blast_radius(
                    sysml_text=str(data.get("sysml_text") or ""),
                    changed_req_ids=list(data.get("changed_req_ids") or []),
                    old_sysml_text=data.get("old_sysml_text"),
                )
                self._send_json(HTTPStatus.OK, res)
            elif path == "/api/v1/preset/load":
                res = load_preset_workspace(
                    str(data.get("preset_id") or "pilot3"),
                    projection_mode=data.get("projection_mode"),
                )
                self._send_json(HTTPStatus.OK, res)
            elif path == "/api/v1/inspect":
                res = inspect_target_model(
                    sysml_text=data.get("sysml_text"),
                    model_key=data.get("model_key"),
                    profile="strict" if data.get("profile") == "strict" else "general",
                    pack_id=data.get("pack_id"),
                    reqs_csv_text=data.get("reqs_csv_text"),
                    focus_req_id=data.get("focus_req_id"),
                    ibd_filter=data.get("ibd_filter"),
                )
                self._send_json(HTTPStatus.OK, res)
            elif path == "/api/v1/parse-file":
                res = svc.parse_and_screen_file(
                    filename=str(data.get("filename") or "requirements.csv"),
                    content_base64=data.get("content_base64"),
                    content_text=data.get("content_text"),
                    pack_id=str(data.get("pack_id") or "ears_incose_default"),
                    slot_profile="strict" if data.get("slot_profile") == "strict" else "standard",
                )
                self._send_json(HTTPStatus.OK, res)
            elif path == "/api/v1/rag-preview":
                res = run_rag_preview_api(
                    rows=list(data.get("rows") or []),
                    pack_id=str(data.get("pack_id") or "ears_incose_default"),
                )
                self._send_json(HTTPStatus.OK, res)
            elif path == "/api/v1/extract":
                res = run_extract_api(
                    rows=list(data.get("rows") or []),
                    pack_id=str(data.get("pack_id") or "ears_incose_default"),
                    package_name=str(data.get("package_name") or "ModelHarness_Build"),
                    soi_name=str(data.get("soi_name") or "CommonCoreSystem"),
                    slot_profile=str(data.get("slot_profile") or "standard"),
                )
                self._send_json(HTTPStatus.OK, res)
            elif path == "/api/v1/seal-and-compile":
                res = seal_and_compile_studio(
                    package_name=str(data.get("package_name") or "ModelHarness_Build"),
                    soi_name=str(data.get("soi_name") or "CommonCoreSystem"),
                    items=list(data.get("items") or []),
                    reviewer_id=str(data.get("reviewer_id") or "lead_systems_eng"),
                    rationale=str(data.get("rationale") or "Approved in ModelHarness Studio."),
                    pack_id=str(data.get("pack_id") or "ears_incose_default"),
                    projection_mode=data.get("projection_mode"),
                    reqs_csv_text=data.get("reqs_csv_text"),
                    baseline_sysml_text=data.get("baseline_sysml_text"),
                    verify_repeatability=bool(data.get("verify_repeatability", False)),
                )
                self._send_json(HTTPStatus.OK, res)
            elif path == "/api/v1/what-if":
                res = run_what_if_ecr(
                    sysml_text=data.get("sysml_text"),
                    model_key=data.get("model_key"),
                    reqs_csv_text=data.get("reqs_csv_text"),
                    pack_id=data.get("pack_id"),
                    edited_req_id=data.get("edited_req_id"),
                    edited_req_text=data.get("edited_req_text"),
                    disable_switch=data.get("disable_switch"),
                )
                self._send_json(HTTPStatus.OK, res)
            elif path == "/api/v1/reports":
                raw_bytes, ctype, fname = build_binary_report(
                    report_format=str(data.get("format") or "xlsx"),
                    sysml_text=data.get("sysml_text"),
                    model_key=data.get("model_key"),
                    reqs_csv_text=data.get("reqs_csv_text"),
                    pack_id=data.get("pack_id"),
                    profile="general" if data.get("profile") == "general" else "strict",
                )
                self._send_binary(raw_bytes, ctype, fname)
            elif path == "/api/v1/watch/scan":
                res = scan_watch_directory(
                    directory=str(data.get("directory") or ""),
                    profile="strict" if data.get("profile") == "strict" else "general",
                    pack_id=data.get("pack_id"),
                    reqs_csv_path=data.get("reqs_csv_path"),
                )
                self._send_json(HTTPStatus.OK, res)
            else:
                self._send_json(
                    HTTPStatus.NOT_FOUND,
                    {"ok": False, "error": "NOT_FOUND", "message": f"Unknown endpoint: {self.path}"},
                )
        except Exception as exc:  # noqa: BLE001
            self._handle_exception(exc)

    def _handle_exception(self, exc: Exception) -> None:
        if isinstance(exc, (BrokenPipeError, ConnectionResetError, ConnectionAbortedError)):
            return  # Client closed connection before response completed
        if isinstance(exc, PayloadTooLargeError):
            self._send_json(
                HTTPStatus.REQUEST_ENTITY_TOO_LARGE,
                {"ok": False, "error": "PAYLOAD_TOO_LARGE", "message": str(exc)},
            )
        elif isinstance(exc, (BaselineSignatureError, ReqIFSecurityError)):
            self._send_json(
                HTTPStatus.UNPROCESSABLE_ENTITY,
                {"ok": False, "error": type(exc).__name__, "message": str(exc)},
            )
        elif isinstance(exc, (ValueError, KeyError, PackValidationError, ReqIFParseError, json.JSONDecodeError)):
            self._send_json(
                HTTPStatus.BAD_REQUEST,
                {"ok": False, "error": type(exc).__name__, "message": str(exc)},
            )
        else:
            self._send_json(
                HTTPStatus.INTERNAL_SERVER_ERROR,
                {"ok": False, "error": type(exc).__name__, "message": str(exc)},
            )


def create_http_server(
    host: str = "127.0.0.1",
    port: int = 8080,
    *,
    service: ModelHarnessService | None = None,
    max_body_bytes: int = MAX_HTTP_BODY_BYTES,
) -> ModelHarnessHTTPServer:
    """Create a configured `ModelHarnessHTTPServer` (`port=0` binds an ephemeral free port for tests)."""
    return ModelHarnessHTTPServer((host, port), service=service, max_body_bytes=max_body_bytes)


def serve_http(
    host: str = "127.0.0.1",
    port: int = 8080,
    *,
    service: ModelHarnessService | None = None,
) -> None:
    """Run the stateless local REST server until interrupted."""
    srv = create_http_server(host=host, port=port, service=service)
    actual_host, actual_port = srv.server_address[:2]
    print(f"ModelHarness v2.1 Stateless REST API listening on http://{actual_host}:{actual_port}/api/v1")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()

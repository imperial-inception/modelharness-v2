"""ModelHarness v2.1 — Unified Systems Engineering CLI (`mh check`, `mh diff`, `mh screen`, `mh compile`, `mh serve`, `mh demo`)."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Sequence

REPO_ROOT = Path(__file__).resolve().parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from core.assembler import assemble_signed_baseline
from core.baseline_merger import merge_baseline_with_delta
from core.emitter import (
    emit_and_hash,
    emit_partitioned_packages,
    write_canonical_utf8_lf,
)
from core.pack_loader import PackRegistry, PackValidationError
from core.parser_adapter import load_sysml_model
from core.schemas import BaselineSignatureError, SignedBaseline
from pipeline.adt.engine import UnmappedPatternError
from pipeline.quality_gate import load_requirements_file, screen_batch
from pipeline.reqif_loader import ReqIFParseError, ReqIFSecurityError
from service.api import serve_http
from validation.blast_radius import compute_blast_radius_for_file, format_blast_radius_markdown
from validation.reports import (
    format_diff_json,
    format_diff_markdown,
    format_validation_json,
    format_validation_markdown,
    generate_excel_report,
    generate_html_report,
)
from validation.rules import validate_loaded_model, validate_model_file
from validation.semantic_diff import diff_model_files

REPO_ROOT = Path(__file__).resolve().parent


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="mh",
        description=(
            "ModelHarness v2.1 — Generic, Pack-Driven, SE-Vee-Native Requirements-to-SysML v2 "
            "Compiler, Incremental Baseline Merger, Stateless REST Service & Read-Only CATIA Magic Sidecar"
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # 1. `screen` — Left-Vee SRR Specification Quality & Anatomy Gate
    p_screen = sub.add_parser(
        "screen",
        help="Run SRR Left-Vee specification quality & anatomy slot screening on .csv, .xlsx, .reqif, or .reqifz.",
    )
    p_screen.add_argument("reqs_file", type=Path, help="Path to requirements file (.csv, .xlsx, .reqif, .reqifz).")
    p_screen.add_argument(
        "--pack",
        type=str,
        default="ears_incose_default",
        help="Governance Pack ID under packs/<pack_id>/ (default: ears_incose_default).",
    )
    p_screen.add_argument(
        "--slot-profile",
        choices=("standard", "strict"),
        default="standard",
        help="Anatomy slot screening rigor: 'standard' (advisory slots) or 'strict' (mandatory category slots & triads).",
    )
    p_screen.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="Output format: 'text' (Markdown) or 'json'.",
    )

    # 2. `check` — Right-Vee TRR/SVR Read-Only Audit Mode
    p_check = sub.add_parser(
        "check",
        help="Validate a .sysml model read-only across MH-01..MH-12 / MH-14 (general or strict profile).",
    )
    p_check.add_argument("model_file", type=Path, help="Path to the .sysml file to audit.")
    p_check.add_argument(
        "--profile",
        choices=("general", "strict"),
        default="general",
        help="Validation profile: 'general' (any Cameo export) or 'strict' (includes MH-12 provenance & suspect links).",
    )
    p_check.add_argument(
        "--pack",
        type=str,
        default=None,
        help="Optional Governance Pack ID enabling MH-13/MH-14 pack slot, hierarchy & conservation verification.",
    )
    p_check.add_argument(
        "--reqs",
        type=Path,
        default=None,
        help="Optional requirements source (.csv, .xlsx, .reqif, .reqifz) for Suspect Link & derivation checks.",
    )
    p_check.add_argument(
        "--blast-radius",
        nargs="*",
        default=None,
        help="Optional changed/suspect requirement IDs to compute downstream V&V re-test blast radius.",
    )
    p_check.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="Output format: 'text' (Markdown) or 'json'.",
    )

    # 3. `diff` — Scoped 10-Bucket Semantic AST Diff
    p_diff = sub.add_parser(
        "diff",
        help="Compute a plain-English 10-bucket AST semantic diff between two .sysml revisions.",
    )
    p_diff.add_argument("old_file", type=Path, help="Baseline (older) .sysml file.")
    p_diff.add_argument("new_file", type=Path, help="Revised (newer) .sysml file.")
    p_diff.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="Output format: 'text' (Markdown) or 'json'.",
    )

    # 4. `compile` — Vee Apex CDR Deterministic Compiler & Lossless Baseline Merger
    p_compile = sub.add_parser(
        "compile",
        help="Deterministically compile or merge an SFR/PDR SignedBaseline JSON into validated .sysml + SE Vee reports.",
    )
    p_compile.add_argument("signed_json", type=Path, help="Path to SignedBaseline JSON.")
    p_compile.add_argument(
        "--out",
        type=Path,
        default=Path("outputs"),
        help="Output directory for emitted .sysml and report artifacts (default: outputs/).",
    )
    p_compile.add_argument(
        "--pack",
        type=str,
        default=None,
        help="Optional Governance Pack ID overriding baseline pack_id.",
    )
    p_compile.add_argument(
        "--baseline",
        type=Path,
        default=None,
        help="Optional existing .sysml baseline (LF or CRLF) for lossless & idempotent Day-2 incremental merge.",
    )
    p_compile.add_argument(
        "--projection",
        choices=("vanilla", "metadata_tags", "semantic_dsl"),
        default=None,
        help="SysML v2 view projection mode (defaults to active pack ontology projection).",
    )
    p_compile.add_argument(
        "--partition-by",
        choices=("none", "owner"),
        default="none",
        help="Optional federated package sharding ('owner' emits SharedInterfaces.sysml + Subsystem_<Owner>.sysml).",
    )
    p_compile.add_argument(
        "--bundle",
        action="store_true",
        help="Emit single-file self-contained .sysml embedding pack libraries for 1-click CATIA Magic import.",
    )
    p_compile.add_argument(
        "--reqs",
        type=Path,
        default=None,
        help="Optional requirements source (.csv, .xlsx, .reqif, .reqifz) to cross-check source_text_hash.",
    )
    p_compile.add_argument(
        "--reports",
        action="store_true",
        help="Also generate 4-sheet Excel (ModelHarness_Report.xlsx) and SVG-embedded HTML reports.",
    )
    p_compile.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="Summary output format: 'text' or 'json'.",
    )

    # 5. `serve` — Hardened Local Loopback REST Service
    p_serve = sub.add_parser(
        "serve",
        help="Start the stateless loopback HTTP JSON REST server (/api/v1/*).",
    )
    p_serve.add_argument("--host", type=str, default="127.0.0.1", help="Bind host (default: 127.0.0.1).")
    p_serve.add_argument("--port", type=int, default=8080, help="HTTP port (default: 8080).")

    # 6. `demo` — Launch SE-Vee-Aligned Streamlit MBSE Workbench
    p_demo = sub.add_parser(
        "demo",
        help="Launch the interactive 4-tab SE Vee Systems Engineering Workbench.",
    )
    p_demo.add_argument("--port", type=int, default=8501, help="Streamlit HTTP port (default: 8501).")

    # 7. `watch` — Live Read-Only CATIA Magic / Cameo Export Folder Sidecar
    p_watch = sub.add_parser(
        "watch",
        help="Watch a local folder for CATIA Magic / Cameo .sysml exports and run read-only audits automatically.",
    )
    p_watch.add_argument("directory", type=Path, help="Folder containing exported .sysml files to monitor.")
    p_watch.add_argument("--profile", choices=("general", "strict"), default="general")
    p_watch.add_argument("--pack", type=str, default=None)
    p_watch.add_argument("--reqs", type=Path, default=None, help="Optional requirements source for Suspect Links.")
    p_watch.add_argument("--interval", type=float, default=1.5, help="Polling interval in seconds (default: 1.5).")
    p_watch.add_argument("--once", action="store_true", help="Scan once and exit (useful for CI/scripts).")

    # 8. `push-cameo` — Push Validated Model to Open Cameo Project via Open-Source MCP
    p_push = sub.add_parser(
        "push-cameo",
        help="Validate and push a .sysml model/test case into an open Cameo project via an open-source MCP plugin.",
    )
    p_push.add_argument("model_file", type=Path, nargs="?", help="Path to validated .sysml file.")
    p_push.add_argument("--mcp-url", default="http://127.0.0.1:18740/mcp")
    p_push.add_argument("--token", default="")
    p_push.add_argument("--target-package", default="DESE_Imported_TestCases")
    p_push.add_argument("--mode", choices=("auto", "sysml2", "sysml1"), default="auto")
    p_push.add_argument("--profile", choices=("general", "strict"), default="general")
    p_push.add_argument("--pack", default=None)
    p_push.add_argument("--reqs", type=Path, default=None)
    p_push.add_argument("--tool", default=None)
    p_push.add_argument("--discover", action="store_true")
    p_push.add_argument("--offline-plan", action="store_true")
    p_push.add_argument("--execute", action="store_true")
    p_push.add_argument("--force", action="store_true")
    p_push.add_argument("--out-plan", type=Path, default=None)

    return parser


def _run_screen(args: argparse.Namespace) -> int:
    if not args.reqs_file.exists():
        print(f"ERROR: Requirements file not found: {args.reqs_file}", file=sys.stderr)
        return 1
    try:
        pack = PackRegistry.load(args.pack)
        rows = load_requirements_file(args.reqs_file)
        passed, quarantined = screen_batch(rows, pack=pack, slot_profile=args.slot_profile)
    except (PackValidationError, ReqIFSecurityError, ReqIFParseError, ValueError) as exc:
        print(f"ERROR: SRR screening failed: {exc}", file=sys.stderr)
        return 1

    payload = {
        "file": str(args.reqs_file.resolve()),
        "pack_id": pack.pack_id,
        "pack_sha256": pack.pack_sha256,
        "slot_profile": args.slot_profile,
        "total": len(rows),
        "passed_count": len(passed),
        "quarantined_count": len(quarantined),
        "passed": [r.model_dump(mode="json") for r in passed],
        "quarantined": [r.model_dump(mode="json") for r in quarantined],
    }
    if args.format == "json":
        print(json.dumps(payload, indent=2))
    else:
        print(f"# ModelHarness v2.1 SRR Screening — {len(passed)}/{len(rows)} Ready, {len(quarantined)} Held")
        print(f"- **Governance Pack:** `{pack.pack_id}` (`{pack.pack_sha256[:12]}`)")
        print(f"- **Slot Profile:** `{args.slot_profile}`")
        for q in quarantined:
            print(f"- **[HOLD / QUARANTINE]** `{q.req_id}`: {' | '.join(q.quarantine_reasons)}")
    return 0 if not quarantined else 1


def _run_compile(args: argparse.Namespace) -> int:
    signed_path: Path = args.signed_json
    if not signed_path.exists():
        print(f"ERROR: Signed baseline file not found: {signed_path}", file=sys.stderr)
        return 1

    try:
        baseline = SignedBaseline.model_validate_json(signed_path.read_text(encoding="utf-8"))
        baseline.assert_valid_signature()
    except (BaselineSignatureError, ValueError) as exc:
        print(f"ERROR: Invalid or tampered SignedBaseline: {exc}", file=sys.stderr)
        return 1

    eff_pack_id = args.pack or baseline.pack_id or "ears_incose_default"
    use_legacy_default = (
        eff_pack_id == "ears_incose_default"
        and args.pack is None
        and not baseline.pack_sha256
        and args.baseline is None
        and args.projection is None
    )
    try:
        pack = None if use_legacy_default else PackRegistry.load(eff_pack_id)
    except PackValidationError as exc:
        print(f"ERROR: Invalid Governance Pack '{eff_pack_id}': {exc}", file=sys.stderr)
        return 1

    try:
        if args.baseline is not None:
            assembled = merge_baseline_with_delta(args.baseline, baseline, pack=pack, strict_adt=True)
        else:
            assembled = assemble_signed_baseline(baseline, pack=pack, strict_adt=True)
    except (UnmappedPatternError, FileNotFoundError, ValueError) as exc:
        print(f"ERROR: Layer 2/3 Compilation or Merge Halted: {exc}", file=sys.stderr)
        return 1

    out_dir: Path = args.out
    out_dir.mkdir(parents=True, exist_ok=True)

    sysml_text, sha256 = emit_and_hash(
        assembled.graph,
        bundle_libraries=bool(args.bundle),
        pack=pack,
        projection_mode=args.projection,
    )
    suffix = "_bundled.sysml" if args.bundle else ".sysml"
    out_sysml = write_canonical_utf8_lf(out_dir / f"{assembled.graph.package_name}{suffix}", sysml_text)

    partition_files: list[str] = []
    if args.partition_by == "owner":
        shards = emit_partitioned_packages(
            assembled.graph,
            pack=pack,
            projection_mode=args.projection,
        )
        shard_dir = out_dir / f"{assembled.graph.package_name}_partitions"
        for fname, content in shards.items():
            sp = write_canonical_utf8_lf(shard_dir / fname, content)
            partition_files.append(str(sp.resolve()))

    extra_libs = list(pack.extra_library_files) if (pack is not None and not args.bundle) else None
    excel_path: Path | None = None
    html_path: Path | None = None

    with load_sysml_model(
        out_sysml,
        include_workspace_libraries=not bool(args.bundle),
        extra_library_files=extra_libs,
    ) as loaded:
        report = validate_loaded_model(
            loaded,
            profile="strict",
            reqs_csv_path=args.reqs,
            pack=pack,
        )
        if args.reports:
            excel_path = generate_excel_report(
                loaded,
                report,
                out_dir / "ModelHarness_Report.xlsx",
                reqs_csv_path=args.reqs,
            )
            html_path = generate_html_report(
                loaded,
                report,
                out_dir / "ModelHarness_Report.html",
                reqs_csv_path=args.reqs,
            )

    summary = {
        "signed_baseline": str(signed_path.resolve()),
        "pack_id": eff_pack_id,
        "projection_mode": args.projection or (pack.ontology.projection_mode if pack else "vanilla"),
        "merged_from_baseline": str(args.baseline.resolve()) if args.baseline else None,
        "bundle_sha256": baseline.bundle_sha256,
        "emitted_sysml": str(out_sysml.resolve()),
        "emitted_sha256": sha256,
        "bundled_mode": bool(args.bundle),
        "partition_files": partition_files,
        "validation_passed": report.passed,
        "error_count": len(report.errors),
        "warning_count": len(report.warnings),
        "semantic_element_count": report.semantic_element_count,
        "cameo_bundle_element_estimate": report.cameo_bundle_element_estimate,
        "conflicts": [c.message for c in assembled.graph.conflicts],
        "excel_report": str(excel_path.resolve()) if excel_path else None,
        "html_report": str(html_path.resolve()) if html_path else None,
    }

    if args.format == "json":
        print(json.dumps(summary, indent=2))
    else:
        status = "PASS" if report.passed else "FAIL"
        print(f"# ModelHarness v2.1 CDR Compile Summary — **{status}**")
        print(f"- **Governance Pack:** `{eff_pack_id}` | **Projection:** `{summary['projection_mode']}`")
        if args.baseline:
            print(f"- **Incremental Merge Baseline:** `{args.baseline}`")
        print(f"- **Emitted SysML:** `{out_sysml}` (bundled={bool(args.bundle)})")
        print(f"- **Emitted SHA-256:** `{sha256}`")
        print(f"- **SFR/PDR Baseline SHA-256:** `{baseline.bundle_sha256}`")
        print(
            f"- **Semantic Elements:** {report.semantic_element_count} "
            f"(bundled est. {report.cameo_bundle_element_estimate}) / 500 Cameo Community cap"
        )
        print(f"- **TRR/SVR Formal Verification:** {len(report.errors)} errors, {len(report.warnings)} warnings")
        if partition_files:
            print(f"- **Federated Owner Shards:** {len(partition_files)} files")
        if excel_path:
            print(f"- **4-Sheet Excel Report:** `{excel_path}`")
        if html_path:
            print(f"- **SVG-Embedded HTML Report:** `{html_path}`")
        if report.errors:
            print("\n## Validation Errors")
            for f in report.errors:
                print(f"- [{f.rule_id}] {f.element}: {f.message}")

    return 0 if report.passed else 1


def _run_demo(args: argparse.Namespace) -> int:
    app_path = REPO_ROOT / "ui" / "app.py"
    if not app_path.exists():
        print(f"ERROR: Streamlit UI entrypoint not found at {app_path}", file=sys.stderr)
        return 1
    cmd = [
        sys.executable,
        "-m",
        "streamlit",
        "run",
        str(app_path),
        "--server.port",
        str(args.port),
    ]
    return subprocess.call(cmd)


def _run_watch(args: argparse.Namespace) -> int:
    import time

    watch_dir: Path = args.directory.expanduser().resolve()
    if not watch_dir.is_dir():
        print(f"ERROR: Watch directory not found: {watch_dir}", file=sys.stderr)
        return 1
    pack = PackRegistry.load(args.pack) if args.pack else None
    seen_mtimes: dict[Path, float] = {}
    print(f"ModelHarness Sidecar Watcher monitoring: {watch_dir} (profile={args.profile}, Ctrl+C to stop)")
    try:
        while True:
            for f in sorted(watch_dir.glob("*.sysml")):
                mtime = f.stat().st_mtime
                if seen_mtimes.get(f) != mtime:
                    seen_mtimes[f] = mtime
                    rep = validate_model_file(f, profile=args.profile, reqs_csv_path=args.reqs, pack=pack)
                    status = "PASS" if rep.passed else f"FAIL ({len(rep.errors)} err)"
                    print(f"[{time.strftime('%H:%M:%S')}] {f.name} -> {status} | {rep.semantic_element_count}/500 elems")
                    for err in rep.errors:
                        print(f"    - [{err.rule_id}] {err.element}: {err.message}")
            if args.once:
                return 0
            time.sleep(max(0.25, float(args.interval)))
    except KeyboardInterrupt:
        return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "screen":
        return _run_screen(args)

    if args.command == "check":
        pack = PackRegistry.load(args.pack) if args.pack else None
        report = validate_model_file(
            args.model_file,
            profile=args.profile,
            reqs_csv_path=args.reqs,
            pack=pack,
        )
        blast = (
            compute_blast_radius_for_file(args.model_file, args.blast_radius)
            if args.blast_radius is not None
            else None
        )
        if args.format == "json":
            if blast is not None:
                out = report.to_dict()
                out["blast_radius"] = blast.to_dict()
                print(json.dumps(out, indent=2))
            else:
                print(format_validation_json(report))
        else:
            print(format_validation_markdown(report))
            if blast is not None:
                print("\n" + format_blast_radius_markdown(blast))
        return 0 if report.passed else 1

    if args.command == "diff":
        diff_report = diff_model_files(args.old_file, args.new_file)
        if args.format == "json":
            print(format_diff_json(diff_report))
        else:
            print(format_diff_markdown(diff_report))
        return 1 if diff_report.load_errors else 0

    if args.command == "compile":
        return _run_compile(args)

    if args.command == "serve":
        serve_http(host=args.host, port=args.port)
        return 0

    if args.command == "demo":
        return _run_demo(args)

    if args.command == "watch":
        return _run_watch(args)

    if args.command == "push-cameo":
        from integrations.cameo_mcp_push import main as push_main

        fwd: list[str] = []
        if args.model_file is not None:
            fwd.append(str(args.model_file))
        fwd.extend(["--mcp-url", args.mcp_url, "--target-package", args.target_package, "--mode", args.mode, "--profile", args.profile])
        if args.token:
            fwd.extend(["--token", args.token])
        if args.pack:
            fwd.extend(["--pack", args.pack])
        if args.reqs:
            fwd.extend(["--reqs", str(args.reqs)])
        if args.tool:
            fwd.extend(["--tool", args.tool])
        if args.discover:
            fwd.append("--discover")
        if args.offline_plan:
            fwd.append("--offline-plan")
        if args.execute:
            fwd.append("--execute")
        if args.force:
            fwd.append("--force")
        if args.out_plan:
            fwd.extend(["--out-plan", str(args.out_plan)])
        return push_main(fwd)

    parser.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

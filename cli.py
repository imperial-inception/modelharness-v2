"""ModelHarness v2 — Unified Command-Line Interface (`mh check`, `mh diff`, `mh compile`, `mh demo`)."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Sequence

from core.assembler import assemble_signed_baseline
from core.emitter import emit_and_hash
from core.parser_adapter import load_sysml_model
from core.schemas import BaselineSignatureError, SignedBaseline
from pipeline.adt.engine import UnmappedPatternError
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
        description="ModelHarness v2 — Governed Deterministic Requirements-to-SysML v2 Compiler & Audit Sidecar",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # 1. `check` — Day-2 Read-Only Audit Mode
    p_check = sub.add_parser(
        "check",
        help="Validate a .sysml model read-only across MH-01..MH-12 (general or strict profile).",
    )
    p_check.add_argument("model_file", type=Path, help="Path to the .sysml file to audit.")
    p_check.add_argument(
        "--profile",
        choices=("general", "strict"),
        default="general",
        help="Validation profile: 'general' (any Cameo export) or 'strict' (includes MH-12 provenance & suspect links).",
    )
    p_check.add_argument(
        "--reqs",
        type=Path,
        default=None,
        help="Optional requirements CSV for Suspect Link detection (MH-12) and derivation checks (MH-11).",
    )
    p_check.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="Output format: 'text' (Markdown) or 'json'.",
    )

    # 2. `diff` — Scoped Semantic AST Diff
    p_diff = sub.add_parser(
        "diff",
        help="Compute a plain-English AST semantic diff between two .sysml revisions.",
    )
    p_diff.add_argument("old_file", type=Path, help="Baseline (older) .sysml file.")
    p_diff.add_argument("new_file", type=Path, help="Revised (newer) .sysml file.")
    p_diff.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="Output format: 'text' (Markdown) or 'json'.",
    )

    # 3. `compile` — Deterministic Layers 2–5 Compiler
    p_compile = sub.add_parser(
        "compile",
        help="Deterministically compile a Gate 1 SignedBaseline JSON into validated .sysml + optional 4-sheet reports.",
    )
    p_compile.add_argument("signed_json", type=Path, help="Path to Gate 1 SignedBaseline JSON.")
    p_compile.add_argument(
        "--out",
        type=Path,
        default=Path("outputs"),
        help="Output directory for emitted .sysml and report artifacts (default: outputs/).",
    )
    p_compile.add_argument(
        "--bundle",
        action="store_true",
        help="Emit single-file self-contained .sysml embedding AvionicsLibrary & TraceabilityLibrary for 1-click Cameo import.",
    )
    p_compile.add_argument(
        "--reqs",
        type=Path,
        default=None,
        help="Optional requirements CSV to cross-check source_text_hash during strict validation and reporting.",
    )
    p_compile.add_argument(
        "--reports",
        action="store_true",
        help="Also generate 4-sheet Excel (ModelHarness_Report.xlsx) and standalone HTML reports.",
    )
    p_compile.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="Summary output format: 'text' or 'json'.",
    )

    # 4. `demo` — Launch Streamlit Live Demo Web App
    p_demo = sub.add_parser(
        "demo",
        help="Launch the interactive 4-tab Streamlit ModelHarness v2 web application.",
    )
    p_demo.add_argument("--port", type=int, default=8501, help="Streamlit HTTP port (default: 8501).")

    return parser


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

    try:
        assembled = assemble_signed_baseline(baseline, strict_adt=True)
    except UnmappedPatternError as exc:
        print(f"ERROR: Layer 2 ADT Quarantine: {exc}", file=sys.stderr)
        return 1

    out_dir: Path = args.out
    out_dir.mkdir(parents=True, exist_ok=True)

    sysml_text, sha256 = emit_and_hash(assembled.graph, bundle_libraries=bool(args.bundle))
    suffix = "_bundled.sysml" if args.bundle else ".sysml"
    out_sysml = out_dir / f"{assembled.graph.package_name}{suffix}"
    out_sysml.write_text(sysml_text, encoding="utf-8", newline="\n")

    # Mandatory Layer 4 strict verification on emitted file
    loaded = load_sysml_model(out_sysml)
    report = validate_loaded_model(loaded, profile="strict", reqs_csv_path=args.reqs)

    excel_path: Path | None = None
    html_path: Path | None = None
    if args.reports:
        excel_path = generate_excel_report(
            loaded, report, out_dir / "ModelHarness_Report.xlsx", reqs_csv_path=args.reqs
        )
        html_path = generate_html_report(
            loaded, report, out_dir / "ModelHarness_Report.html", reqs_csv_path=args.reqs
        )

    summary = {
        "signed_baseline": str(signed_path.resolve()),
        "bundle_sha256": baseline.bundle_sha256,
        "emitted_sysml": str(out_sysml.resolve()),
        "emitted_sha256": sha256,
        "bundled_mode": bool(args.bundle),
        "validation_passed": report.passed,
        "error_count": len(report.errors),
        "warning_count": len(report.warnings),
        "semantic_element_count": report.semantic_element_count,
        "conflicts": [c.message for c in assembled.graph.conflicts],
        "excel_report": str(excel_path.resolve()) if excel_path else None,
        "html_report": str(html_path.resolve()) if html_path else None,
    }

    if args.format == "json":
        print(json.dumps(summary, indent=2))
    else:
        status = "PASS" if report.passed else "FAIL"
        print(f"# ModelHarness v2 Compile Summary — **{status}**")
        print(f"- **Emitted SysML:** `{out_sysml}` (bundled={bool(args.bundle)})")
        print(f"- **Emitted SHA-256:** `{sha256}`")
        print(f"- **Gate 1 Baseline SHA-256:** `{baseline.bundle_sha256}`")
        print(f"- **Semantic Elements:** {report.semantic_element_count} / 500 (Cameo Community cap)")
        print(f"- **Layer 4 Strict Audit:** {len(report.errors)} errors, {len(report.warnings)} warnings")
        if excel_path:
            print(f"- **4-Sheet Excel Report:** `{excel_path}`")
        if html_path:
            print(f"- **HTML Report:** `{html_path}`")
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


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "check":
        report = validate_model_file(
            args.model_file,
            profile=args.profile,
            reqs_csv_path=args.reqs,
        )
        if args.format == "json":
            print(format_validation_json(report))
        else:
            print(format_validation_markdown(report))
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

    if args.command == "demo":
        return _run_demo(args)

    parser.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

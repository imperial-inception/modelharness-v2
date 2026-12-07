"""ModelHarness v2 — 4-Tab Interactive Streamlit Demo & Engineering Workbench.

Wired directly to the real deterministic backend (zero faked outputs):
  Tab 1: Build & Quarantine (Layer 0 screening + Quarantine Queue + Layer 1 3-Store RAG extraction)
  Tab 2: Gate 1 Human Sign-Off & Compile (Side-by-side claims, mandatory override rationale, SHA-256 lock, 5x determinism)
  Tab 3: Audit Mode, Semantic Diff & Suspect Links (MH-01..MH-12 General/Strict, Plain-English Diff, CSV Suspect Links)
  Tab 4: RTM, ICD & N² Viewer (AST-driven interactive tables + 4-sheet Excel & HTML report downloads)
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path
from typing import Any

import streamlit as st

from core.assembler import assemble_signed_baseline
from core.emitter import emit_and_hash
from core.parser_adapter import load_sysml_model
from core.schemas import BaselineSignatureError, IntentBundle, RequirementRow, SignedBaseline
from pipeline.adt.engine import ADTEngine, UnmappedPatternError
from pipeline.extractor import extract_batch
from pipeline.human_gate import Gate1Session
from pipeline.llm_adapter import DualProviderLLMAdapter, LLMConfig
from pipeline.quality_gate import (
    load_requirements_csv_text,
    load_requirements_excel,
    load_requirements_file,
    screen_batch,
)
from pipeline.retriever import ThreeStoreRetriever
from validation.reports import (
    build_audit_rows,
    build_icd_rows,
    build_n2_matrix,
    build_rtm_rows,
    generate_excel_report,
    generate_html_report,
)
from validation.rules import validate_loaded_model
from validation.semantic_diff import diff_model_files

REPO_ROOT = Path(__file__).resolve().parent.parent
INPUTS_DIR = REPO_ROOT / "tests" / "inputs"
GOLDEN_DIR = REPO_ROOT / "tests" / "golden"
BROKEN_DIR = REPO_ROOT / "tests" / "broken_models"

PRESET_CSVS: dict[str, Path] = {
    "Mixed Demo (Quarantine Showcase)": INPUTS_DIR / "demo_mixed_reqs.csv",
    "Pilot 1 — FMC -> CAS Alert (200 ms)": INPUTS_DIR / "pilot1_reqs.csv",
    "Pilot 2 — ARINC 664 IMA (7 Reqs)": INPUTS_DIR / "pilot2_reqs.csv",
}

PRESET_SIGNED: dict[str, tuple[Path, Path]] = {
    "Pilot 1 (FMC -> CAS)": (INPUTS_DIR / "pilot1_signed.json", INPUTS_DIR / "pilot1_reqs.csv"),
    "Pilot 2 (ARINC 664 IMA)": (INPUTS_DIR / "pilot2_signed.json", INPUTS_DIR / "pilot2_reqs.csv"),
}


def _init_state() -> None:
    defaults: dict[str, Any] = {
        "screened_passed": [],
        "screened_quarantined": [],
        "gate_session": None,
        "signed_baseline": None,
        "compiled_standard_sysml": "",
        "compiled_bundled_sysml": "",
        "compiled_standard_sha256": "",
        "compiled_bundled_sha256": "",
        "compiled_package_name": "",
        "compiled_temp_path": "",
        "compiled_reqs_csv_path": "",
        "determinism_hashes": [],
        "last_audit_loaded": None,
        "last_audit_report": None,
        "last_audit_csv_path": None,
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


def _load_preset_into_gate(label: str) -> None:
    signed_path, csv_path = PRESET_SIGNED[label]
    baseline = SignedBaseline.model_validate_json(signed_path.read_text(encoding="utf-8"))
    rows = load_requirements_file(csv_path)
    passed, quarantined = screen_batch(rows)
    st.session_state["screened_passed"] = passed
    st.session_state["screened_quarantined"] = quarantined
    st.session_state["gate_session"] = Gate1Session.from_extraction(
        package_name=baseline.package_name,
        soi_name=baseline.soi_name,
        extracted_bundles=baseline.bundles,
        layer0_quarantined_ids=[q.req_id for q in quarantined],
    )
    st.session_state["signed_baseline"] = baseline
    st.session_state["compiled_reqs_csv_path"] = str(csv_path)


def _compile_signed_baseline(baseline: SignedBaseline, reqs_csv: Path | None = None) -> None:
    adt = ADTEngine(auto_compile=False)
    assembled = assemble_signed_baseline(baseline, adt_engine=adt, strict_adt=True)
    std_text, std_sha = emit_and_hash(assembled.graph, bundle_libraries=False)
    bnd_text, bnd_sha = emit_and_hash(assembled.graph, bundle_libraries=True)

    tmp_dir = Path(tempfile.gettempdir()) / "modelharness_ui_artifacts"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    out_file = tmp_dir / f"{assembled.graph.package_name}_bundled.sysml"
    out_file.write_text(bnd_text, encoding="utf-8", newline="\n")

    loaded = load_sysml_model(out_file)
    report = validate_loaded_model(loaded, profile="strict", reqs_csv_path=reqs_csv)

    st.session_state["compiled_standard_sysml"] = std_text
    st.session_state["compiled_bundled_sysml"] = bnd_text
    st.session_state["compiled_standard_sha256"] = std_sha
    st.session_state["compiled_bundled_sha256"] = bnd_sha
    st.session_state["compiled_package_name"] = assembled.graph.package_name
    st.session_state["compiled_temp_path"] = str(out_file)
    st.session_state["last_audit_loaded"] = loaded
    st.session_state["last_audit_report"] = report
    st.session_state["last_audit_csv_path"] = str(reqs_csv) if reqs_csv else None


def main() -> None:
    st.set_page_config(
        page_title="ModelHarness v2 — Governed SysML v2 Compiler & Audit Sidecar",
        layout="wide",
    )
    _init_state()

    llm_cfg = LLMConfig.from_env()
    rag_mode_label = "Hybrid BM25 + ChromaDB MMR (RRF)" if llm_cfg.embedding_model else "Zero-Dependency BM25 (Default)"

    with st.sidebar:
        st.title("ModelHarness v2")
        st.caption("Governed Deterministic Requirements-to-SysML v2 Compiler & CATIA Magic 2026x Audit Sidecar")
        st.divider()
        st.markdown(f"**Layer 1 AI Provider:** `{llm_cfg.provider}`")
        st.markdown(f"**Layer 1 Model:** `{llm_cfg.model}`")
        st.markdown(f"**3-Store RAG Mode:** `{rag_mode_label}`")
        st.markdown("**Layers 2–5:** `100% Deterministic Python + Rust (zen-engine / sysml-sdk)`")
        st.divider()
        st.subheader("Quick Demo Presets")
        if st.button("Load Pilot 1 Baseline (FMC -> CAS)", key="btn_quick_p1"):
            _load_preset_into_gate("Pilot 1 (FMC -> CAS)")
            st.success("Loaded Pilot 1 into Gate 1!")
        if st.button("Load Pilot 2 Baseline (ARINC 664 IMA)", key="btn_quick_p2"):
            _load_preset_into_gate("Pilot 2 (ARINC 664 IMA)")
            st.success("Loaded Pilot 2 into Gate 1!")

    st.title("ModelHarness v2 — Deterministic SysML v2 Workbench")
    tab1, tab2, tab3, tab4 = st.tabs(
        [
            "1. Build & Quarantine",
            "2. Gate 1 Sign-Off & Compile",
            "3. Audit Mode, Semantic Diff & Suspect Links",
            "4. RTM, ICD & N² Viewer",
        ]
    )

    # =====================================================================
    # TAB 1 — BUILD & QUARANTINE (LAYER 0 + LAYER 1 3-STORE RAG)
    # =====================================================================
    with tab1:
        st.header("Layer 0 Quality Screening & Layer 1 3-Store RAG Extraction")
        input_mode = st.radio(
            "Input Source",
            ["Built-in Preset CSV", "Upload CSV / Excel", "Single Requirement Text"],
            horizontal=True,
            key="tab1_input_mode",
        )

        rows: list[RequirementRow] = []
        active_csv_path: Path | None = None

        if input_mode == "Built-in Preset CSV":
            preset_name = st.selectbox("Select Preset Dataset", list(PRESET_CSVS.keys()), key="tab1_preset")
            active_csv_path = PRESET_CSVS[preset_name]
            rows = load_requirements_file(active_csv_path)
        elif input_mode == "Upload CSV / Excel":
            uploaded = st.file_uploader("Upload requirements (.csv or .xlsx)", type=["csv", "xlsx"], key="tab1_upload")
            if uploaded is not None:
                if uploaded.name.lower().endswith(".xlsx"):
                    tmp_x = Path(tempfile.gettempdir()) / "mh_upload_reqs.xlsx"
                    tmp_x.write_bytes(uploaded.getvalue())
                    rows = load_requirements_excel(tmp_x)
                else:
                    rows = load_requirements_csv_text(uploaded.getvalue().decode("utf-8"))
        else:
            c1, c2, c3, c4 = st.columns([2, 1, 1, 1])
            s_req_id = c1.text_input("Req ID", value="REQ-DEMO-001", key="single_req_id")
            s_dal = c2.selectbox("DAL", ["DAL-A", "DAL-B", "DAL-C", "DAL-D", "DAL-E", "QM"], key="single_dal")
            s_ver = c3.selectbox("Verification (IADT)", ["Test", "Analysis", "Inspection", "Demonstration"], key="single_ver")
            s_owner = c4.text_input("Owner", value="FMC_Team", key="single_owner")
            s_text = st.text_area(
                "Derived Requirement Text",
                value="When the FMC detects a sensor failure, the FMC shall transmit a Failure Alert to the CAS within 200 ms.",
                key="single_text",
            )
            rows = [
                RequirementRow(
                    req_id=s_req_id,
                    parent_req_id=None,
                    text=s_text,
                    dal=s_dal,
                    verification_method=s_ver,
                    owner=s_owner,
                )
            ]

        if rows:
            passed, quarantined = screen_batch(rows)
            st.session_state["screened_passed"] = passed
            st.session_state["screened_quarantined"] = quarantined

            m1, m2, m3 = st.columns(3)
            m1.metric("Total Ingested", len(rows))
            m2.metric("Layer 0 PASS", len(passed))
            m3.metric("Quarantined (Blocked from AI)", len(quarantined))

            if quarantined:
                st.error(f"Quarantine Queue: {len(quarantined)} requirement(s) blocked before Layer 1 AI extraction.")
                q_table = [
                    {
                        "Req ID": q.req_id,
                        "Text": q.raw_text,
                        "Missing Fields": ", ".join(q.missing_fields) or "-",
                        "Vague Terms": ", ".join(q.vague_terms) or "-",
                        "Remediation Reasons": " | ".join(q.quarantine_reasons),
                    }
                    for q in quarantined
                ]
                st.dataframe(q_table, width="stretch")

            if passed:
                st.success(f"{len(passed)} requirement(s) passed Layer 0 screening.")
                p_table = [
                    {
                        "Req ID": p.req_id,
                        "Parent": p.parent_req_id or "-",
                        "DAL": p.dal,
                        "IADT": p.verification_method,
                        "EARS Pattern": p.ears_pattern,
                        "Compound": "Yes" if p.is_compound else "No",
                        "Text": p.raw_text,
                    }
                    for p in passed
                ]
                st.dataframe(p_table, width="stretch")

                col_a, col_b, col_c = st.columns(3)
                pkg_name = col_a.text_input("Target SysML Package Name", value="ModelHarness_Build", key="t1_pkg")
                soi_name = col_b.text_input("System-of-Interest (SoI)", value="AlertSystem", key="t1_soi")

                if col_a.button("Run Layer 1 3-Store RAG Extraction (Live LLM)", key="btn_run_l1_llm"):
                    with st.spinner(f"Running 3-Store RAG + {llm_cfg.provider}:{llm_cfg.model} (temperature=0)..."):
                        try:
                            retriever = ThreeStoreRetriever(embedding_model=llm_cfg.embedding_model)
                            adapter = DualProviderLLMAdapter(config=llm_cfg)
                            extracted = extract_batch(passed, retriever=retriever, adapter=adapter)
                            st.session_state["gate_session"] = Gate1Session.from_extraction(
                                package_name=pkg_name,
                                soi_name=soi_name,
                                extracted_bundles=extracted,
                                layer0_quarantined_ids=[q.req_id for q in quarantined],
                            )
                            st.session_state["compiled_reqs_csv_path"] = (
                                str(active_csv_path) if active_csv_path is not None else ""
                            )
                            st.success(
                                f"Extracted {len(extracted)} IntentBundle(s) via {adapter.last_model_used}. "
                                f"Proceed to Tab 2 (Gate 1 Sign-Off)."
                            )
                            for b in extracted:
                                st.caption(f"`{b.req_id}` RAG Citations: {', '.join(b.rag_citations)}")
                        except Exception as exc:
                            st.error(f"Layer 1 extraction error: {exc}")

                if col_c.button("Preview 3-Store RAG Citations (Offline BM25)", key="btn_preview_rag"):
                    retriever = ThreeStoreRetriever(active_model_path=GOLDEN_DIR / "pilot1_fmc_cas.sysml", embedding_model="")
                    first_req = passed[0]
                    ret = retriever.retrieve(f"{first_req.req_id} {first_req.raw_text}")
                    st.info(f"Retrieved {len(ret.rag_citations)} snippets in `{ret.mode}` mode for `{first_req.req_id}`:")
                    st.write(list(ret.rag_citations))

    # =====================================================================
    # TAB 2 — GATE 1 HUMAN SIGN-OFF & DETERMINISTIC COMPILE
    # =====================================================================
    with tab2:
        st.header("Gate 1 Human Sign-Off, SHA-256 Lock & Deterministic Compilation (Layers 2–5)")
        gate: Gate1Session | None = st.session_state.get("gate_session")
        if gate is None or not gate.bundles:
            st.info(
                "No IntentBundles in Gate 1 yet. Run Layer 1 extraction in Tab 1 or click a Quick Demo Preset in the sidebar."
            )
        else:
            st.markdown(
                f"**Package:** `{gate.package_name}` | **SoI:** `{gate.soi_name}` | "
                f"**Draft Bundles:** `{len(gate.bundles)}` | **Quarantined IDs:** `{sorted(gate.quarantined_ids)}`"
            )
            req_ids = sorted(gate.bundles.keys())
            selected_rid = st.selectbox("Inspect / Edit IntentBundle", req_ids, key="gate1_select_req")
            current_bundle: IntentBundle = gate.bundles[selected_rid]

            left, right = st.columns(2)
            with left:
                st.subheader(f"Source Requirement (`{current_bundle.req_id}`)")
                st.info(current_bundle.raw_text)
                st.markdown(
                    f"- **DAL:** `{current_bundle.dal}` | **Verification:** `{current_bundle.verification_method}` | **Owner:** `{current_bundle.owner}`"
                )
                st.markdown(f"- **Normalized Text SHA-256:** `{current_bundle.source_text_hash}`")
                st.markdown(f"- **RAG Citations:** {', '.join(f'`{c}`' for c in current_bundle.rag_citations) or 'None'}")
                if current_bundle.ambiguity_flags:
                    st.warning(f"Ambiguity Flags: {', '.join(current_bundle.ambiguity_flags)}")

            with right:
                st.subheader("Structured IntentBundle JSON (Editable)")
                orig_json = current_bundle.model_dump_json(indent=2)
                edited_json = st.text_area(
                    "Extracted Claims JSON",
                    value=orig_json,
                    height=260,
                    key=f"json_edit_{selected_rid}",
                )
                override_rationale = st.text_input(
                    "Override Rationale (MANDATORY if JSON was modified)",
                    value=gate.override_rationales.get(selected_rid, ""),
                    key=f"override_rat_{selected_rid}",
                )
                b1, b2 = st.columns(2)
                if b1.button("Save Human Override", key=f"btn_save_override_{selected_rid}"):
                    try:
                        gate.override_bundle_json(selected_rid, edited_json, rationale=override_rationale)
                        st.success(f"Saved human override for {selected_rid} with audit rationale.")
                    except (BaselineSignatureError, ValueError) as exc:
                        st.error(str(exc))
                if b2.button("Move to Quarantine", key=f"btn_quarantine_{selected_rid}"):
                    gate.quarantine_bundle(selected_rid)
                    st.warning(f"Moved {selected_rid} to Quarantine Queue.")

            st.divider()
            st.subheader("Seal Gate 1 Baseline & Compile Deterministic SysML v2")
            r1, r2 = st.columns(2)
            reviewer_id = r1.text_input("Approving Engineer ID", value="chief_systems_eng", key="gate1_reviewer")
            sign_rationale = r2.text_input(
                "Baseline Approval Rationale",
                value="Verified architectural allocation, port conjugation, and latency budgets.",
                key="gate1_rationale",
            )

            c_lock, c_compile, c_det = st.columns(3)
            if c_lock.button("Approve & Lock SHA-256", key="btn_lock_sha256"):
                try:
                    signed = gate.seal(reviewer_id=reviewer_id, rationale=sign_rationale)
                    st.session_state["signed_baseline"] = signed
                    st.success(f"SignedBaseline SEALED! SHA-256: `{signed.bundle_sha256}`")
                except BaselineSignatureError as exc:
                    st.error(str(exc))

            signed_bl: SignedBaseline | None = st.session_state.get("signed_baseline")
            if signed_bl is not None:
                st.code(f"Locked Gate 1 SignedBaseline SHA-256: {signed_bl.bundle_sha256}", language="text")
                if c_compile.button("Compile Deterministic .sysml", key="btn_compile_sysml"):
                    try:
                        reqs_csv_str = st.session_state.get("compiled_reqs_csv_path")
                        reqs_csv = Path(reqs_csv_str) if reqs_csv_str and Path(reqs_csv_str).exists() else None
                        _compile_signed_baseline(signed_bl, reqs_csv=reqs_csv)
                        st.success("Compiled & validated through Layers 2 -> 3 -> 5 -> Layer 4!")
                    except (BaselineSignatureError, UnmappedPatternError, ValueError) as exc:
                        st.error(f"Compilation halted: {exc}")

                if c_det.button("Re-Compile Determinism Check (5x)", key="btn_det_check"):
                    hashes = []
                    for _ in range(5):
                        res = assemble_signed_baseline(
                            signed_bl,
                            adt_engine=ADTEngine(auto_compile=False),
                            strict_adt=True,
                        )
                        _, h = emit_and_hash(res.graph, bundle_libraries=True)
                        hashes.append(h)
                    st.session_state["determinism_hashes"] = hashes

            det_hashes = st.session_state.get("determinism_hashes") or []
            if det_hashes:
                unique = len(set(det_hashes))
                if unique == 1:
                    st.success(f"5/5 Runs Bit-for-Bit Identical! SHA-256 = `{det_hashes[0]}`")
                else:
                    st.error(f"Determinism mismatch across runs: {det_hashes}")

            if st.session_state.get("compiled_bundled_sysml"):
                rep = st.session_state.get("last_audit_report")
                if rep is not None:
                    verdict = "PASS (12/12 Rules)" if rep.passed else f"FAIL ({len(rep.errors)} errors)"
                    st.markdown(
                        f"**Layer 4 Strict Validation:** `{verdict}` | "
                        f"**Semantic Elements:** `{rep.semantic_element_count} / 500` | "
                        f"**Bundled SHA-256:** `{st.session_state['compiled_bundled_sha256']}`"
                    )
                d1, d2 = st.columns(2)
                pkg = st.session_state["compiled_package_name"]
                d1.download_button(
                    "Download Standard .sysml (Modular)",
                    data=st.session_state["compiled_standard_sysml"],
                    file_name=f"{pkg}.sysml",
                    mime="text/plain",
                    key="dl_std_sysml",
                )
                d2.download_button(
                    "Download --bundle .sysml (1-Click CATIA Magic Import)",
                    data=st.session_state["compiled_bundled_sysml"],
                    file_name=f"{pkg}_bundled.sysml",
                    mime="text/plain",
                    key="dl_bnd_sysml",
                )
                with st.expander("Preview Generated SysML v2 Text", expanded=False):
                    st.code(st.session_state["compiled_standard_sysml"], language="text")

    # =====================================================================
    # TAB 3 — AUDIT MODE, SEMANTIC DIFF & SUSPECT LINKS
    # =====================================================================
    with tab3:
        st.header("Day-2 Read-Only CATIA Magic Audit Sidecar, Semantic Diff & Suspect Links")

        audit_choices: dict[str, Path] = {
            "Golden Pilot 1 (pilot1_fmc_cas.sysml)": GOLDEN_DIR / "pilot1_fmc_cas.sysml",
            "Golden Pilot 2 (pilot2_arinc664.sysml)": GOLDEN_DIR / "pilot2_arinc664.sysml",
        }
        if st.session_state.get("compiled_temp_path") and Path(st.session_state["compiled_temp_path"]).exists():
            audit_choices["Latest Compiled Model"] = Path(st.session_state["compiled_temp_path"])
        for bf in sorted(BROKEN_DIR.glob("*.sysml")):
            audit_choices[f"Fault Injection: {bf.name}"] = bf

        ac1, ac2, ac3 = st.columns([2, 1, 1])
        audit_source = ac1.selectbox("Select Model to Audit (or Upload Below)", list(audit_choices.keys()), key="audit_select")
        profile_choice = ac2.radio("Profile", ["general", "strict"], horizontal=True, key="audit_profile")
        simulate_suspect = ac3.checkbox("Simulate Edited CSV (Suspect Link)", value=False, key="audit_sim_suspect")

        uploaded_sysml = st.file_uploader("Or Upload Any CATIA Magic .sysml Export", type=["sysml"], key="audit_upload_sysml")
        uploaded_csv = st.file_uploader("Optional Requirements CSV for MH-12 Suspect Links", type=["csv"], key="audit_upload_csv")

        if st.button("Run Read-Only Audit (MH-01..MH-12)", key="btn_run_audit"):
            if uploaded_sysml is not None:
                tmp_s = Path(tempfile.gettempdir()) / f"mh_audit_{uploaded_sysml.name}"
                tmp_s.write_bytes(uploaded_sysml.getvalue())
                target_sysml = tmp_s
            else:
                target_sysml = audit_choices[audit_source]

            reqs_csv_for_audit: Path | None = None
            if uploaded_csv is not None:
                tmp_c = Path(tempfile.gettempdir()) / "mh_audit_reqs.csv"
                tmp_c.write_bytes(uploaded_csv.getvalue())
                reqs_csv_for_audit = tmp_c
            elif simulate_suspect:
                tmp_c = Path(tempfile.gettempdir()) / "mh_audit_suspect_reqs.csv"
                if "Pilot 2" in audit_source:
                    edited = (INPUTS_DIR / "pilot2_reqs.csv").read_text(encoding="utf-8").replace(
                        "not exceed 100 ms.", "not exceed 80 ms."
                    )
                else:
                    edited = (INPUTS_DIR / "pilot1_reqs.csv").read_text(encoding="utf-8").replace(
                        "within 200 ms.", "within 150 ms."
                    )
                tmp_c.write_text(edited, encoding="utf-8", newline="\n")
                reqs_csv_for_audit = tmp_c
            elif "Pilot 1" in audit_source:
                reqs_csv_for_audit = INPUTS_DIR / "pilot1_reqs.csv"
            elif "Pilot 2" in audit_source:
                reqs_csv_for_audit = INPUTS_DIR / "pilot2_reqs.csv"

            loaded = load_sysml_model(target_sysml)
            report = validate_loaded_model(
                loaded,
                profile=profile_choice,  # type: ignore[arg-type]
                reqs_csv_path=reqs_csv_for_audit,
            )
            st.session_state["last_audit_loaded"] = loaded
            st.session_state["last_audit_report"] = report
            st.session_state["last_audit_csv_path"] = str(reqs_csv_for_audit) if reqs_csv_for_audit else None

        rep = st.session_state.get("last_audit_report")
        if rep is not None:
            k1, k2, k3, k4 = st.columns(4)
            k1.metric("Audit Verdict", "PASS" if rep.passed else "FAIL")
            k2.metric("Errors", len(rep.errors))
            k3.metric("Warnings", len(rep.warnings))
            k4.metric("Semantic Elements", f"{rep.semantic_element_count} / 500")

            st.dataframe(build_audit_rows(rep), width="stretch")
            if rep.findings:
                st.subheader("Diagnostic Findings")
                for f in rep.findings:
                    if f.details.get("suspect"):
                        st.error(f"SUSPECT LINK [{f.rule_id}] `{f.element}`: {f.message}")
                    elif f.severity == "ERROR":
                        st.error(f"[{f.rule_id}] `{f.element}`: {f.message}")
                    else:
                        st.warning(f"[{f.rule_id}] `{f.element}`: {f.message}")

        st.divider()
        st.subheader("Plain-English Scoped Semantic Diff")
        dc1, dc2 = st.columns(2)
        old_key = dc1.selectbox("Baseline Revision (Old)", list(audit_choices.keys()), index=0, key="diff_old")
        new_key = dc2.selectbox(
            "Updated Revision (New)",
            list(audit_choices.keys()),
            index=min(2, len(audit_choices) - 1),
            key="diff_new",
        )
        if st.button("Compare Revisions (AST Semantic Diff)", key="btn_run_diff"):
            drep = diff_model_files(audit_choices[old_key], audit_choices[new_key])
            if drep.load_errors:
                st.error("; ".join(drep.load_errors))
            elif not drep.has_changes:
                st.success("Zero semantic differences detected.")
            else:
                st.info(f"Detected {len(drep.changes)} semantic change(s):")
                for ch in drep.changes:
                    st.markdown(f"- **[{ch.category.upper()} / {ch.change_type}]** {ch.summary}")

    # =====================================================================
    # TAB 4 — AST-DRIVEN RTM, ICD & N² VIEWER + EXCEL/HTML DOWNLOADS
    # =====================================================================
    with tab4:
        st.header("AST-Driven Engineering Deliverables (RTM, ICD, N² Matrix & Audit Log)")
        loaded_for_rpt = st.session_state.get("last_audit_loaded")
        report_for_rpt = st.session_state.get("last_audit_report")
        csv_for_rpt_str = st.session_state.get("last_audit_csv_path")
        csv_for_rpt = Path(csv_for_rpt_str) if csv_for_rpt_str and Path(csv_for_rpt_str).exists() else None

        if loaded_for_rpt is None or report_for_rpt is None:
            # Default to Golden Pilot 2 so Tab 4 is immediately rich on first open
            loaded_for_rpt = load_sysml_model(GOLDEN_DIR / "pilot2_arinc664.sysml")
            csv_for_rpt = INPUTS_DIR / "pilot2_reqs.csv"
            report_for_rpt = validate_loaded_model(loaded_for_rpt, profile="strict", reqs_csv_path=csv_for_rpt)

        rtm_rows = build_rtm_rows(loaded_for_rpt, report_for_rpt, reqs_csv_path=csv_for_rpt)
        icd_rows = build_icd_rows(loaded_for_rpt, report_for_rpt)
        n2_comps, n2_grid = build_n2_matrix(loaded_for_rpt)
        audit_rows = build_audit_rows(report_for_rpt)

        tmp_rpt_dir = Path(tempfile.gettempdir()) / "modelharness_ui_reports"
        xlsx_file = generate_excel_report(
            loaded_for_rpt,
            report_for_rpt,
            tmp_rpt_dir / "ModelHarness_Report.xlsx",
            reqs_csv_path=csv_for_rpt,
        )
        html_file = generate_html_report(
            loaded_for_rpt,
            report_for_rpt,
            tmp_rpt_dir / "ModelHarness_Report.html",
            reqs_csv_path=csv_for_rpt,
        )

        dl1, dl2 = st.columns(2)
        dl1.download_button(
            "Download 4-Sheet Excel Workbook (ModelHarness_Report.xlsx)",
            data=xlsx_file.read_bytes(),
            file_name="ModelHarness_Report.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key="dl_excel_report",
        )
        dl2.download_button(
            "Download Standalone HTML Report (ModelHarness_Report.html)",
            data=html_file.read_bytes(),
            file_name="ModelHarness_Report.html",
            mime="text/html",
            key="dl_html_report",
        )

        st.subheader("Sheet 1 — Requirements Traceability Matrix (RTM)")
        st.dataframe(rtm_rows, width="stretch")

        st.subheader("Sheet 2 — Interface Control Document (ICD)")
        st.dataframe(icd_rows, width="stretch")

        st.subheader("Sheet 3 — N² Component Interaction Matrix")
        if n2_comps:
            n2_table = [
                {
                    "Source \\ Target": src,
                    **{dst: (src if src == dst else n2_grid.get((src, dst), "")) for dst in n2_comps},
                }
                for src in n2_comps
            ]
            st.dataframe(n2_table, width="stretch")

        st.subheader("Sheet 4 — Layer 4 Audit Log (MH-01..MH-12)")
        st.dataframe(audit_rows, width="stretch")


if __name__ == "__main__":
    main()

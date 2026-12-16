"""ModelHarness v2.1 — SE-Vee-Aligned Systems Engineering Workbench (4-Tab Streamlit App, < 750 lines).

Aligned directly to the ISO/IEC/IEEE 15288 / INCOSE Systems Engineering Vee Lifecycle:
  Tab 1 (`SRR`):     Left-Vee Specification Quality, Anatomy Slots & Inline Clarification Hold Queue
  Tab 2 (`SFR/CDR`): Left-Vee -> Apex Architecture Allocation Tables, CCB Freeze & Deterministic Synthesis
  Tab 3 (`TRR`):     Right-Vee Design Verification (`MH-01..14`), Semantic Diff & V&V Re-Test Blast Radius
  Tab 4 (`SVR`):     Right-Vee V-Model Closure SVGs, Forward/Reverse RTM, ICD, N² & Deliverables
"""

from __future__ import annotations

import tempfile
from pathlib import Path

import streamlit as st

from core.assembler import assemble_signed_baseline
from core.baseline_merger import merge_baseline_with_delta
from core.emitter import emit_and_hash
from core.pack_loader import PackRegistry, ProjectionMode
from core.parser_adapter import load_sysml_model
from core.schemas import BaselineSignatureError, IntentBundle, RequirementRow, SignedBaseline
from pipeline.adt.engine import ADTEngine, UnmappedPatternError
from pipeline.extraction_cache import ExtractionCache
from pipeline.extractor import extract_batch
from pipeline.human_gate import AllocationTablesView, Gate1Session
from pipeline.llm_adapter import DualProviderLLMAdapter, LLMConfig
from pipeline.quality_gate import (
    load_requirements_csv_text,
    load_requirements_excel,
    load_requirements_file,
    screen_batch,
)
from pipeline.reqif_loader import load_requirements_reqif_text
from pipeline.retriever import ThreeStoreRetriever
from ui.view_helpers import (
    BROKEN_DIR,
    ENTERPRISE_CSS,
    GOLDEN_DIR,
    INPUTS_DIR,
    PRESET_CSVS,
    REPO_ROOT,
    build_editable_quarantine_rows,
    compile_signed_baseline_for_ui,
    init_workbench_state,
    load_pack_dictionary_rows,
    load_preset_into_gate,
    merge_inline_quarantine_edits,
    render_blast_radius_cards_html,
    render_se_vee_gate_ribbon_html,
    render_slot_badges_html,
    render_svg_card_html,
    replace_audit_loaded,
)
from validation.blast_radius import compute_blast_radius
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
from validation.svg_views import (
    render_interconnection_ibd_svg,
    render_requirement_linkage_svg,
    render_se_vee_closure_svg,
)

APP_SUBTITLE = "Pack-Driven SE Vee Requirements-to-SysML v2 Compiler, Merger & CATIA Magic Sidecar"


def main() -> None:
    st.set_page_config(page_title="ModelHarness v2.1 — SE Vee Systems Engineering Workbench", layout="wide")
    st.markdown(ENTERPRISE_CSS, unsafe_allow_html=True)
    init_workbench_state(st.session_state)

    discovered_packs = PackRegistry.discover()
    pack_map = {p.pack_id: p for p in discovered_packs}
    pack_ids = list(pack_map.keys()) or ["ears_incose_default"]

    llm_cfg = LLMConfig.from_env()
    rag_mode_label = "Hybrid BM25 + Vector MMR" if llm_cfg.embedding_model else "Offline Lexical Index (BM25)"

    baseline_merge_options: dict[str, Path | None] = {
        "Greenfield Build (No Existing .sysml Baseline)": None,
        "Day-2 Merge: Pilot 1 Baseline (pilot1_fmc_cas.sysml)": GOLDEN_DIR / "pilot1_fmc_cas.sysml",
        "Day-2 Merge: Pilot 2 IMA Baseline (pilot2_bundled.sysml)": REPO_ROOT / "outputs" / "pilot2_bundled.sysml",
    }

    with st.sidebar:
        st.markdown('<div class="mh-sidebar-brand">ModelHarness v2.1</div>', unsafe_allow_html=True)
        st.markdown(
            '<div class="mh-sidebar-cap">ISO/IEC/IEEE 15288 SE Vee Workbench for OMG SysML v2 &amp; CATIA Magic 2026x</div>',
            unsafe_allow_html=True,
        )
        st.divider()
        st.markdown("**Reference MBSE Baselines**")
        if st.button("Pilot 1 — Flight Alert (FMC -> CAS)", key="btn_quick_p1"):
            load_preset_into_gate(st.session_state, "Pilot 1 (FMC -> CAS)")
            st.success("Loaded Pilot 1 into SFR/PDR Review.")
        if st.button("Pilot 2 — ARINC 664 IMA Platform", key="btn_quick_p2"):
            load_preset_into_gate(st.session_state, "Pilot 2 (ARINC 664 IMA)")
            st.success("Loaded Pilot 2 into SFR/PDR Review.")
        if st.button("Pilot 3 — 8-LRU Multi-Category Avionics", key="btn_quick_p3"):
            load_preset_into_gate(st.session_state, "Pilot 3 (8-LRU Modular Avionics)")
            st.success("Loaded Pilot 3 (8-LRU Multi-Category) into SFR/PDR Review.")

        st.divider()
        st.markdown("**Governance Standard & Projection**")
        cur_pack_idx = pack_ids.index(st.session_state["active_pack_id"]) if st.session_state["active_pack_id"] in pack_ids else 0
        sel_pack_id = st.selectbox(
            "Engineering Governance Pack",
            pack_ids,
            index=cur_pack_idx,
            format_func=lambda pid: f"{pack_map[pid].name[:32]} ({pid})" if pid in pack_map else pid,
            key="sb_pack_select",
        )
        st.session_state["active_pack_id"] = sel_pack_id
        active_pack = pack_map.get(sel_pack_id) or PackRegistry.load("ears_incose_default")

        proj_choices: list[ProjectionMode] = ["vanilla", "metadata_tags", "semantic_dsl"]
        cur_proj = st.session_state.get("active_projection") or active_pack.ontology.projection_mode
        proj_idx = proj_choices.index(cur_proj) if cur_proj in proj_choices else 0
        sel_projection: ProjectionMode = st.selectbox(
            "SysML v2 View Projection", proj_choices, index=proj_idx, key="sb_projection_select"
        )
        st.session_state["active_projection"] = sel_projection

        sel_merge_label = st.selectbox(
            "Day-2 Incremental Merge Baseline", list(baseline_merge_options.keys()), key="sb_baseline_merge"
        )
        selected_merge_path = baseline_merge_options[sel_merge_label]

        st.divider()
        with st.expander("Engine & Governance Diagnostics", expanded=False):
            st.caption(f"Pack Hash: {active_pack.pack_sha256[:16]}")
            st.caption(f"Hierarchy: {' -> '.join(active_pack.hierarchy.levels)}")
            st.caption(f"Extraction Provider: {llm_cfg.provider} ({llm_cfg.model})")
            st.caption(f"Context Grounding: {rag_mode_label}")

    st.markdown(
        f"""
        <div class="mh-topbar">
            <div class="mh-brand">
                <div class="mh-logo">MH</div>
                <div>
                    <div class="mh-title">ModelHarness v2.1</div>
                    <div class="mh-subtitle">{APP_SUBTITLE}</div>
                </div>
            </div>
            <div class="mh-env-pill">Pack: {active_pack.pack_id} &bull; Projection: {sel_projection} &bull; CATIA Magic 2026x</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if not st.session_state.get("screened_passed") and not st.session_state.get("screened_quarantined"):
        init_rows = load_requirements_file(next(iter(PRESET_CSVS.values())))
        p0, q0 = screen_batch(init_rows, pack=active_pack)
        st.session_state["screened_passed"] = p0
        st.session_state["screened_quarantined"] = q0

    last_rep = st.session_state.get("last_audit_report")
    st.markdown(
        render_se_vee_gate_ribbon_html(
            srr_ready=len(st.session_state.get("screened_passed") or []),
            srr_held=len(st.session_state.get("screened_quarantined") or []),
            sfr_frozen=st.session_state.get("signed_baseline") is not None,
            cdr_compiled=bool(st.session_state.get("compiled_bundled_sha256")),
            svr_passed=last_rep.passed if last_rep is not None else None,
        ),
        unsafe_allow_html=True,
    )

    tab1, tab2, tab3, tab4 = st.tabs(
        [
            "1. SRR (Left-Vee): Spec Quality & Anatomy",
            "2. SFR/PDR & CDR: Allocation & Synthesis",
            "3. TRR (Right-Vee): Verification & Impact",
            "4. SVR (Right-Vee): V-Closure & Reports",
        ]
    )

    # =====================================================================
    # TAB 1 — LEFT-VEE (SRR): SPECIFICATION QUALITY, ANATOMY & HOLD QUEUE
    # =====================================================================
    with tab1:
        st.markdown('<div class="mh-sec-head">SRR Gate — Specification Quality, Anatomy Slots &amp; Decomposition</div>', unsafe_allow_html=True)
        st.markdown(
            '<div class="mh-sec-sub">Ingest CSV, Excel, OMG ReqIF (.reqif), or guided specifications; verify requirement anatomy slots and resolve held items inline before AI extraction.</div>',
            unsafe_allow_html=True,
        )

        c_src, c_ds, c_rig = st.columns([2.2, 2.2, 1.2])
        input_mode = c_src.radio(
            "Specification Source",
            ["Sample Dataset", "Upload CSV / Excel / ReqIF", "Guided Single Specification"],
            horizontal=True,
            key="tab1_input_mode",
        )
        slot_rigor = c_rig.selectbox("SRR Anatomy Rigor", ["standard", "strict"], key="tab1_slot_rigor")

        rows: list[RequirementRow] = []
        active_csv_path: Path | None = None

        if input_mode == "Sample Dataset":
            preset_name = c_ds.selectbox("Dataset", list(PRESET_CSVS.keys()), key="tab1_preset")
            active_csv_path = PRESET_CSVS[preset_name]
            dataset_key = f"preset:{preset_name}"
            if st.session_state.get("working_dataset_key") != dataset_key or st.session_state.get("working_rows") is None:
                st.session_state["working_rows"] = load_requirements_file(active_csv_path)
                st.session_state["working_dataset_key"] = dataset_key
            rows = list(st.session_state["working_rows"])
        elif input_mode == "Upload CSV / Excel / ReqIF":
            uploaded = c_ds.file_uploader(
                "Upload specification (.csv, .xlsx, .reqif, .reqifz)",
                type=["csv", "xlsx", "reqif", "reqifz"],
                key="tab1_upload",
            )
            if uploaded is not None:
                uname = uploaded.name.lower()
                dataset_key = f"upload:{uname}:{len(uploaded.getvalue())}"
                if st.session_state.get("working_dataset_key") != dataset_key:
                    if uname.endswith((".xlsx", ".xlsm")):
                        tmp_x = Path(tempfile.gettempdir()) / "mh_upload_reqs.xlsx"
                        tmp_x.write_bytes(uploaded.getvalue())
                        parsed_rows = load_requirements_excel(tmp_x)
                    elif uname.endswith(".reqif"):
                        parsed_rows = load_requirements_reqif_text(uploaded.getvalue().decode("utf-8-sig"))
                    elif uname.endswith(".reqifz"):
                        tmp_r = Path(tempfile.gettempdir()) / "mh_upload_reqs.reqifz"
                        tmp_r.write_bytes(uploaded.getvalue())
                        parsed_rows = load_requirements_file(tmp_r)
                    else:
                        parsed_rows = load_requirements_csv_text(uploaded.getvalue().decode("utf-8-sig"))
                    st.session_state["working_rows"] = parsed_rows
                    st.session_state["working_dataset_key"] = dataset_key
                rows = list(st.session_state.get("working_rows") or [])
        else:
            c1, c2, c3, c4 = st.columns([2, 1.2, 1.2, 1.4])
            s_req_id = c1.text_input("Requirement ID", value="L2-DEMO-001", key="single_req_id")
            s_dal = c2.selectbox("Assurance Tier", list(active_pack.assurance_levels), key="single_dal")
            s_ver = c3.selectbox("V&V Method", list(active_pack.verification_methods), key="single_ver")
            s_owner = c4.text_input("Responsible Subsystem Team", value="Avionics_SE", key="single_owner")
            s_text = st.text_area(
                "Specification Statement",
                value="While operating in FlightMode, when the FMC detects a sensor failure through FaultPort, the FMC shall transmit a Failure Alert to the CAS within 200 ms.",
                key="single_text",
            )
            rows = [RequirementRow(req_id=s_req_id, text=s_text, dal=s_dal, verification_method=s_ver, owner=s_owner)]

        if rows:
            passed, quarantined = screen_batch(
                rows, pack=active_pack, slot_profile="strict" if slot_rigor == "strict" else "standard"
            )
            st.session_state["screened_passed"] = passed
            st.session_state["screened_quarantined"] = quarantined

            m1, m2, m3 = st.columns(3)
            m1.metric("Specifications Ingested", len(rows))
            m2.metric("SRR Ready for Allocation", len(passed))
            m3.metric("Clarification Hold (Quarantine)", len(quarantined))

            if quarantined:
                st.error(
                    f"SRR Clarification Hold / Quarantine Queue: {len(quarantined)} requirement(s) held for engineering clarification before extraction."
                )
                edited_q = st.data_editor(
                    build_editable_quarantine_rows(quarantined),
                    width="stretch",
                    hide_index=True,
                    disabled=["Req ID", "Clarification Needed"],
                    key="tab1_quarantine_editor",
                )
                if st.button("Apply Inline Clarifications & Re-Screen SRR", key="btn_rescreen_quarantine"):
                    st.session_state["working_rows"] = merge_inline_quarantine_edits(rows, edited_q)
                    st.rerun()

            if passed:
                st.markdown(
                    f'<div class="mh-status-ok">SRR Gate Passed for {len(passed)} specification(s) — ready for grounded architecture extraction.</div>',
                    unsafe_allow_html=True,
                )
                st.dataframe(
                    [
                        {
                            "Req ID": p.req_id,
                            "Parent": p.parent_req_id or "—",
                            "Tier": p.spec_level or "—",
                            "Category": p.inferred_category or p.ears_pattern,
                            "Assurance": p.dal,
                            "V&V Method": p.verification_method,
                            "Specification Text": p.raw_text,
                        }
                        for p in passed
                    ],
                    width="stretch",
                    hide_index=True,
                )

                with st.expander("Requirement Anatomy Slot Badges & Domain Data Dictionary", expanded=False):
                    st.markdown(render_slot_badges_html([*passed, *quarantined]), unsafe_allow_html=True)
                    st.dataframe(load_pack_dictionary_rows(active_pack), width="stretch", hide_index=True)

                st.divider()
                col_a, col_b, col_c, col_d = st.columns([2, 2, 2, 2])
                pkg_name = col_a.text_input("Target SysML v2 Package", value="ModelHarness_Build", key="t1_pkg")
                soi_name = col_b.text_input("System of Interest (SoI)", value="CommonCoreSystem", key="t1_soi")

                col_c.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
                if col_c.button("Extract Grounded MBSE Allocations", type="primary", key="btn_run_l1_llm"):
                    with st.spinner("Running 3-Store RAG & SHA-256 cached extraction..."):
                        try:
                            retriever = ThreeStoreRetriever.from_pack(
                                active_pack, active_model_path=selected_merge_path, embedding_model=llm_cfg.embedding_model
                            )
                            extracted = extract_batch(
                                passed,
                                retriever=retriever,
                                adapter=DualProviderLLMAdapter(config=llm_cfg),
                                pack=active_pack,
                                cache=ExtractionCache(),
                            )
                            st.session_state["gate_session"] = Gate1Session.from_extraction(
                                package_name=pkg_name,
                                soi_name=soi_name,
                                extracted_bundles=extracted,
                                layer0_quarantined_ids=[q.req_id for q in quarantined],
                                pack_id=active_pack.pack_id,
                                pack_sha256=active_pack.pack_sha256,
                            )
                            st.session_state["compiled_reqs_csv_path"] = str(active_csv_path) if active_csv_path else ""
                            st.success(f"Extracted {len(extracted)} specification bundle(s). Proceed to Tab 2 (SFR/PDR).")
                        except Exception as exc:
                            st.error(f"Extraction error: {exc}")

                col_d.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
                if col_d.button("Preview 3-Store RAG Grounding", key="btn_preview_rag"):
                    retriever = ThreeStoreRetriever.from_pack(
                        active_pack,
                        active_model_path=selected_merge_path or (GOLDEN_DIR / "pilot1_fmc_cas.sysml"),
                        embedding_model="",
                    )
                    first_req = passed[0]
                    ret = retriever.retrieve(f"{first_req.req_id} {first_req.raw_text}")
                    st.info(f"Retrieved {len(ret.rag_citations)} grounded dictionary/baseline entries for `{first_req.req_id}`:")
                    st.write(list(ret.rag_citations))

    # =====================================================================
    # TAB 2 — LEFT-VEE -> APEX (SFR/PDR & CDR): ALLOCATION TABLES & SYNTHESIS
    # =====================================================================
    with tab2:
        st.markdown('<div class="mh-sec-head">SFR / PDR &amp; CDR Gate — Architecture Allocation Tables &amp; Baseline Freeze</div>', unsafe_allow_html=True)
        st.markdown(
            '<div class="mh-sec-sub">Inspect and refine tabular MBSE allocations with mandatory CM rationale, seal the cryptographic CCB baseline, and synthesize validated SysML v2.</div>',
            unsafe_allow_html=True,
        )

        gate: Gate1Session | None = st.session_state.get("gate_session")
        if gate is None or not gate.bundles:
            st.info("No specification bundles loaded yet. Run extraction in Tab 1 or load Pilot 1 / Pilot 2 / Pilot 3 from the sidebar.")
        else:
            s1, s2, s3, s4 = st.columns(4)
            s1.metric("SysML v2 Package", gate.package_name)
            s2.metric("System of Interest", gate.soi_name)
            s3.metric("Allocated Scope", f"{len(gate.bundles)} Reqs")
            s4.metric("Held Items", len(gate.quarantined_ids))

            selected_rid = st.selectbox("Select Specification for Allocation Review", sorted(gate.bundles.keys()), key="gate1_select_req")
            current_bundle: IntentBundle = gate.bundles[selected_rid]
            tables_view = gate.bundle_to_se_tables(selected_rid)

            st.markdown(
                f'<div class="mh-card"><strong>{current_bundle.req_id}</strong> &nbsp;|&nbsp; '
                f'Assurance: <code>{current_bundle.dal}</code> &nbsp;|&nbsp; V&amp;V: <code>{current_bundle.verification_method}</code> '
                f'&nbsp;|&nbsp; Owner: <code>{current_bundle.owner}</code><br/>{current_bundle.raw_text}</div>',
                unsafe_allow_html=True,
            )
            if current_bundle.ambiguity_flags:
                st.warning(f"Grounding / Review Advisories: {', '.join(current_bundle.ambiguity_flags)}")

            tc1, tc2 = st.columns(2)
            with tc1:
                st.caption("1. Requirement Anatomy Slots")
                ed_anat = st.data_editor(tables_view.anatomy_rows, width="stretch", hide_index=True, num_rows="dynamic", key=f"ed_anat_{selected_rid}")
                st.caption("3. Interfaces & Port Conjugation (Base Port -> ~Conjugated Port)")
                ed_if = st.data_editor(tables_view.interface_rows, width="stretch", hide_index=True, num_rows="dynamic", key=f"ed_if_{selected_rid}")
            with tc2:
                st.caption("2. System, Function & Operational Mode Allocations")
                ed_arch = st.data_editor(tables_view.architecture_rows, width="stretch", hide_index=True, num_rows="dynamic", key=f"ed_arch_{selected_rid}")
                st.caption("4. Quantitative Budgets & Margins")
                ed_bud = st.data_editor(tables_view.budget_rows, width="stretch", hide_index=True, num_rows="dynamic", key=f"ed_bud_{selected_rid}")

            override_rationale = st.text_input(
                "Configuration Management (CM) Engineering Rationale (mandatory when modifying allocations)",
                value=gate.override_rationales.get(selected_rid, ""),
                key=f"override_rat_{selected_rid}",
            )
            b1, b2 = st.columns(2)
            if b1.button("Save Tabular Allocation Revision", key=f"btn_save_override_{selected_rid}"):
                try:
                    updated_tables = AllocationTablesView(
                        anatomy_rows=list(ed_anat),
                        architecture_rows=list(ed_arch),
                        interface_rows=list(ed_if),
                        budget_rows=list(ed_bud),
                    )
                    gate.apply_se_tables_edit(selected_rid, updated_tables, rationale=override_rationale)
                    st.success(f"Recorded CM-governed allocation revision for {selected_rid}.")
                except (BaselineSignatureError, ValueError) as exc:
                    st.error(str(exc))
            if b2.button("Move Specification to Hold Queue", key=f"btn_quarantine_{selected_rid}"):
                gate.quarantine_bundle(selected_rid)
                st.warning(f"Moved {selected_rid} to Clarification Hold Queue.")

            with st.expander("Advanced: Raw Baseline JSON Inspection", expanded=False):
                raw_json = st.text_area(
                    "Raw IntentBundle JSON", value=current_bundle.model_dump_json(indent=2), height=160, key=f"json_edit_{selected_rid}"
                )
                if st.button("Apply Raw JSON Override", key=f"btn_raw_json_{selected_rid}"):
                    try:
                        gate.override_bundle_json(selected_rid, raw_json, rationale=override_rationale)
                        st.success(f"Applied raw JSON override for {selected_rid}.")
                    except (BaselineSignatureError, ValueError) as exc:
                        st.error(str(exc))

            st.divider()
            r1, r2 = st.columns([2, 4])
            reviewer_id = r1.text_input("CCB Approving Lead Engineer", value="chief_systems_eng", key="gate1_reviewer")
            sign_rationale = r2.text_input(
                "SFR / PDR Baseline Freeze Rationale",
                value="Verified architectural allocation, port conjugation, hierarchy conservation, and V&V rigor.",
                key="gate1_rationale",
            )

            c_lock, c_compile, c_det = st.columns(3)
            if c_lock.button("Approve & Freeze CCB Baseline (SHA-256)", type="primary", key="btn_lock_sha256"):
                try:
                    eff_sha = (
                        ""
                        if (active_pack.pack_id == "ears_incose_default" and not gate.pack_sha256)
                        else active_pack.pack_sha256
                    )
                    signed = gate.seal(
                        reviewer_id=reviewer_id,
                        rationale=sign_rationale,
                        pack_id=active_pack.pack_id,
                        pack_sha256=eff_sha,
                    )
                    st.session_state["signed_baseline"] = signed
                    st.success(f"CCB Baseline frozen (`{signed.bundle_sha256[:12]}`) by {signed.reviewer_id}.")
                except BaselineSignatureError as exc:
                    st.error(str(exc))

            signed_bl: SignedBaseline | None = st.session_state.get("signed_baseline")
            if signed_bl is not None:
                if c_compile.button("Synthesize & Verify SysML v2 (CDR)", type="primary", key="btn_compile_sysml"):
                    try:
                        reqs_csv_str = st.session_state.get("compiled_reqs_csv_path")
                        reqs_csv = Path(reqs_csv_str) if reqs_csv_str and Path(reqs_csv_str).exists() else None
                        compile_signed_baseline_for_ui(
                            st.session_state,
                            signed_bl,
                            reqs_csv=reqs_csv,
                            pack_id=signed_bl.pack_id or active_pack.pack_id,
                            projection_mode=sel_projection,
                            baseline_sysml_path=selected_merge_path,
                        )
                        st.success("Synthesized and formally verified SysML v2 baseline.")
                    except (BaselineSignatureError, UnmappedPatternError, ValueError) as exc:
                        st.error(f"CDR synthesis halted: {exc}")

                if c_det.button("Verify Repeatability (5x SHA-256)", key="btn_det_check"):
                    eff_pid = signed_bl.pack_id or active_pack.pack_id
                    is_leg = eff_pid == "ears_incose_default" and not signed_bl.pack_sha256 and selected_merge_path is None
                    p_obj = None if is_leg else PackRegistry.load(eff_pid)
                    adt_det = ADTEngine(auto_compile=False) if p_obj is None else ADTEngine.from_pack(p_obj)
                    st.session_state["determinism_hashes"] = [
                        emit_and_hash(
                            (
                                merge_baseline_with_delta(selected_merge_path, signed_bl, pack=p_obj, adt_engine=adt_det).graph
                                if selected_merge_path is not None
                                else assemble_signed_baseline(signed_bl, pack=p_obj, adt_engine=adt_det).graph
                            ),
                            bundle_libraries=True,
                            pack=p_obj,
                            projection_mode=None if is_leg else sel_projection,
                        )[1]
                        for _ in range(5)
                    ]

                st.markdown(
                    f'<div class="mh-status-ok">Baseline Status: <strong>CCB Frozen</strong> &nbsp;&bull;&nbsp; '
                    f'Approver: <strong>{signed_bl.reviewer_id}</strong> &nbsp;&bull;&nbsp; '
                    f'SHA-256: <code>{signed_bl.bundle_sha256[:16]}</code></div>',
                    unsafe_allow_html=True,
                )

            det_hashes = st.session_state.get("determinism_hashes") or []
            if det_hashes and len(set(det_hashes)) == 1:
                st.success(f"CDR Repeatability Verified: 5/5 runs bit-for-bit identical (`{det_hashes[0][:16]}`).")

            if st.session_state.get("compiled_bundled_sysml"):
                rep = st.session_state.get("last_audit_report")
                if rep is not None:
                    verdict = f"PASS ({len(rep.rule_summaries)}/{len(rep.rule_summaries)} Rules)" if rep.passed else f"FAIL ({len(rep.errors)} errors)"
                    st.markdown(
                        f"**Formal Verification:** `{verdict}` &nbsp;&bull;&nbsp; "
                        f"**Cameo Element Budget:** `{rep.semantic_element_count} semantic ({rep.cameo_bundle_element_estimate} bundled) / 500`"
                    )
                pkg = st.session_state["compiled_package_name"]
                d1, d2, d3 = st.columns(3)
                d1.download_button("1. Modular Model (.sysml)", data=st.session_state["compiled_standard_sysml"], file_name=f"{pkg}.sysml", mime="text/plain", key="dl_std_sysml")
                d2.download_button("2. Shared Libraries (.zip — Import Once)", data=st.session_state["compiled_libraries_zip"], file_name=f"{active_pack.pack_id}_libraries.zip", mime="application/zip", key="dl_lib_zip")
                d3.download_button("3. 1-Click Cameo Starter Bundle (.sysml)", data=st.session_state["compiled_bundled_sysml"], file_name=f"{pkg}_bundled.sysml", mime="text/plain", key="dl_bnd_sysml")
                with st.expander("Preview Synthesized OMG SysML v2 Text", expanded=False):
                    st.code(st.session_state["compiled_standard_sysml"], language="text")

    # =====================================================================
    # TAB 3 — RIGHT-VEE (TRR): FORMAL AUDIT, DIFF & V&V RE-TEST BLAST RADIUS
    # =====================================================================
    with tab3:
        st.markdown('<div class="mh-sec-head">TRR Gate — Read-Only CATIA Magic Verification, Margins &amp; Blast Radius</div>', unsafe_allow_html=True)
        st.markdown(
            '<div class="mh-sec-sub">Audit any CATIA Magic / Cameo .sysml export across MH-01..MH-14, detect Suspect Links, compare 10-bucket semantic diffs, and identify V&amp;V test cases requiring re-execution.</div>',
            unsafe_allow_html=True,
        )

        audit_choices: dict[str, Path] = {
            "Pilot 1 — Flight Alert (pilot1_fmc_cas.sysml)": GOLDEN_DIR / "pilot1_fmc_cas.sysml",
            "Pilot 2 — ARINC 664 IMA (pilot2_arinc664.sysml)": GOLDEN_DIR / "pilot2_arinc664.sysml",
        }
        if st.session_state.get("compiled_temp_path") and Path(st.session_state["compiled_temp_path"]).exists():
            audit_choices["Latest Compiled Model"] = Path(st.session_state["compiled_temp_path"])
        for bf in sorted(BROKEN_DIR.glob("*.sysml")):
            audit_choices[f"Fault Test: {bf.name}"] = bf

        ac1, ac2, ac3, ac4 = st.columns([3, 1.4, 1.8, 1.5])
        audit_source = ac1.selectbox("Model to Audit", list(audit_choices.keys()), key="audit_select")
        profile_choice = ac2.radio("Audit Profile", ["general", "strict"], horizontal=True, key="audit_profile")
        ac3.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
        simulate_suspect = ac3.checkbox("Simulate Requirement Edit", value=False, key="audit_sim_suspect")
        ac4.markdown("<div style='height:26px'></div>", unsafe_allow_html=True)
        run_audit_clicked = ac4.button("Run Read-Only Audit", type="primary", key="btn_run_audit")

        with st.expander("Upload External CATIA Magic Export (.sysml) or Specification (.csv / .reqif)", expanded=False):
            u1, u2 = st.columns(2)
            uploaded_sysml = u1.file_uploader("Upload .sysml export", type=["sysml"], key="audit_upload_sysml")
            uploaded_csv = u2.file_uploader("Optional Requirements (.csv or .reqif)", type=["csv", "reqif"], key="audit_upload_csv")

        if run_audit_clicked:
            if uploaded_sysml is not None:
                target_sysml = Path(tempfile.gettempdir()) / f"mh_audit_{uploaded_sysml.name}"
                target_sysml.write_bytes(uploaded_sysml.getvalue())
            else:
                target_sysml = audit_choices[audit_source]

            reqs_csv_for_audit: Path | None = None
            if uploaded_csv is not None:
                ext = ".reqif" if uploaded_csv.name.lower().endswith(".reqif") else ".csv"
                reqs_csv_for_audit = Path(tempfile.gettempdir()) / f"mh_audit_reqs{ext}"
                reqs_csv_for_audit.write_bytes(uploaded_csv.getvalue())
            elif simulate_suspect:
                reqs_csv_for_audit = Path(tempfile.gettempdir()) / "mh_audit_suspect_reqs.csv"
                if "Pilot 2" in audit_source:
                    edited = (INPUTS_DIR / "pilot2_reqs.csv").read_text(encoding="utf-8").replace("not exceed 100 ms.", "not exceed 80 ms.")
                else:
                    edited = (INPUTS_DIR / "pilot1_reqs.csv").read_text(encoding="utf-8").replace("within 200 ms.", "within 150 ms.")
                reqs_csv_for_audit.write_text(edited, encoding="utf-8", newline="\n")
            elif "Pilot 1" in audit_source:
                reqs_csv_for_audit = INPUTS_DIR / "pilot1_reqs.csv"
            elif "Pilot 2" in audit_source:
                reqs_csv_for_audit = INPUTS_DIR / "pilot2_reqs.csv"

            audit_pack = active_pack if active_pack.pack_id != "ears_incose_default" else None
            loaded = load_sysml_model(
                target_sysml, extra_library_files=list(audit_pack.extra_library_files) if audit_pack else None
            )
            report = validate_loaded_model(
                loaded, profile=profile_choice, reqs_csv_path=reqs_csv_for_audit, pack=audit_pack  # type: ignore[arg-type]
            )
            suspect_rids = [
                str(f.details.get("req_id"))
                for f in report.findings
                if f.rule_id == "MH-12" and f.details.get("suspect") and f.details.get("req_id")
            ]
            seed_rids = suspect_rids or ([loaded.requirements[0].req_id] if loaded.requirements else [])
            st.session_state["last_blast_radius"] = compute_blast_radius(loaded, seed_rids) if seed_rids else None
            replace_audit_loaded(st.session_state, loaded)
            st.session_state["last_audit_report"] = report
            st.session_state["last_audit_csv_path"] = str(reqs_csv_for_audit) if reqs_csv_for_audit else None

        rep = st.session_state.get("last_audit_report")
        if rep is not None:
            k1, k2, k3, k4 = st.columns(4)
            k1.metric("TRR Audit Verdict", "PASS" if rep.passed else "FAIL")
            k2.metric("Errors / Warnings", f"{len(rep.errors)} / {len(rep.warnings)}")
            k3.metric("Forward / Reverse Trace", f"{rep.forward_coverage_pct:.0f}% / {rep.backward_traceability_pct:.0f}%")
            k4.metric("Cameo Budget", f"{rep.semantic_element_count} / 500")

            for f in rep.findings:
                if f.details.get("suspect"):
                    st.error(f"SUSPECT LINK [{f.rule_id}] `{f.element}` — {f.message}")
                elif f.severity == "ERROR":
                    st.error(f"[{f.rule_id}] `{f.element}` — {f.message}")
                else:
                    st.warning(f"[{f.rule_id}] `{f.element}` — {f.message}")

            blast_rep = st.session_state.get("last_blast_radius")
            if blast_rep is not None:
                st.markdown(render_blast_radius_cards_html(blast_rep), unsafe_allow_html=True)
            st.dataframe(build_audit_rows(rep), width="stretch", hide_index=True)

        st.divider()
        st.markdown('<div class="mh-sec-head">10-Bucket Scoped AST Semantic Diff</div>', unsafe_allow_html=True)
        dc1, dc2, dc3 = st.columns([2.5, 2.5, 1.5])
        old_key = dc1.selectbox("Baseline Revision", list(audit_choices.keys()), index=0, key="diff_old")
        new_key = dc2.selectbox("Updated Revision", list(audit_choices.keys()), index=min(1, len(audit_choices) - 1), key="diff_new")
        dc3.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
        if dc3.button("Compare Revisions", key="btn_run_diff"):
            drep = diff_model_files(audit_choices[old_key], audit_choices[new_key])
            if drep.load_errors:
                st.error("; ".join(drep.load_errors))
            elif not drep.has_changes:
                st.success("No semantic differences detected across all 10 MBSE buckets.")
            else:
                st.info(f"Detected {len(drep.changes)} semantic change(s) across AST:")
                for ch in drep.changes:
                    st.markdown(f"- **[{ch.category.upper()} / {ch.change_type}]** {ch.summary}")

    # =====================================================================
    # TAB 4 — RIGHT-VEE (SVR): SE VEE SVGS, RTM, ICD, N² & DELIVERABLES
    # =====================================================================
    with tab4:
        st.markdown('<div class="mh-sec-head">SVR Gate — V-Model Closure Diagrams, RTM/ICD &amp; Engineering Exports</div>', unsafe_allow_html=True)
        st.markdown(
            '<div class="mh-sec-sub">Live pure-Python SVG architecture views, bidirectional RTM, conjugated ICD, N² matrix, and formal review packages.</div>',
            unsafe_allow_html=True,
        )

        loaded_for_rpt = st.session_state.get("last_audit_loaded")
        report_for_rpt = st.session_state.get("last_audit_report")
        csv_for_rpt_str = st.session_state.get("last_audit_csv_path")
        csv_for_rpt = Path(csv_for_rpt_str) if csv_for_rpt_str and Path(csv_for_rpt_str).exists() else None

        if loaded_for_rpt is None or report_for_rpt is None:
            loaded_for_rpt = load_sysml_model(GOLDEN_DIR / "pilot2_arinc664.sysml")
            replace_audit_loaded(st.session_state, loaded_for_rpt)
            csv_for_rpt = INPUTS_DIR / "pilot2_reqs.csv"
            report_for_rpt = validate_loaded_model(loaded_for_rpt, profile="strict", reqs_csv_path=csv_for_rpt)
            st.session_state["last_audit_report"] = report_for_rpt

        rtm_rows = build_rtm_rows(loaded_for_rpt, report_for_rpt, reqs_csv_path=csv_for_rpt)
        icd_rows = build_icd_rows(loaded_for_rpt, report_for_rpt)
        n2_comps, n2_grid = build_n2_matrix(loaded_for_rpt)
        audit_rows = build_audit_rows(report_for_rpt)

        tmp_rpt_dir = Path(tempfile.gettempdir()) / "modelharness_ui_reports"
        xlsx_file = generate_excel_report(loaded_for_rpt, report_for_rpt, tmp_rpt_dir / "ModelHarness_Report.xlsx", reqs_csv_path=csv_for_rpt)
        html_file = generate_html_report(loaded_for_rpt, report_for_rpt, tmp_rpt_dir / "ModelHarness_Report.html", reqs_csv_path=csv_for_rpt)

        dl1, dl2, _ = st.columns([2.2, 2.4, 3])
        dl1.download_button("Export 4-Sheet Excel Workbook (.xlsx)", data=xlsx_file.read_bytes(), file_name="ModelHarness_Report.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", key="dl_excel_report")
        dl2.download_button("Export SVG-Embedded HTML Report (.html)", data=html_file.read_bytes(), file_name="ModelHarness_Report.html", mime="text/html", key="dl_html_report")

        st.markdown("**1. Systems Engineering Vee Lifecycle Closure View**")
        st.markdown(render_svg_card_html(render_se_vee_closure_svg(loaded_for_rpt, report_for_rpt)), unsafe_allow_html=True)

        v_left, v_right = st.columns(2)
        with v_left:
            req_choices = [r.req_id for r in sorted(loaded_for_rpt.requirements, key=lambda r: r.req_id)]
            focus_rid = st.selectbox("Inspect Requirement Linkage", req_choices or [""], key="tab4_req_focus")
            st.markdown(render_svg_card_html(render_requirement_linkage_svg(loaded_for_rpt, focus_rid or None)), unsafe_allow_html=True)
        with v_right:
            ibd_filter = st.text_input("Filter Physical IBD Neighborhood (LRU / Switch)", value="", key="tab4_ibd_filter")
            st.markdown(
                render_svg_card_html(render_interconnection_ibd_svg(loaded_for_rpt, report_for_rpt, focus_filter=ibd_filter or None)),
                unsafe_allow_html=True,
            )

        st.markdown("**2. Bidirectional Requirements Traceability Matrix (RTM)**")
        st.dataframe(rtm_rows, width="stretch", hide_index=True)

        st.markdown("**3. Conjugated Interface Control Document (ICD)**")
        st.dataframe(icd_rows, width="stretch", hide_index=True)

        with st.expander("4. N² Component Interaction Matrix & Formal Verification Log", expanded=False):
            if n2_comps:
                n2_table = [
                    {"Source \\ Target": src, **{dst: (src if src == dst else n2_grid.get((src, dst), "")) for dst in n2_comps}}
                    for src in n2_comps
                ]
                st.dataframe(n2_table, width="stretch", hide_index=True)
            st.dataframe(audit_rows, width="stretch", hide_index=True)


if __name__ == "__main__":
    main()

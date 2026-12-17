"""ModelHarness v2.1 — Modern MBSE Engineering Workbench (`ui/app.py`).

User-friendly 4-stage Systems Engineering Workbench built on a 100% deterministic SysML v2 core:
  Left Dock:  Quick Reference Projects (with active highlight), Collapsible Containment Tree & Options
  Top Bar:    Live Package, Pack, Element Budget & Validation Status + 4-Stage Guided Workflow Stepper
  Tab 1:      Requirements Table (KPI summary, Quarantine callouts + inline editor, RAG preview & AI extract)
  Tab 2:      Allocation & SysML (Lifecycle actions, Requirement Context + Citations, typed grids & live SysML)
  Tab 3:      Diagrams & Matrices (De-overlapped IBD, Requirement Trace, V-Model, RTM, ICD & N² + cached exports)
  Tab 4:      Validation Panel (Read-only Cameo sidecar, Interactive Blast Radius Explorer & persisted AST Diff)
"""

from __future__ import annotations

from pathlib import Path

import streamlit as st

from core.pack_loader import PackRegistry, ProjectionMode
from core.schemas import BaselineSignatureError, IntentBundle, RequirementRow, SignedBaseline
from pipeline.adt.engine import UnmappedPatternError
from pipeline.extraction_cache import ExtractionCache
from pipeline.extractor import extract_batch
from pipeline.human_gate import AllocationTablesView, Gate1Session
from pipeline.llm_adapter import DualProviderLLMAdapter, LLMConfig
from pipeline.quality_gate import load_requirements_file, screen_batch
from pipeline.retriever import ThreeStoreRetriever
from ui.view_helpers import (
    ANATOMY_COLUMNS,
    ARCH_COLUMNS,
    BUDGET_COLUMNS,
    ENTERPRISE_CSS,
    GOLDEN_DIR,
    INTERFACE_COLUMNS,
    PRESET_CSVS,
    REPO_ROOT,
    build_audit_choices,
    build_editable_quarantine_rows,
    build_rag_preview_rows,
    compile_signed_baseline_for_ui,
    editor_df_to_rows,
    get_or_build_reports,
    init_workbench_state,
    load_pack_dictionary_rows,
    load_preset_into_gate,
    merge_inline_quarantine_edits,
    parse_uploaded_requirements_bytes,
    render_blast_radius_cards_html,
    render_catia_command_bar_html,
    render_containment_tree_html,
    render_diff_cards_html,
    render_kpi_strip_html,
    render_quarantine_callouts_html,
    render_req_context_card_html,
    render_svg_card_html,
    render_workflow_stepper_html,
    rows_to_editor_df,
    run_audit_for_ui,
    run_determinism_check_for_ui,
)
from validation.blast_radius import compute_blast_radius
from validation.reports import build_audit_rows, build_icd_rows, build_n2_matrix, build_rtm_rows
from validation.semantic_diff import diff_model_files
from validation.svg_views import (
    render_interconnection_ibd_svg,
    render_requirement_linkage_svg,
    render_se_vee_closure_svg,
)


def main() -> None:
    st.set_page_config(page_title="ModelHarness — SysML v2 MBSE Workbench", layout="wide")
    st.markdown(ENTERPRISE_CSS, unsafe_allow_html=True)
    init_workbench_state(st.session_state)

    discovered_packs = PackRegistry.discover()
    pack_map = {p.pack_id: p for p in discovered_packs}
    pack_ids = list(pack_map.keys()) or ["ears_incose_default"]
    llm_cfg = LLMConfig.from_env()

    baseline_merge_options: dict[str, Path | None] = {
        "None (New Model)": None,
        "Merge: Pilot 1 Cameo Baseline (.sysml)": GOLDEN_DIR / "pilot1_fmc_cas.sysml",
        "Merge: Pilot 2 IMA Baseline (.sysml)": REPO_ROOT / "outputs" / "pilot2_bundled.sysml",
    }

    # -----------------------------------------------------------------
    # LEFT DOCK — REFERENCE PROJECTS, PROFILE OPTIONS & CONTAINMENT TREE
    # -----------------------------------------------------------------
    with st.sidebar:
        st.markdown('<div class="mh-dock-hdr">Reference Projects</div>', unsafe_allow_html=True)
        active_proj = st.session_state.get("active_project_label", "")
        quick_projects = [
            ("Flight Alert (FMC -> CAS)", "Pilot 1 (FMC -> CAS)", "btn_quick_p1"),
            ("ARINC 664 IMA Platform", "Pilot 2 (ARINC 664 IMA)", "btn_quick_p2"),
            ("Common Core Avionics (8 LRUs)", "Pilot 3 (8-LRU Modular Avionics)", "btn_quick_p3"),
        ]
        for btn_lbl, preset_key, btn_key in quick_projects:
            is_cur = active_proj == preset_key
            if st.button(
                f"● {btn_lbl}" if is_cur else btn_lbl,
                key=btn_key,
                type="primary" if is_cur else "secondary",
                width="stretch",
            ):
                load_preset_into_gate(st.session_state, preset_key)
                st.rerun()

        if st.session_state.get("sb_pack_select") not in pack_ids:
            cur_pid = st.session_state["active_pack_id"]
            st.session_state["sb_pack_select"] = cur_pid if cur_pid in pack_ids else pack_ids[0]
        proj_choices: list[ProjectionMode] = ["vanilla", "metadata_tags", "semantic_dsl"]
        if st.session_state.get("sb_projection_select") not in proj_choices:
            st.session_state["sb_projection_select"] = st.session_state.get("active_projection", "vanilla")

        with st.expander("Profile & Merge Options", expanded=False):
            sel_pack_id = st.selectbox(
                "Domain Profile (Pack)",
                pack_ids,
                format_func=lambda pid: pack_map[pid].name[:32] if pid in pack_map else pid,
                key="sb_pack_select",
            )
            st.session_state["active_pack_id"] = sel_pack_id
            active_pack = pack_map.get(sel_pack_id) or PackRegistry.load("ears_incose_default")
            sel_projection: ProjectionMode = st.selectbox("SysML v2 Notation", proj_choices, key="sb_projection_select")
            st.session_state["active_projection"] = sel_projection
            sel_merge_label = st.selectbox("Cameo Baseline Merge", list(baseline_merge_options.keys()), key="sb_baseline_merge")
            selected_merge_path = baseline_merge_options[sel_merge_label]
            slot_rigor = st.selectbox("Requirement Check Mode", ["standard", "strict"], key="tab1_slot_rigor")
            st.caption(f"AI Layer 1: `{llm_cfg.provider}` / `{llm_cfg.model}`")

        if not st.session_state.get("screened_passed") and not st.session_state.get("screened_quarantined"):
            init_rows = load_requirements_file(next(iter(PRESET_CSVS.values())))
            p0, q0 = screen_batch(init_rows, pack=active_pack)
            st.session_state["screened_passed"] = p0
            st.session_state["screened_quarantined"] = q0

        gate_sb: Gate1Session | None = st.session_state.get("gate_session")
        active_pkg_label = (
            st.session_state.get("active_model_label")
            or st.session_state.get("compiled_package_name")
            or (gate_sb.package_name if gate_sb else "")
            or "Draft_Specifications"
        )
        st.markdown('<div class="mh-dock-hdr">Model Containment Tree</div>', unsafe_allow_html=True)
        st.markdown(
            render_containment_tree_html(
                package_name=active_pkg_label,
                loaded=st.session_state.get("last_audit_loaded"),
                gate=gate_sb,
                screened_passed=st.session_state.get("screened_passed") or [],
                screened_quarantined=st.session_state.get("screened_quarantined") or [],
            ),
            unsafe_allow_html=True,
        )

    # -----------------------------------------------------------------
    # TOP COMMAND BAR, 4-STAGE STEPPER & FLASH FEEDBACK
    # -----------------------------------------------------------------
    last_rep = st.session_state.get("last_audit_report")
    ready_cnt = len(st.session_state.get("screened_passed") or [])
    held_cnt = len(st.session_state.get("screened_quarantined") or [])
    st.markdown(
        render_catia_command_bar_html(
            package_name=f"{active_pkg_label}.sysml",
            element_count=last_rep.semantic_element_count if last_rep is not None else None,
            audit_passed=last_rep.passed if last_rep is not None else None,
            error_count=len(last_rep.errors) if last_rep is not None else 0,
            ready_count=ready_cnt,
            held_count=held_cnt,
            pack_label=active_pack.pack_id,
        ),
        unsafe_allow_html=True,
    )
    st.markdown(
        render_workflow_stepper_html(
            ready_count=ready_cnt,
            held_count=held_cnt,
            has_gate=bool(gate_sb and gate_sb.bundles),
            is_approved=st.session_state.get("signed_baseline") is not None,
            has_built=bool(st.session_state.get("compiled_bundled_sysml")),
            audit_passed=last_rep.passed if last_rep is not None else None,
            error_count=len(last_rep.errors) if last_rep is not None else 0,
        ),
        unsafe_allow_html=True,
    )

    flash = st.session_state.pop("flash_notice", None)
    if flash:
        getattr(st, flash[0] if flash[0] in ("success", "warning", "error", "info") else "info")(flash[1])

    tab1, tab2, tab3, tab4 = st.tabs(
        ["1. Requirements Table", "2. Allocation & SysML", "3. Diagrams & Matrices", "4. Validation Panel"]
    )

    # =====================================================================
    # TAB 1 — REQUIREMENTS TABLE & QUARANTINE GATE (SRR)
    # =====================================================================
    with tab1:
        c_src, c_ds = st.columns([1.8, 2.6])
        input_mode = c_src.radio(
            "Input",
            ["Reference Table", "Import File (.csv / .xlsx / .reqif)", "New Row"],
            horizontal=True,
            label_visibility="collapsed",
            key="tab1_input_mode",
        )

        rows: list[RequirementRow] = []
        active_csv_path: Path | None = None
        if input_mode == "Reference Table":
            preset_name = c_ds.selectbox("Specification Table", list(PRESET_CSVS.keys()), label_visibility="collapsed", key="tab1_preset")
            active_csv_path = PRESET_CSVS[preset_name]
            dataset_key = f"preset:{preset_name}"
            if st.session_state.get("working_dataset_key") != dataset_key or st.session_state.get("working_rows") is None:
                st.session_state["working_rows"] = load_requirements_file(active_csv_path)
                st.session_state["working_dataset_key"] = dataset_key
            rows = list(st.session_state["working_rows"])
        elif input_mode.startswith("Import File"):
            uploaded = c_ds.file_uploader(
                "Import (.csv, .xlsx, .reqif, .reqifz)",
                type=["csv", "xlsx", "reqif", "reqifz"],
                label_visibility="collapsed",
                key="tab1_upload",
            )
            if uploaded is not None:
                dataset_key = f"upload:{uploaded.name.lower()}:{len(uploaded.getvalue())}"
                if st.session_state.get("working_dataset_key") != dataset_key:
                    st.session_state["working_rows"] = parse_uploaded_requirements_bytes(uploaded.name, uploaded.getvalue())
                    st.session_state["working_dataset_key"] = dataset_key
                rows = list(st.session_state.get("working_rows") or [])
        else:
            c1, c2, c3, c4 = st.columns([1.6, 1.1, 1.1, 1.4])
            s_req_id = c1.text_input("ID", value="REQ-001", key="single_req_id")
            s_dal = c2.selectbox("Criticality", list(active_pack.assurance_levels), key="single_dal")
            s_ver = c3.selectbox("Verify", list(active_pack.verification_methods), key="single_ver")
            s_owner = c4.text_input("Owner", value="Avionics_SE", key="single_owner")
            s_text = st.text_input(
                "Specification Text",
                value="While operating in FlightMode, when the FMC detects a sensor failure through FaultPort, the FMC shall transmit a Failure Alert to the CAS within 200 ms.",
                key="single_text",
            )
            rows = [RequirementRow(req_id=s_req_id, text=s_text, dal=s_dal, verification_method=s_ver, owner=s_owner)]

        if rows:
            passed, quarantined = screen_batch(rows, pack=active_pack, slot_profile="strict" if slot_rigor == "strict" else "standard")
            st.session_state["screened_passed"] = passed
            st.session_state["screened_quarantined"] = quarantined
            st.markdown(
                render_kpi_strip_html([
                    ("Total Specifications", str(len(rows)), "Ingested at SRR Gate", "mh-kpi-blue"),
                    ("Ready for Modeling", str(len(passed)), "Passed EARS & slot checks", "mh-kpi-ok"),
                    ("Quarantine Hold", str(len(quarantined)), "Fix inline before AI sees them" if quarantined else "Zero blocked rows", "mh-kpi-fail" if quarantined else "mh-kpi-ok"),
                    ("Active Pack & AI", active_pack.pack_id, f"{llm_cfg.provider}: {llm_cfg.model}", "mh-kpi-blue"),
                ]),
                unsafe_allow_html=True,
            )

            if quarantined:
                st.error(f"Quarantine Queue: {len(quarantined)} row(s) blocked before Layer 1 AI — resolve the issues below inline.")
                st.markdown(render_quarantine_callouts_html(quarantined), unsafe_allow_html=True)
                edited_q = st.data_editor(
                    build_editable_quarantine_rows(quarantined),
                    width="stretch",
                    hide_index=True,
                    disabled=["Req ID", "Issue"],
                    column_config={
                        "Requirement Text": st.column_config.TextColumn(width="large"),
                        "Issue": st.column_config.TextColumn(width="large"),
                    },
                    key="tab1_quarantine_editor",
                )
                if st.button("Apply Edits & Re-Check Table", key="btn_rescreen_quarantine"):
                    repaired = merge_inline_quarantine_edits(rows, edited_q)
                    if input_mode == "New Row" and repaired:
                        st.session_state["single_req_id"] = repaired[0].req_id
                        if repaired[0].dal in active_pack.assurance_levels:
                            st.session_state["single_dal"] = repaired[0].dal
                        if repaired[0].verification_method in active_pack.verification_methods:
                            st.session_state["single_ver"] = repaired[0].verification_method
                        st.session_state["single_owner"] = repaired[0].owner
                        st.session_state["single_text"] = repaired[0].text
                    else:
                        st.session_state["working_rows"] = repaired
                    st.rerun()

            if passed:
                st.dataframe(
                    [
                        {
                            "#": idx + 1,
                            "ID": p.req_id,
                            "Parent": p.parent_req_id or "—",
                            "Specification Text": p.raw_text,
                            "Category": p.inferred_category or p.ears_pattern,
                            "Tier": p.spec_level or "—",
                            "DAL": p.dal,
                            "Verify": p.verification_method,
                        }
                        for idx, p in enumerate(passed)
                    ],
                    width="stretch",
                    hide_index=True,
                    column_config={"Specification Text": st.column_config.TextColumn(width="large")},
                )

                act_l, act_m, act_r = st.columns([2.6, 1.35, 1.35])
                with act_l.expander("Target Package & Domain Glossary", expanded=False):
                    p_col1, p_col2 = st.columns(2)
                    pkg_name = p_col1.text_input("Package Name", value="ModelHarness_Build", key="t1_pkg")
                    soi_name = p_col2.text_input("System Block (SoI)", value="CommonCoreSystem", key="t1_soi")
                    st.dataframe(load_pack_dictionary_rows(active_pack), width="stretch", hide_index=True)

                if act_m.button("Preview RAG Citations", width="stretch", key="btn_preview_rag"):
                    st.session_state["rag_preview_rows"] = build_rag_preview_rows(passed, active_pack, selected_merge_path)

                if act_r.button("Extract Architecture", type="primary", width="stretch", key="btn_run_l1_llm"):
                    with st.spinner(f"Extracting structured allocations via {llm_cfg.provider} ({llm_cfg.model})..."):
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
                            st.session_state["signed_baseline"] = None
                            st.session_state["active_model_label"] = pkg_name
                            st.session_state["compiled_reqs_csv_path"] = str(active_csv_path) if active_csv_path else ""
                            st.session_state["flash_notice"] = (
                                "success",
                                f"Extracted {len(extracted)} requirement allocation(s). Open Tab 2 ('2. Allocation & SysML') to review & approve.",
                            )
                            st.rerun()
                        except Exception as exc:
                            st.error(f"Extraction failed: {exc}")

                if st.session_state.get("rag_preview_rows"):
                    st.caption("Offline 3-Store RAG Grounding Preview (Glossary + Active Model + Few-Shot Bank)")
                    st.dataframe(
                        st.session_state["rag_preview_rows"],
                        width="stretch",
                        hide_index=True,
                        column_config={"Top Grounding Citations (3-Store BM25)": st.column_config.TextColumn(width="large")},
                    )

    # =====================================================================
    # TAB 2 — ALLOCATION INSPECTOR & LIVE SYSML v2 (SFR / PDR & CDR)
    # =====================================================================
    with tab2:
        gate: Gate1Session | None = st.session_state.get("gate_session")
        if gate is None or not gate.bundles:
            st.info("Pick a Reference Project in the left sidebar for an instant walkthrough, or click **Extract Architecture** in Tab 1.")
        else:
            signed_bl: SignedBaseline | None = st.session_state.get("signed_baseline")
            tb1, tb2, tb3 = st.columns([1.3, 1.35, 1.45])
            if tb1.button("Approve Baseline", width="stretch", key="btn_lock_sha256"):
                try:
                    eff_sha = "" if (active_pack.pack_id == "ears_incose_default" and not gate.pack_sha256) else active_pack.pack_sha256
                    sealed = gate.seal(
                        reviewer_id=st.session_state.get("gate1_reviewer", "lead_systems_eng"),
                        rationale=st.session_state.get("gate1_rationale", "Baseline approved."),
                        pack_id=active_pack.pack_id,
                        pack_sha256=eff_sha,
                    )
                    st.session_state["signed_baseline"] = sealed
                    st.session_state["flash_notice"] = ("success", f"Baseline approved & locked (SHA-256: {sealed.bundle_sha256[:12]}…). Click 'Build SysML v2' to compile.")
                    st.rerun()
                except BaselineSignatureError as exc:
                    st.error(str(exc))

            if tb2.button("Build SysML v2", type="primary", width="stretch", disabled=(signed_bl is None), key="btn_compile_sysml"):
                if signed_bl is not None:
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
                        st.session_state["audit_select"] = "Active Built Model"
                        rep_done = st.session_state.get("last_audit_report")
                        verdict = "PASS" if (rep_done and rep_done.passed) else "FAIL"
                        st.session_state["flash_notice"] = (
                            "success" if verdict == "PASS" else "warning",
                            f"Compiled '{gate.package_name}' deterministically (SHA-256: {st.session_state['compiled_bundled_sha256'][:12]}…) — Validation: {verdict}.",
                        )
                        st.rerun()
                    except (BaselineSignatureError, UnmappedPatternError, ValueError) as exc:
                        st.error(f"Build halted: {exc}")

            if st.session_state.get("compiled_bundled_sysml"):
                pkg_dl = st.session_state["compiled_package_name"]
                tb3.download_button(
                    "Export Cameo (.sysml)",
                    data=st.session_state["compiled_bundled_sysml"],
                    file_name=f"{pkg_dl}_bundled.sysml",
                    mime="text/plain",
                    width="stretch",
                    key="dl_bnd_sysml",
                )
            else:
                tb3.button("Export Cameo (.sysml)", disabled=True, width="stretch", key="dl_bnd_disabled")

            rep_now = st.session_state.get("last_audit_report")
            seal_badge = (
                f'<span class="mh-chip mh-chip-ok">SHA-256 Locked ({signed_bl.bundle_sha256[:10]}…)</span>'
                if signed_bl is not None
                else '<span class="mh-chip mh-chip-warn">Draft / Modified — Click Approve Baseline</span>'
            )
            chk_badge = (
                f'<span class="mh-chip {"mh-chip-ok" if rep_now.passed else "mh-chip-err"}">{"PASS" if rep_now.passed else "FAIL"} ({len(rep_now.rule_summaries)} rules)</span>'
                if rep_now is not None
                else '<span class="mh-chip">Not Built Yet</span>'
            )
            elem_txt = f"{rep_now.semantic_element_count} / 500" if rep_now is not None else "—"
            st.markdown(
                f'<div class="mh-status-pill-bar"><span><strong>Package:</strong> <code>{gate.package_name}</code> &nbsp;|&nbsp; '
                f'<strong>Elements:</strong> <code>{elem_txt}</code></span><span>{seal_badge}{chk_badge}</span></div>',
                unsafe_allow_html=True,
            )

            col_left, col_right = st.columns([1.18, 1.0], gap="medium")
            with col_left:
                sel_c1, sel_c2 = st.columns([1.2, 1.5])
                req_keys = sorted(gate.bundles.keys())
                if st.session_state.get("gate1_select_req") not in req_keys:
                    st.session_state["gate1_select_req"] = req_keys[0]
                selected_rid = sel_c1.selectbox("Requirement", req_keys, key="gate1_select_req")
                table_focus = sel_c2.radio("Property Group", ["Blocks & Ports", "Budgets & Slots"], horizontal=True, key="tab2_prop_group")
                current_bundle: IntentBundle = gate.bundles[selected_rid]
                tables_view = gate.bundle_to_se_tables(selected_rid)
                st.markdown(render_req_context_card_html(current_bundle), unsafe_allow_html=True)

                ed_arch: object = tables_view.architecture_rows
                ed_if: object = tables_view.interface_rows
                ed_bud: object = tables_view.budget_rows
                ed_anat: object = tables_view.anatomy_rows
                if table_focus == "Blocks & Ports":
                    st.caption("Allocated Blocks, Functions & States (click `+` below to add)")
                    ed_arch = st.data_editor(rows_to_editor_df(tables_view.architecture_rows, ARCH_COLUMNS), width="stretch", hide_index=True, num_rows="dynamic", key=f"ed_arch_{selected_rid}")
                    st.caption("Ports & Directed Flows (`Port` -> `~Port`)")
                    ed_if = st.data_editor(rows_to_editor_df(tables_view.interface_rows, INTERFACE_COLUMNS, bool_cols=("Boundary Crossing",)), width="stretch", hide_index=True, num_rows="dynamic", key=f"ed_if_{selected_rid}")
                else:
                    st.caption("Parametric Budgets (Unit-Aware Rollups)")
                    ed_bud = st.data_editor(rows_to_editor_df(tables_view.budget_rows, BUDGET_COLUMNS, float_cols=("Limit",)), width="stretch", hide_index=True, num_rows="dynamic", key=f"ed_bud_{selected_rid}")
                    st.caption("Requirement Anatomy Slots")
                    ed_anat = st.data_editor(rows_to_editor_df(tables_view.anatomy_rows, ANATOMY_COLUMNS), width="stretch", hide_index=True, num_rows="dynamic", column_config={"Extracted Value": st.column_config.TextColumn(width="large")}, key=f"ed_anat_{selected_rid}")

                r_in, b_sv = st.columns([2.4, 1.0])
                override_rationale = r_in.text_input("Change Rationale", value=gate.override_rationales.get(selected_rid, ""), placeholder="Mandatory engineering rationale for any allocation edit...", label_visibility="collapsed", key=f"override_rat_{selected_rid}")
                if b_sv.button("Save Edits", width="stretch", key=f"btn_save_override_{selected_rid}"):
                    try:
                        prev_b = gate.bundles[selected_rid]
                        updated_b = gate.apply_se_tables_edit(
                            selected_rid,
                            AllocationTablesView(
                                anatomy_rows=editor_df_to_rows(ed_anat),
                                architecture_rows=editor_df_to_rows(ed_arch),
                                interface_rows=editor_df_to_rows(ed_if),
                                budget_rows=editor_df_to_rows(ed_bud),
                            ),
                            rationale=override_rationale,
                        )
                        if updated_b != prev_b:
                            st.session_state["signed_baseline"] = None
                            st.session_state["flash_notice"] = ("warning", f"Saved edits to {selected_rid}. Click 'Approve Baseline' to re-seal SHA-256 before building.")
                        else:
                            st.session_state["flash_notice"] = ("info", f"No changes detected on {selected_rid}.")
                        st.rerun()
                    except (BaselineSignatureError, ValueError) as exc:
                        st.error(str(exc))

            with col_right:
                hdr_l, hdr_r = st.columns([2.2, 1.0])
                hdr_l.caption("OMG SysML v2 Textual Notation (Deterministic Output)")
                wrap_code = hdr_r.checkbox("Wrap lines", value=True, key="tab2_wrap_code")
                sysml_preview = st.session_state.get("compiled_standard_sysml") or "// Approve Baseline and click 'Build SysML v2' to generate deterministic SysML v2..."
                st.code(sysml_preview, language="text", line_numbers=True, wrap_lines=wrap_code, height=455)

            with st.expander("Options: Modular Exports & Repeatability Verification", expanded=False):
                o1, o2, o3 = st.columns([1.4, 2.2, 1.3])
                o1.text_input("Approver ID", value="lead_systems_eng", key="gate1_reviewer")
                o2.text_input("Approval Note", value="Verified architecture allocations & port conjugation.", key="gate1_rationale")
                if signed_bl is not None and o3.button("Verify 5x Repeatability", width="stretch", key="btn_det_check"):
                    run_determinism_check_for_ui(
                        st.session_state,
                        signed_bl,
                        active_pack_id=active_pack.pack_id,
                        sel_projection=sel_projection,
                        selected_merge_path=selected_merge_path,
                    )
                det_hashes = st.session_state.get("determinism_hashes") or []
                if det_hashes and len(set(det_hashes)) == 1:
                    st.success(f"Repeatability verified: 5/5 bit-for-bit identical builds (`{det_hashes[0][:16]}…`).")
                if st.session_state.get("compiled_standard_sysml"):
                    pkg_m = st.session_state["compiled_package_name"]
                    dx1, dx2 = st.columns(2)
                    dx1.download_button("Download Modular Package (.sysml)", data=st.session_state["compiled_standard_sysml"], file_name=f"{pkg_m}.sysml", mime="text/plain", width="stretch", key="dl_std_sysml")
                    dx2.download_button("Download Shared Libraries (.zip)", data=st.session_state["compiled_libraries_zip"], file_name=f"{active_pack.pack_id}_libraries.zip", mime="application/zip", width="stretch", key="dl_lib_zip")

    # =====================================================================
    # TAB 3 — DIAGRAMS & MATRICES (CACHED REPORTS + DE-OVERLAPPED SVGs)
    # =====================================================================
    with tab3:
        loaded_for_rpt = st.session_state.get("last_audit_loaded")
        report_for_rpt = st.session_state.get("last_audit_report")
        csv_for_rpt_str = st.session_state.get("last_audit_csv_path")
        csv_for_rpt = Path(csv_for_rpt_str) if csv_for_rpt_str and Path(csv_for_rpt_str).exists() else None

        if loaded_for_rpt is None or report_for_rpt is None:
            st.info("No compiled or audited SysML v2 model is loaded yet. Open a Reference Project from the left sidebar, build in Tab 2, or load the sample IMA model below.")
            if st.button("Load Sample Model (ARINC 664 IMA)", type="primary", key="btn_tab3_load_sample"):
                load_preset_into_gate(st.session_state, "Pilot 2 (ARINC 664 IMA)")
                st.rerun()
        else:
            xlsx_bytes, html_bytes = get_or_build_reports(st.session_state, loaded_for_rpt, report_for_rpt, csv_for_rpt)
            view_options = ["IBD Diagram", "Requirement Trace", "V-Model Closure", "RTM Matrix", "ICD Table", "N² Matrix"]
            vc1, vc2, vc3 = st.columns([4.4, 1.0, 1.0])
            active_view = vc1.segmented_control("Diagram / Matrix View", view_options, default="IBD Diagram", selection_mode="single", label_visibility="collapsed", key="tab3_active_view") or "IBD Diagram"
            vc2.download_button("Export Excel", data=xlsx_bytes, file_name="ModelHarness_Report.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", width="stretch", key="dl_excel_report")
            vc3.download_button("Export HTML", data=html_bytes, file_name="ModelHarness_Report.html", mime="text/html", width="stretch", key="dl_html_report")

            if active_view == "IBD Diagram":
                f_col, _ = st.columns([1.8, 2.6])
                ibd_filter = f_col.text_input("Filter Block Neighborhood", value="", placeholder="Filter by block name (e.g., gpm, rdc, acs)...", label_visibility="collapsed", key="tab4_ibd_filter")
                st.markdown(render_svg_card_html(render_interconnection_ibd_svg(loaded_for_rpt, report_for_rpt, focus_filter=ibd_filter or None)), unsafe_allow_html=True)
            elif active_view == "Requirement Trace":
                req_choices = [r.req_id for r in sorted(loaded_for_rpt.requirements, key=lambda r: r.req_id)] or [""]
                if st.session_state.get("tab4_req_focus") not in req_choices:
                    st.session_state["tab4_req_focus"] = req_choices[0]
                f_col, _ = st.columns([1.8, 2.6])
                focus_rid = f_col.selectbox("Focus Requirement", req_choices, key="tab4_req_focus")
                st.markdown(render_svg_card_html(render_requirement_linkage_svg(loaded_for_rpt, focus_rid or None)), unsafe_allow_html=True)
            elif active_view == "V-Model Closure":
                st.markdown(render_svg_card_html(render_se_vee_closure_svg(loaded_for_rpt, report_for_rpt)), unsafe_allow_html=True)
            elif active_view == "RTM Matrix":
                st.dataframe(
                    build_rtm_rows(loaded_for_rpt, report_for_rpt, reqs_csv_path=csv_for_rpt),
                    width="stretch",
                    hide_index=True,
                    column_config={"Text": st.column_config.TextColumn(width="large"), "Allocated Functions": st.column_config.TextColumn(width="medium"), "Verified By (IADT)": st.column_config.TextColumn(width="medium")},
                )
            elif active_view == "ICD Table":
                st.dataframe(build_icd_rows(loaded_for_rpt, report_for_rpt), width="stretch", hide_index=True, height=440)
            else:
                n2_comps, n2_grid = build_n2_matrix(loaded_for_rpt)
                if n2_comps:
                    st.dataframe(
                        [{"Source \\ Target": src, **{dst: (src if src == dst else n2_grid.get((src, dst), "")) for dst in n2_comps}} for src in n2_comps],
                        width="stretch",
                        hide_index=True,
                    )

    # =====================================================================
    # TAB 4 — VALIDATION PANEL, BLAST RADIUS & AST SEMANTIC DIFF
    # =====================================================================
    with tab4:
        audit_choices = build_audit_choices(st.session_state)
        if st.session_state.get("audit_select") not in audit_choices:
            st.session_state["audit_select"] = "Active Built Model" if "Active Built Model" in audit_choices else next(iter(audit_choices.keys()))

        ac1, ac2 = st.columns([3.6, 1.2])
        audit_source = ac1.selectbox("Target Model", list(audit_choices.keys()), label_visibility="collapsed", key="audit_select")
        run_audit_clicked = ac2.button("Run Validation", type="primary", width="stretch", key="btn_run_audit")

        with st.expander("Validation Options, External Cameo Upload & Model Compare", expanded=False):
            vo1, vo2, vo3, vo4 = st.columns([1.3, 1.5, 1.8, 1.8])
            profile_choice = vo1.radio("Rule Set", ["general", "strict"], horizontal=True, key="audit_profile")
            simulate_suspect = vo2.checkbox("Simulate Req Change", value=False, key="audit_sim_suspect")
            uploaded_sysml = vo3.file_uploader("Cameo Export (.sysml)", type=["sysml"], key="audit_upload_sysml")
            uploaded_csv = vo4.file_uploader("Requirements (.csv / .reqif)", type=["csv", "reqif"], key="audit_upload_csv")

            dc1, dc2, dc3 = st.columns([2.2, 2.2, 1.2])
            old_key = dc1.selectbox("Baseline Model", list(audit_choices.keys()), index=0, key="diff_old")
            new_key = dc2.selectbox("Revised Model", list(audit_choices.keys()), index=min(1, len(audit_choices) - 1), key="diff_new")
            if dc3.button("Compare Models", width="stretch", key="btn_run_diff"):
                st.session_state["last_diff_report"] = diff_model_files(audit_choices[old_key], audit_choices[new_key])

        if run_audit_clicked:
            run_audit_for_ui(
                st.session_state,
                audit_source=audit_source,
                audit_choices=audit_choices,
                profile_choice=profile_choice,
                simulate_suspect=simulate_suspect,
                uploaded_sysml=uploaded_sysml,
                uploaded_csv=uploaded_csv,
                active_pack=active_pack,
            )
            st.rerun()

        drep = st.session_state.get("last_diff_report")
        if drep is not None:
            if drep.load_errors:
                st.error("; ".join(drep.load_errors))
            elif not drep.has_changes:
                st.success("AST Semantic Diff: No semantic differences found between the two models.")
            else:
                st.markdown(render_diff_cards_html(drep), unsafe_allow_html=True)

        rep = st.session_state.get("last_audit_report")
        loaded_now = st.session_state.get("last_audit_loaded")
        if rep is not None:
            audited_pkg = ", ".join(rep.target_packages) if rep.target_packages else Path(rep.model_path).stem
            st.caption(f"Showing validation results for **`{audited_pkg}`** (`{rep.profile}` profile)")
            st.markdown(
                render_kpi_strip_html([
                    ("Validation Verdict", "PASS" if rep.passed else "FAIL", f"{len(rep.rule_summaries)} SysML v2 rules checked", "mh-kpi-ok" if rep.passed else "mh-kpi-fail"),
                    ("Errors / Warnings", f"{len(rep.errors)} / {len(rep.warnings)}", "Zero blocking issues" if not rep.errors else "Action required before release", "mh-kpi-ok" if not rep.errors else "mh-kpi-fail"),
                    ("Traceability Closure", f"{rep.forward_coverage_pct:.0f}% / {rep.backward_traceability_pct:.0f}%", "Forward Req / Backward Design", "mh-kpi-blue"),
                    ("Cameo Element Budget", f"{rep.semantic_element_count} / 500", "Community Edition safe" if rep.semantic_element_count <= 500 else "Exceeds 500 cap", "mh-kpi-ok" if rep.semantic_element_count <= 500 else "mh-kpi-fail"),
                ]),
                unsafe_allow_html=True,
            )
            if rep.findings:
                st.dataframe(
                    [{"Severity": "SUSPECT LINK" if f.details.get("suspect") else f.severity, "Rule": f.rule_id, "Element": f.element, "Description": f.message} for f in rep.findings],
                    width="stretch",
                    hide_index=True,
                    column_config={"Element": st.column_config.TextColumn(width="medium"), "Description": st.column_config.TextColumn(width="large")},
                )

            if loaded_now is not None and loaded_now.requirements:
                br_c1, br_c2 = st.columns([1.6, 3.2])
                req_opts = sorted(r.req_id for r in loaded_now.requirements)
                if st.session_state.get("tab4_blast_req_pick") not in req_opts:
                    blast_rep = st.session_state.get("last_blast_radius")
                    st.session_state["tab4_blast_req_pick"] = (
                        blast_rep.seed_req_ids[0]
                        if (blast_rep and blast_rep.seed_req_ids and blast_rep.seed_req_ids[0] in req_opts)
                        else req_opts[0]
                    )
                picked_br = br_c1.selectbox("Explore Change Impact (Blast Radius)", req_opts, key="tab4_blast_req_pick")
                br_c2.markdown(render_blast_radius_cards_html(compute_blast_radius(loaded_now, [picked_br])), unsafe_allow_html=True)

            audit_rows = build_audit_rows(rep)
            st.dataframe(
                audit_rows,
                width="stretch",
                hide_index=True,
                height=min(560, 42 + len(audit_rows) * 35),
                column_config={"Check": st.column_config.TextColumn(width="medium"), "Notes": st.column_config.TextColumn(width="large")},
            )


if __name__ == "__main__":
    main()

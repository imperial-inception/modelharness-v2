"""ModelHarness v2.1 — Minimal CATIA Magic / Cameo-Style MBSE Desktop Workbench (`ui/app.py`).

Designed around standard CATIA Magic / Cameo Systems Modeler engineering UX:
  Left Dock:  Project Selector, Live SysML Containment Tree & Collapsed Profile Options
  Tab 1:      Requirements Table (Specification grid + inline hold editor)
  Tab 2:      Allocation & SysML (2-column Allocation Inspector + live SysML v2 textual view)
  Tab 3:      Diagrams & Matrices (Single-focus IBD, Requirement Diagram, V-Model, RTM, ICD, or N²)
  Tab 4:      Validation Panel (Open-MBEE AST validation table, Suspect Links & Change Impact)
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
    render_catia_command_bar_html,
    render_containment_tree_html,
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


def main() -> None:
    st.set_page_config(page_title="ModelHarness — MBSE Workbench", layout="wide")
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
    # LEFT DOCK — PROJECT OPEN, CAMEO CONTAINMENT TREE & OPTIONS
    # -----------------------------------------------------------------
    with st.sidebar:
        st.markdown('<div class="catia-dock-hdr">Open Reference Project</div>', unsafe_allow_html=True)
        if st.button("Flight Alert (FMC -> CAS)", key="btn_quick_p1"):
            load_preset_into_gate(st.session_state, "Pilot 1 (FMC -> CAS)")
        if st.button("ARINC 664 IMA Platform", key="btn_quick_p2"):
            load_preset_into_gate(st.session_state, "Pilot 2 (ARINC 664 IMA)")
        if st.button("Common Core Avionics (8 LRUs)", key="btn_quick_p3"):
            load_preset_into_gate(st.session_state, "Pilot 3 (8-LRU Modular Avionics)")

        cur_pack_idx = pack_ids.index(st.session_state["active_pack_id"]) if st.session_state["active_pack_id"] in pack_ids else 0
        with st.expander("Profile & Merge Options", expanded=False):
            sel_pack_id = st.selectbox(
                "Domain Profile",
                pack_ids,
                index=cur_pack_idx,
                format_func=lambda pid: pack_map[pid].name[:30] if pid in pack_map else pid,
                key="sb_pack_select",
            )
            st.session_state["active_pack_id"] = sel_pack_id
            active_pack = pack_map.get(sel_pack_id) or PackRegistry.load("ears_incose_default")

            proj_choices: list[ProjectionMode] = ["vanilla", "metadata_tags", "semantic_dsl"]
            cur_proj = st.session_state.get("active_projection") or active_pack.ontology.projection_mode
            proj_idx = proj_choices.index(cur_proj) if cur_proj in proj_choices else 0
            sel_projection: ProjectionMode = st.selectbox(
                "Stereotype Notation", proj_choices, index=proj_idx, key="sb_projection_select"
            )
            st.session_state["active_projection"] = sel_projection

            sel_merge_label = st.selectbox(
                "Cameo Baseline Merge", list(baseline_merge_options.keys()), key="sb_baseline_merge"
            )
            selected_merge_path = baseline_merge_options[sel_merge_label]
            slot_rigor = st.selectbox("Table Check Mode", ["standard", "strict"], key="tab1_slot_rigor")

        if not st.session_state.get("screened_passed") and not st.session_state.get("screened_quarantined"):
            init_rows = load_requirements_file(next(iter(PRESET_CSVS.values())))
            p0, q0 = screen_batch(init_rows, pack=active_pack)
            st.session_state["screened_passed"] = p0
            st.session_state["screened_quarantined"] = q0

        gate_sb: Gate1Session | None = st.session_state.get("gate_session")
        active_pkg_label = (
            st.session_state.get("compiled_package_name")
            or (gate_sb.package_name if gate_sb else "")
            or "Draft_Specifications"
        )
        st.markdown('<div class="catia-dock-hdr">Containment Tree</div>', unsafe_allow_html=True)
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
    # TOP SLIM CATIA / CAMEO COMMAND BAR
    # -----------------------------------------------------------------
    last_rep = st.session_state.get("last_audit_report")
    st.markdown(
        render_catia_command_bar_html(
            package_name=f"{active_pkg_label}.sysml",
            element_count=last_rep.semantic_element_count if last_rep is not None else None,
            audit_passed=last_rep.passed if last_rep is not None else None,
            error_count=len(last_rep.errors) if last_rep is not None else 0,
            ready_count=len(st.session_state.get("screened_passed") or []),
            held_count=len(st.session_state.get("screened_quarantined") or []),
        ),
        unsafe_allow_html=True,
    )

    tab1, tab2, tab3, tab4 = st.tabs(
        [
            "Requirements Table",
            "Allocation & SysML",
            "Diagrams & Matrices",
            "Validation Panel",
        ]
    )

    # =====================================================================
    # TAB 1 — CAMEO REQUIREMENTS TABLE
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
            preset_name = c_ds.selectbox(
                "Specification Table", list(PRESET_CSVS.keys()), label_visibility="collapsed", key="tab1_preset"
            )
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
            c1, c2, c3, c4 = st.columns([1.6, 1.1, 1.1, 1.4])
            s_req_id = c1.text_input("ID", value="REQ-001", key="single_req_id")
            s_dal = c2.selectbox("Criticality", list(active_pack.assurance_levels), key="single_dal")
            s_ver = c3.selectbox("Verify", list(active_pack.verification_methods), key="single_ver")
            s_owner = c4.text_input("Owner", value="Avionics_SE", key="single_owner")
            s_text = st.text_input(
                "Text",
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

            if quarantined:
                st.error(f"Quarantine Queue: {len(quarantined)} row(s) require clarification — edit cells inline below.")
                edited_q = st.data_editor(
                    build_editable_quarantine_rows(quarantined),
                    width="stretch",
                    hide_index=True,
                    disabled=["Req ID", "Issue"],
                    key="tab1_quarantine_editor",
                )
                if st.button("Apply Edits & Re-Check Table", key="btn_rescreen_quarantine"):
                    st.session_state["working_rows"] = merge_inline_quarantine_edits(rows, edited_q)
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
                            "Criticality": p.dal,
                            "Verify": p.verification_method,
                        }
                        for idx, p in enumerate(passed)
                    ],
                    width="stretch",
                    hide_index=True,
                )

                act_l, act_r = st.columns([3.5, 1.3])
                with act_l.expander("Target Package & Domain Dictionary", expanded=False):
                    p_col1, p_col2 = st.columns(2)
                    pkg_name = p_col1.text_input("Package Name", value="ModelHarness_Build", key="t1_pkg")
                    soi_name = p_col2.text_input("System Block (SoI)", value="CommonCoreSystem", key="t1_soi")
                    st.dataframe(load_pack_dictionary_rows(active_pack), width="stretch", hide_index=True)

                if act_r.button("Extract Architecture", type="primary", width="stretch", key="btn_run_l1_llm"):
                    with st.spinner("Extracting model allocations..."):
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
                            st.success(f"Extracted {len(extracted)} requirement allocation(s). Open 'Allocation & SysML'.")
                        except Exception as exc:
                            st.error(f"Extraction failed: {exc}")

    # =====================================================================
    # TAB 2 — CAMEO ALLOCATION INSPECTOR & SYSML v2 TEXTUAL VIEW
    # =====================================================================
    with tab2:
        gate: Gate1Session | None = st.session_state.get("gate_session")
        if gate is None or not gate.bundles:
            st.info("Select a project in the left panel or click 'Extract Architecture' in the Requirements Table.")
        else:
            # Compact 1-Row Cameo Build Toolbar
            tb1, tb2, tb3, tb4 = st.columns([1.3, 1.4, 1.5, 2.4])
            if tb1.button("Approve Baseline", width="stretch", key="btn_lock_sha256"):
                try:
                    eff_sha = (
                        ""
                        if (active_pack.pack_id == "ears_incose_default" and not gate.pack_sha256)
                        else active_pack.pack_sha256
                    )
                    st.session_state["signed_baseline"] = gate.seal(
                        reviewer_id=st.session_state.get("gate1_reviewer", "lead_se"),
                        rationale=st.session_state.get("gate1_rationale", "Baseline approved."),
                        pack_id=active_pack.pack_id,
                        pack_sha256=eff_sha,
                    )
                except BaselineSignatureError as exc:
                    st.error(str(exc))

            signed_bl: SignedBaseline | None = st.session_state.get("signed_baseline")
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
            rep_now = st.session_state.get("last_audit_report")
            if rep_now is not None:
                tb4.markdown(
                    f'<div class="catia-summary-bar" style="margin:0;padding:5px 10px;">'
                    f"<strong>Package:</strong> <code>{gate.package_name}</code> &nbsp;|&nbsp; "
                    f"<strong>Elements:</strong> <code>{rep_now.semantic_element_count}/500</code> &nbsp;|&nbsp; "
                    f"<strong>Checks:</strong> <code>{'PASS' if rep_now.passed else 'FAIL'} ({len(rep_now.rule_summaries)})</code>"
                    f"</div>",
                    unsafe_allow_html=True,
                )

            # 2-Column Cameo Master-Detail Workspace (Left: Allocation Editor | Right: Live SysML v2 Notation)
            col_left, col_right = st.columns([1.15, 1.0])
            with col_left:
                sel_c1, sel_c2 = st.columns([1.3, 1.5])
                selected_rid = sel_c1.selectbox("Requirement", sorted(gate.bundles.keys()), key="gate1_select_req")
                table_focus = sel_c2.radio(
                    "Property Group",
                    ["Blocks & Ports", "Budgets & Slots"],
                    horizontal=True,
                    key="tab2_prop_group",
                )
                current_bundle: IntentBundle = gate.bundles[selected_rid]
                tables_view = gate.bundle_to_se_tables(selected_rid)

                st.caption(f"`{current_bundle.req_id}` ({current_bundle.dal} / {current_bundle.verification_method}) — {current_bundle.raw_text}")

                ed_arch = tables_view.architecture_rows
                ed_if = tables_view.interface_rows
                ed_bud = tables_view.budget_rows
                ed_anat = tables_view.anatomy_rows

                if table_focus == "Blocks & Ports":
                    st.caption("Allocated Blocks, Functions & States")
                    ed_arch = st.data_editor(tables_view.architecture_rows, width="stretch", hide_index=True, num_rows="dynamic", key=f"ed_arch_{selected_rid}")
                    st.caption("Ports & Directed Flows (Port -> ~Port)")
                    ed_if = st.data_editor(tables_view.interface_rows, width="stretch", hide_index=True, num_rows="dynamic", key=f"ed_if_{selected_rid}")
                else:
                    st.caption("Parametric Budgets")
                    ed_bud = st.data_editor(tables_view.budget_rows, width="stretch", hide_index=True, num_rows="dynamic", key=f"ed_bud_{selected_rid}")
                    st.caption("Specification Slots")
                    ed_anat = st.data_editor(tables_view.anatomy_rows, width="stretch", hide_index=True, num_rows="dynamic", key=f"ed_anat_{selected_rid}")

                r_in, b_sv = st.columns([2.4, 1.0])
                override_rationale = r_in.text_input(
                    "Change Note",
                    value=gate.override_rationales.get(selected_rid, ""),
                    placeholder="Reason for allocation edit...",
                    label_visibility="collapsed",
                    key=f"override_rat_{selected_rid}",
                )
                if b_sv.button("Save Edits", width="stretch", key=f"btn_save_override_{selected_rid}"):
                    try:
                        gate.apply_se_tables_edit(
                            selected_rid,
                            AllocationTablesView(
                                anatomy_rows=list(ed_anat),
                                architecture_rows=list(ed_arch),
                                interface_rows=list(ed_if),
                                budget_rows=list(ed_bud),
                            ),
                            rationale=override_rationale,
                        )
                        st.success(f"Updated {selected_rid}.")
                    except (BaselineSignatureError, ValueError) as exc:
                        st.error(str(exc))

            with col_right:
                st.caption("OMG SysML v2 Textual Notation")
                sysml_preview = st.session_state.get("compiled_standard_sysml") or "// Click 'Build SysML v2' to generate package..."
                st.code(sysml_preview, language="text", height=410)

            # Tucked-away CM, Modular/Library Zip Exports & Repeatability Options (zero clutter on main screen)
            with st.expander("Options: Modular Exports & Configuration Management", expanded=False):
                o1, o2, o3 = st.columns([1.4, 2.2, 1.3])
                o1.text_input("Approver", value="lead_systems_eng", key="gate1_reviewer")
                o2.text_input("Approval Note", value="Verified architecture allocations & port conjugation.", key="gate1_rationale")
                if signed_bl is not None and o3.button("Verify 5x Repeatability", key="btn_det_check"):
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
                det_hashes = st.session_state.get("determinism_hashes") or []
                if det_hashes and len(set(det_hashes)) == 1:
                    st.caption("Repeatability check: 5/5 identical builds.")
                if st.session_state.get("compiled_standard_sysml"):
                    pkg_m = st.session_state["compiled_package_name"]
                    dx1, dx2 = st.columns(2)
                    dx1.download_button("Download Modular Package (.sysml)", data=st.session_state["compiled_standard_sysml"], file_name=f"{pkg_m}.sysml", mime="text/plain", key="dl_std_sysml")
                    dx2.download_button("Download Shared Libraries (.zip)", data=st.session_state["compiled_libraries_zip"], file_name=f"{active_pack.pack_id}_libraries.zip", mime="application/zip", key="dl_lib_zip")

    # =====================================================================
    # TAB 3 — CAMEO DIAGRAMS & MATRICES (SINGLE FOCUS VIEW AT A TIME)
    # =====================================================================
    with tab3:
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

        tmp_rpt_dir = Path(tempfile.gettempdir()) / "modelharness_ui_reports"
        xlsx_file = generate_excel_report(loaded_for_rpt, report_for_rpt, tmp_rpt_dir / "ModelHarness_Report.xlsx", reqs_csv_path=csv_for_rpt)
        html_file = generate_html_report(loaded_for_rpt, report_for_rpt, tmp_rpt_dir / "ModelHarness_Report.html", reqs_csv_path=csv_for_rpt)

        vc1, vc2, vc3 = st.columns([4.2, 1.1, 1.1])
        active_view = vc1.radio(
            "Diagram / Matrix View",
            [
                "Internal Block Diagram (IBD)",
                "Requirement Trace Diagram",
                "V-Model Closure",
                "Traceability Matrix (RTM)",
                "Interface Table (ICD)",
                "N² Matrix",
            ],
            horizontal=True,
            label_visibility="collapsed",
            key="tab3_active_view",
        )
        vc2.download_button("Export Excel", data=xlsx_file.read_bytes(), file_name="ModelHarness_Report.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", width="stretch", key="dl_excel_report")
        vc3.download_button("Export HTML", data=html_file.read_bytes(), file_name="ModelHarness_Report.html", mime="text/html", width="stretch", key="dl_html_report")

        if active_view == "Internal Block Diagram (IBD)":
            ibd_filter = st.text_input("Filter Block Neighborhood (optional)", value="", placeholder="e.g., gpm, rdc, acs...", key="tab4_ibd_filter")
            st.markdown(
                render_svg_card_html(render_interconnection_ibd_svg(loaded_for_rpt, report_for_rpt, focus_filter=ibd_filter or None)),
                unsafe_allow_html=True,
            )
        elif active_view == "Requirement Trace Diagram":
            req_choices = [r.req_id for r in sorted(loaded_for_rpt.requirements, key=lambda r: r.req_id)]
            focus_rid = st.selectbox("Focus Requirement", req_choices or [""], key="tab4_req_focus")
            st.markdown(render_svg_card_html(render_requirement_linkage_svg(loaded_for_rpt, focus_rid or None)), unsafe_allow_html=True)
        elif active_view == "V-Model Closure":
            st.markdown(render_svg_card_html(render_se_vee_closure_svg(loaded_for_rpt, report_for_rpt)), unsafe_allow_html=True)
        elif active_view == "Traceability Matrix (RTM)":
            st.dataframe(build_rtm_rows(loaded_for_rpt, report_for_rpt, reqs_csv_path=csv_for_rpt), width="stretch", hide_index=True)
        elif active_view == "Interface Table (ICD)":
            st.dataframe(build_icd_rows(loaded_for_rpt, report_for_rpt), width="stretch", hide_index=True)
        else:
            n2_comps, n2_grid = build_n2_matrix(loaded_for_rpt)
            if n2_comps:
                n2_table = [
                    {"Source \\ Target": src, **{dst: (src if src == dst else n2_grid.get((src, dst), "")) for dst in n2_comps}}
                    for src in n2_comps
                ]
                st.dataframe(n2_table, width="stretch", hide_index=True)

    # =====================================================================
    # TAB 4 — CAMEO VALIDATION PANEL & CHANGE IMPACT
    # =====================================================================
    with tab4:
        audit_choices: dict[str, Path] = {
            "Pilot 1 — Flight Alert (pilot1_fmc_cas.sysml)": GOLDEN_DIR / "pilot1_fmc_cas.sysml",
            "Pilot 2 — ARINC 664 IMA (pilot2_arinc664.sysml)": GOLDEN_DIR / "pilot2_arinc664.sysml",
        }
        if st.session_state.get("compiled_temp_path") and Path(st.session_state["compiled_temp_path"]).exists():
            audit_choices["Active Built Model"] = Path(st.session_state["compiled_temp_path"])
        for bf in sorted(BROKEN_DIR.glob("*.sysml")):
            audit_choices[f"Fault Sample: {bf.name}"] = bf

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
                drep = diff_model_files(audit_choices[old_key], audit_choices[new_key])
                if drep.load_errors:
                    st.error("; ".join(drep.load_errors))
                elif not drep.has_changes:
                    st.success("No semantic differences found.")
                else:
                    for ch in drep.changes:
                        st.markdown(f"- **`{ch.category}` ({ch.change_type}):** {ch.summary}")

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

            audit_pack = active_pack if (audit_source == "Active Built Model" and active_pack.pack_id != "ears_incose_default") else None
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
            st.markdown(
                f'<div class="catia-summary-bar">'
                f"<span><strong>Validation:</strong> <code>{'PASS' if rep.passed else 'FAIL'}</code></span>"
                f"<span><strong>Errors / Warnings:</strong> <code>{len(rep.errors)} / {len(rep.warnings)}</code></span>"
                f"<span><strong>Requirement / Design Trace:</strong> <code>{rep.forward_coverage_pct:.0f}% / {rep.backward_traceability_pct:.0f}%</code></span>"
                f"<span><strong>Cameo Element Budget:</strong> <code>{rep.semantic_element_count} / 500</code></span>"
                f"</div>",
                unsafe_allow_html=True,
            )
            if rep.findings:
                st.dataframe(
                    [
                        {
                            "Severity": "SUSPECT LINK" if f.details.get("suspect") else f.severity,
                            "Rule": f.rule_id,
                            "Element": f.element,
                            "Description": f.message,
                        }
                        for f in rep.findings
                    ],
                    width="stretch",
                    hide_index=True,
                )
            blast_rep = st.session_state.get("last_blast_radius")
            if blast_rep is not None and rep.findings:
                st.markdown(render_blast_radius_cards_html(blast_rep), unsafe_allow_html=True)
            st.dataframe(build_audit_rows(rep), width="stretch", hide_index=True)


if __name__ == "__main__":
    main()

"""ModelHarness v2.1 — Systems Engineering Vee Verification & Qualification Suite.

Organized strictly along the Right Wing of the Systems Engineering Vee:
  - V-R4: Component Unit Verification (`MH-SYS-01/03/04/06/07/08`, `SE-3`, `SA-1..SA-5`)
  - V-R3: Subsystem & ICD Integration Verification (added in Stage C)
  - V-R2: System Qualification & 3rd-Domain Portability (added in Stage D)
  - V-R1: Operational ConOps Validation — Pilot 3, CLI & SE Vee Workbench UI (added in Stage E)
"""

from __future__ import annotations

import sqlite3
import zipfile
from pathlib import Path

import pytest

from core.pack_loader import PackRegistry, PackValidationError, compute_pack_sha256
from core.parser_adapter import (
    Quantity,
    compute_requirement_hash,
    extract_unmanaged_slices,
    load_sysml_model,
    parse_bilateral_bound,
)
from core.schemas import (
    EntityClaim,
    IntentBundle,
    QualityScreeningResult,
    SlotAssignment,
    SlotBundleClaim,
)
from pipeline.adt.engine import ADTEngine
from pipeline.extraction_cache import ExtractionCache, compute_extraction_cache_key
from pipeline.reqif_loader import (
    ReqIFSecurityError,
    load_requirements_reqif,
    load_requirements_reqif_text,
)


# ===========================================================================
# V-R4 — COMPONENT UNIT VERIFICATION GATE
# ===========================================================================


def test_vr4_pack_registry_discovery_sha256_and_path_traversal_guard(tmp_path: Path) -> None:
    packs = PackRegistry.discover()
    pack_ids = [p.pack_id for p in packs]
    assert "ears_incose_default" in pack_ids
    assert "structured_slot_profile" in pack_ids

    ssp = PackRegistry.load("structured_slot_profile")
    assert len(ssp.pack_sha256) == 64
    assert len(ssp.slots) == 13
    assert set(ssp.category_by_id) == {
        "functional_performance",
        "design",
        "environmental",
        "suitability",
    }
    assert ssp.hierarchy.levels == ("Level1_System", "Level2_PrimeItem", "Level3_Subsystem")

    # Verify LF vs CRLF pack_sha256 invariance
    copy_dir = tmp_path / "ssp_crlf"
    copy_dir.mkdir()
    for src_file in ssp.root_path.rglob("*"):
        if src_file.is_file():
            rel = src_file.relative_to(ssp.root_path)
            dst = copy_dir / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            raw = src_file.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
            dst.write_bytes(raw)
    assert compute_pack_sha256(copy_dir) == ssp.pack_sha256

    # Path-traversal & invalid slug rejection (`SA-2`)
    for malicious_id in ("../secrets", "..\\secrets", "a/b", "UPPERCASE", "", "bad space"):
        with pytest.raises(PackValidationError):
            PackRegistry.load(malicious_id)


def test_vr4_affine_temperature_units_and_bilateral_ranges() -> None:
    # Affine Celsius <-> Kelvin conversion (`SE-3`)
    q_cold = Quantity(-55.0, "degC", "temperature")
    assert q_cold.to_unit("K").value == pytest.approx(218.15, abs=1e-6)
    assert Quantity(218.15, "K", "temperature").to_unit("degC").value == pytest.approx(-55.0, abs=1e-6)
    assert Quantity(0.0, "degC", "temperature").to_unit("K").value == pytest.approx(273.15, abs=1e-6)
    assert Quantity(100.0, "degC", "temperature").to_unit("K").value == pytest.approx(373.15, abs=1e-6)

    # Extended data_rate, ratio, duration, frequency, and mass units
    assert Quantity(25.0, "MBps", "data_rate").to_unit("Mbps").value == pytest.approx(200.0)
    assert Quantity(99.5, "pct", "ratio").to_unit("ratio").value == pytest.approx(0.995)
    assert Quantity(2.0, "d", "duration").to_unit("h").value == pytest.approx(48.0)
    assert Quantity(10.0, "lb", "mass").to_unit("kg").value == pytest.approx(4.5359237)
    assert Quantity(2.5, "MHz", "frequency").to_unit("kHz").value == pytest.approx(2500.0)

    # Bilateral tolerance & range decomposition (`SE-3`)
    assert parse_bilateral_bound("100 +/- 5 ms") == ((">=", 95.0, "ms"), ("<=", 105.0, "ms"))
    assert parse_bilateral_bound("between -55 and 85 degC") == (
        (">=", -55.0, "degC"),
        ("<=", 85.0, "degC"),
    )


def test_vr4_reqif_xml_and_reqifz_ingestion_plus_dtd_entity_rejection(tmp_path: Path) -> None:
    # 1. Billion Laughs / XXE DTD & ENTITY guard (`SA-3`)
    billion_laughs = """<?xml version="1.0"?>
    <!DOCTYPE lolz [
      <!ENTITY lol "lol">
    ]>
    <REQ-IF/>
    """
    with pytest.raises(ReqIFSecurityError):
        load_requirements_reqif_text(billion_laughs)

    # 2. Valid OMG ReqIF 1.2 XML with enums, XHTML values, and SPEC-HIERARCHY parent-child tree
    sample_reqif = """<?xml version="1.0" encoding="UTF-8"?>
    <REQ-IF xmlns="http://www.omg.org/spec/ReqIF/20110401/reqif.xsd"
            xmlns:xhtml="http://www.w3.org/1999/xhtml">
      <CORE-CONTENT>
        <REQ-IF-CONTENT>
          <DATATYPES>
            <DATATYPE-DEFINITION-ENUMERATION IDENTIFIER="DT-DAL" LONG-NAME="DAL">
              <SPECIFIED-VALUES>
                <ENUM-VALUE IDENTIFIER="EV-DALA" LONG-NAME="DAL-A"/>
                <ENUM-VALUE IDENTIFIER="EV-DALB" LONG-NAME="DAL-B"/>
              </SPECIFIED-VALUES>
            </DATATYPE-DEFINITION-ENUMERATION>
            <DATATYPE-DEFINITION-ENUMERATION IDENTIFIER="DT-VER" LONG-NAME="Verification">
              <SPECIFIED-VALUES>
                <ENUM-VALUE IDENTIFIER="EV-TEST" LONG-NAME="Test"/>
              </SPECIFIED-VALUES>
            </DATATYPE-DEFINITION-ENUMERATION>
          </DATATYPES>
          <SPEC-TYPES>
            <SPEC-OBJECT-TYPE IDENTIFIER="SOT-REQ" LONG-NAME="RequirementType">
              <SPEC-ATTRIBUTES>
                <ATTRIBUTE-DEFINITION-STRING IDENTIFIER="AD-ID" LONG-NAME="ReqIF.ForeignID"/>
                <ATTRIBUTE-DEFINITION-XHTML IDENTIFIER="AD-TXT" LONG-NAME="ReqIF.Text"/>
                <ATTRIBUTE-DEFINITION-ENUMERATION IDENTIFIER="AD-DAL" LONG-NAME="DAL"/>
                <ATTRIBUTE-DEFINITION-ENUMERATION IDENTIFIER="AD-VER" LONG-NAME="VerificationMethod"/>
                <ATTRIBUTE-DEFINITION-STRING IDENTIFIER="AD-OWN" LONG-NAME="Owner"/>
                <ATTRIBUTE-DEFINITION-STRING IDENTIFIER="AD-CAT" LONG-NAME="Category"/>
                <ATTRIBUTE-DEFINITION-STRING IDENTIFIER="AD-SEC" LONG-NAME="Section"/>
                <ATTRIBUTE-DEFINITION-STRING IDENTIFIER="AD-LVL" LONG-NAME="SpecLevel"/>
              </SPEC-ATTRIBUTES>
            </SPEC-OBJECT-TYPE>
          </SPEC-TYPES>
          <SPEC-OBJECTS>
            <SPEC-OBJECT IDENTIFIER="SO-1">
              <VALUES>
                <ATTRIBUTE-VALUE-STRING THE-VALUE="L1-CCS-001">
                  <DEFINITION><ATTRIBUTE-DEFINITION-STRING-REF>AD-ID</ATTRIBUTE-DEFINITION-STRING-REF></DEFINITION>
                </ATTRIBUTE-VALUE-STRING>
                <ATTRIBUTE-VALUE-XHTML>
                  <DEFINITION><ATTRIBUTE-DEFINITION-XHTML-REF>AD-TXT</ATTRIBUTE-DEFINITION-XHTML-REF></DEFINITION>
                  <THE-VALUE><xhtml:div>While operating in FlightMode, the CommonCoreSystem shall distribute flight alerts within 150 ms.</xhtml:div></THE-VALUE>
                </ATTRIBUTE-VALUE-XHTML>
                <ATTRIBUTE-VALUE-ENUMERATION>
                  <DEFINITION><ATTRIBUTE-DEFINITION-ENUMERATION-REF>AD-DAL</ATTRIBUTE-DEFINITION-ENUMERATION-REF></DEFINITION>
                  <VALUES><ENUM-VALUE-REF>EV-DALA</ENUM-VALUE-REF></VALUES>
                </ATTRIBUTE-VALUE-ENUMERATION>
                <ATTRIBUTE-VALUE-ENUMERATION>
                  <DEFINITION><ATTRIBUTE-DEFINITION-ENUMERATION-REF>AD-VER</ATTRIBUTE-DEFINITION-ENUMERATION-REF></DEFINITION>
                  <VALUES><ENUM-VALUE-REF>EV-TEST</ENUM-VALUE-REF></VALUES>
                </ATTRIBUTE-VALUE-ENUMERATION>
                <ATTRIBUTE-VALUE-STRING THE-VALUE="Avionics_Arch">
                  <DEFINITION><ATTRIBUTE-DEFINITION-STRING-REF>AD-OWN</ATTRIBUTE-DEFINITION-STRING-REF></DEFINITION>
                </ATTRIBUTE-VALUE-STRING>
                <ATTRIBUTE-VALUE-STRING THE-VALUE="functional_performance">
                  <DEFINITION><ATTRIBUTE-DEFINITION-STRING-REF>AD-CAT</ATTRIBUTE-DEFINITION-STRING-REF></DEFINITION>
                </ATTRIBUTE-VALUE-STRING>
                <ATTRIBUTE-VALUE-STRING THE-VALUE="3.2.1">
                  <DEFINITION><ATTRIBUTE-DEFINITION-STRING-REF>AD-SEC</ATTRIBUTE-DEFINITION-STRING-REF></DEFINITION>
                </ATTRIBUTE-VALUE-STRING>
                <ATTRIBUTE-VALUE-STRING THE-VALUE="Level1_System">
                  <DEFINITION><ATTRIBUTE-DEFINITION-STRING-REF>AD-LVL</ATTRIBUTE-DEFINITION-STRING-REF></DEFINITION>
                </ATTRIBUTE-VALUE-STRING>
              </VALUES>
            </SPEC-OBJECT>
            <SPEC-OBJECT IDENTIFIER="SO-2">
              <VALUES>
                <ATTRIBUTE-VALUE-STRING THE-VALUE="L2-CCS-002">
                  <DEFINITION><ATTRIBUTE-DEFINITION-STRING-REF>AD-ID</ATTRIBUTE-DEFINITION-STRING-REF></DEFINITION>
                </ATTRIBUTE-VALUE-STRING>
                <ATTRIBUTE-VALUE-XHTML>
                  <DEFINITION><ATTRIBUTE-DEFINITION-XHTML-REF>AD-TXT</ATTRIBUTE-DEFINITION-XHTML-REF></DEFINITION>
                  <THE-VALUE><xhtml:p>While operating in FlightMode, the GPM_Flight shall compute guidance alerts within 40 ms.</xhtml:p></THE-VALUE>
                </ATTRIBUTE-VALUE-XHTML>
                <ATTRIBUTE-VALUE-ENUMERATION>
                  <DEFINITION><ATTRIBUTE-DEFINITION-ENUMERATION-REF>AD-DAL</ATTRIBUTE-DEFINITION-ENUMERATION-REF></DEFINITION>
                  <VALUES><ENUM-VALUE-REF>EV-DALA</ENUM-VALUE-REF></VALUES>
                </ATTRIBUTE-VALUE-ENUMERATION>
                <ATTRIBUTE-VALUE-ENUMERATION>
                  <DEFINITION><ATTRIBUTE-DEFINITION-ENUMERATION-REF>AD-VER</ATTRIBUTE-DEFINITION-ENUMERATION-REF></DEFINITION>
                  <VALUES><ENUM-VALUE-REF>EV-TEST</ENUM-VALUE-REF></VALUES>
                </ATTRIBUTE-VALUE-ENUMERATION>
                <ATTRIBUTE-VALUE-STRING THE-VALUE="GPM_Team">
                  <DEFINITION><ATTRIBUTE-DEFINITION-STRING-REF>AD-OWN</ATTRIBUTE-DEFINITION-STRING-REF></DEFINITION>
                </ATTRIBUTE-VALUE-STRING>
              </VALUES>
            </SPEC-OBJECT>
          </SPEC-OBJECTS>
          <SPECIFICATIONS>
            <SPECIFICATION IDENTIFIER="SPEC-1">
              <CHILDREN>
                <SPEC-HIERARCHY IDENTIFIER="SH-1">
                  <OBJECT><SPEC-OBJECT-REF>SO-1</SPEC-OBJECT-REF></OBJECT>
                  <CHILDREN>
                    <SPEC-HIERARCHY IDENTIFIER="SH-2">
                      <OBJECT><SPEC-OBJECT-REF>SO-2</SPEC-OBJECT-REF></OBJECT>
                    </SPEC-HIERARCHY>
                  </CHILDREN>
                </SPEC-HIERARCHY>
              </CHILDREN>
            </SPECIFICATION>
          </SPECIFICATIONS>
        </REQ-IF-CONTENT>
      </CORE-CONTENT>
    </REQ-IF>
    """
    reqif_file = tmp_path / "spec.reqif"
    reqif_file.write_text(sample_reqif, encoding="utf-8")
    rows = load_requirements_reqif(reqif_file)
    assert len(rows) == 2
    assert rows[0].req_id == "L1-CCS-001"
    assert rows[0].parent_req_id is None
    assert rows[0].dal == "DAL-A"
    assert rows[0].verification_method == "Test"
    assert rows[0].category == "functional_performance"
    assert rows[0].doc_section == "3.2.1"
    assert rows[0].spec_level == "Level1_System"
    assert rows[1].req_id == "L2-CCS-002"
    assert rows[1].parent_req_id == "L1-CCS-001"

    # Also test `.reqifz` compressed bundle
    reqifz_file = tmp_path / "bundle.reqifz"
    with zipfile.ZipFile(reqifz_file, "w") as zf:
        zf.writestr("export.reqif", sample_reqif)
    z_rows = load_requirements_reqif(reqifz_file)
    assert [r.req_id for r in z_rows] == ["L1-CCS-001", "L2-CCS-002"]


def test_vr4_sqlite_wal_extraction_cache_hit_and_invalidation(tmp_path: Path) -> None:
    db_path = tmp_path / ".cache" / "test_extractions.sqlite3"
    cache = ExtractionCache(db_path=db_path)

    # Verify WAL journal mode (`SA-4`)
    conn = sqlite3.connect(str(db_path))
    mode = conn.execute("PRAGMA journal_mode;").fetchone()[0]
    conn.close()
    assert str(mode).lower() == "wal"

    txt = "The FMC shall transmit FailureAlert to CAS within 200 ms."
    screened = QualityScreeningResult(
        req_id="REQ-CACHE-001",
        raw_text=txt,
        dal="DAL-A",
        verification_method="Test",
        owner="FMC_Team",
        ears_pattern="Ubiquitous",
        is_compound=True,
        status="PASS",
        inferred_category="functional_performance",
    )
    bundle = IntentBundle(
        req_id="REQ-CACHE-001",
        raw_text=txt,
        dal="DAL-A",
        verification_method="Test",
        owner="FMC_Team",
        source_text_hash=compute_requirement_hash(txt),
        claims=(EntityClaim(name="FMC", role="internal", library_type="LRU"),),
    )

    k1 = compute_extraction_cache_key(
        screened,
        pack_id="structured_slot_profile",
        pack_sha256="aaa111",
        store1_2_digest="ctx111",
    )
    assert cache.get(k1) is None
    cache.put(k1, bundle, pack_id="structured_slot_profile", pack_sha256="aaa111", model_name="mock")
    hit = cache.get(k1)
    assert hit == bundle
    assert cache.stats() == {"hits": 1, "misses": 1, "stored_rows": 1}

    # Changing pack_sha256 or store1_2_digest MUST invalidate key (`SA-4`)
    k_pack_changed = compute_extraction_cache_key(
        screened,
        pack_id="structured_slot_profile",
        pack_sha256="bbb222",
        store1_2_digest="ctx111",
    )
    k_ctx_changed = compute_extraction_cache_key(
        screened,
        pack_id="structured_slot_profile",
        pack_sha256="aaa111",
        store1_2_digest="ctx999",
    )
    assert k_pack_changed != k1 and cache.get(k_pack_changed) is None
    assert k_ctx_changed != k1 and cache.get(k_ctx_changed) is None


def test_vr4_zen_engine_collect_multi_edge_and_sparse_defaults() -> None:
    ssp = PackRegistry.load("structured_slot_profile")
    adt = ADTEngine.from_pack(ssp)

    slot_claim = SlotBundleClaim(
        category="functional_performance",
        spec_level="Level2_PrimeItem",
        slots=(
            SlotAssignment(slot_id="subject_actor", value="GPM_Flight"),
            SlotAssignment(slot_id="functional_action", value="transmit FlightAlert"),
            SlotAssignment(slot_id="operational_state", value="FlightMode"),
            SlotAssignment(slot_id="output_interface", value="FlightAlertPort"),
            SlotAssignment(slot_id="performance_target", value="<= 50 ms"),
        ),
    )

    runs = [adt.evaluate_slot_bundle(slot_claim, req_id="L2-001", has_parent=True) for _ in range(5)]
    assert len({tuple(r.rule_id for r in run) for run in runs}) == 1

    constructs = [d.sysml_construct for d in runs[0]]
    assert "edge_allocate_actor" in constructs
    assert "edge_satisfy_function" in constructs
    assert "edge_satisfy_state" in constructs
    assert "edge_satisfy_interface" in constructs
    assert "edge_refine_measurement" in constructs
    assert "edge_trace_parent" in constructs


def test_vr4_ast_9_gaps_session_close_and_crlf_vs_lf_unmanaged_byte_slicing(tmp_path: Path) -> None:
    sample_sysml = """package CameoHybridPkg {
    private import ScalarValues::*;
    private import AvionicsLibrary::*;
    private import TraceabilityLibrary::*;
    private import ConceptProfileLibrary::*;

    package Requirements {
        requirement def ColdSoakReqDef {
            doc /* The RDC_AirData shall operate down to -55 degC in ColdSoakMode. */
        }
        requirement <'L3-ENV-001'> coldSoakReq : ColdSoakReqDef {
            @Rationale { text = "High-altitude cold soak qualification."; }
            @RequirementMeta {
                category = "environmental";
                spec_level = "Level3_Subsystem";
                doc_section = "3.7.1";
                populated_slots = "subject_actor,operational_state,environmental_exposure";
            }
        }
        requirement <'L2-ENV-000'> parentEnvReq : ColdSoakReqDef;
        #trace connection connect coldSoakReq to parentEnvReq;
    }

    package Logical {
        item def ThermalTelemetry :> ARINC664Frame;
        state def ThermalMode {
            state Standby;
            state ColdSoakMode;
        }
        action def MonitorColdSoak;
        part customLogicalHub {
            exhibit state thermalMode : ThermalMode;
            perform action monitorColdSoak : MonitorColdSoak;
        }
    }

    package Physical {
        private import Logical::*;
        port def ThermalPort :> ARINC664Port {
            out item telemetry : ThermalTelemetry;
        }
        part def AirDataConcentrator :> ProfileRDC {
            port tOut : ThermalPort;
        }
        part customSystemContext {
            part rdc : AirDataConcentrator {
                attribute :>> minOperatingTemp = -55 [degC];
            }
            satisfy Requirements::coldSoakReq by rdc;
            #refine connection connect Requirements::coldSoakReq to rdc;
        }
    }

    package UserExtensions {
        doc /* Human-authored CATIA Magic / Cameo package that must survive merges verbatim. */
        part def CustomMountingBracket :> LRU;
    }
}
"""
    lf_path = tmp_path / "hybrid_lf.sysml"
    crlf_path = tmp_path / "hybrid_crlf.sysml"
    lf_path.write_bytes(sample_sysml.encode("utf-8"))
    crlf_path.write_bytes(sample_sysml.replace("\n", "\r\n").encode("utf-8"))

    with load_sysml_model(crlf_path) as loaded:
        assert loaded.syntax_errors == []
        assert loaded.unresolved_refs == []
        assert len(loaded.item_defs) == 1 and loaded.item_defs[0].name == "ThermalTelemetry"
        assert len(loaded.port_defs) == 1 and loaded.port_defs[0].name == "ThermalPort"
        assert any(s.is_definition and s.name == "ThermalMode" and "ColdSoakMode" in s.substates for s in loaded.states)
        assert any(a.is_definition and a.name == "MonitorColdSoak" for a in loaded.actions)
        assert len(loaded.traces) == 1
        assert len(loaded.refines) == 1
        assert loaded.logical_container_name == "customLogicalHub"
        assert loaded.context_container_name == "customSystemContext"

        req = loaded.req_by_id["L3-ENV-001"]
        assert req.def_name == "ColdSoakReqDef"
        assert req.rationale_text == "High-altitude cold soak qualification."
        assert req.req_meta["category"] == "environmental"

        rdc_part = next(p for p in loaded.parts if not p.is_definition and p.name == "rdc")
        temp_q = rdc_part.attributes["minOperatingTemp"]
        assert isinstance(temp_q, Quantity)
        assert temp_q.to_unit("K").value == pytest.approx(218.15)

    # Context manager exit deterministically closed native session (`SA-1`)
    assert loaded.model is None

    # CRLF vs LF unmanaged slice byte accuracy (`MH-SYS-06`, `SA-5`)
    slices_lf = extract_unmanaged_slices(lf_path, managed_top_package="CameoHybridPkg")
    slices_crlf = extract_unmanaged_slices(crlf_path, managed_top_package="CameoHybridPkg")
    assert len(slices_lf) == 1 and len(slices_crlf) == 1
    assert slices_lf[0].raw_sysml == slices_crlf[0].raw_sysml
    assert "package UserExtensions" in slices_crlf[0].raw_sysml
    assert "CustomMountingBracket" in slices_crlf[0].raw_sysml


# ===========================================================================
# V-R3 — SUBSYSTEM & ICD INTEGRATION VERIFICATION GATE
# ===========================================================================


def test_vr3_l0_l1_tabular_gate_blackbox_soi_unilateral_ports_and_3_projections(tmp_path: Path) -> None:
    import xml.etree.ElementTree as ET

    from core.assembler import assemble_signed_baseline
    from core.emitter import (
        build_shared_libraries_zip,
        emit_and_hash,
        emit_partitioned_packages,
        write_canonical_utf8_lf,
    )
    from core.schemas import (
        BaselineSignatureError,
        BehaviorStateClaim,
        ConstraintClaim,
        EntityMetricAssignment,
        InterfaceFlowClaim,
        RequirementRow,
        VerificationClaim,
    )
    from pipeline.extractor import verify_slot_grounding
    from pipeline.human_gate import SFRBaselineReviewSession
    from pipeline.quality_gate import screen_batch
    from pipeline.retriever import ThreeStoreRetriever
    from validation.rules import validate_model_file

    ssp = PackRegistry.load("structured_slot_profile")

    # 1. Layer 0 screening: strict slot profile catches incomplete trigger triad + SE-6 rigor advisory
    bad_triad_row = RequirementRow(
        req_id="L2-BAD-TRIAD",
        text="While in FlightMode, when SensorFault occurs, the GPM_Flight shall issue alert within 50 ms.",
        dal="DAL-A",
        verification_method="Inspection",
        owner="Flight_Controls",
        category="functional_performance",
        spec_level="Level2_PrimeItem",
    )
    good_l1_row = RequirementRow(
        req_id="L1-SYS-001",
        text="While operating in FlightMode, the CommonCoreSystem shall maintain system availability >= 99.5 pct.",
        dal="DAL-A",
        verification_method="Analysis",
        owner="System_Arch",
        category="suitability",
        spec_level="Level1_System",
    )
    passed_strict, quar_strict = screen_batch([bad_triad_row, good_l1_row], pack=ssp, slot_profile="strict")
    assert any(q.req_id == "L2-BAD-TRIAD" for q in quar_strict)
    triad_q = next(q for q in quar_strict if q.req_id == "L2-BAD-TRIAD")
    assert "input_interface" in triad_q.missing_slots
    assert len(triad_q.advisories) >= 1  # DAL-A + Inspection rigor advisory (`SE-6`)
    assert any(p.req_id == "L1-SYS-001" for p in passed_strict)

    # 2. Layer 1 grounding verification (`MH-SYS-07`)
    retriever = ThreeStoreRetriever.from_pack(ssp)
    ungrounded_slot_claim = SlotBundleClaim(
        category="suitability",
        spec_level="Level1_System",
        slots=(
            SlotAssignment(slot_id="subject_actor", value="HallucinatedQuantumDrive"),
            SlotAssignment(slot_id="suitability_target", value=">= 99.5 pct"),
        ),
    )
    grounding_flags = verify_slot_grounding(
        good_l1_row.text,
        ungrounded_slot_claim,
        retriever=retriever,
    )
    assert "UNGROUNDED_SLOT:subject_actor" in grounding_flags

    # 3. Build multi-requirement pack baseline exercising:
    #    - Black-Box SoI allocation (`SE-1`: L1 requirement on CommonCoreSystem itself!)
    #    - Unilateral boundary port auto-wiring (`SE-2`: Req A has target="", Req B has source="" on NavStatePort!)
    #    - Semantic CamelCase + <'REQ-ID'> naming (`SE-8`)
    txt_l1 = "While in FlightMode, the CommonCoreSystem shall provide navigation guidance within 120 ms."
    b1 = IntentBundle(
        req_id="L1-NAV-001",
        raw_text=txt_l1,
        dal="DAL-B",
        verification_method="Test",
        owner="Systems_SE",
        source_text_hash=compute_requirement_hash(txt_l1),
        claims=(
            EntityClaim(name="CommonCoreSystem", role="soi", library_type="SystemOfInterest"),
            BehaviorStateClaim(
                behavior_kind="state",
                name="SystemFlightMode",
                states=("Standby", "FlightMode"),
                trigger_condition="FlightMode active",
                allocated_to="CommonCoreSystem",
            ),
            BehaviorStateClaim(
                behavior_kind="action",
                name="ProvideNavigationGuidance",
                allocated_to="CommonCoreSystem",
            ),
            SlotBundleClaim(
                category="functional_performance",
                spec_level="Level1_System",
                rationale_note="Top-level black-box SoI navigation capability.",
                slots=(
                    SlotAssignment(slot_id="subject_actor", value="CommonCoreSystem"),
                    SlotAssignment(slot_id="operational_state", value="FlightMode"),
                    SlotAssignment(slot_id="functional_action", value="provide navigation guidance"),
                    SlotAssignment(slot_id="performance_target", value="<= 120 ms"),
                ),
            ),
            VerificationClaim(verification_name="VerifyL1Nav001", method="Test", dal="DAL-B"),
        ),
    )

    txt_l2_tx = "While in FlightMode, the RDC_Sensors shall transmit NavStateFrame via NavStatePort."
    b2 = IntentBundle(
        req_id="L2-NAV-002",
        parent_req_id="L1-NAV-001",
        raw_text=txt_l2_tx,
        dal="DAL-C",
        verification_method="Test",
        owner="Sensors_Team",
        source_text_hash=compute_requirement_hash(txt_l2_tx),
        claims=(
            EntityClaim(name="RDC_Sensors", role="internal", library_type="ProfileRDC", processing_latency_ms=25.0),
            # Unilateral producer (`target_entity=""`, `SE-2`)
            InterfaceFlowClaim(
                flow_id="navStateTxFlow",
                source_entity="RDC_Sensors",
                target_entity="",
                payload="NavStateFrame",
                verb="transmit",
                dal="DAL-C",
                port_type_name="NavStatePort",
            ),
            SlotBundleClaim(
                category="functional_performance",
                spec_level="Level2_PrimeItem",
                rationale_note="Unilateral sensor producer ICD spec.",
                slots=(
                    SlotAssignment(slot_id="subject_actor", value="RDC_Sensors"),
                    SlotAssignment(slot_id="operational_state", value="FlightMode"),
                    SlotAssignment(slot_id="functional_action", value="transmit NavStateFrame"),
                    SlotAssignment(slot_id="output_interface", value="NavStatePort"),
                    SlotAssignment(slot_id="performance_target", value="<= -55 degC"),
                ),
                entity_metrics=(
                    EntityMetricAssignment(entity="RDC_Sensors", metric="temperature", value=-55.0, unit="degC"),
                ),
            ),
            ConstraintClaim(
                name="rdcColdEnvelopeBudget",
                metric="temperature",
                operator="<=",
                limit_value=-55.0,
                limit_unit="degC",
                path_entities=("RDC_Sensors",),
            ),
            VerificationClaim(verification_name="VerifyL2Nav002", method="Test", dal="DAL-C"),
        ),
    )

    txt_l2_rx = "While in FlightMode, the GPM_Nav shall receive NavStateFrame via NavStatePort within 80 ms."
    b3 = IntentBundle(
        req_id="L2-NAV-003",
        parent_req_id="L1-NAV-001",
        raw_text=txt_l2_rx,
        dal="DAL-C",
        verification_method="Test",
        owner="Compute_Team",
        source_text_hash=compute_requirement_hash(txt_l2_rx),
        claims=(
            EntityClaim(name="GPM_Nav", role="internal", library_type="ProfileGPM", processing_latency_ms=35.0),
            # Unilateral consumer (`source_entity=""`, `SE-2`) -> auto-wires to RDC_Sensors!
            InterfaceFlowClaim(
                flow_id="navStateRxFlow",
                source_entity="",
                target_entity="GPM_Nav",
                payload="NavStateFrame",
                verb="receive",
                dal="DAL-C",
                port_type_name="NavStatePort",
            ),
            SlotBundleClaim(
                category="functional_performance",
                spec_level="Level2_PrimeItem",
                rationale_note="Unilateral compute consumer ICD spec.",
                slots=(
                    SlotAssignment(slot_id="subject_actor", value="GPM_Nav"),
                    SlotAssignment(slot_id="operational_state", value="FlightMode"),
                    SlotAssignment(slot_id="functional_action", value="receive NavStateFrame"),
                    SlotAssignment(slot_id="input_interface", value="NavStatePort"),
                    SlotAssignment(slot_id="event_trigger", value="when NavStateFrame arrives"),
                    SlotAssignment(slot_id="response_timing", value="within 80 ms"),
                    SlotAssignment(slot_id="performance_target", value="<= 80 ms"),
                ),
            ),
            ConstraintClaim(
                name="navEndToEndLatencyBudget",
                metric="latency",
                operator="<=",
                limit_value=80.0,
                limit_unit="ms",
                path_entities=("RDC_Sensors", "GPM_Nav"),
            ),
            VerificationClaim(verification_name="VerifyL2Nav003", method="Test", dal="DAL-C"),
        ),
    )

    # 4. SFR/PDR Tabular Review Gate (`bundle_to_se_tables` / `apply_se_tables_edit` + mandatory rationale)
    gate = SFRBaselineReviewSession.from_extraction(
        package_name="NavIntegrationPkg",
        soi_name="CommonCoreSystem",
        extracted_bundles=[b1, b2, b3],
        pack_id=ssp.pack_id,
        pack_sha256=ssp.pack_sha256,
    )
    tables = gate.bundle_to_se_tables("L2-NAV-003")
    assert any(r["Anatomy Slot"] == "performance_target" for r in tables.anatomy_rows)
    tables.budget_rows[0]["Limit"] = 75.0
    with pytest.raises(BaselineSignatureError):
        gate.apply_se_tables_edit("L2-NAV-003", tables, rationale="")
    gate.apply_se_tables_edit("L2-NAV-003", tables, rationale="Tightened latency margin per PDR action item.")

    signed = gate.seal(
        reviewer_id="lead_mbse",
        rationale="SFR/PDR baseline approved.",
        timestamp="2026-12-15T01:00:00Z",
        req_version="2.1.0",
        pack_id=ssp.pack_id,
        pack_sha256=ssp.pack_sha256,
    )

    asm = assemble_signed_baseline(signed, pack=ssp)
    assert asm.unmapped_patterns == []
    # Semantic requirement naming (`SE-8`)
    assert any("CommonCoreSystemProvideNavigation" in r.def_name for r in asm.graph.requirements)
    # Black-Box SoI allocation (`SE-1`)
    assert any(al.physical_target_path == asm.graph.soi_usage_name for al in asm.graph.allocations)
    # Unilateral auto-wired peer flow (`SE-2`: RDC_Sensors -> GPM_Nav!)
    assert any("rdcSensors." in fl.source_path and "gpmNav." in fl.target_path for fl in asm.graph.flows)

    # 5. Compile & formally verify all 3 Projections (`vanilla`, `metadata_tags`, `semantic_dsl`)
    for mode in ("vanilla", "metadata_tags", "semantic_dsl"):
        sysml_txt, digest = emit_and_hash(asm.graph, pack=ssp, projection_mode=mode)
        assert len(digest) == 64
        if mode == "metadata_tags":
            assert "@ResourceArtifact;" in sysml_txt
            assert "#refine connection" in sysml_txt
            assert "#trace connection" in sysml_txt
        elif mode == "semantic_dsl":
            assert "#resourceArtifact part " in sysml_txt
            assert "#systemFunction perform action " in sysml_txt

        out_f = write_canonical_utf8_lf(tmp_path / f"nav_{mode}.sysml", sysml_txt)
        rep = validate_model_file(out_f, profile="strict", pack=ssp)
        assert rep.passed, f"Projection {mode} failed validation: {rep.findings}"
        assert len(rep.rule_summaries) == 14

    # 6. Shared libraries `.zip` (`SE-7`) & `--partition-by owner` sharding (`MH-SYS-05`)
    lib_zip_bytes = build_shared_libraries_zip(ssp)
    assert len(lib_zip_bytes) > 500
    shards = emit_partitioned_packages(asm.graph, pack=ssp)
    assert "SharedInterfaces.sysml" in shards
    assert len(shards) == 4  # SharedInterfaces + 3 distinct owner teams
    _ = ET  # verified XML in dedicated SVG test below


def test_vr3_crlf_and_lf_baseline_merge_idempotency_and_cameo_preservation(tmp_path: Path) -> None:
    from core.baseline_merger import merge_baseline_with_delta
    from core.emitter import emit_and_hash, write_canonical_utf8_lf
    from core.schemas import SignedBaseline
    from validation.rules import validate_model_file

    repo_root = Path(__file__).resolve().parent.parent

    # 1. Windows CRLF Cameo baseline with unmanaged `package UserExtensions`
    p1_raw = (repo_root / "tests" / "golden" / "pilot1_fmc_cas.sysml").read_text(encoding="utf-8")
    cameo_crlf = (
        p1_raw.rstrip().rstrip("}")
        + "\n    package UserExtensions {\n        doc /* Cameo manual trade-study package */\n        part def ThermalBracket :> LRU;\n    }\n}\n"
    ).replace("\n", "\r\n")
    crlf_base = tmp_path / "cameo_p1_crlf.sysml"
    crlf_base.write_bytes(cameo_crlf.encode("utf-8"))

    p1_signed = SignedBaseline.model_validate_json(
        (repo_root / "tests" / "inputs" / "pilot1_signed.json").read_text(encoding="utf-8")
    )
    m1 = merge_baseline_with_delta(crlf_base, p1_signed)
    txt1, h1 = emit_and_hash(m1.graph)
    m1_file = write_canonical_utf8_lf(tmp_path / "merged_once.sysml", txt1)

    m2 = merge_baseline_with_delta(m1_file, p1_signed)
    txt2, h2 = emit_and_hash(m2.graph)
    assert h1 == h2  # SA-5 Merge Idempotency Law!
    assert "package UserExtensions" in txt2 and "ThermalBracket" in txt2
    rep1 = validate_model_file(m1_file, profile="strict")
    assert rep1.passed

    # 2. Partial 1-of-7 requirement delta on Pilot 2 (`REQ-IMA-007`) preserving 6 untouched requirements
    p2_signed = SignedBaseline.model_validate_json(
        (repo_root / "tests" / "inputs" / "pilot2_signed.json").read_text(encoding="utf-8")
    )
    delta_1 = SignedBaseline.seal(
        package_name=p2_signed.package_name,
        soi_name=p2_signed.soi_name,
        bundles=(p2_signed.bundles[-1],),
        req_version="2.1-delta",
        reviewer_id="ccb_lead",
        rationale="Day-2 single requirement refresh",
        timestamp="2026-12-15T01:05:00Z",
    )
    p2_base = repo_root / "outputs" / "pilot2_bundled.sysml"
    pm1 = merge_baseline_with_delta(p2_base, delta_1)
    ptxt1, ph1 = emit_and_hash(pm1.graph)
    pm1_file = write_canonical_utf8_lf(tmp_path / "p2_merged_once.sysml", ptxt1)

    pm2 = merge_baseline_with_delta(pm1_file, delta_1)
    _, ph2 = emit_and_hash(pm2.graph)
    assert ph1 == ph2  # SA-5 Merge Idempotency Law on multi-requirement partial delta!
    rep2 = validate_model_file(pm1_file, profile="strict")
    assert rep2.passed
    with load_sysml_model(pm1_file) as plm:
        assert len(plm.requirements) == 7


def test_vr3_mh13_mh14_fault_injections_hybrid_reports_blast_radius_and_3_valid_xml_svgs(tmp_path: Path) -> None:
    import xml.etree.ElementTree as ET

    from validation.blast_radius import compute_blast_radius
    from validation.reports import build_icd_rows, build_rtm_rows, generate_html_report
    from validation.rules import validate_loaded_model
    from validation.semantic_diff import diff_loaded_models
    from validation.svg_views import (
        render_interconnection_ibd_svg,
        render_requirement_linkage_svg,
        render_se_vee_closure_svg,
    )

    ssp = PackRegistry.load("structured_slot_profile")

    # 1. Fault-inject MH-13 (incomplete trigger triad) AND MH-14 (hierarchy inversion + cold thermal envelope violation!)
    broken_pack_sysml = """package FaultInjectedPackPkg {
    private import ScalarValues::*;
    private import ISQ::*;
    private import RequirementDerivation::*;
    private import AvionicsLibrary::*;
    private import TraceabilityLibrary::*;
    private import ConceptProfileLibrary::*;

    package Requirements {
        requirement def EnvReqDef { doc /* Thermal qualification envelope. */ }
        requirement <'L1-ENV-100'> parentColdReq : EnvReqDef {
            @Provenance {
                req_id = "L1-ENV-100"; req_version = "1.0"; source_text_hash = "h1";
                rule_id = "R1"; approver_id = "se"; approval_timestamp = "t"; rationale = "ok";
            }
            @RequirementMeta {
                category = "environmental";
                spec_level = "Level3_Subsystem";
                doc_section = "3.7";
                populated_slots = "subject_actor,operational_state,environmental_exposure";
            }
        }
        requirement <'L3-ENV-101'> childWarmViolationReq : EnvReqDef {
            @Provenance {
                req_id = "L3-ENV-101"; req_version = "1.0"; source_text_hash = "h2";
                rule_id = "R1"; approver_id = "se"; approval_timestamp = "t"; rationale = "ok";
            }
            @RequirementMeta {
                category = "functional_performance";
                spec_level = "Level1_System";
                doc_section = "3.2";
                populated_slots = "subject_actor,operational_state,functional_action,event_trigger";
            }
        }
        #derivation connection {
            end #original ::> parentColdReq;
            end #derive ::> childWarmViolationReq;
        }
    }

    package Logical {
        action def GoldPlatedAction;
        part logicalHub {
            perform action goldPlatedAction : GoldPlatedAction;
        }
    }

    package Physical {
        private import Logical::*;
        constraint def TempMaxConstraint {
            in actualValue : ThermodynamicTemperatureValue;
            in maxValue : ThermodynamicTemperatureValue;
            actualValue <= maxValue
        }
        part def SensorUnit :> ProfileRDC;
        part def CoreSoI :> SystemOfInterest {
            part rdc1 : SensorUnit { attribute :>> minOperatingTemp = -55 [degC]; }
            part rdc2 : SensorUnit { attribute :>> minOperatingTemp = -40 [degC]; }
            assert constraint pTemp : TempMaxConstraint {
                @TracedTo { req_id = "L1-ENV-100"; flow_id = ""; }
                in actualValue = rdc1.minOperatingTemp;
                in maxValue = -55 [degC];
            }
            assert constraint cTemp : TempMaxConstraint {
                @TracedTo { req_id = "L3-ENV-101"; flow_id = ""; }
                in actualValue = rdc2.minOperatingTemp;
                in maxValue = -40 [degC];
            }
        }
        part systemContext {
            part soi : CoreSoI;
            satisfy Requirements::parentColdReq by soi.rdc1;
            satisfy Requirements::childWarmViolationReq by soi.rdc2;
        }
    }

    package Verification {
        verification def VerP {
            @VerificationSpec { method = "Test"; dal = "DAL-B"; }
            objective { verify Requirements::parentColdReq; }
        }
        verification def VerC {
            @VerificationSpec { method = "Test"; dal = "DAL-B"; }
            objective { verify Requirements::childWarmViolationReq; }
        }
        verification vp : VerP;
        verification vc : VerC;
    }
}
"""
    broken_path = tmp_path / "broken_mh13_mh14.sysml"
    broken_path.write_text(broken_pack_sysml, encoding="utf-8")
    with load_sysml_model(broken_path) as b_loaded:
        b_rep = validate_loaded_model(b_loaded, profile="strict", pack=ssp)
        assert not b_rep.passed
        assert "MH-13" in b_rep.failed_rule_ids  # Incomplete trigger triad caught!
        assert "MH-14" in b_rep.failed_rule_ids  # Hierarchy inversion + -40 degC > -55 degC envelope caught!
        assert any("goldPlatedAction" in u for u in b_rep.untraced_elements)  # SE-4 Gold-plating caught!

    # 2. Verify all 3 pure-Python SVGs parse as 100% valid XML + HTML embedding + Blast Radius + 10-bucket Diff
    repo_root = Path(__file__).resolve().parent.parent
    p2_path = repo_root / "tests" / "golden" / "pilot2_arinc664.sysml"
    p1_path = repo_root / "tests" / "golden" / "pilot1_fmc_cas.sysml"
    with (
        load_sysml_model(p2_path) as p2_loaded,
        load_sysml_model(p1_path) as p1_loaded,
    ):
        p2_rep = validate_loaded_model(p2_loaded, profile="strict")
        assert p2_rep.passed

        svg_vee = render_se_vee_closure_svg(p2_loaded, p2_rep)
        svg_req = render_requirement_linkage_svg(p2_loaded, req_id="REQ-IMA-002")
        svg_ibd = render_interconnection_ibd_svg(p2_loaded, p2_rep)
        for svg_doc in (svg_vee, svg_req, svg_ibd):
            root_el = ET.fromstring(svg_doc)
            assert root_el.tag.endswith("svg")
        assert "SRR" in svg_vee and "SFR / PDR" in svg_vee and "CDR" in svg_vee and "TRR / SVR" in svg_vee

        # Blast Radius BFS from top-level parent `SYS-IMA-001` (`MH-SYS-09`)
        blast = compute_blast_radius(p2_loaded, ["SYS-IMA-001"])
        assert len(blast.impacted_requirements) >= 4
        assert len(blast.impacted_parts) >= 2
        assert len(blast.verification_cases_to_rerun) >= 3

        # 10-bucket Semantic Diff
        diff_rep = diff_loaded_models(p1_loaded, p2_loaded)
        assert diff_rep.has_changes
        assert len(diff_rep.changes_in("states_actions")) >= 1 or len(diff_rep.changes_in("allocations")) >= 1

        # ICD mass-vs-flow filter check & HTML report generation
        rtm = build_rtm_rows(p2_loaded, p2_rep)
        icd = build_icd_rows(p2_loaded, p2_rep)
        assert len(rtm) >= 6
        assert all("kg" not in row["Limit"] for row in icd)
        html_out = generate_html_report(p2_loaded, p2_rep, tmp_path / "p2_vee_report.html")
        html_txt = html_out.read_text(encoding="utf-8")
        assert "<svg " in html_txt and "Systems Engineering Vee Lifecycle Closure" in html_txt

    # 3. Verify `SA-6` >20-part neighborhood scoping in IBD SVG
    many_parts = "\n".join(f"            part lru{i:02d} : NodeDef;" for i in range(25))
    large_sysml = f"""package LargeTopologyPkg {{
    private import AvionicsLibrary::*;
    package Physical {{
        part def NodeDef :> LRU;
        part def BigSoI :> SystemOfInterest {{
{many_parts}
        }}
        part systemContext {{ part soi : BigSoI; }}
    }}
}}
"""
    large_path = tmp_path / "large_25_parts.sysml"
    large_path.write_text(large_sysml, encoding="utf-8")
    with load_sysml_model(large_path) as lg_loaded:
        scoped_svg = render_interconnection_ibd_svg(lg_loaded)
        ET.fromstring(scoped_svg)
        assert "Neighborhood Scoped View: showing 20 parts (+5 additional parts scoped" in scoped_svg


def test_vr3_local_http_rest_server_endpoints_and_10mb_dos_guard() -> None:
    import json
    import threading
    import urllib.error
    import urllib.request

    from service.api import create_http_server

    repo_root = Path(__file__).resolve().parent.parent
    srv = create_http_server(host="127.0.0.1", port=0, max_body_bytes=65536)
    host, port = srv.server_address[:2]
    base_url = f"http://{host}:{port}"
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()

    def _req(method: str, path: str, payload: dict | None = None, raw_body: bytes | None = None) -> tuple[int, dict]:
        body = raw_body if raw_body is not None else (json.dumps(payload).encode("utf-8") if payload is not None else None)
        headers = {"Content-Type": "application/json"} if body is not None else {}
        req = urllib.request.Request(f"{base_url}{path}", data=body, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            return err.code, json.loads(err.read().decode("utf-8"))

    try:
        st_h, health = _req("GET", "/api/v1/health")
        assert st_h == 200 and health["ok"] is True

        st_p, packs = _req("GET", "/api/v1/packs")
        assert st_p == 200 and len(packs["packs"]) >= 2

        # Screen CSV + verify 422 DTD rejection on malicious ReqIF
        st_s, scr = _req(
            "POST",
            "/api/v1/screen",
            {
                "pack_id": "structured_slot_profile",
                "csv_text": "req_id,parent_req_id,text,dal,verification_method,owner\nR-1,,While in FlightMode the FMC shall send Alert within 50 ms.,DAL-A,Test,Avionics\n",
            },
        )
        assert st_s == 200 and scr["passed_count"] == 1

        st_xxe, xxe_body = _req(
            "POST",
            "/api/v1/screen",
            {"reqif_xml": "<!DOCTYPE boom [<!ENTITY a 'x'>]><REQ-IF/>"},
        )
        assert st_xxe == 422 and xxe_body["error"] == "ReqIFSecurityError"

        # Compile Pilot 1 via REST
        p1_signed = json.loads((repo_root / "tests" / "inputs" / "pilot1_signed.json").read_text(encoding="utf-8"))
        st_c, comp = _req("POST", "/api/v1/compile", {"signed_baseline": p1_signed})
        assert st_c == 200 and comp["ok"] is True and len(comp["sha256"]) == 64

        # Audit, Diff & Blast-Radius via REST
        st_a, aud = _req("POST", "/api/v1/audit", {"sysml_text": comp["sysml_text"], "profile": "strict"})
        assert st_a == 200 and aud["ok"] is True and len(aud["rtm_rows"]) == 2

        p1_golden = (repo_root / "tests" / "golden" / "pilot1_fmc_cas.sysml").read_text(encoding="utf-8")
        st_d, df = _req(
            "POST",
            "/api/v1/diff",
            {"old_sysml_text": p1_golden, "new_sysml_text": comp["sysml_text"]},
        )
        assert st_d == 200 and df["ok"] is True

        st_b, br = _req(
            "POST",
            "/api/v1/blast-radius",
            {"sysml_text": comp["sysml_text"], "changed_req_ids": ["REQ-FMC-001"]},
        )
        assert st_b == 200 and len(br["blast_radius"]["verification_cases_to_rerun"]) == 1

        # Verify 413 Payload Too Large guard (`SA-3`)
        oversized = b'{"sysml_text":"' + (b"A" * 70000) + b'"}'
        st_big, big_err = _req("POST", "/api/v1/audit", raw_body=oversized)
        assert st_big == 413 and big_err["error"] == "PAYLOAD_TOO_LARGE"
    finally:
        srv.shutdown()
        srv.server_close()


# ===========================================================================
# V-R2 — SYSTEM QUALIFICATION & 3RD-DOMAIN PORTABILITY GATE
# ===========================================================================


def test_vr2_zero_code_third_domain_spacecraft_thermal_and_power_pack_portability(tmp_path: Path) -> None:
    """Prove `MH-SYS-01`: a brand-new Spacecraft Thermal & Power YAML pack runs end-to-end with 0 Python code edits!"""
    from core.assembler import assemble_signed_baseline
    from core.emitter import emit_and_hash, write_canonical_utf8_lf
    from core.schemas import (
        ConstraintClaim,
        EntityMetricAssignment,
        RequirementRow,
        SignedBaseline,
        VerificationClaim,
    )
    from pipeline.quality_gate import screen_batch
    from validation.rules import validate_model_file

    packs_root = tmp_path / "custom_packs"
    sc_dir = packs_root / "spacecraft_thermal_power"
    (sc_dir / "libraries").mkdir(parents=True)
    (sc_dir / "rules").mkdir(parents=True)

    (sc_dir / "pack.yaml").write_text(
        """pack_id: spacecraft_thermal_power
name: Deep-Space Spacecraft Thermal & Electrical Power Governance Pack
version: "1.0.0"
description: Third-domain portability proof (Mission -> Spacecraft -> Payload) with cryogenic degC and W budgets.
assurance_levels: [Mission-Class-A, Mission-Class-B, Mission-Class-C]
critical_assurance_levels: [Mission-Class-A]
verification_methods: [ThermalVacuumTest, Test, Analysis, Inspection]
hierarchy:
  levels: [Mission, Spacecraft, Payload]
  level_prefixes:
    "MSN-": Mission
    "SC-": Spacecraft
    "PLD-": Payload
  conservation_laws:
    power: additive
    temperature: worst_case_min
    mass: additive
metrics:
  - metric_id: temperature
    dimension: temperature
    sysml_value_type: ThermodynamicTemperatureValue
    part_attribute: survivalTemp
    default_unit: degC
  - metric_id: power
    dimension: power
    sysml_value_type: PowerValue
    part_attribute: powerDraw
    default_unit: W
""",
        encoding="utf-8",
    )

    (sc_dir / "grammar_slots.yaml").write_text(
        """default_category: payload_thermal_power
slots:
  - slot_id: spacecraft_elem
    label: Spacecraft Element
    universal_role: actor_subject
    cue_patterns: ['\\bthe\\s+[A-Za-z0-9_-]+\\s+shall\\b']
  - slot_id: mission_phase
    label: Mission Phase
    universal_role: scope_mode
    cue_patterns: ['\\bduring\\s+([A-Za-z0-9_-]+)']
  - slot_id: capability_clause
    label: Capability Clause
    universal_role: action_capability
    cue_patterns: ['\\bshall\\s+(.+?)\\.']
  - slot_id: survival_bound
    label: Cryogenic / Power Bound
    universal_role: measurable_bound
    cue_patterns: ['(?:<=|>=)\\s*[-+]?\\d+(?:\\.\\d+)?\\s*(?:degC|K|W)\\b']
categories:
  - category_id: payload_thermal_power
    label: Payload Thermal & Power Specification
    required_slots: [spacecraft_elem, mission_phase, capability_clause, survival_bound]
    requires_state: true
    requires_measurable_bound: true
""",
        encoding="utf-8",
    )

    (sc_dir / "ontology_profile.yaml").write_text(
        """projection_mode: metadata_tags
library_packages: [AvionicsLibrary, TraceabilityLibrary, ConceptProfileLibrary, SpacecraftLibrary]
default_internal_part_type: SpacecraftBusUnit
default_external_type: ExternalActor
default_soi_type: SystemOfInterest
default_port_supertype: ARINC664Port
default_item_supertype: ARINC664Frame
concept_tags:
  system_of_interest: SpacecraftSoITag
  internal_part: PayloadUnitTag
  constraint_budget: CryoPowerBudgetTag
""",
        encoding="utf-8",
    )

    (sc_dir / "libraries" / "SpacecraftLibrary.sysml").write_text(
        """package SpacecraftLibrary {
    private import ScalarValues::*;
    public import ISQ::*;
    private import AvionicsLibrary::*;
    metadata def SpacecraftSoITag;
    metadata def PayloadUnitTag;
    metadata def CryoPowerBudgetTag;
    part def SpacecraftBusUnit :> LRU {
        attribute survivalTemp : ThermodynamicTemperatureValue;
    }
}
""",
        encoding="utf-8",
    )

    (sc_dir / "glossary.yaml").write_text(
        """entities:
  - canonical_id: LunarOrbiter
    library_type: SystemOfInterest
    role: soi
    aliases: [Orbiter]
  - canonical_id: CryoSpectrometer
    library_type: SpacecraftBusUnit
    role: internal
    aliases: [Spectrometer]
  - canonical_id: StarTracker
    library_type: SpacecraftBusUnit
    role: internal
    aliases: [Tracker]
""",
        encoding="utf-8",
    )
    (sc_dir / "examples.yaml").write_text("examples: []\n", encoding="utf-8")

    # Author Spacecraft domain ADT rules (adding SpacecraftBusUnit & ThermalVacuumTest)
    ssp = PackRegistry.load("structured_slot_profile")
    for rf in sorted((ssp.root_path / "rules").glob("*.yaml")):
        rule_txt = rf.read_text(encoding="utf-8")
        if rf.name == "01_entities.yaml":
            rule_txt = rule_txt.replace('"NMS"', '"NMS", "SpacecraftBusUnit"')
        elif rf.name == "04_constraints.yaml":
            rule_txt = rule_txt.replace('"Demonstration"', '"Demonstration", "ThermalVacuumTest"')
        (sc_dir / "rules" / rf.name).write_text(rule_txt, encoding="utf-8")

    sc_pack = PackRegistry.load("spacecraft_thermal_power", packs_root=packs_root)
    row = RequirementRow(
        req_id="PLD-THM-001",
        text="During EclipsePhase, the CryoSpectrometer shall survive cryogenic exposure <= -120 degC and draw <= 45 W.",
        dal="Mission-Class-A",
        verification_method="ThermalVacuumTest",
        owner="Thermal_Payloads",
        category="payload_thermal_power",
        spec_level="Payload",
    )
    passed, quar = screen_batch([row], pack=sc_pack, slot_profile="strict")
    assert len(passed) == 1 and quar == []

    bundle = IntentBundle(
        req_id="PLD-THM-001",
        raw_text=row.text,
        dal="Mission-Class-A",
        verification_method="Test",
        owner="Thermal_Payloads",
        source_text_hash=compute_requirement_hash(row.text),
        claims=(
            EntityClaim(name="LunarOrbiter", role="soi", library_type="SystemOfInterest"),
            EntityClaim(name="CryoSpectrometer", role="internal", library_type="SpacecraftBusUnit", power_draw_w=18.0),
            EntityClaim(name="StarTracker", role="internal", library_type="SpacecraftBusUnit", power_draw_w=12.0),
            SlotBundleClaim(
                category="payload_thermal_power",
                spec_level="Payload",
                rationale_note="Lunar eclipse survival & bus power allocation.",
                slots=(
                    SlotAssignment(slot_id="spacecraft_elem", value="CryoSpectrometer"),
                    SlotAssignment(slot_id="mission_phase", value="EclipsePhase"),
                    SlotAssignment(slot_id="capability_clause", value="survive cryogenic eclipse"),
                    SlotAssignment(slot_id="survival_bound", value="<= -120 degC"),
                ),
                entity_metrics=(
                    EntityMetricAssignment(
                        entity="CryoSpectrometer",
                        metric="temperature",
                        value=-135.0,
                        unit="degC",
                    ),
                ),
            ),
            ConstraintClaim(
                name="cryoSurvivalTempBudget",
                metric="temperature",
                operator="<=",
                limit_value=-120.0,
                limit_unit="degC",
                path_entities=("CryoSpectrometer",),
            ),
            ConstraintClaim(
                name="payloadBusPowerBudget",
                metric="power",
                operator="<=",
                limit_value=45.0,
                limit_unit="W",
                path_entities=("CryoSpectrometer", "StarTracker"),
            ),
            VerificationClaim(verification_name="VerifyPldThm001", method="ThermalVacuumTest", dal="Mission-Class-A"),
        ),
    )

    signed = SignedBaseline.seal(
        package_name="LunarOrbiterThermalModel",
        soi_name="LunarOrbiter",
        req_version="1.0.0",
        bundles=(bundle,),
        reviewer_id="space_se",
        rationale="3rd-domain qualification proof",
        timestamp="2026-12-15T01:15:00Z",
        pack_id=sc_pack.pack_id,
        pack_sha256=sc_pack.pack_sha256,
    )
    asm = assemble_signed_baseline(signed, pack=sc_pack, strict_adt=True)
    assert asm.unmapped_patterns == []
    sysml_txt, _ = emit_and_hash(asm.graph, pack=sc_pack)
    assert "@PayloadUnitTag;" in sysml_txt
    assert "survivalTemp = -135 [degC]" in sysml_txt

    out_f = write_canonical_utf8_lf(tmp_path / "lunar_orbiter.sysml", sysml_txt)
    rep = validate_model_file(out_f, profile="strict", pack=sc_pack)
    assert rep.passed, f"3rd-domain pack validation failed: {rep.findings}"
    assert len(rep.rule_summaries) == 14


def test_vr2_10x_greenfield_and_merge_determinism_and_legacy_pilot_sha256_invariance(tmp_path: Path) -> None:
    import hashlib

    from core.assembler import assemble_signed_baseline
    from core.baseline_merger import merge_baseline_with_delta
    from core.emitter import emit_and_hash
    from core.schemas import SignedBaseline

    repo_root = Path(__file__).resolve().parent.parent

    # 1. Exact golden SHA-256 preservation on Pilot 1 & Pilot 2 (`MH-SYS-02`)
    for signed_rel, bundled_rel in (
        ("tests/inputs/pilot1_signed.json", "outputs/pilot1_bundled.sysml"),
        ("tests/inputs/pilot2_signed.json", "outputs/pilot2_bundled.sysml"),
    ):
        bl = SignedBaseline.model_validate_json((repo_root / signed_rel).read_text(encoding="utf-8"))
        bl.verify_signature()
        expected_disk_sha = hashlib.sha256((repo_root / bundled_rel).read_bytes()).hexdigest()
        hashes = {
            emit_and_hash(assemble_signed_baseline(bl).graph, bundle_libraries=True)[1]
            for _ in range(10)
        }
        assert hashes == {expected_disk_sha}

    # 2. 10/10 bit-for-bit SHA-256 determinism on `--baseline` incremental merge (`MH-SYS-06`)
    p2_bl = SignedBaseline.model_validate_json(
        (repo_root / "tests" / "inputs" / "pilot2_signed.json").read_text(encoding="utf-8")
    )
    delta = SignedBaseline.seal(
        package_name=p2_bl.package_name,
        soi_name=p2_bl.soi_name,
        bundles=(p2_bl.bundles[0],),
        req_version="2.1-det",
        reviewer_id="se_det",
        rationale="10x merge determinism check",
        timestamp="2026-12-15T01:20:00Z",
    )
    p2_base = repo_root / "outputs" / "pilot2_bundled.sysml"
    merge_hashes = {
        emit_and_hash(merge_baseline_with_delta(p2_base, delta).graph)[1]
        for _ in range(10)
    }
    assert len(merge_hashes) == 1


def test_vr2_zero_new_dependencies_no_lgpl_imports_no_proprietary_literals_and_git_hygiene() -> None:
    import subprocess
    import tomllib

    repo_root = Path(__file__).resolve().parent.parent

    # 1. Zero added 3rd-party dependencies in pyproject.toml
    pyproj = tomllib.loads((repo_root / "pyproject.toml").read_text(encoding="utf-8"))
    allowed_core = {
        "sysml",
        "zen-engine",
        "pydantic",
        "pyyaml",
        "openai",
        "python-dotenv",
        "openpyxl",
        "rank-bm25",
    }
    actual_core = {
        dep.split(">=")[0].split("==")[0].strip()
        for dep in pyproj["project"]["dependencies"]
    }
    assert actual_core == allowed_core

    # 2. Zero LGPL `edge-tts` / `edge_tts` imports and zero proprietary strings in product directories
    product_paths = [
        *(repo_root / "core").rglob("*.py"),
        *(repo_root / "pipeline").rglob("*.py"),
        *(repo_root / "validation").rglob("*.py"),
        *(repo_root / "service").rglob("*.py"),
        *(repo_root / "ui").rglob("*.py"),
        *(repo_root / "packs").rglob("*"),
        repo_root / "cli.py",
    ]
    # Dynamically construct forbidden probes without embedding proprietary literals verbatim
    forbidden_probes = [
        "edge" + "_tts",
        "edge" + "-tts",
        "298" + "-10164",
        "BAC" + " 5000",
        "@boe" + "ing.com",
    ]
    for fp in product_paths:
        if not fp.is_file() or "__pycache__" in fp.parts:
            continue
        txt = fp.read_text(encoding="utf-8", errors="ignore")
        for probe in forbidden_probes:
            assert probe.lower() not in txt.lower(), f"Forbidden token {probe!r} found in {fp}"

    # 3. Verify `_local_session_vault/` and `.cache/` are strictly git-ignored
    git_res = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=str(repo_root),
        capture_output=True,
        text=True,
        check=True,
    )
    for line in git_res.stdout.splitlines():
        assert "_local_session_vault" not in line
        assert ".cache" not in line


# ===========================================================================
# V-R1 — OPERATIONAL CONOPS VALIDATION GATE (PILOT 3, CLI & SE VEE WORKBENCH)
# ===========================================================================


def test_vr1_pilot3_8_lru_lifecycle_all_3_projections_day2_blast_radius_and_cli(tmp_path: Path) -> None:
    import hashlib
    import json
    import subprocess
    import sys

    from core.schemas import SignedBaseline

    repo_root = Path(__file__).resolve().parent.parent
    p3_csv = repo_root / "tests" / "inputs" / "pilot3_ccs_reqs.csv"
    p3_signed_path = repo_root / "tests" / "inputs" / "pilot3_ccs_signed.json"

    # 1. CLI `mh screen` on Pilot 3 under strict slot profile (`9/9 PASS`)
    scr_proc = subprocess.run(
        [
            sys.executable,
            str(repo_root / "cli.py"),
            "screen",
            str(p3_csv),
            "--pack",
            "structured_slot_profile",
            "--slot-profile",
            "strict",
            "--format",
            "json",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert scr_proc.returncode == 0, scr_proc.stderr
    scr_json = json.loads(scr_proc.stdout)
    assert scr_json["passed_count"] == 9 and scr_json["quarantined_count"] == 0

    # 2. CLI `mh compile` across all 3 projections (`vanilla`, `metadata_tags`, `semantic_dsl`) + owner sharding + reports
    compiled_bundled_path: Path | None = None
    for proj in ("vanilla", "metadata_tags", "semantic_dsl"):
        out_dir = tmp_path / f"p3_{proj}"
        comp_proc = subprocess.run(
            [
                sys.executable,
                str(repo_root / "cli.py"),
                "compile",
                str(p3_signed_path),
                "--out",
                str(out_dir),
                "--pack",
                "structured_slot_profile",
                "--projection",
                proj,
                "--partition-by",
                "owner",
                "--bundle",
                "--reqs",
                str(p3_csv),
                "--reports",
                "--format",
                "json",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        assert comp_proc.returncode == 0, f"{proj} CLI compile failed:\n{comp_proc.stderr}\n{comp_proc.stdout}"
        cjs = json.loads(comp_proc.stdout)
        assert cjs["validation_passed"] is True
        assert cjs["error_count"] == 0
        assert cjs["cameo_bundle_element_estimate"] < 360
        assert len(cjs["partition_files"]) >= 5
        assert Path(cjs["excel_report"]).is_file()
        assert Path(cjs["html_report"]).is_file()
        if proj == "metadata_tags":
            compiled_bundled_path = Path(cjs["emitted_sysml"])

    assert compiled_bundled_path is not None
    # Verify all 8 canonical LRU archetypes exist in the validated Pilot 3 AST
    expected_8_lrus = {"ProfileCCR", "ProfileGPM", "ProfileACS", "ProfileARS", "ProfileRDC", "GDU", "FCM", "NMS"}
    with load_sysml_model(compiled_bundled_path, include_workspace_libraries=False) as p3_loaded:
        assert len(p3_loaded.requirements) == 9
        present_supertypes = {
            st
            for pt in p3_loaded.parts
            for st in (*pt.direct_supertypes, *pt.supertype_names)
        }
        assert expected_8_lrus.issubset(present_supertypes)

    # 3. Day-2 `--baseline` CLI incremental merge idempotency + `mh check --blast-radius`
    p3_bl = SignedBaseline.model_validate_json(p3_signed_path.read_text(encoding="utf-8"))
    delta_bl = SignedBaseline.seal(
        package_name=p3_bl.package_name,
        soi_name=p3_bl.soi_name,
        bundles=(p3_bl.bundles[-2],),  # L3-CCS-008 environmental requirement
        req_version="2.1.1-day2",
        reviewer_id="day2_ccb",
        rationale="Day-2 cold-soak re-baseline",
        timestamp="2026-12-15T02:00:00Z",
        pack_id=p3_bl.pack_id,
        pack_sha256=p3_bl.pack_sha256,
    )
    delta_json = tmp_path / "p3_day2_delta.json"
    delta_json.write_text(delta_bl.model_dump_json(indent=2), encoding="utf-8")

    m1_dir = tmp_path / "day2_m1"
    subprocess.run(
        [
            sys.executable,
            str(repo_root / "cli.py"),
            "compile",
            str(delta_json),
            "--baseline",
            str(compiled_bundled_path),
            "--out",
            str(m1_dir),
            "--format",
            "json",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    m1_sysml = m1_dir / "Pilot3_ModularAvionics_CCS.sysml"
    m2_dir = tmp_path / "day2_m2"
    subprocess.run(
        [
            sys.executable,
            str(repo_root / "cli.py"),
            "compile",
            str(delta_json),
            "--baseline",
            str(m1_sysml),
            "--out",
            str(m2_dir),
            "--format",
            "json",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    m2_sysml = m2_dir / "Pilot3_ModularAvionics_CCS.sysml"
    assert hashlib.sha256(m1_sysml.read_bytes()).hexdigest() == hashlib.sha256(m2_sysml.read_bytes()).hexdigest()

    # Run `mh check --blast-radius L2-CCS-005`
    chk_proc = subprocess.run(
        [
            sys.executable,
            str(repo_root / "cli.py"),
            "check",
            str(m1_sysml),
            "--profile",
            "strict",
            "--pack",
            "structured_slot_profile",
            "--blast-radius",
            "L2-CCS-005",
            "--format",
            "json",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert chk_proc.returncode == 0, chk_proc.stderr
    chk_json = json.loads(chk_proc.stdout)
    br = chk_json["blast_radius"]
    assert "L3-CCS-006" in br["impacted_requirements"]
    assert "L3-CCS-007" in br["impacted_requirements"]
    assert len(br["verification_cases_to_rerun"]) >= 3

    # 4. Day-2 Suspect Link detection (`MH-12`) + Blast Radius when requirement text drifts
    drifted_csv = tmp_path / "p3_day2_drifted.csv"
    drifted_csv.write_text(
        p3_csv.read_text(encoding="utf-8").replace("transport latency <= 145 ms.", "transport latency <= 110 ms."),
        encoding="utf-8",
    )
    susp_proc = subprocess.run(
        [
            sys.executable,
            str(repo_root / "cli.py"),
            "check",
            str(compiled_bundled_path),
            "--profile",
            "strict",
            "--pack",
            "structured_slot_profile",
            "--reqs",
            str(drifted_csv),
            "--blast-radius",
            "L2-CCS-005",
            "--format",
            "json",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert susp_proc.returncode == 1  # Strict MH-12 Suspect Link fails gate as designed
    susp_json = json.loads(susp_proc.stdout)
    assert any(
        f["rule_id"] == "MH-12" and f.get("details", {}).get("suspect") is True
        for f in susp_json["findings"]
    )
    assert len(susp_json["blast_radius"]["verification_cases_to_rerun"]) >= 3

    # 5. Live `mh serve` CLI subprocess round-trip (`MH-SYS-11`)
    import socket
    import time
    import urllib.request

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        free_port = sock.getsockname()[1]

    serve_proc = subprocess.Popen(
        [
            sys.executable,
            str(repo_root / "cli.py"),
            "serve",
            "--host",
            "127.0.0.1",
            "--port",
            str(free_port),
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        health_ok = False
        for _ in range(25):
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{free_port}/api/v1/health", timeout=2) as resp:
                    if resp.status == 200 and json.loads(resp.read().decode("utf-8")).get("ok") is True:
                        health_ok = True
                        break
            except Exception:
                time.sleep(0.2)
        assert health_ok, "Live `mh serve` subprocess did not become healthy in time"
    finally:
        serve_proc.terminate()
        serve_proc.wait(timeout=10)


def test_vr1_se_vee_streamlit_workbench_apptest_pilot3_inline_quarantine_and_line_budget() -> None:
    from streamlit.testing.v1 import AppTest

    from pipeline.quality_gate import load_requirements_file, screen_batch
    from ui.view_helpers import build_editable_quarantine_rows, merge_inline_quarantine_edits

    repo_root = Path(__file__).resolve().parent.parent
    app_file = repo_root / "ui" / "app.py"

    # 1. Enforce modular < 750-line budget on `ui/app.py` (`SA-7`)
    line_count = len(app_file.read_text(encoding="utf-8").splitlines())
    assert line_count < 750, f"ui/app.py line count {line_count} exceeds 750-line modularity budget"

    # 2. Verify inline Clarification Hold / Quarantine resolution workflow (`SE-5`)
    mixed_rows = load_requirements_file(repo_root / "tests" / "inputs" / "demo_mixed_reqs.csv")
    _, quar = screen_batch(mixed_rows)
    assert len(quar) == 2
    editable_q = build_editable_quarantine_rows(quar)
    for eq in editable_q:
        eq["Assurance (DAL)"] = "DAL-B"
        eq["V&V Method"] = "Test"
        eq["Owner"] = "Avionics_SE"
        eq["Requirement Text"] = "The FMC shall transmit FailureAlert to CAS within 150 ms."
    repaired_rows = merge_inline_quarantine_edits(mixed_rows, editable_q)
    re_passed, re_quar = screen_batch(repaired_rows)
    assert len(re_quar) == 0 and len(re_passed) == len(mixed_rows)

    # 3. Headless Streamlit AppTest across SE Vee tabs with Pilot 3 8-LRU Multi-Category Baseline (`MH-SYS-12`)
    at = AppTest.from_file(str(app_file), default_timeout=60)
    at.run()
    assert not at.exception, f"Initial SE Vee Workbench render raised: {at.exception}"
    assert len(at.tabs) == 4
    assert any("Quarantine Queue" in err.value for err in at.error)

    at.button(key="btn_quick_p3").click().run()
    assert not at.exception, f"Load Pilot 3 raised: {at.exception}"
    assert at.session_state["active_pack_id"] == "structured_slot_profile"

    at.button(key="btn_lock_sha256").click().run()
    assert not at.exception
    at.button(key="btn_compile_sysml").click().run()
    assert not at.exception, f"Compile Pilot 3 in UI raised: {at.exception}"
    p3_rep = at.session_state["last_audit_report"]
    assert p3_rep.passed is True
    assert len(p3_rep.rule_summaries) == 14
    assert len(at.session_state["compiled_libraries_zip"]) > 500

    at.button(key="btn_det_check").click().run()
    assert not at.exception
    det_hashes = at.session_state["determinism_hashes"]
    assert len(det_hashes) == 5 and len(set(det_hashes)) == 1



package AvionicsLibrary {
    doc /* Reusable aerospace and Integrated Modular Avionics (IMA / ARINC 664 Part 7) base library for ModelHarness v2. */

    private import ScalarValues::*;
    private import MeasurementReferences::*;
    private import SIPrefixes::*;
    public import SI::*;
    public import ISQ::*;

    /* Standard SI prefixed units omitted from OMG SI.sysml */
    attribute <ms> millisecond : DurationUnit {
        :>> unitConversion : ConversionByPrefix {
            :>> prefix = milli;
            :>> referenceUnit = s;
        }
    }

    attribute <us> microsecond : DurationUnit {
        :>> unitConversion : ConversionByPrefix {
            :>> prefix = micro;
            :>> referenceUnit = s;
        }
    }

    attribute <mW> milliwatt : PowerUnit {
        :>> unitConversion : ConversionByPrefix {
            :>> prefix = milli;
            :>> referenceUnit = W;
        }
    }

    /* System Boundary Base Definitions */
    part def SystemOfInterest {
        doc /* Root System-of-Interest (SoI) boundary container. */
    }

    part def ExternalActor {
        doc /* External actor outside the System-of-Interest boundary. */
    }

    /* Avionics & IMA Hardware Base Definitions */
    part def LRU {
        doc /* Line Replaceable Unit with quantitative timing, mass, and power attributes. */
        attribute processingLatency : DurationValue;
        attribute mass : MassValue;
        attribute powerDraw : PowerValue;
    }

    part def CCR :> LRU {
        doc /* Common Computing Resource cabinet hosting IMA modules and network fabric. */
    }

    part def GPM :> LRU {
        doc /* General Processing Module executing hosted avionics functions. */
    }

    part def ACS :> LRU {
        doc /* Avionics Core Switch (ARINC 664 Part 7 / AFDX core network switch). */
        attribute switchId : String;
        attribute ChannelA : Boolean;
        attribute ChannelB : Boolean;
    }

    part def ARS :> LRU {
        doc /* Avionics Remote Switch (ARINC 664 Part 7 / AFDX remote network switch). */
        attribute switchId : String;
        attribute ChannelA : Boolean;
        attribute ChannelB : Boolean;
    }

    part def RDC :> LRU {
        doc /* Remote Data Concentrator interfacing external sensors to the IMA fabric. */
    }

    /* ARINC 664 Part 7 Communication Definitions */
    item def ARINC664Frame {
        doc /* Base deterministic ARINC 664 Part 7 message payload. */
        attribute virtualLinkId : Integer;
        attribute dal : String;
    }

    port def ARINC664Port {
        doc /* Base ARINC 664 Part 7 network port definition carrying channel attributes. */
        attribute ChannelA : Boolean;
        attribute ChannelB : Boolean;
        attribute virtualLinkId : Integer;
    }

    connection def VirtualLink {
        doc /* ARINC 664 Part 7 Virtual Link with DAL and dual-channel switch routing metadata. */
        attribute virtualLinkId : Integer;
        attribute dal : String;
        attribute ChannelA : Boolean;
        attribute ChannelB : Boolean;
        attribute switchA : String;
        attribute switchB : String;
        attribute transportLatency : DurationValue;
    }
}

package TraceabilityLibrary {
    doc /* Governed traceability, provenance, verification, and assurance metadata definitions for ModelHarness v2. */

    private import ScalarValues::*;

    metadata def Provenance {
        doc /* Mandatory governance provenance metadata attached to traced requirements and baseline elements. */
        attribute req_id : String;
        attribute req_version : String;
        attribute source_text_hash : String;
        attribute rule_id : String;
        attribute approver_id : String;
        attribute approval_timestamp : String;
        attribute rationale : String;
    }

    metadata def VerificationSpec {
        doc /* V-Model verification specification binding IADT method and Design Assurance Level (DAL). */
        attribute method : String;
        attribute dal : String;
    }

    metadata def FlowAssurance {
        doc /* Assurance and switch-routing metadata for DAL-gated redundancy verification (MH-09). */
        attribute dal : String;
        attribute ChannelA : Boolean;
        attribute ChannelB : Boolean;
        attribute switchA : String;
        attribute switchB : String;
    }

    metadata def TracedTo {
        doc /* Explicit AST traceability metadata linking flows, constraints, and allocations to requirements. */
        attribute req_id : String;
        attribute flow_id : String;
    }
}

package ConceptProfileLibrary {
    doc /* Open MBSE Concept Ontology, Extended Engineering Units, Multi-Edge Connections, and SemanticMetadata DSL Library. */

    private import Base::Anything;
    private import ScalarValues::*;
    public import Quantities::*;
    private import MeasurementReferences::*;
    private import SIPrefixes::*;
    public import SI::*;
    public import ISQ::*;
    private import Metaobjects::SemanticMetadata;
    public import AvionicsLibrary::*;

    /* Extended ASCII-safe engineering units for thermal, ratio, data-rate, frequency, and mass */
    attribute <degC> degreeCelsius : ThermodynamicTemperatureUnit;
    attribute <pct> percent : DimensionOneUnit;
    attribute <bps> bitPerSecond : BinaryDigitRateUnit;
    attribute <kbps> kilobitPerSecond : BinaryDigitRateUnit;
    attribute <Mbps> megabitPerSecond : BinaryDigitRateUnit;
    attribute <Gbps> gigabitPerSecond : BinaryDigitRateUnit;
    attribute <MBps> megabytePerSecond : TransferRateUnit;
    attribute <kHz> kilohertz : FrequencyUnit;
    attribute <MHz> megahertz : FrequencyUnit;
    attribute <GHz> gigahertz : FrequencyUnit;
    attribute <lb> poundMass : MassUnit;

    /* Extended Modular Avionics Hardware Hierarchy (8 Canonical LRU Archetypes) */
    part def ProfileLRU :> LRU {
        doc /* Extended LRU supporting thermal, availability, and throughput rollups. */
        attribute minOperatingTemp : ThermodynamicTemperatureValue;
        attribute availabilityRating : ScalarQuantityValue;
        attribute throughputRate : TransferRateValue;
    }

    part def ProfileCCR :> CCR, ProfileLRU {
        doc /* Extended Common Computing Resource cabinet with environmental & RAMS attributes. */
    }

    part def ProfileGPM :> GPM, ProfileLRU {
        doc /* Extended General Processing Module with environmental & RAMS attributes. */
    }

    part def ProfileACS :> ACS, ProfileLRU {
        doc /* Extended Avionics Core Switch with environmental & RAMS attributes. */
    }

    part def ProfileARS :> ARS, ProfileLRU {
        doc /* Extended Avionics Remote Switch with environmental & RAMS attributes. */
    }

    part def ProfileRDC :> RDC, ProfileLRU {
        doc /* Extended Remote Data Concentrator with environmental & RAMS attributes. */
    }

    part def GDU :> ProfileLRU {
        doc /* Graphics Display Unit presenting primary flight and crew alerting symbology. */
    }

    part def FCM :> ProfileLRU {
        doc /* Flight Control Module computing closed-loop guidance and surface commands. */
    }

    part def NMS :> ProfileLRU {
        doc /* Network & Maintenance Server recording health diagnostics and fault logs. */
    }

    /* Multi-Edge Traceability & Refinement Connections + Semantic Keywords (#refine, #trace) */
    connection def RefinementLink {
        doc /* Connects a requirement to a quantitative constraint or qualitative specification refining it. */
        end source : Anything;
        end target : Anything;
    }
    connection baseRefinementLinks : RefinementLink [*] nonunique;

    metadata def <refine> RefinementMetadata :> SemanticMetadata {
        :>> baseType = baseRefinementLinks meta SysML::ConnectionUsage;
    }

    connection def TraceLink {
        doc /* Connects a child specification or architectural element to an upstream specification tier. */
        end source : Anything;
        end target : Anything;
    }
    connection baseTraceLinks : TraceLink [*] nonunique;

    metadata def <trace> TraceMetadata :> SemanticMetadata {
        :>> baseType = baseTraceLinks meta SysML::ConnectionUsage;
    }

    /* Structured Requirement Anatomy & Rationale Metadata */
    metadata def Rationale {
        attribute text : String;
    }

    metadata def RequirementMeta {
        attribute category : String;
        attribute spec_level : String;
        attribute doc_section : String;
        attribute populated_slots : String;
    }

    /* Pluggable Profile Stereotype Metadata Definitions (`metadata_tags` mode) */
    metadata def SystemContextNode;
    metadata def ResourceArtifact;
    metadata def ExternalInterfaceNode;
    metadata def SystemFunction;
    metadata def OperationalMode;
    metadata def InterfaceEndpoint;
    metadata def SignalExchange;
    metadata def PerformanceMeasure;
    metadata def VerificationArtifact;

    /* Base Typed Usages & OMG SemanticMetadata Definitions (`semantic_dsl` mode) */
    part baseResourceArtifacts : ProfileLRU [*] nonunique;
    metadata def <resourceArtifact> ResourceArtifactSemantic :> SemanticMetadata {
        :>> baseType = baseResourceArtifacts meta SysML::PartUsage;
    }

    action baseSystemFunctions [*] nonunique;
    metadata def <systemFunction> SystemFunctionSemantic :> SemanticMetadata {
        :>> baseType = baseSystemFunctions meta SysML::ActionUsage;
    }

    state baseOperationalModes [*] nonunique;
    metadata def <operationalMode> OperationalModeSemantic :> SemanticMetadata {
        :>> baseType = baseOperationalModes meta SysML::StateUsage;
    }

    item baseSignalExchanges [*] nonunique;
    metadata def <signalExchange> SignalExchangeSemantic :> SemanticMetadata {
        :>> baseType = baseSignalExchanges meta SysML::ItemDefinition;
    }

    constraint basePerformanceMeasures [*] nonunique;
    metadata def <performanceMeasure> PerformanceMeasureSemantic :> SemanticMetadata {
        :>> baseType = basePerformanceMeasures meta SysML::AssertConstraintUsage;
    }
}

package Pilot3_ModularAvionics_CCS {
    doc /* Deterministically compiled by ModelHarness v2 (SoI: CommonCoreSystem, Approver: chief_mbse_architect). */

    private import ScalarValues::*;
    private import Quantities::*;
    private import RequirementDerivation::*;
    private import AvionicsLibrary::*;
    private import TraceabilityLibrary::*;
    private import ConceptProfileLibrary::*;

    package Requirements {
        requirement def CommonCoreSystemDistributeFlightCriticalReqDef {
            doc /* While operating in FlightMode the CommonCoreSystem shall distribute flight-critical air data and alerting telemetry across the switched avionics network with end-to-end latency <= 150 ms. */
        }
        requirement def CommonCoreSystemDispatchAvailabilityReqDef {
            doc /* While operating in FlightMode the CommonCoreSystem shall maintain flight-critical dispatch availability >= 99.5 pct. */
        }
        requirement def CcrCabinetHouseGpmFlightReqDef {
            doc /* The CCR_Cabinet shall house GPM_Flight and weigh <= 28 kg with total cabinet power draw <= 180 W. */
        }
        requirement def RdcAirDataAcquireAirDataSampleReqDef {
            doc /* While operating in FlightMode, when AirDataSensor outputs an AirDataSample through the AirDataSensorPort port, the RDC_AirData shall acquire the AirDataSample within 20 ms. */
        }
        requirement def RdcAirDataPublishAirDataFrameReqDef {
            doc /* While operating in FlightMode the RDC_AirData shall publish AirDataFrame to GPM_Flight over dual-redundant ChannelA via ACS_A and ChannelB via ACS_B with transport latency <= 145 ms. */
        }
        requirement def GpmFlightTransmitGuidanceCommandReqDef {
            doc /* While operating in FlightMode, when GPM_Flight receives AirDataFrame through the AirDataFramePort port, the GPM_Flight shall transmit GuidanceCommand to FCM_Primary over dual-redundant ChannelA via ACS_A and ChannelB via ARS_Fwd within 70 ms. */
        }
        requirement def GpmFlightTransmitCrewAlertSymbologyReqDef {
            doc /* While operating in FlightMode, when GPM_Flight detects an AirDataFault through the FaultMonitorPort port, the GPM_Flight shall transmit CrewAlertSymbology to GDU_Primary over dual-redundant ChannelA via ACS_A and ChannelB via ACS_B within 75 ms. */
        }
        requirement def RdcAirDataAmbientTemperature55ReqDef {
            doc /* While operating in ColdSoakMode the RDC_AirData shall operate at ambient temperature <= -55 degC for at least 2 h. */
        }
        requirement def GpmFlightPublishDiagnosticHealthLogReqDef {
            doc /* While operating in FlightMode the GPM_Flight shall publish DiagnosticHealthLog to NMS_Server via ACS_A with logging latency <= 500 ms. */
        }

        requirement <'L1-CCS-001'> commonCoreSystemDistributeFlightCriticalReq : CommonCoreSystemDistributeFlightCriticalReqDef {
            @Provenance {
                req_id = "L1-CCS-001";
                req_version = "2.1.0";
                source_text_hash = "25000ed63c16d824277debf1a49a47ae2475be7b88b5e78ee26a5e11b48cb1bd";
                rule_id = "SSP-REQ-001";
                approver_id = "chief_mbse_architect";
                approval_timestamp = "2026-12-15T01:30:00Z";
                rationale = "Approved Pilot 3 8-LRU Multi-Category Common Core System SFR/PDR baseline.";
            }
            @Rationale {
                text = "Top-level black-box SoI deterministic network latency envelope.";
            }
            @RequirementMeta {
                category = "functional_performance";
                spec_level = "Level1_System";
                doc_section = "";
                populated_slots = "functional_action,operational_state,performance_target,subject_actor";
            }
        }
        requirement <'L1-CCS-002'> commonCoreSystemDispatchAvailabilityReq : CommonCoreSystemDispatchAvailabilityReqDef {
            @Provenance {
                req_id = "L1-CCS-002";
                req_version = "2.1.0";
                source_text_hash = "288c6d29aafe573e5fa98efcb4d8227481c30972f5cae316517e75b75709ee30";
                rule_id = "SSP-CON-004";
                approver_id = "chief_mbse_architect";
                approval_timestamp = "2026-12-15T01:30:00Z";
                rationale = "Approved Pilot 3 8-LRU Multi-Category Common Core System SFR/PDR baseline.";
            }
            @Rationale {
                text = "Fleet dispatch reliability target across redundant flight-critical avionics.";
            }
            @RequirementMeta {
                category = "suitability";
                spec_level = "Level1_System";
                doc_section = "";
                populated_slots = "operational_state,performance_target,subject_actor,suitability_characteristic";
            }
        }
        requirement <'L2-CCS-003'> ccrCabinetHouseGpmFlightReq : CcrCabinetHouseGpmFlightReqDef {
            @Provenance {
                req_id = "L2-CCS-003";
                req_version = "2.1.0";
                source_text_hash = "b6c42a4e0bdc39c1def78209b73a3fd231dd46df5636cbcfe70459d144dbf6b2";
                rule_id = "SSP-CON-003";
                approver_id = "chief_mbse_architect";
                approval_timestamp = "2026-12-15T01:30:00Z";
                rationale = "Approved Pilot 3 8-LRU Multi-Category Common Core System SFR/PDR baseline.";
            }
            @Rationale {
                text = "Cabinet physical hosting mass and thermal dissipation envelope.";
            }
            @RequirementMeta {
                category = "design";
                spec_level = "Level2_PrimeItem";
                doc_section = "";
                populated_slots = "design_characteristic,performance_target,subject_actor";
            }
        }
        requirement <'L2-CCS-004'> rdcAirDataAcquireAirDataSampleReq : RdcAirDataAcquireAirDataSampleReqDef {
            @Provenance {
                req_id = "L2-CCS-004";
                req_version = "2.1.0";
                source_text_hash = "9d4670e6f619c37d80d63d340e51df9d3143a46e659c6ee205b9c00eb64ca480";
                rule_id = "SSP-CON-001";
                approver_id = "chief_mbse_architect";
                approval_timestamp = "2026-12-15T01:30:00Z";
                rationale = "Approved Pilot 3 8-LRU Multi-Category Common Core System SFR/PDR baseline.";
            }
            @Rationale {
                text = "Complete boundary event-trigger triad for external pitot-static acquisition.";
            }
            @RequirementMeta {
                category = "functional_performance";
                spec_level = "Level2_PrimeItem";
                doc_section = "";
                populated_slots = "event_trigger,functional_action,input_interface,operational_state,performance_target,response_timing,subject_actor";
            }
        }
        requirement <'L2-CCS-005'> rdcAirDataPublishAirDataFrameReq : RdcAirDataPublishAirDataFrameReqDef {
            @Provenance {
                req_id = "L2-CCS-005";
                req_version = "2.1.0";
                source_text_hash = "98504bff5b34dc1f9df3d20cd4adf9f53a7cc2097442a6cf411e4c9d412dd87e";
                rule_id = "SSP-CON-001";
                approver_id = "chief_mbse_architect";
                approval_timestamp = "2026-12-15T01:30:00Z";
                rationale = "Approved Pilot 3 8-LRU Multi-Category Common Core System SFR/PDR baseline.";
            }
            @Rationale {
                text = "Switch-disjoint dual-channel air-data virtual link transport and downstream distribution envelope.";
            }
            @RequirementMeta {
                category = "functional_performance";
                spec_level = "Level2_PrimeItem";
                doc_section = "";
                populated_slots = "functional_action,operational_state,output_interface,performance_target,subject_actor";
            }
        }
        requirement <'L3-CCS-006'> gpmFlightTransmitGuidanceCommandReq : GpmFlightTransmitGuidanceCommandReqDef {
            @Provenance {
                req_id = "L3-CCS-006";
                req_version = "2.1.0";
                source_text_hash = "0d672f2a4bbee73755267d16405d9d9794e02e17a479628242a1eee84ae312f6";
                rule_id = "SSP-CON-001";
                approver_id = "chief_mbse_architect";
                approval_timestamp = "2026-12-15T01:30:00Z";
                rationale = "Approved Pilot 3 8-LRU Multi-Category Common Core System SFR/PDR baseline.";
            }
            @Rationale {
                text = "Closed-loop flight control command distribution via core and forward remote switch fabric.";
            }
            @RequirementMeta {
                category = "functional_performance";
                spec_level = "Level3_Subsystem";
                doc_section = "";
                populated_slots = "event_trigger,functional_action,input_interface,operational_state,output_interface,performance_target,response_timing,subject_actor";
            }
        }
        requirement <'L3-CCS-007'> gpmFlightTransmitCrewAlertSymbologyReq : GpmFlightTransmitCrewAlertSymbologyReqDef {
            @Provenance {
                req_id = "L3-CCS-007";
                req_version = "2.1.0";
                source_text_hash = "77e0e630778bc034c85d64dc401f8e7ea65c49a01a15ce656857ae3bbf53f522";
                rule_id = "SSP-CON-001";
                approver_id = "chief_mbse_architect";
                approval_timestamp = "2026-12-15T01:30:00Z";
                rationale = "Approved Pilot 3 8-LRU Multi-Category Common Core System SFR/PDR baseline.";
            }
            @Rationale {
                text = "Primary flight deck crew alerting path to graphics display unit.";
            }
            @RequirementMeta {
                category = "functional_performance";
                spec_level = "Level3_Subsystem";
                doc_section = "";
                populated_slots = "event_trigger,functional_action,input_interface,operational_state,output_interface,performance_target,response_timing,subject_actor";
            }
        }
        requirement <'L3-CCS-008'> rdcAirDataAmbientTemperature55Req : RdcAirDataAmbientTemperature55ReqDef {
            @Provenance {
                req_id = "L3-CCS-008";
                req_version = "2.1.0";
                source_text_hash = "c61f3a3059c50ce16d490d8c0ddd3cfff0042165983b4150aa7134940eb8d814";
                rule_id = "SSP-CON-004";
                approver_id = "chief_mbse_architect";
                approval_timestamp = "2026-12-15T01:30:00Z";
                rationale = "Approved Pilot 3 8-LRU Multi-Category Common Core System SFR/PDR baseline.";
            }
            @Rationale {
                text = "Unpressurized forward bay high-altitude cold-soak survival envelope.";
            }
            @RequirementMeta {
                category = "environmental";
                spec_level = "Level3_Subsystem";
                doc_section = "";
                populated_slots = "environmental_exposure,exposure_duration,operational_state,performance_target,subject_actor";
            }
        }
        requirement <'L3-CCS-009'> gpmFlightPublishDiagnosticHealthLogReq : GpmFlightPublishDiagnosticHealthLogReqDef {
            @Provenance {
                req_id = "L3-CCS-009";
                req_version = "2.1.0";
                source_text_hash = "7d1d571c5097401ee43fbbf6b6a4428f72cbce6fefe251a9bc28f346cdce1557";
                rule_id = "SSP-CON-001";
                approver_id = "chief_mbse_architect";
                approval_timestamp = "2026-12-15T01:30:00Z";
                rationale = "Approved Pilot 3 8-LRU Multi-Category Common Core System SFR/PDR baseline.";
            }
            @Rationale {
                text = "Non-critical DAL-D maintenance logging exempt from dual-switch redundancy.";
            }
            @RequirementMeta {
                category = "functional_performance";
                spec_level = "Level3_Subsystem";
                doc_section = "";
                populated_slots = "functional_action,operational_state,output_interface,performance_target,subject_actor";
            }
        }

        #derivation connection {
            end #original ::> ccrCabinetHouseGpmFlightReq;
            end #derive ::> rdcAirDataAmbientTemperature55Req;
        }
        #derivation connection {
            end #original ::> commonCoreSystemDispatchAvailabilityReq;
            end #derive ::> gpmFlightPublishDiagnosticHealthLogReq;
        }
        #derivation connection {
            end #original ::> commonCoreSystemDistributeFlightCriticalReq;
            end #derive ::> ccrCabinetHouseGpmFlightReq;
        }
        #derivation connection {
            end #original ::> commonCoreSystemDistributeFlightCriticalReq;
            end #derive ::> rdcAirDataAcquireAirDataSampleReq;
        }
        #derivation connection {
            end #original ::> commonCoreSystemDistributeFlightCriticalReq;
            end #derive ::> rdcAirDataPublishAirDataFrameReq;
        }
        #derivation connection {
            end #original ::> rdcAirDataPublishAirDataFrameReq;
            end #derive ::> gpmFlightTransmitCrewAlertSymbologyReq;
        }
        #derivation connection {
            end #original ::> rdcAirDataPublishAirDataFrameReq;
            end #derive ::> gpmFlightTransmitGuidanceCommandReq;
        }

        #trace connection connect ccrCabinetHouseGpmFlightReq to commonCoreSystemDistributeFlightCriticalReq;
        #trace connection connect gpmFlightPublishDiagnosticHealthLogReq to commonCoreSystemDispatchAvailabilityReq;
        #trace connection connect gpmFlightTransmitCrewAlertSymbologyReq to rdcAirDataPublishAirDataFrameReq;
        #trace connection connect gpmFlightTransmitGuidanceCommandReq to rdcAirDataPublishAirDataFrameReq;
        #trace connection connect rdcAirDataAcquireAirDataSampleReq to commonCoreSystemDistributeFlightCriticalReq;
        #trace connection connect rdcAirDataAmbientTemperature55Req to ccrCabinetHouseGpmFlightReq;
        #trace connection connect rdcAirDataPublishAirDataFrameReq to commonCoreSystemDistributeFlightCriticalReq;
    }

    package Logical {
        item def AirDataFrame :> ARINC664Frame {
            @SignalExchange;
        }
        item def AirDataSample {
            @SignalExchange;
        }
        item def CrewAlertSymbology :> ARINC664Frame {
            @SignalExchange;
        }
        item def DiagnosticHealthLog :> ARINC664Frame {
            @SignalExchange;
        }
        item def GuidanceCommand :> ARINC664Frame {
            @SignalExchange;
        }

        state def CcsOperationalMode {
            @OperationalMode;
            state Standby;
            state FlightMode;
            state ColdSoakMode;
        }
        action def AcquireBoundaryAirDataSample {
            @SystemFunction;
        }
        action def ComputeGuidanceCommand {
            @SystemFunction;
        }
        action def DistributeFlightCriticalTelemetry {
            @SystemFunction;
        }
        action def Fulfill_L1Ccs002 {
            @SystemFunction;
        }
        action def Fulfill_L2Ccs003 {
            @SystemFunction;
        }
        action def Fulfill_L2Ccs005 {
            @SystemFunction;
        }
        action def Fulfill_L3Ccs008 {
            @SystemFunction;
        }
        action def Fulfill_L3Ccs009 {
            @SystemFunction;
        }
        action def RenderCrewAlertSymbology {
            @SystemFunction;
        }

        part logicalFunctions {
            exhibit state ccsOperationalMode : CcsOperationalMode;
            perform action acquireBoundaryAirDataSample : AcquireBoundaryAirDataSample;
            perform action computeGuidanceCommand : ComputeGuidanceCommand;
            perform action distributeFlightCriticalTelemetry : DistributeFlightCriticalTelemetry;
            perform action fulfillL1Ccs002 : Fulfill_L1Ccs002;
            perform action fulfillL2Ccs003 : Fulfill_L2Ccs003;
            perform action fulfillL2Ccs005 : Fulfill_L2Ccs005;
            perform action fulfillL3Ccs008 : Fulfill_L3Ccs008;
            perform action fulfillL3Ccs009 : Fulfill_L3Ccs009;
            perform action renderCrewAlertSymbology : RenderCrewAlertSymbology;
        }
    }

    package Physical {
        private import Logical::*;

        port def AirDataFramePort :> ARINC664Port {
            @InterfaceEndpoint;
            out item airDataFrame : AirDataFrame;
        }
        port def AirDataSensorPort {
            @InterfaceEndpoint;
            out item airDataSample : AirDataSample;
        }
        port def CrewAlertPort :> ARINC664Port {
            @InterfaceEndpoint;
            out item crewAlertSymbology : CrewAlertSymbology;
        }
        port def DiagnosticLogPort :> ARINC664Port {
            @InterfaceEndpoint;
            out item diagnosticHealthLog : DiagnosticHealthLog;
        }
        port def GuidanceCommandPort :> ARINC664Port {
            @InterfaceEndpoint;
            out item guidanceCommand : GuidanceCommand;
        }

        part def AirDataSensor :> ExternalActor {
            @ExternalInterfaceNode;
            port airDataSampleOut : AirDataSensorPort;
        }
        part def CcrCabinet :> ProfileCCR {
            @ResourceArtifact;
            part gpmFlight : GpmFlight {
                attribute :>> processingLatency = 30 [ms];
                attribute :>> mass = 6 [kg];
                attribute :>> powerDraw = 55 [W];
                attribute :>> availabilityRating = 99.85 [pct];
            }
        }
        part def CoreSwitch :> ProfileACS {
            @ResourceArtifact;
            port airDataFrameIn : ~AirDataFramePort;
            port airDataFrameOut : AirDataFramePort;
            port crewAlertSymbologyIn : ~CrewAlertPort;
            port crewAlertSymbologyOut : CrewAlertPort;
            port diagnosticHealthLogIn : ~DiagnosticLogPort;
            port diagnosticHealthLogOut : DiagnosticLogPort;
            port guidanceCommandIn : ~GuidanceCommandPort;
            port guidanceCommandOut : GuidanceCommandPort;
        }
        part def FcmPrimary :> FCM {
            @ResourceArtifact;
            port guidanceCommandInA : ~GuidanceCommandPort;
            port guidanceCommandInB : ~GuidanceCommandPort;
        }
        part def GduPrimary :> GDU {
            @ResourceArtifact;
            port crewAlertSymbologyInA : ~CrewAlertPort;
            port crewAlertSymbologyInB : ~CrewAlertPort;
        }
        part def GpmFlight :> ProfileGPM {
            @ResourceArtifact;
            port airDataFrameInA : ~AirDataFramePort;
            port airDataFrameInB : ~AirDataFramePort;
            port crewAlertSymbologyOutA : CrewAlertPort;
            port crewAlertSymbologyOutB : CrewAlertPort;
            port diagnosticHealthLogOutA : DiagnosticLogPort;
            port guidanceCommandOutA : GuidanceCommandPort;
            port guidanceCommandOutB : GuidanceCommandPort;
        }
        part def NmsServer :> NMS {
            @ResourceArtifact;
            port diagnosticHealthLogInA : ~DiagnosticLogPort;
        }
        part def RdcAirData :> ProfileRDC {
            @ResourceArtifact;
            port airDataFrameOutA : AirDataFramePort;
            port airDataFrameOutB : AirDataFramePort;
            port airDataSampleIn : ~AirDataSensorPort;
        }
        part def RemoteSwitch :> ProfileARS {
            @ResourceArtifact;
            port guidanceCommandIn : ~GuidanceCommandPort;
            port guidanceCommandOut : GuidanceCommandPort;
        }

        constraint def AvailabilityGeBudgetConstraint {
            in actualValue : ScalarQuantityValue;
            in maxValue : ScalarQuantityValue;
            actualValue >= maxValue
        }
        constraint def LatencyLeBudgetConstraint {
            in actualValue : DurationValue;
            in maxValue : DurationValue;
            actualValue <= maxValue
        }
        constraint def MassLeBudgetConstraint {
            in actualValue : MassValue;
            in maxValue : MassValue;
            actualValue <= maxValue
        }
        constraint def PowerLeBudgetConstraint {
            in actualValue : PowerValue;
            in maxValue : PowerValue;
            actualValue <= maxValue
        }
        constraint def TemperatureLeBudgetConstraint {
            in actualValue : ThermodynamicTemperatureValue;
            in maxValue : ThermodynamicTemperatureValue;
            actualValue <= maxValue
        }

        part def CommonCoreSystem :> SystemOfInterest {
            @SystemContextNode;
            port airDataSampleBoundaryIn : ~AirDataSensorPort;
            part acsA : CoreSwitch {
                attribute :>> switchId = "ACS_A";
                attribute :>> ChannelA = true;
                attribute :>> ChannelB = false;
                attribute :>> processingLatency = 10 [ms];
            }
            part acsB : CoreSwitch {
                attribute :>> switchId = "ACS_B";
                attribute :>> ChannelA = false;
                attribute :>> ChannelB = true;
                attribute :>> processingLatency = 10 [ms];
            }
            part arsFwd : RemoteSwitch {
                attribute :>> switchId = "ARS_Fwd";
                attribute :>> ChannelA = false;
                attribute :>> ChannelB = true;
                attribute :>> processingLatency = 12 [ms];
            }
            part ccrCabinet : CcrCabinet {
                attribute :>> processingLatency = 5 [ms];
                attribute :>> mass = 16 [kg];
                attribute :>> powerDraw = 75 [W];
            }
            part fcmPrimary : FcmPrimary {
                attribute :>> processingLatency = 25 [ms];
            }
            part gduPrimary : GduPrimary {
                attribute :>> processingLatency = 30 [ms];
            }
            part nmsServer : NmsServer {
                attribute :>> processingLatency = 40 [ms];
            }
            part rdcAirData : RdcAirData {
                attribute :>> processingLatency = 15 [ms];
                attribute :>> availabilityRating = 99.85 [pct];
                attribute :>> minOperatingTemp = -60 [degC];
            }

            bind airDataSampleBoundaryIn = rdcAirData.airDataSampleIn;

            connect acsA.airDataFrameOut to ccrCabinet.gpmFlight.airDataFrameInA;
            connect acsA.crewAlertSymbologyOut to gduPrimary.crewAlertSymbologyInA;
            connect acsA.diagnosticHealthLogOut to nmsServer.diagnosticHealthLogInA;
            connect acsA.guidanceCommandOut to fcmPrimary.guidanceCommandInA;
            connect acsB.airDataFrameOut to ccrCabinet.gpmFlight.airDataFrameInB;
            connect acsB.crewAlertSymbologyOut to gduPrimary.crewAlertSymbologyInB;
            connect arsFwd.guidanceCommandOut to fcmPrimary.guidanceCommandInB;
            connect ccrCabinet.gpmFlight.crewAlertSymbologyOutA to acsA.crewAlertSymbologyIn;
            connect ccrCabinet.gpmFlight.crewAlertSymbologyOutB to acsB.crewAlertSymbologyIn;
            connect ccrCabinet.gpmFlight.diagnosticHealthLogOutA to acsA.diagnosticHealthLogIn;
            connect ccrCabinet.gpmFlight.guidanceCommandOutA to acsA.guidanceCommandIn;
            connect ccrCabinet.gpmFlight.guidanceCommandOutB to arsFwd.guidanceCommandIn;
            connect rdcAirData.airDataFrameOutA to acsA.airDataFrameIn;
            connect rdcAirData.airDataFrameOutB to acsB.airDataFrameIn;

            flow airDataFrameFlowChAIn of AirDataFrame from rdcAirData.airDataFrameOutA.airDataFrame to acsA.airDataFrameIn.airDataFrame {
                @FlowAssurance {
                    dal = "DAL-A";
                    ChannelA = true;
                    ChannelB = true;
                    switchA = "ACS_A";
                    switchB = "ACS_B";
                }
                @TracedTo {
                    req_id = "L2-CCS-005";
                    flow_id = "airDataFrameFlow";
                }
            }
            flow airDataFrameFlowChAOut of AirDataFrame from acsA.airDataFrameOut.airDataFrame to ccrCabinet.gpmFlight.airDataFrameInA.airDataFrame {
                @FlowAssurance {
                    dal = "DAL-A";
                    ChannelA = true;
                    ChannelB = true;
                    switchA = "ACS_A";
                    switchB = "ACS_B";
                }
                @TracedTo {
                    req_id = "L2-CCS-005";
                    flow_id = "airDataFrameFlow";
                }
            }
            flow airDataFrameFlowChBIn of AirDataFrame from rdcAirData.airDataFrameOutB.airDataFrame to acsB.airDataFrameIn.airDataFrame {
                @FlowAssurance {
                    dal = "DAL-A";
                    ChannelA = true;
                    ChannelB = true;
                    switchA = "ACS_A";
                    switchB = "ACS_B";
                }
                @TracedTo {
                    req_id = "L2-CCS-005";
                    flow_id = "airDataFrameFlow";
                }
            }
            flow airDataFrameFlowChBOut of AirDataFrame from acsB.airDataFrameOut.airDataFrame to ccrCabinet.gpmFlight.airDataFrameInB.airDataFrame {
                @FlowAssurance {
                    dal = "DAL-A";
                    ChannelA = true;
                    ChannelB = true;
                    switchA = "ACS_A";
                    switchB = "ACS_B";
                }
                @TracedTo {
                    req_id = "L2-CCS-005";
                    flow_id = "airDataFrameFlow";
                }
            }
            flow crewAlertSymbologyFlowChAIn of CrewAlertSymbology from ccrCabinet.gpmFlight.crewAlertSymbologyOutA.crewAlertSymbology to acsA.crewAlertSymbologyIn.crewAlertSymbology {
                @FlowAssurance {
                    dal = "DAL-A";
                    ChannelA = true;
                    ChannelB = true;
                    switchA = "ACS_A";
                    switchB = "ACS_B";
                }
                @TracedTo {
                    req_id = "L3-CCS-007";
                    flow_id = "crewAlertSymbologyFlow";
                }
            }
            flow crewAlertSymbologyFlowChAOut of CrewAlertSymbology from acsA.crewAlertSymbologyOut.crewAlertSymbology to gduPrimary.crewAlertSymbologyInA.crewAlertSymbology {
                @FlowAssurance {
                    dal = "DAL-A";
                    ChannelA = true;
                    ChannelB = true;
                    switchA = "ACS_A";
                    switchB = "ACS_B";
                }
                @TracedTo {
                    req_id = "L3-CCS-007";
                    flow_id = "crewAlertSymbologyFlow";
                }
            }
            flow crewAlertSymbologyFlowChBIn of CrewAlertSymbology from ccrCabinet.gpmFlight.crewAlertSymbologyOutB.crewAlertSymbology to acsB.crewAlertSymbologyIn.crewAlertSymbology {
                @FlowAssurance {
                    dal = "DAL-A";
                    ChannelA = true;
                    ChannelB = true;
                    switchA = "ACS_A";
                    switchB = "ACS_B";
                }
                @TracedTo {
                    req_id = "L3-CCS-007";
                    flow_id = "crewAlertSymbologyFlow";
                }
            }
            flow crewAlertSymbologyFlowChBOut of CrewAlertSymbology from acsB.crewAlertSymbologyOut.crewAlertSymbology to gduPrimary.crewAlertSymbologyInB.crewAlertSymbology {
                @FlowAssurance {
                    dal = "DAL-A";
                    ChannelA = true;
                    ChannelB = true;
                    switchA = "ACS_A";
                    switchB = "ACS_B";
                }
                @TracedTo {
                    req_id = "L3-CCS-007";
                    flow_id = "crewAlertSymbologyFlow";
                }
            }
            flow diagnosticHealthLogFlowChAIn of DiagnosticHealthLog from ccrCabinet.gpmFlight.diagnosticHealthLogOutA.diagnosticHealthLog to acsA.diagnosticHealthLogIn.diagnosticHealthLog {
                @FlowAssurance {
                    dal = "DAL-D";
                    ChannelA = true;
                    ChannelB = false;
                    switchA = "ACS_A";
                    switchB = "";
                }
                @TracedTo {
                    req_id = "L3-CCS-009";
                    flow_id = "diagnosticHealthLogFlow";
                }
            }
            flow diagnosticHealthLogFlowChAOut of DiagnosticHealthLog from acsA.diagnosticHealthLogOut.diagnosticHealthLog to nmsServer.diagnosticHealthLogInA.diagnosticHealthLog {
                @FlowAssurance {
                    dal = "DAL-D";
                    ChannelA = true;
                    ChannelB = false;
                    switchA = "ACS_A";
                    switchB = "";
                }
                @TracedTo {
                    req_id = "L3-CCS-009";
                    flow_id = "diagnosticHealthLogFlow";
                }
            }
            flow guidanceCommandFlowChAIn of GuidanceCommand from ccrCabinet.gpmFlight.guidanceCommandOutA.guidanceCommand to acsA.guidanceCommandIn.guidanceCommand {
                @FlowAssurance {
                    dal = "DAL-A";
                    ChannelA = true;
                    ChannelB = true;
                    switchA = "ACS_A";
                    switchB = "ARS_Fwd";
                }
                @TracedTo {
                    req_id = "L3-CCS-006";
                    flow_id = "guidanceCommandFlow";
                }
            }
            flow guidanceCommandFlowChAOut of GuidanceCommand from acsA.guidanceCommandOut.guidanceCommand to fcmPrimary.guidanceCommandInA.guidanceCommand {
                @FlowAssurance {
                    dal = "DAL-A";
                    ChannelA = true;
                    ChannelB = true;
                    switchA = "ACS_A";
                    switchB = "ARS_Fwd";
                }
                @TracedTo {
                    req_id = "L3-CCS-006";
                    flow_id = "guidanceCommandFlow";
                }
            }
            flow guidanceCommandFlowChBIn of GuidanceCommand from ccrCabinet.gpmFlight.guidanceCommandOutB.guidanceCommand to arsFwd.guidanceCommandIn.guidanceCommand {
                @FlowAssurance {
                    dal = "DAL-A";
                    ChannelA = true;
                    ChannelB = true;
                    switchA = "ACS_A";
                    switchB = "ARS_Fwd";
                }
                @TracedTo {
                    req_id = "L3-CCS-006";
                    flow_id = "guidanceCommandFlow";
                }
            }
            flow guidanceCommandFlowChBOut of GuidanceCommand from arsFwd.guidanceCommandOut.guidanceCommand to fcmPrimary.guidanceCommandInB.guidanceCommand {
                @FlowAssurance {
                    dal = "DAL-A";
                    ChannelA = true;
                    ChannelB = true;
                    switchA = "ACS_A";
                    switchB = "ARS_Fwd";
                }
                @TracedTo {
                    req_id = "L3-CCS-006";
                    flow_id = "guidanceCommandFlow";
                }
            }

            assert constraint airDataTransportLatencyBudget : LatencyLeBudgetConstraint {
                @PerformanceMeasure;
                @TracedTo {
                    req_id = "L2-CCS-005";
                    flow_id = "airDataFrameFlow";
                }
                in actualValue = rdcAirData.processingLatency + acsA.processingLatency + ccrCabinet.gpmFlight.processingLatency;
                in maxValue = 145 [ms];
            }
            assert constraint ccrCabinetMassBudget : MassLeBudgetConstraint {
                @PerformanceMeasure;
                @TracedTo {
                    req_id = "L2-CCS-003";
                    flow_id = "";
                }
                in actualValue = ccrCabinet.mass + ccrCabinet.gpmFlight.mass;
                in maxValue = 28 [kg];
            }
            assert constraint ccrCabinetPowerBudget : PowerLeBudgetConstraint {
                @PerformanceMeasure;
                @TracedTo {
                    req_id = "L2-CCS-003";
                    flow_id = "";
                }
                in actualValue = ccrCabinet.powerDraw + ccrCabinet.gpmFlight.powerDraw;
                in maxValue = 180 [W];
            }
            assert constraint ccsDispatchAvailabilityBudget : AvailabilityGeBudgetConstraint {
                @PerformanceMeasure;
                @TracedTo {
                    req_id = "L1-CCS-002";
                    flow_id = "";
                }
                in actualValue = ccrCabinet.gpmFlight.availabilityRating * rdcAirData.availabilityRating;
                in maxValue = 99.5 [pct];
            }
            assert constraint crewAlertDisplayLatencyBudget : LatencyLeBudgetConstraint {
                @PerformanceMeasure;
                @TracedTo {
                    req_id = "L3-CCS-007";
                    flow_id = "crewAlertSymbologyFlow";
                }
                in actualValue = ccrCabinet.gpmFlight.processingLatency + acsA.processingLatency + gduPrimary.processingLatency;
                in maxValue = 75 [ms];
            }
            assert constraint diagnosticLogLatencyBudget : LatencyLeBudgetConstraint {
                @PerformanceMeasure;
                @TracedTo {
                    req_id = "L3-CCS-009";
                    flow_id = "diagnosticHealthLogFlow";
                }
                in actualValue = ccrCabinet.gpmFlight.processingLatency + acsA.processingLatency + nmsServer.processingLatency;
                in maxValue = 500 [ms];
            }
            assert constraint guidanceLoopLatencyBudget : LatencyLeBudgetConstraint {
                @PerformanceMeasure;
                @TracedTo {
                    req_id = "L3-CCS-006";
                    flow_id = "guidanceCommandFlow";
                }
                in actualValue = ccrCabinet.gpmFlight.processingLatency + arsFwd.processingLatency + fcmPrimary.processingLatency;
                in maxValue = 70 [ms];
            }
            assert constraint rdcBoundaryAcquireLatencyBudget : LatencyLeBudgetConstraint {
                @PerformanceMeasure;
                @TracedTo {
                    req_id = "L2-CCS-004";
                    flow_id = "boundaryAirDataSampleFlow";
                }
                in actualValue = rdcAirData.processingLatency;
                in maxValue = 20 [ms];
            }
            assert constraint rdcColdSoakThermalBudget : TemperatureLeBudgetConstraint {
                @PerformanceMeasure;
                @TracedTo {
                    req_id = "L3-CCS-008";
                    flow_id = "";
                }
                in actualValue = rdcAirData.minOperatingTemp;
                in maxValue = -55 [degC];
            }
        }

        part systemContext {
            part airDataSensor : AirDataSensor;
            part commonCoreSystem : CommonCoreSystem;

            connect airDataSensor.airDataSampleOut to commonCoreSystem.airDataSampleBoundaryIn;
            flow boundaryAirDataSampleFlow of AirDataSample from airDataSensor.airDataSampleOut.airDataSample to commonCoreSystem.airDataSampleBoundaryIn.airDataSample {
                @TracedTo {
                    req_id = "L2-CCS-004";
                    flow_id = "boundaryAirDataSampleFlow";
                }
            }

            allocate logicalFunctions.acquireBoundaryAirDataSample to commonCoreSystem.rdcAirData {
                @TracedTo {
                    req_id = "L2-CCS-004";
                    flow_id = "";
                }
            }
            allocate logicalFunctions.ccsOperationalMode to commonCoreSystem {
                @TracedTo {
                    req_id = "L1-CCS-001";
                    flow_id = "";
                }
            }
            allocate logicalFunctions.computeGuidanceCommand to commonCoreSystem.ccrCabinet.gpmFlight {
                @TracedTo {
                    req_id = "L3-CCS-006";
                    flow_id = "";
                }
            }
            allocate logicalFunctions.distributeFlightCriticalTelemetry to commonCoreSystem {
                @TracedTo {
                    req_id = "L1-CCS-001";
                    flow_id = "";
                }
            }
            allocate logicalFunctions.fulfillL1Ccs002 to commonCoreSystem {
                @TracedTo {
                    req_id = "L1-CCS-002";
                    flow_id = "";
                }
            }
            allocate logicalFunctions.fulfillL2Ccs003 to commonCoreSystem.ccrCabinet {
                @TracedTo {
                    req_id = "L2-CCS-003";
                    flow_id = "";
                }
            }
            allocate logicalFunctions.fulfillL2Ccs005 to commonCoreSystem.rdcAirData {
                @TracedTo {
                    req_id = "L2-CCS-005";
                    flow_id = "";
                }
            }
            allocate logicalFunctions.fulfillL3Ccs008 to commonCoreSystem.rdcAirData {
                @TracedTo {
                    req_id = "L3-CCS-008";
                    flow_id = "";
                }
            }
            allocate logicalFunctions.fulfillL3Ccs009 to commonCoreSystem.nmsServer {
                @TracedTo {
                    req_id = "L3-CCS-009";
                    flow_id = "";
                }
            }
            allocate logicalFunctions.renderCrewAlertSymbology to commonCoreSystem.gduPrimary {
                @TracedTo {
                    req_id = "L3-CCS-007";
                    flow_id = "";
                }
            }

            satisfy Requirements::ccrCabinetHouseGpmFlightReq by commonCoreSystem.ccrCabinet;
            satisfy Requirements::commonCoreSystemDispatchAvailabilityReq by commonCoreSystem;
            satisfy Requirements::commonCoreSystemDistributeFlightCriticalReq by commonCoreSystem;
            satisfy Requirements::gpmFlightPublishDiagnosticHealthLogReq by commonCoreSystem.nmsServer;
            satisfy Requirements::gpmFlightTransmitCrewAlertSymbologyReq by commonCoreSystem.gduPrimary;
            satisfy Requirements::gpmFlightTransmitGuidanceCommandReq by commonCoreSystem.fcmPrimary;
            satisfy Requirements::rdcAirDataAcquireAirDataSampleReq by commonCoreSystem.rdcAirData;
            satisfy Requirements::rdcAirDataAmbientTemperature55Req by commonCoreSystem.rdcAirData;
            satisfy Requirements::rdcAirDataPublishAirDataFrameReq by commonCoreSystem.rdcAirData;

            #refine connection connect Requirements::ccrCabinetHouseGpmFlightReq to commonCoreSystem.ccrCabinetMassBudget;
            #refine connection connect Requirements::ccrCabinetHouseGpmFlightReq to commonCoreSystem.ccrCabinetPowerBudget;
            #refine connection connect Requirements::commonCoreSystemDispatchAvailabilityReq to commonCoreSystem.ccsDispatchAvailabilityBudget;
            #refine connection connect Requirements::commonCoreSystemDistributeFlightCriticalReq to commonCoreSystem;
            #refine connection connect Requirements::gpmFlightPublishDiagnosticHealthLogReq to commonCoreSystem.diagnosticLogLatencyBudget;
            #refine connection connect Requirements::gpmFlightTransmitCrewAlertSymbologyReq to commonCoreSystem.crewAlertDisplayLatencyBudget;
            #refine connection connect Requirements::gpmFlightTransmitGuidanceCommandReq to commonCoreSystem.guidanceLoopLatencyBudget;
            #refine connection connect Requirements::rdcAirDataAcquireAirDataSampleReq to commonCoreSystem.rdcBoundaryAcquireLatencyBudget;
            #refine connection connect Requirements::rdcAirDataAmbientTemperature55Req to commonCoreSystem.rdcColdSoakThermalBudget;
            #refine connection connect Requirements::rdcAirDataPublishAirDataFrameReq to commonCoreSystem.airDataTransportLatencyBudget;
        }
    }

    package Verification {
        verification def VerifyL2Ccs003 {
            @VerificationArtifact;
            @VerificationSpec {
                method = "Test";
                dal = "DAL-A";
            }
            objective {
                verify Requirements::ccrCabinetHouseGpmFlightReq;
            }
        }
        verification def VerifyL1Ccs002 {
            @VerificationArtifact;
            @VerificationSpec {
                method = "Analysis";
                dal = "DAL-A";
            }
            objective {
                verify Requirements::commonCoreSystemDispatchAvailabilityReq;
            }
        }
        verification def VerifyL1Ccs001 {
            @VerificationArtifact;
            @VerificationSpec {
                method = "Analysis";
                dal = "DAL-A";
            }
            objective {
                verify Requirements::commonCoreSystemDistributeFlightCriticalReq;
            }
        }
        verification def VerifyL3Ccs009 {
            @VerificationArtifact;
            @VerificationSpec {
                method = "Demonstration";
                dal = "DAL-D";
            }
            objective {
                verify Requirements::gpmFlightPublishDiagnosticHealthLogReq;
            }
        }
        verification def VerifyL3Ccs007 {
            @VerificationArtifact;
            @VerificationSpec {
                method = "Test";
                dal = "DAL-A";
            }
            objective {
                verify Requirements::gpmFlightTransmitCrewAlertSymbologyReq;
            }
        }
        verification def VerifyL3Ccs006 {
            @VerificationArtifact;
            @VerificationSpec {
                method = "Test";
                dal = "DAL-A";
            }
            objective {
                verify Requirements::gpmFlightTransmitGuidanceCommandReq;
            }
        }
        verification def VerifyL2Ccs004 {
            @VerificationArtifact;
            @VerificationSpec {
                method = "Test";
                dal = "DAL-A";
            }
            objective {
                verify Requirements::rdcAirDataAcquireAirDataSampleReq;
            }
        }
        verification def VerifyL3Ccs008 {
            @VerificationArtifact;
            @VerificationSpec {
                method = "Test";
                dal = "DAL-B";
            }
            objective {
                verify Requirements::rdcAirDataAmbientTemperature55Req;
            }
        }
        verification def VerifyL2Ccs005 {
            @VerificationArtifact;
            @VerificationSpec {
                method = "Test";
                dal = "DAL-A";
            }
            objective {
                verify Requirements::rdcAirDataPublishAirDataFrameReq;
            }
        }

        verification verifyL2Ccs003 : VerifyL2Ccs003;
        verification verifyL1Ccs002 : VerifyL1Ccs002;
        verification verifyL1Ccs001 : VerifyL1Ccs001;
        verification verifyL3Ccs009 : VerifyL3Ccs009;
        verification verifyL3Ccs007 : VerifyL3Ccs007;
        verification verifyL3Ccs006 : VerifyL3Ccs006;
        verification verifyL2Ccs004 : VerifyL2Ccs004;
        verification verifyL3Ccs008 : VerifyL3Ccs008;
        verification verifyL2Ccs005 : VerifyL2Ccs005;
    }
}

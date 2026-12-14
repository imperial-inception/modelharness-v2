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

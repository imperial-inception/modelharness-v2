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

package Pilot2_ARINC664_IMA_Compiled {
    doc /* Deterministically compiled by ModelHarness v2 (SoI: IMAPlatform, Approver: ima_lead_eng). */

    private import ScalarValues::*;
    private import RequirementDerivation::*;
    private import AvionicsLibrary::*;
    private import TraceabilityLibrary::*;

    package Requirements {
        requirement def ReqIma001Req {
            doc /* The CCR shall house the GPM and execute hosted air data monitoring and fault evaluation functions. */
        }
        requirement def ReqIma002Req {
            doc /* When the external AirDataSensor outputs an AirDataSample, the RDC shall acquire the AirDataSample through the IMA Platform boundary port within 20 ms. */
        }
        requirement def ReqIma003Req {
            doc /* The RDC shall transmit AirDataFrame to the GPM over dual-redundant ARINC 664 ChannelA via ACS_A and ChannelB via ACS_B with no shared switch. */
        }
        requirement def ReqIma004Req {
            doc /* The end-to-end air data transport latency from RDC through ACS_A to GPM shall not exceed 100 ms. */
        }
        requirement def ReqIma005Req {
            doc /* When the GPM detects an AirDataFault state, the GPM shall transmit a FlightAlert to the CAS over dual-redundant ARINC 664 ChannelA via ACS_A and ChannelB via ACS_B within 150 ms. */
        }
        requirement def ReqIma006Req {
            doc /* The GPM shall transmit non-critical MaintenanceLog records to the MaintenanceTerminal over a single ARINC 664 ChannelA link via ACS_A. */
        }
        requirement def SysIma001Req {
            doc /* The ARINC 664 IMA Platform shall acquire external air data and distribute flight-critical and maintenance data deterministically across the avionics network. */
        }

        requirement <'REQ-IMA-001'> reqIma001 : ReqIma001Req {
            @Provenance {
                req_id = "REQ-IMA-001";
                req_version = "1.0";
                source_text_hash = "7a4fc4a95ac94eb63a4105469aa1e3079cecf1a5829c6fbd49af426e7546037e";
                rule_id = "ADT-REQ-002";
                approver_id = "ima_lead_eng";
                approval_timestamp = "2026-12-07T00:00:00Z";
                rationale = "Approved Pilot 2 ARINC 664 IMA Gate 1 signed baseline.";
            }
        }
        requirement <'REQ-IMA-002'> reqIma002 : ReqIma002Req {
            @Provenance {
                req_id = "REQ-IMA-002";
                req_version = "1.0";
                source_text_hash = "f98b0e0fa278ba53f284f3fc998a6c3e0bb26ee9940d5f10a6cdb621705a1a7f";
                rule_id = "ADT-CON-001";
                approver_id = "ima_lead_eng";
                approval_timestamp = "2026-12-07T00:00:00Z";
                rationale = "Approved Pilot 2 ARINC 664 IMA Gate 1 signed baseline.";
            }
        }
        requirement <'REQ-IMA-003'> reqIma003 : ReqIma003Req {
            @Provenance {
                req_id = "REQ-IMA-003";
                req_version = "1.0";
                source_text_hash = "6ce4ac5e3037365d7196e042a293c120b72c2539811ea1c9e71ba39d442ac3bc";
                rule_id = "ADT-IF-003";
                approver_id = "ima_lead_eng";
                approval_timestamp = "2026-12-07T00:00:00Z";
                rationale = "Approved Pilot 2 ARINC 664 IMA Gate 1 signed baseline.";
            }
        }
        requirement <'REQ-IMA-004'> reqIma004 : ReqIma004Req {
            @Provenance {
                req_id = "REQ-IMA-004";
                req_version = "1.0";
                source_text_hash = "50ab176931678c5dd182ab410d2a09a6f5f9e5b9db16a9e1c1f3f9b68d67b669";
                rule_id = "ADT-CON-001";
                approver_id = "ima_lead_eng";
                approval_timestamp = "2026-12-07T00:00:00Z";
                rationale = "Approved Pilot 2 ARINC 664 IMA Gate 1 signed baseline.";
            }
        }
        requirement <'REQ-IMA-005'> reqIma005 : ReqIma005Req {
            @Provenance {
                req_id = "REQ-IMA-005";
                req_version = "1.0";
                source_text_hash = "b7e23879b2d6a6adc8c6e93c4cbebf043a1674de56472155ee54d142e9a7e4dd";
                rule_id = "ADT-CON-001";
                approver_id = "ima_lead_eng";
                approval_timestamp = "2026-12-07T00:00:00Z";
                rationale = "Approved Pilot 2 ARINC 664 IMA Gate 1 signed baseline.";
            }
        }
        requirement <'REQ-IMA-006'> reqIma006 : ReqIma006Req {
            @Provenance {
                req_id = "REQ-IMA-006";
                req_version = "1.0";
                source_text_hash = "2fc7fc073c58f03cf7bb73c7356c6e89f73b20c50ea9fbae176c29d489bddad8";
                rule_id = "ADT-IF-007";
                approver_id = "ima_lead_eng";
                approval_timestamp = "2026-12-07T00:00:00Z";
                rationale = "Approved Pilot 2 ARINC 664 IMA Gate 1 signed baseline.";
            }
        }
        requirement <'SYS-IMA-001'> reqSysIma001 : SysIma001Req {
            @Provenance {
                req_id = "SYS-IMA-001";
                req_version = "1.0";
                source_text_hash = "4f95f00dbc4655a2545db53f140b76160592c20a463ddb420282573247020936";
                rule_id = "ADT-REQ-001";
                approver_id = "ima_lead_eng";
                approval_timestamp = "2026-12-07T00:00:00Z";
                rationale = "Approved Pilot 2 ARINC 664 IMA Gate 1 signed baseline.";
            }
        }

        #derivation connection {
            end #original ::> reqSysIma001;
            end #derive ::> reqIma001;
        }
        #derivation connection {
            end #original ::> reqSysIma001;
            end #derive ::> reqIma002;
        }
        #derivation connection {
            end #original ::> reqSysIma001;
            end #derive ::> reqIma003;
        }
        #derivation connection {
            end #original ::> reqSysIma001;
            end #derive ::> reqIma004;
        }
        #derivation connection {
            end #original ::> reqSysIma001;
            end #derive ::> reqIma005;
        }
        #derivation connection {
            end #original ::> reqSysIma001;
            end #derive ::> reqIma006;
        }
    }

    package Logical {
        item def AirDataFrame :> ARINC664Frame;
        item def AirDataSample;
        item def FlightAlert :> ARINC664Frame;
        item def MaintenanceLog :> ARINC664Frame;

        state def AirDataMonitorState {
            state Nominal;
            state AirDataFault;
        }
        action def AcquireAirData;
        action def EvaluateAirDataFault;
        action def RecordMaintenanceLog;

        part logicalFunctions {
            exhibit state airDataMonitorState : AirDataMonitorState;
            perform action acquireAirData : AcquireAirData;
            perform action evaluateAirDataFault : EvaluateAirDataFault;
            perform action recordMaintenanceLog : RecordMaintenanceLog;
        }
    }

    package Physical {
        private import Logical::*;

        port def AirDataBusPort :> ARINC664Port {
            out item airDataFrame : AirDataFrame;
        }
        port def AirDataSensorPort {
            out item airDataSample : AirDataSample;
        }
        port def FlightAlertBusPort :> ARINC664Port {
            out item flightAlert : FlightAlert;
        }
        port def MaintenanceBusPort :> ARINC664Port {
            out item maintenanceLog : MaintenanceLog;
        }

        part def AirDataSensor :> ExternalActor {
            port airDataSampleOut : AirDataSensorPort;
        }
        part def CAS :> LRU {
            port flightAlertInA : ~FlightAlertBusPort;
            port flightAlertInB : ~FlightAlertBusPort;
        }
        part def CoreSwitch :> ACS {
            port airDataFrameIn : ~AirDataBusPort;
            port airDataFrameOut : AirDataBusPort;
            port flightAlertIn : ~FlightAlertBusPort;
            port flightAlertOut : FlightAlertBusPort;
            port maintenanceLogIn : ~MaintenanceBusPort;
            port maintenanceLogOut : MaintenanceBusPort;
        }
        part def MaintenanceTerminal :> LRU {
            port maintenanceLogInA : ~MaintenanceBusPort;
        }
        part def SysCCR :> CCR {
            part gpm : SysGPM {
                attribute :>> processingLatency = 35 [ms];
            }
        }
        part def SysGPM :> GPM {
            port airDataFrameInA : ~AirDataBusPort;
            port airDataFrameInB : ~AirDataBusPort;
            port flightAlertOutA : FlightAlertBusPort;
            port flightAlertOutB : FlightAlertBusPort;
            port maintenanceLogOutA : MaintenanceBusPort;
        }
        part def SysRDC :> RDC {
            port airDataFrameOutA : AirDataBusPort;
            port airDataFrameOutB : AirDataBusPort;
            port airDataSampleIn : ~AirDataSensorPort;
        }

        constraint def LatencyLeBudgetConstraint {
            in actualValue : DurationValue;
            in maxValue : DurationValue;
            actualValue <= maxValue
        }

        part def IMAPlatform :> SystemOfInterest {
            port airDataSampleBoundaryIn : ~AirDataSensorPort;
            part acsA : CoreSwitch {
                attribute :>> switchId = "ACS_A";
                attribute :>> ChannelA = true;
                attribute :>> ChannelB = false;
                attribute :>> processingLatency = 15 [ms];
            }
            part acsB : CoreSwitch {
                attribute :>> switchId = "ACS_B";
                attribute :>> ChannelA = false;
                attribute :>> ChannelB = true;
                attribute :>> processingLatency = 15 [ms];
            }
            part cas : CAS {
                attribute :>> processingLatency = 50 [ms];
            }
            part ccr : SysCCR {
                attribute :>> processingLatency = 5 [ms];
            }
            part maintenanceTerminal : MaintenanceTerminal {
                attribute :>> processingLatency = 25 [ms];
            }
            part rdc : SysRDC {
                attribute :>> processingLatency = 20 [ms];
            }

            bind airDataSampleBoundaryIn = rdc.airDataSampleIn;

            connect acsA.airDataFrameOut to ccr.gpm.airDataFrameInA;
            connect acsA.flightAlertOut to cas.flightAlertInA;
            connect acsA.maintenanceLogOut to maintenanceTerminal.maintenanceLogInA;
            connect acsB.airDataFrameOut to ccr.gpm.airDataFrameInB;
            connect acsB.flightAlertOut to cas.flightAlertInB;
            connect ccr.gpm.flightAlertOutA to acsA.flightAlertIn;
            connect ccr.gpm.flightAlertOutB to acsB.flightAlertIn;
            connect ccr.gpm.maintenanceLogOutA to acsA.maintenanceLogIn;
            connect rdc.airDataFrameOutA to acsA.airDataFrameIn;
            connect rdc.airDataFrameOutB to acsB.airDataFrameIn;

            flow airDataFlowChAIn of AirDataFrame from rdc.airDataFrameOutA.airDataFrame to acsA.airDataFrameIn.airDataFrame {
                @FlowAssurance {
                    dal = "DAL-A";
                    ChannelA = true;
                    ChannelB = true;
                    switchA = "ACS_A";
                    switchB = "ACS_B";
                }
                @TracedTo {
                    req_id = "REQ-IMA-003";
                    flow_id = "airDataFlow";
                }
            }
            flow airDataFlowChAOut of AirDataFrame from acsA.airDataFrameOut.airDataFrame to ccr.gpm.airDataFrameInA.airDataFrame {
                @FlowAssurance {
                    dal = "DAL-A";
                    ChannelA = true;
                    ChannelB = true;
                    switchA = "ACS_A";
                    switchB = "ACS_B";
                }
                @TracedTo {
                    req_id = "REQ-IMA-003";
                    flow_id = "airDataFlow";
                }
            }
            flow airDataFlowChBIn of AirDataFrame from rdc.airDataFrameOutB.airDataFrame to acsB.airDataFrameIn.airDataFrame {
                @FlowAssurance {
                    dal = "DAL-A";
                    ChannelA = true;
                    ChannelB = true;
                    switchA = "ACS_A";
                    switchB = "ACS_B";
                }
                @TracedTo {
                    req_id = "REQ-IMA-003";
                    flow_id = "airDataFlow";
                }
            }
            flow airDataFlowChBOut of AirDataFrame from acsB.airDataFrameOut.airDataFrame to ccr.gpm.airDataFrameInB.airDataFrame {
                @FlowAssurance {
                    dal = "DAL-A";
                    ChannelA = true;
                    ChannelB = true;
                    switchA = "ACS_A";
                    switchB = "ACS_B";
                }
                @TracedTo {
                    req_id = "REQ-IMA-003";
                    flow_id = "airDataFlow";
                }
            }
            flow flightAlertFlowChAIn of FlightAlert from ccr.gpm.flightAlertOutA.flightAlert to acsA.flightAlertIn.flightAlert {
                @FlowAssurance {
                    dal = "DAL-A";
                    ChannelA = true;
                    ChannelB = true;
                    switchA = "ACS_A";
                    switchB = "ACS_B";
                }
                @TracedTo {
                    req_id = "REQ-IMA-005";
                    flow_id = "flightAlertFlow";
                }
            }
            flow flightAlertFlowChAOut of FlightAlert from acsA.flightAlertOut.flightAlert to cas.flightAlertInA.flightAlert {
                @FlowAssurance {
                    dal = "DAL-A";
                    ChannelA = true;
                    ChannelB = true;
                    switchA = "ACS_A";
                    switchB = "ACS_B";
                }
                @TracedTo {
                    req_id = "REQ-IMA-005";
                    flow_id = "flightAlertFlow";
                }
            }
            flow flightAlertFlowChBIn of FlightAlert from ccr.gpm.flightAlertOutB.flightAlert to acsB.flightAlertIn.flightAlert {
                @FlowAssurance {
                    dal = "DAL-A";
                    ChannelA = true;
                    ChannelB = true;
                    switchA = "ACS_A";
                    switchB = "ACS_B";
                }
                @TracedTo {
                    req_id = "REQ-IMA-005";
                    flow_id = "flightAlertFlow";
                }
            }
            flow flightAlertFlowChBOut of FlightAlert from acsB.flightAlertOut.flightAlert to cas.flightAlertInB.flightAlert {
                @FlowAssurance {
                    dal = "DAL-A";
                    ChannelA = true;
                    ChannelB = true;
                    switchA = "ACS_A";
                    switchB = "ACS_B";
                }
                @TracedTo {
                    req_id = "REQ-IMA-005";
                    flow_id = "flightAlertFlow";
                }
            }
            flow maintFlowChAIn of MaintenanceLog from ccr.gpm.maintenanceLogOutA.maintenanceLog to acsA.maintenanceLogIn.maintenanceLog {
                @FlowAssurance {
                    dal = "DAL-D";
                    ChannelA = true;
                    ChannelB = false;
                    switchA = "ACS_A";
                    switchB = "";
                }
                @TracedTo {
                    req_id = "REQ-IMA-006";
                    flow_id = "maintFlow";
                }
            }
            flow maintFlowChAOut of MaintenanceLog from acsA.maintenanceLogOut.maintenanceLog to maintenanceTerminal.maintenanceLogInA.maintenanceLog {
                @FlowAssurance {
                    dal = "DAL-D";
                    ChannelA = true;
                    ChannelB = false;
                    switchA = "ACS_A";
                    switchB = "";
                }
                @TracedTo {
                    req_id = "REQ-IMA-006";
                    flow_id = "maintFlow";
                }
            }

            assert constraint airDataLatencyBudget : LatencyLeBudgetConstraint {
                @TracedTo {
                    req_id = "REQ-IMA-004";
                    flow_id = "airDataFlow";
                }
                in actualValue = rdc.processingLatency + acsA.processingLatency + ccr.gpm.processingLatency;
                in maxValue = 100 [ms];
            }
            assert constraint flightAlertLatencyBudget : LatencyLeBudgetConstraint {
                @TracedTo {
                    req_id = "REQ-IMA-005";
                    flow_id = "flightAlertFlow";
                }
                in actualValue = ccr.gpm.processingLatency + acsA.processingLatency + cas.processingLatency;
                in maxValue = 150 [ms];
            }
            assert constraint rdcAcquisitionBudget : LatencyLeBudgetConstraint {
                @TracedTo {
                    req_id = "REQ-IMA-002";
                    flow_id = "externalAirDataFlow";
                }
                in actualValue = rdc.processingLatency;
                in maxValue = 20 [ms];
            }
        }

        part systemContext {
            part airDataSensor : AirDataSensor;
            part imaPlatform : IMAPlatform;

            connect airDataSensor.airDataSampleOut to imaPlatform.airDataSampleBoundaryIn;
            flow externalAirDataFlow of AirDataSample from airDataSensor.airDataSampleOut.airDataSample to imaPlatform.airDataSampleBoundaryIn.airDataSample {
                @TracedTo {
                    req_id = "REQ-IMA-002";
                    flow_id = "externalAirDataFlow";
                }
            }

            allocate logicalFunctions.acquireAirData to imaPlatform.rdc {
                @TracedTo {
                    req_id = "REQ-IMA-002";
                    flow_id = "";
                }
            }
            allocate logicalFunctions.airDataMonitorState to imaPlatform.ccr.gpm {
                @TracedTo {
                    req_id = "REQ-IMA-001";
                    flow_id = "";
                }
            }
            allocate logicalFunctions.evaluateAirDataFault to imaPlatform.ccr.gpm {
                @TracedTo {
                    req_id = "REQ-IMA-001";
                    flow_id = "";
                }
            }
            allocate logicalFunctions.recordMaintenanceLog to imaPlatform.ccr.gpm {
                @TracedTo {
                    req_id = "REQ-IMA-006";
                    flow_id = "";
                }
            }

            satisfy Requirements::reqIma001 by imaPlatform.ccr;
            satisfy Requirements::reqIma002 by imaPlatform.rdc;
            satisfy Requirements::reqIma003 by imaPlatform;
            satisfy Requirements::reqIma004 by imaPlatform;
            satisfy Requirements::reqIma005 by imaPlatform.ccr.gpm;
            satisfy Requirements::reqIma006 by imaPlatform.ccr.gpm;
            satisfy Requirements::reqSysIma001 by imaPlatform;
        }
    }

    package Verification {
        verification def VerifyCcrHosting {
            @VerificationSpec {
                method = "Inspection";
                dal = "DAL-A";
            }
            objective {
                verify Requirements::reqIma001;
            }
        }
        verification def VerifyRdcAcquisition {
            @VerificationSpec {
                method = "Test";
                dal = "DAL-A";
            }
            objective {
                verify Requirements::reqIma002;
            }
        }
        verification def VerifyRdcToGpmRedundancy {
            @VerificationSpec {
                method = "Test";
                dal = "DAL-A";
            }
            objective {
                verify Requirements::reqIma003;
            }
        }
        verification def VerifyAirDataLatency {
            @VerificationSpec {
                method = "Analysis";
                dal = "DAL-A";
            }
            objective {
                verify Requirements::reqIma004;
            }
        }
        verification def VerifyGpmToCasAlert {
            @VerificationSpec {
                method = "Test";
                dal = "DAL-A";
            }
            objective {
                verify Requirements::reqIma005;
            }
        }
        verification def VerifyMaintenanceLogging {
            @VerificationSpec {
                method = "Demonstration";
                dal = "DAL-D";
            }
            objective {
                verify Requirements::reqIma006;
            }
        }
        verification def VerifyImaPlatform {
            @VerificationSpec {
                method = "Analysis";
                dal = "DAL-A";
            }
            objective {
                verify Requirements::reqSysIma001;
            }
        }

        verification verifyCcrHosting : VerifyCcrHosting;
        verification verifyRdcAcquisition : VerifyRdcAcquisition;
        verification verifyRdcToGpmRedundancy : VerifyRdcToGpmRedundancy;
        verification verifyAirDataLatency : VerifyAirDataLatency;
        verification verifyGpmToCasAlert : VerifyGpmToCasAlert;
        verification verifyMaintenanceLogging : VerifyMaintenanceLogging;
        verification verifyImaPlatform : VerifyImaPlatform;
    }
}

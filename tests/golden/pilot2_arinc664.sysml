package Pilot2_ARINC664_IMA {
    doc /* Golden Pilot 2: ARINC 664 Part 7 Integrated Modular Avionics (IMA) Architecture with DAL-A Dual-Switch Redundancy and DAL-D Maintenance Flow. */

    private import ScalarValues::*;
    private import RequirementDerivation::*;
    private import AvionicsLibrary::*;
    private import TraceabilityLibrary::*;

    package Requirements {
        requirement def ImaPlatformReq {
            doc /* The ARINC 664 IMA Platform shall acquire external air data and distribute flight-critical and maintenance data deterministically across the avionics network. */
        }

        requirement def CcrHostingReq {
            doc /* The CCR shall house the GPM and execute hosted air data monitoring and fault evaluation functions. */
        }

        requirement def RdcAcquisitionReq {
            doc /* When the external AirDataSensor outputs an AirDataSample, the RDC shall acquire the AirDataSample through the IMA Platform boundary port within 20 ms. */
        }

        requirement def RdcToGpmRedundancyReq {
            doc /* The RDC shall transmit AirDataFrame to the GPM over dual-redundant ARINC 664 ChannelA via ACS_A and ChannelB via ACS_B with no shared switch. */
        }

        requirement def AirDataLatencyReq {
            doc /* The end-to-end air data transport latency from RDC through ACS_A to GPM shall not exceed 100 ms. */
        }

        requirement def GpmToCasAlertReq {
            doc /* When the GPM detects an AirDataFault state, the GPM shall transmit a FlightAlert to the CAS over dual-redundant ARINC 664 ChannelA via ACS_A and ChannelB via ACS_B within 150 ms. */
        }

        requirement def MaintenanceLoggingReq {
            doc /* The GPM shall transmit non-critical MaintenanceLog records to the MaintenanceTerminal over a single ARINC 664 ChannelA link via ACS_A. */
        }

        requirement <'SYS-IMA-001'> sysImaReq : ImaPlatformReq {
            @Provenance {
                req_id = "SYS-IMA-001";
                req_version = "1.0";
                source_text_hash = "4f95f00dbc4655a2545db53f140b76160592c20a463ddb420282573247020936";
                rule_id = "ADT-REQ-001";
                approver_id = "ima_lead_eng";
                approval_timestamp = "2026-12-07T00:00:00Z";
                rationale = "Approved Pilot 2 top-level IMA platform baseline.";
            }
        }

        requirement <'REQ-IMA-001'> reqCcrHosting : CcrHostingReq {
            @Provenance {
                req_id = "REQ-IMA-001";
                req_version = "1.0";
                source_text_hash = "7a4fc4a95ac94eb63a4105469aa1e3079cecf1a5829c6fbd49af426e7546037e";
                rule_id = "ADT-DECOMP-001";
                approver_id = "ima_lead_eng";
                approval_timestamp = "2026-12-07T00:00:00Z";
                rationale = "Approved CCR/GPM containment and logical hosting.";
            }
        }

        requirement <'REQ-IMA-002'> reqRdcAcquisition : RdcAcquisitionReq {
            @Provenance {
                req_id = "REQ-IMA-002";
                req_version = "1.0";
                source_text_hash = "f98b0e0fa278ba53f284f3fc998a6c3e0bb26ee9940d5f10a6cdb621705a1a7f";
                rule_id = "ADT-BOUNDARY-001";
                approver_id = "ima_lead_eng";
                approval_timestamp = "2026-12-07T00:00:00Z";
                rationale = "Approved external sensor boundary acquisition within 20 ms.";
            }
        }

        requirement <'REQ-IMA-003'> reqRdcToGpmRedundancy : RdcToGpmRedundancyReq {
            @Provenance {
                req_id = "REQ-IMA-003";
                req_version = "1.0";
                source_text_hash = "6ce4ac5e3037365d7196e042a293c120b72c2539811ea1c9e71ba39d442ac3bc";
                rule_id = "ADT-ARINC664-REDUND-001";
                approver_id = "ima_lead_eng";
                approval_timestamp = "2026-12-07T00:00:00Z";
                rationale = "Approved dual-channel ACS_A/ACS_B routing for DAL-A AirDataFrame.";
            }
        }

        requirement <'REQ-IMA-004'> reqAirDataLatency : AirDataLatencyReq {
            @Provenance {
                req_id = "REQ-IMA-004";
                req_version = "1.0";
                source_text_hash = "50ab176931678c5dd182ab410d2a09a6f5f9e5b9db16a9e1c1f3f9b68d67b669";
                rule_id = "ADT-BUDGET-001";
                approver_id = "ima_lead_eng";
                approval_timestamp = "2026-12-07T00:00:00Z";
                rationale = "Approved 100 ms RDC-to-GPM latency budget.";
            }
        }

        requirement <'REQ-IMA-005'> reqGpmToCasAlert : GpmToCasAlertReq {
            @Provenance {
                req_id = "REQ-IMA-005";
                req_version = "1.0";
                source_text_hash = "b7e23879b2d6a6adc8c6e93c4cbebf043a1674de56472155ee54d142e9a7e4dd";
                rule_id = "ADT-FLOW-TIME-001";
                approver_id = "ima_lead_eng";
                approval_timestamp = "2026-12-07T00:00:00Z";
                rationale = "Approved DAL-A GPM-to-CAS FlightAlert dual-channel flow and 150 ms limit.";
            }
        }

        requirement <'REQ-IMA-006'> reqMaintenanceLogging : MaintenanceLoggingReq {
            @Provenance {
                req_id = "REQ-IMA-006";
                req_version = "1.0";
                source_text_hash = "2fc7fc073c58f03cf7bb73c7356c6e89f73b20c50ea9fbae176c29d489bddad8";
                rule_id = "ADT-FLOW-NONCRIT-001";
                approver_id = "ima_lead_eng";
                approval_timestamp = "2026-12-07T00:00:00Z";
                rationale = "Approved DAL-D non-critical maintenance log single-channel flow.";
            }
        }

        #derivation connection {
            end #original ::> sysImaReq;
            end #derive ::> reqCcrHosting;
        }
        #derivation connection {
            end #original ::> sysImaReq;
            end #derive ::> reqRdcAcquisition;
        }
        #derivation connection {
            end #original ::> sysImaReq;
            end #derive ::> reqRdcToGpmRedundancy;
        }
        #derivation connection {
            end #original ::> sysImaReq;
            end #derive ::> reqAirDataLatency;
        }
        #derivation connection {
            end #original ::> sysImaReq;
            end #derive ::> reqGpmToCasAlert;
        }
        #derivation connection {
            end #original ::> sysImaReq;
            end #derive ::> reqMaintenanceLogging;
        }
    }

    package Logical {
        item def AirDataSample;
        item def AirDataFrame :> ARINC664Frame;
        item def FlightAlert :> ARINC664Frame;
        item def MaintenanceLog :> ARINC664Frame;

        state def AirDataMonitorState {
            state Nominal;
            state AirDataFault;
        }

        action def AcquireAirData;
        action def EvaluateAirDataFault;
        action def RecordMaintenanceLog;

        part imaLogicalFunctions {
            exhibit state airDataMonitor : AirDataMonitorState;
            perform action acquireAirData : AcquireAirData;
            perform action evaluateAirDataFault : EvaluateAirDataFault;
            perform action recordMaintenanceLog : RecordMaintenanceLog;
        }
    }

    package Physical {
        private import Logical::*;

        port def AirDataSensorPort {
            out item sample : AirDataSample;
        }

        port def AirDataBusPort :> ARINC664Port {
            out item airData : AirDataFrame;
        }

        port def FlightAlertBusPort :> ARINC664Port {
            out item alert : FlightAlert;
        }

        port def MaintenanceBusPort :> ARINC664Port {
            out item log : MaintenanceLog;
        }

        part def AirDataSensor :> ExternalActor {
            port sampleOut : AirDataSensorPort;
        }

        part def ImaRdc :> RDC {
            port sampleIn : ~AirDataSensorPort;
            port airDataOutA : AirDataBusPort;
            port airDataOutB : AirDataBusPort;
        }

        part def ImaGpm :> GPM {
            port airDataInA : ~AirDataBusPort;
            port airDataInB : ~AirDataBusPort;
            port alertOutA : FlightAlertBusPort;
            port alertOutB : FlightAlertBusPort;
            port maintOutA : MaintenanceBusPort;
        }

        part def ImaCcr :> CCR {
            part gpm : ImaGpm {
                attribute :>> processingLatency = 35 [ms];
            }
        }

        part def ImaCoreSwitch :> ACS {
            port airDataIn : ~AirDataBusPort;
            port airDataOut : AirDataBusPort;
            port alertIn : ~FlightAlertBusPort;
            port alertOut : FlightAlertBusPort;
            port maintIn : ~MaintenanceBusPort;
            port maintOut : MaintenanceBusPort;
        }

        part def ImaCas :> LRU {
            port alertInA : ~FlightAlertBusPort;
            port alertInB : ~FlightAlertBusPort;
        }

        part def MaintenanceTerminal :> LRU {
            port maintInA : ~MaintenanceBusPort;
        }

        constraint def PathLatencyBudget {
            in actualLatency : DurationValue;
            in maxLatency : DurationValue;
            actualLatency <= maxLatency
        }

        part def IMAPlatform :> SystemOfInterest {
            port airDataBoundaryIn : ~AirDataSensorPort;

            part rdc : ImaRdc {
                attribute :>> processingLatency = 20 [ms];
            }

            part ccr : ImaCcr {
                attribute :>> processingLatency = 5 [ms];
            }

            part acsA : ImaCoreSwitch {
                attribute :>> switchId = "ACS_A";
                attribute :>> ChannelA = true;
                attribute :>> ChannelB = false;
                attribute :>> processingLatency = 15 [ms];
            }

            part acsB : ImaCoreSwitch {
                attribute :>> switchId = "ACS_B";
                attribute :>> ChannelA = false;
                attribute :>> ChannelB = true;
                attribute :>> processingLatency = 15 [ms];
            }

            part cas : ImaCas {
                attribute :>> processingLatency = 50 [ms];
            }

            part maintTerminal : MaintenanceTerminal {
                attribute :>> processingLatency = 25 [ms];
            }

            /* External sensor crosses SoI boundary port to RDC */
            bind airDataBoundaryIn = rdc.sampleIn;

            /* DAL-A AirDataFrame: RDC -> ACS_A -> GPM (ChannelA) & RDC -> ACS_B -> GPM (ChannelB) */
            connect rdc.airDataOutA to acsA.airDataIn;
            connect acsA.airDataOut to ccr.gpm.airDataInA;
            flow airDataChAIn of AirDataFrame from rdc.airDataOutA.airData to acsA.airDataIn.airData {
                @FlowAssurance {
                    dal = "DAL-A";
                    ChannelA = true;
                    ChannelB = true;
                    switchA = "ACS_A";
                    switchB = "ACS_B";
                }
            }
            flow airDataChAOut of AirDataFrame from acsA.airDataOut.airData to ccr.gpm.airDataInA.airData {
                @FlowAssurance {
                    dal = "DAL-A";
                    ChannelA = true;
                    ChannelB = true;
                    switchA = "ACS_A";
                    switchB = "ACS_B";
                }
            }

            connect rdc.airDataOutB to acsB.airDataIn;
            connect acsB.airDataOut to ccr.gpm.airDataInB;
            flow airDataChBIn of AirDataFrame from rdc.airDataOutB.airData to acsB.airDataIn.airData {
                @FlowAssurance {
                    dal = "DAL-A";
                    ChannelA = true;
                    ChannelB = true;
                    switchA = "ACS_A";
                    switchB = "ACS_B";
                }
            }
            flow airDataChBOut of AirDataFrame from acsB.airDataOut.airData to ccr.gpm.airDataInB.airData {
                @FlowAssurance {
                    dal = "DAL-A";
                    ChannelA = true;
                    ChannelB = true;
                    switchA = "ACS_A";
                    switchB = "ACS_B";
                }
            }

            /* DAL-A FlightAlert: GPM -> ACS_A -> CAS (ChannelA) & GPM -> ACS_B -> CAS (ChannelB) */
            connect ccr.gpm.alertOutA to acsA.alertIn;
            connect acsA.alertOut to cas.alertInA;
            flow alertChAIn of FlightAlert from ccr.gpm.alertOutA.alert to acsA.alertIn.alert {
                @FlowAssurance {
                    dal = "DAL-A";
                    ChannelA = true;
                    ChannelB = true;
                    switchA = "ACS_A";
                    switchB = "ACS_B";
                }
            }
            flow alertChAOut of FlightAlert from acsA.alertOut.alert to cas.alertInA.alert {
                @FlowAssurance {
                    dal = "DAL-A";
                    ChannelA = true;
                    ChannelB = true;
                    switchA = "ACS_A";
                    switchB = "ACS_B";
                }
            }

            connect ccr.gpm.alertOutB to acsB.alertIn;
            connect acsB.alertOut to cas.alertInB;
            flow alertChBIn of FlightAlert from ccr.gpm.alertOutB.alert to acsB.alertIn.alert {
                @FlowAssurance {
                    dal = "DAL-A";
                    ChannelA = true;
                    ChannelB = true;
                    switchA = "ACS_A";
                    switchB = "ACS_B";
                }
            }
            flow alertChBOut of FlightAlert from acsB.alertOut.alert to cas.alertInB.alert {
                @FlowAssurance {
                    dal = "DAL-A";
                    ChannelA = true;
                    ChannelB = true;
                    switchA = "ACS_A";
                    switchB = "ACS_B";
                }
            }

            /* DAL-D Non-Critical MaintenanceLog: Single ChannelA via ACS_A ONLY (Exempt from MH-09) */
            connect ccr.gpm.maintOutA to acsA.maintIn;
            connect acsA.maintOut to maintTerminal.maintInA;
            flow maintChAIn of MaintenanceLog from ccr.gpm.maintOutA.log to acsA.maintIn.log {
                @FlowAssurance {
                    dal = "DAL-D";
                    ChannelA = true;
                    ChannelB = false;
                    switchA = "ACS_A";
                    switchB = "";
                }
            }
            flow maintChAOut of MaintenanceLog from acsA.maintOut.log to maintTerminal.maintInA.log {
                @FlowAssurance {
                    dal = "DAL-D";
                    ChannelA = true;
                    ChannelB = false;
                    switchA = "ACS_A";
                    switchB = "";
                }
            }

            /* Bound Quantitative Timing Constraints */
            /* 1. RDC acquisition: 20 ms <= 20 ms (margin 0 ms) */
            assert constraint rdcAcquisitionBudget : PathLatencyBudget {
                in actualLatency = rdc.processingLatency;
                in maxLatency = 20 [ms];
            }

            /* 2. RDC -> ACS_A -> GPM: 20 + 15 + 35 = 70 ms <= 100 ms (margin +30 ms) */
            assert constraint airDataLatencyBudget : PathLatencyBudget {
                in actualLatency = rdc.processingLatency + acsA.processingLatency + ccr.gpm.processingLatency;
                in maxLatency = 100 [ms];
            }

            /* 3. GPM -> ACS_A -> CAS: 35 + 15 + 50 = 100 ms <= 150 ms (margin +50 ms) */
            assert constraint flightAlertLatencyBudget : PathLatencyBudget {
                in actualLatency = ccr.gpm.processingLatency + acsA.processingLatency + cas.processingLatency;
                in maxLatency = 150 [ms];
            }
        }

        part imaContext {
            part airDataSensor : AirDataSensor;
            part imaPlatform : IMAPlatform;

            connect airDataSensor.sampleOut to imaPlatform.airDataBoundaryIn;
            flow externalAirDataFlow of AirDataSample from airDataSensor.sampleOut.sample to imaPlatform.airDataBoundaryIn.sample;

            /* Logical-to-Physical Allocations */
            allocate imaLogicalFunctions.acquireAirData to imaPlatform.rdc;
            allocate imaLogicalFunctions.airDataMonitor to imaPlatform.ccr.gpm;
            allocate imaLogicalFunctions.evaluateAirDataFault to imaPlatform.ccr.gpm;
            allocate imaLogicalFunctions.recordMaintenanceLog to imaPlatform.ccr.gpm;

            /* Requirement Satisfaction */
            satisfy Requirements::sysImaReq by imaPlatform;
            satisfy Requirements::reqCcrHosting by imaPlatform.ccr;
            satisfy Requirements::reqRdcAcquisition by imaPlatform.rdc;
            satisfy Requirements::reqRdcToGpmRedundancy by imaPlatform;
            satisfy Requirements::reqAirDataLatency by imaPlatform;
            satisfy Requirements::reqGpmToCasAlert by imaPlatform.ccr.gpm;
            satisfy Requirements::reqMaintenanceLogging by imaPlatform.ccr.gpm;
        }
    }

    package Verification {
        verification def VerifyImaPlatform {
            @VerificationSpec { method = "Analysis"; dal = "DAL-A"; }
            objective { verify Requirements::sysImaReq; }
        }
        verification def VerifyCcrHosting {
            @VerificationSpec { method = "Inspection"; dal = "DAL-A"; }
            objective { verify Requirements::reqCcrHosting; }
        }
        verification def VerifyRdcAcquisition {
            @VerificationSpec { method = "Test"; dal = "DAL-A"; }
            objective { verify Requirements::reqRdcAcquisition; }
        }
        verification def VerifyRdcToGpmRedundancy {
            @VerificationSpec { method = "Test"; dal = "DAL-A"; }
            objective { verify Requirements::reqRdcToGpmRedundancy; }
        }
        verification def VerifyAirDataLatency {
            @VerificationSpec { method = "Analysis"; dal = "DAL-A"; }
            objective { verify Requirements::reqAirDataLatency; }
        }
        verification def VerifyGpmToCasAlert {
            @VerificationSpec { method = "Test"; dal = "DAL-A"; }
            objective { verify Requirements::reqGpmToCasAlert; }
        }
        verification def VerifyMaintenanceLogging {
            @VerificationSpec { method = "Demonstration"; dal = "DAL-D"; }
            objective { verify Requirements::reqMaintenanceLogging; }
        }

        verification verifyImaPlatform : VerifyImaPlatform;
        verification verifyCcrHosting : VerifyCcrHosting;
        verification verifyRdcAcquisition : VerifyRdcAcquisition;
        verification verifyRdcToGpmRedundancy : VerifyRdcToGpmRedundancy;
        verification verifyAirDataLatency : VerifyAirDataLatency;
        verification verifyGpmToCasAlert : VerifyGpmToCasAlert;
        verification verifyMaintenanceLogging : VerifyMaintenanceLogging;
    }
}

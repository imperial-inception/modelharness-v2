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

package Pilot1_FMC_CAS_Compiled {
    doc /* Deterministically compiled by ModelHarness v2 (SoI: AlertSystem, Approver: chief_systems_eng). */

    private import ScalarValues::*;
    private import RequirementDerivation::*;
    private import AvionicsLibrary::*;
    private import TraceabilityLibrary::*;

    package Requirements {
        requirement def ReqFmc001Req {
            doc /* When the FMC detects a sensor failure, the FMC shall transmit a Failure Alert to the CAS within 200 ms. */
        }
        requirement def SysAlert001Req {
            doc /* The Avionics Alert System shall notify the flight crew of critical sensor failures within certified latency limits. */
        }

        requirement <'REQ-FMC-001'> reqFmc001 : ReqFmc001Req {
            @Provenance {
                req_id = "REQ-FMC-001";
                req_version = "1.0";
                source_text_hash = "4ff4c0a7be3e1e59a4562311a63931c96fb0e98e76dd12164a6c6f1883a01110";
                rule_id = "ADT-CON-001";
                approver_id = "chief_systems_eng";
                approval_timestamp = "2026-12-07T00:00:00Z";
                rationale = "Approved Pilot 1 Gate 1 signed baseline.";
            }
        }
        requirement <'SYS-ALERT-001'> reqSysAlert001 : SysAlert001Req {
            @Provenance {
                req_id = "SYS-ALERT-001";
                req_version = "1.0";
                source_text_hash = "21f93f01dd5c014b03f29fbb0ea71677353958cf6b0785e5c135b43c91591148";
                rule_id = "ADT-REQ-001";
                approver_id = "chief_systems_eng";
                approval_timestamp = "2026-12-07T00:00:00Z";
                rationale = "Approved Pilot 1 Gate 1 signed baseline.";
            }
        }

        #derivation connection {
            end #original ::> reqSysAlert001;
            end #derive ::> reqFmc001;
        }
    }

    package Logical {
        item def FailureAlert :> ARINC664Frame;
        item def SensorFaultSignal;

        state def SensorHealthState {
            state Normal;
            state SensorFailure;
        }
        action def DetectSensorFailure;
        action def TransmitFailureAlert;

        part logicalFunctions {
            exhibit state sensorHealthState : SensorHealthState;
            perform action detectSensorFailure : DetectSensorFailure;
            perform action transmitFailureAlert : TransmitFailureAlert;
        }
    }

    package Physical {
        private import Logical::*;

        port def AlertPort :> ARINC664Port {
            out item failureAlert : FailureAlert;
        }
        port def SensorFaultPort {
            out item sensorFaultSignal : SensorFaultSignal;
        }

        part def AirDataSensor :> ExternalActor {
            port sensorFaultSignalOut : SensorFaultPort;
        }
        part def CAS :> LRU {
            port failureAlertInA : ~AlertPort;
            port failureAlertInB : ~AlertPort;
        }
        part def CoreSwitch :> ACS {
            port failureAlertIn : ~AlertPort;
            port failureAlertOut : AlertPort;
        }
        part def FMC :> LRU {
            port failureAlertOutA : AlertPort;
            port failureAlertOutB : AlertPort;
            port sensorFaultSignalIn : ~SensorFaultPort;
        }

        constraint def LatencyLeBudgetConstraint {
            in actualValue : DurationValue;
            in maxValue : DurationValue;
            actualValue <= maxValue
        }

        part def AlertSystem :> SystemOfInterest {
            port sensorFaultSignalBoundaryIn : ~SensorFaultPort;
            part acsA : CoreSwitch {
                attribute :>> switchId = "ACS_A";
                attribute :>> ChannelA = true;
                attribute :>> ChannelB = false;
                attribute :>> processingLatency = 50 [ms];
            }
            part acsB : CoreSwitch {
                attribute :>> switchId = "ACS_B";
                attribute :>> ChannelA = false;
                attribute :>> ChannelB = true;
                attribute :>> processingLatency = 50 [ms];
            }
            part cas : CAS {
                attribute :>> processingLatency = 60 [ms];
            }
            part fmc : FMC {
                attribute :>> processingLatency = 40 [ms];
            }

            bind sensorFaultSignalBoundaryIn = fmc.sensorFaultSignalIn;

            connect acsA.failureAlertOut to cas.failureAlertInA;
            connect acsB.failureAlertOut to cas.failureAlertInB;
            connect fmc.failureAlertOutA to acsA.failureAlertIn;
            connect fmc.failureAlertOutB to acsB.failureAlertIn;

            flow alertFlowChAIn of FailureAlert from fmc.failureAlertOutA.failureAlert to acsA.failureAlertIn.failureAlert {
                @FlowAssurance {
                    dal = "DAL-A";
                    ChannelA = true;
                    ChannelB = true;
                    switchA = "ACS_A";
                    switchB = "ACS_B";
                }
                @TracedTo {
                    req_id = "REQ-FMC-001";
                    flow_id = "alertFlow";
                }
            }
            flow alertFlowChAOut of FailureAlert from acsA.failureAlertOut.failureAlert to cas.failureAlertInA.failureAlert {
                @FlowAssurance {
                    dal = "DAL-A";
                    ChannelA = true;
                    ChannelB = true;
                    switchA = "ACS_A";
                    switchB = "ACS_B";
                }
                @TracedTo {
                    req_id = "REQ-FMC-001";
                    flow_id = "alertFlow";
                }
            }
            flow alertFlowChBIn of FailureAlert from fmc.failureAlertOutB.failureAlert to acsB.failureAlertIn.failureAlert {
                @FlowAssurance {
                    dal = "DAL-A";
                    ChannelA = true;
                    ChannelB = true;
                    switchA = "ACS_A";
                    switchB = "ACS_B";
                }
                @TracedTo {
                    req_id = "REQ-FMC-001";
                    flow_id = "alertFlow";
                }
            }
            flow alertFlowChBOut of FailureAlert from acsB.failureAlertOut.failureAlert to cas.failureAlertInB.failureAlert {
                @FlowAssurance {
                    dal = "DAL-A";
                    ChannelA = true;
                    ChannelB = true;
                    switchA = "ACS_A";
                    switchB = "ACS_B";
                }
                @TracedTo {
                    req_id = "REQ-FMC-001";
                    flow_id = "alertFlow";
                }
            }

            assert constraint fmcToCasLatency : LatencyLeBudgetConstraint {
                @TracedTo {
                    req_id = "REQ-FMC-001";
                    flow_id = "alertFlow";
                }
                in actualValue = fmc.processingLatency + acsA.processingLatency + cas.processingLatency;
                in maxValue = 200 [ms];
            }
        }

        part systemContext {
            part airDataSensor : AirDataSensor;
            part alertSystem : AlertSystem;

            connect airDataSensor.sensorFaultSignalOut to alertSystem.sensorFaultSignalBoundaryIn;
            flow sensorFaultFlow of SensorFaultSignal from airDataSensor.sensorFaultSignalOut.sensorFaultSignal to alertSystem.sensorFaultSignalBoundaryIn.sensorFaultSignal {
                @TracedTo {
                    req_id = "REQ-FMC-001";
                    flow_id = "sensorFaultFlow";
                }
            }

            allocate logicalFunctions.detectSensorFailure to alertSystem.fmc {
                @TracedTo {
                    req_id = "REQ-FMC-001";
                    flow_id = "";
                }
            }
            allocate logicalFunctions.sensorHealthState to alertSystem.fmc {
                @TracedTo {
                    req_id = "REQ-FMC-001";
                    flow_id = "";
                }
            }
            allocate logicalFunctions.transmitFailureAlert to alertSystem.fmc {
                @TracedTo {
                    req_id = "REQ-FMC-001";
                    flow_id = "";
                }
            }

            satisfy Requirements::reqFmc001 by alertSystem.fmc;
            satisfy Requirements::reqSysAlert001 by alertSystem;
        }
    }

    package Verification {
        verification def VerifyFmcFailureAlert {
            @VerificationSpec {
                method = "Test";
                dal = "DAL-A";
            }
            objective {
                verify Requirements::reqFmc001;
            }
        }
        verification def VerifySystemAlert {
            @VerificationSpec {
                method = "Test";
                dal = "DAL-A";
            }
            objective {
                verify Requirements::reqSysAlert001;
            }
        }

        verification verifyFmcFailureAlert : VerifyFmcFailureAlert;
        verification verifySystemAlert : VerifySystemAlert;
    }
}

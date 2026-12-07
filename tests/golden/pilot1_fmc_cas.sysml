package Pilot1_FMC_CAS {
    doc /* Golden Pilot 1: FMC Sensor Failure Detection and Failure Alert Transmission to CAS within 200 ms (DAL-A). */

    private import ScalarValues::*;
    private import RequirementDerivation::*;
    private import AvionicsLibrary::*;
    private import TraceabilityLibrary::*;

    package Requirements {
        requirement def SystemAlertReq {
            doc /* The Avionics Alert System shall notify the flight crew of critical sensor failures within certified latency limits. */
        }

        requirement def FmcFailureAlertReq {
            doc /* When the FMC detects a sensor failure, the FMC shall transmit a Failure Alert to the CAS within 200 ms. */
        }

        requirement <'SYS-ALERT-001'> sysAlertReq : SystemAlertReq {
            @Provenance {
                req_id = "SYS-ALERT-001";
                req_version = "1.0";
                source_text_hash = "21f93f01dd5c014b03f29fbb0ea71677353958cf6b0785e5c135b43c91591148";
                rule_id = "ADT-REQ-001";
                approver_id = "chief_systems_eng";
                approval_timestamp = "2026-12-07T00:00:00Z";
                rationale = "Approved Pilot 1 top-level alert baseline.";
            }
        }

        requirement <'REQ-FMC-001'> fmcFailureAlertReq : FmcFailureAlertReq {
            @Provenance {
                req_id = "REQ-FMC-001";
                req_version = "1.0";
                source_text_hash = "4ff4c0a7be3e1e59a4562311a63931c96fb0e98e76dd12164a6c6f1883a01110";
                rule_id = "ADT-FLOW-TIME-001";
                approver_id = "chief_systems_eng";
                approval_timestamp = "2026-12-07T00:00:00Z";
                rationale = "Approved Pilot 1 compound trigger, directed flow, and 200 ms latency budget.";
            }
        }

        #derivation connection {
            end #original ::> sysAlertReq;
            end #derive ::> fmcFailureAlertReq;
        }
    }

    package Logical {
        item def SensorFaultSignal;
        item def FailureAlert :> ARINC664Frame;

        state def SensorHealthState {
            state Normal;
            state SensorFailure;
        }

        action def DetectSensorFailure;
        action def TransmitFailureAlert;

        part alertLogicalBehavior {
            exhibit state sensorHealth : SensorHealthState;
            perform action detectSensorFailure : DetectSensorFailure;
            perform action transmitFailureAlert : TransmitFailureAlert;
        }
    }

    package Physical {
        private import Logical::*;

        port def SensorFaultPort {
            out item fault : SensorFaultSignal;
        }

        port def AlertPort :> ARINC664Port {
            out item alert : FailureAlert;
        }

        part def AirDataSensor :> ExternalActor {
            port faultOut : SensorFaultPort;
        }

        part def FMC :> LRU {
            port faultIn : ~SensorFaultPort;
            port alertOutA : AlertPort;
            port alertOutB : AlertPort;
        }

        part def CAS :> LRU {
            port alertInA : ~AlertPort;
            port alertInB : ~AlertPort;
        }

        part def AlertCoreSwitch :> ACS {
            port alertIn : ~AlertPort;
            port alertOut : AlertPort;
        }

        constraint def AlertLatencyBudget {
            in actualLatency : DurationValue;
            in maxLatency : DurationValue;
            actualLatency <= maxLatency
        }

        part def AlertSystem :> SystemOfInterest {
            port sensorBoundaryIn : ~SensorFaultPort;

            part fmc : FMC {
                attribute :>> processingLatency = 40 [ms];
            }

            part acsA : AlertCoreSwitch {
                attribute :>> switchId = "ACS_A";
                attribute :>> ChannelA = true;
                attribute :>> ChannelB = false;
                attribute :>> processingLatency = 50 [ms];
            }

            part acsB : AlertCoreSwitch {
                attribute :>> switchId = "ACS_B";
                attribute :>> ChannelA = false;
                attribute :>> ChannelB = true;
                attribute :>> processingLatency = 50 [ms];
            }

            part cas : CAS {
                attribute :>> processingLatency = 60 [ms];
            }

            /* Boundary port delegation into internal FMC */
            bind sensorBoundaryIn = fmc.faultIn;

            /* Redundant DAL-A ChannelA path via ACS_A */
            connect fmc.alertOutA to acsA.alertIn;
            connect acsA.alertOut to cas.alertInA;
            flow alertFlowChA of FailureAlert from fmc.alertOutA.alert to acsA.alertIn.alert {
                @FlowAssurance {
                    dal = "DAL-A";
                    ChannelA = true;
                    ChannelB = true;
                    switchA = "ACS_A";
                    switchB = "ACS_B";
                }
            }
            flow alertFlowChAOut of FailureAlert from acsA.alertOut.alert to cas.alertInA.alert {
                @FlowAssurance {
                    dal = "DAL-A";
                    ChannelA = true;
                    ChannelB = true;
                    switchA = "ACS_A";
                    switchB = "ACS_B";
                }
            }

            /* Redundant DAL-A ChannelB path via ACS_B */
            connect fmc.alertOutB to acsB.alertIn;
            connect acsB.alertOut to cas.alertInB;
            flow alertFlowChB of FailureAlert from fmc.alertOutB.alert to acsB.alertIn.alert {
                @FlowAssurance {
                    dal = "DAL-A";
                    ChannelA = true;
                    ChannelB = true;
                    switchA = "ACS_A";
                    switchB = "ACS_B";
                }
            }
            flow alertFlowChBOut of FailureAlert from acsB.alertOut.alert to cas.alertInB.alert {
                @FlowAssurance {
                    dal = "DAL-A";
                    ChannelA = true;
                    ChannelB = true;
                    switchA = "ACS_A";
                    switchB = "ACS_B";
                }
            }

            /* Bound quantitative timing constraint: 40 + 50 + 60 = 150 ms <= 200 ms */
            assert constraint fmcToCasLatency : AlertLatencyBudget {
                in actualLatency = fmc.processingLatency + acsA.processingLatency + cas.processingLatency;
                in maxLatency = 200 [ms];
            }
        }

        part systemContext {
            part airDataSensor : AirDataSensor;
            part alertSystem : AlertSystem;

            /* External actor crosses SoI boundary port only */
            connect airDataSensor.faultOut to alertSystem.sensorBoundaryIn;
            flow sensorFaultFlow of SensorFaultSignal from airDataSensor.faultOut.fault to alertSystem.sensorBoundaryIn.fault;

            /* Logical-to-Physical Allocations */
            allocate alertLogicalBehavior.sensorHealth to alertSystem.fmc;
            allocate alertLogicalBehavior.detectSensorFailure to alertSystem.fmc;
            allocate alertLogicalBehavior.transmitFailureAlert to alertSystem.fmc;

            /* Requirement Satisfaction */
            satisfy Requirements::sysAlertReq by alertSystem;
            satisfy Requirements::fmcFailureAlertReq by alertSystem.fmc;
        }
    }

    package Verification {
        verification def VerifySystemAlert {
            @VerificationSpec {
                method = "Test";
                dal = "DAL-A";
            }
            objective {
                verify Requirements::sysAlertReq;
            }
        }

        verification def VerifyFmcFailureAlert {
            @VerificationSpec {
                method = "Test";
                dal = "DAL-A";
            }
            objective {
                verify Requirements::fmcFailureAlertReq;
            }
        }

        verification verifySystemAlert : VerifySystemAlert;
        verification verifyFmcFailureAlert : VerifyFmcFailureAlert;
    }
}

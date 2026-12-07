package Broken_MH09_DalASingleSwitchSpof {
    doc /* Fault Injection MH-09: DAL-A redundant ChannelA & ChannelB paths share a single physical switch ACS_A (SPOF). */

    private import ScalarValues::*;
    private import AvionicsLibrary::*;
    private import TraceabilityLibrary::*;

    package Requirements {
        requirement def RedundReq { doc /* DAL-A FailureAlert shall traverse independent switches. */ }
        requirement <'SYS-B09-001'> redundReq : RedundReq;
    }

    package Physical {
        item def FailureAlert :> ARINC664Frame;
        port def AlertPort :> ARINC664Port {
            out item alert : FailureAlert;
        }
        part def FMC :> LRU {
            port alertOutA : AlertPort;
            port alertOutB : AlertPort;
        }
        part def CAS :> LRU {
            port alertInA : ~AlertPort;
            port alertInB : ~AlertPort;
        }
        part def SingleCoreSwitch :> ACS {
            port alertInA : ~AlertPort;
            port alertOutA : AlertPort;
            port alertInB : ~AlertPort;
            port alertOutB : AlertPort;
        }

        part alertSystem {
            part fmc : FMC;
            part acsA : SingleCoreSwitch {
                attribute :>> switchId = "ACS_A";
                attribute :>> ChannelA = true;
                attribute :>> ChannelB = true;
            }
            part cas : CAS;

            /* DEFECT: Both ChannelA and ChannelB route through the SAME physical switch acsA! */
            connect fmc.alertOutA to acsA.alertInA;
            connect acsA.alertOutA to cas.alertInA;
            connect fmc.alertOutB to acsA.alertInB;
            connect acsA.alertOutB to cas.alertInB;

            flow alertChA of FailureAlert from fmc.alertOutA.alert to acsA.alertInA.alert {
                @FlowAssurance {
                    dal = "DAL-A";
                    ChannelA = true;
                    ChannelB = true;
                    switchA = "ACS_A";
                    switchB = "ACS_A";
                }
            }
            flow alertChB of FailureAlert from fmc.alertOutB.alert to acsA.alertInB.alert {
                @FlowAssurance {
                    dal = "DAL-A";
                    ChannelA = true;
                    ChannelB = true;
                    switchA = "ACS_A";
                    switchB = "ACS_A";
                }
            }

            satisfy Requirements::redundReq by fmc;
        }
    }

    package Verification {
        verification def VerifyRedund {
            @VerificationSpec { method = "Test"; dal = "DAL-A"; }
            objective { verify Requirements::redundReq; }
        }
        verification verifyRedund : VerifyRedund;
    }
}

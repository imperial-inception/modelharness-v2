package Broken_MH03_SenderConjugated {
    doc /* Fault Injection MH-03: Sender FMC erroneously conjugates outgoing AlertPort with ~. */

    private import ScalarValues::*;
    private import AvionicsLibrary::*;
    private import TraceabilityLibrary::*;

    package Requirements {
        requirement def AlertReq { doc /* FMC transmits alert to CAS. */ }
        requirement <'SYS-B03B-001'> alertReq : AlertReq;
    }

    package Physical {
        item def FailureAlert :> ARINC664Frame;
        port def AlertPort :> ARINC664Port {
            out item alert : FailureAlert;
        }
        part def FMC :> LRU {
            /* DEFECT: Sender port should NOT be conjugated when AlertPort declares out item! */
            port alertOut : ~AlertPort;
        }
        part def CAS :> LRU {
            port alertIn : ~AlertPort;
        }
        part alertAssembly {
            part fmc : FMC;
            part cas : CAS;
            connect fmc.alertOut to cas.alertIn;
            flow invertedSenderFlow of FailureAlert from fmc.alertOut.alert to cas.alertIn.alert;
            satisfy Requirements::alertReq by fmc;
        }
    }

    package Verification {
        verification def VerifyAlert {
            @VerificationSpec { method = "Test"; dal = "DAL-A"; }
            objective { verify Requirements::alertReq; }
        }
        verification verifyAlert : VerifyAlert;
    }
}

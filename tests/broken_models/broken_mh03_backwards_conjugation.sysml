package Broken_MH03_BackwardsConjugation {
    doc /* Fault Injection MH-03: Receiver CAS uses non-conjugated AlertPort (missing ~) like AeroSEC Slide 7. */

    private import ScalarValues::*;
    private import AvionicsLibrary::*;
    private import TraceabilityLibrary::*;

    package Requirements {
        requirement def AlertReq { doc /* FMC transmits alert to CAS. */ }
        requirement <'SYS-B03-001'> alertReq : AlertReq;
    }

    package Physical {
        item def FailureAlert :> ARINC664Frame;
        port def AlertPort :> ARINC664Port {
            out item alert : FailureAlert;
        }
        part def FMC :> LRU {
            port alertOut : AlertPort;
        }
        part def CAS :> LRU {
            /* DEFECT: Missing ~ conjugation on receiver port! */
            port alertIn : AlertPort;
        }
        part alertAssembly {
            part fmc : FMC;
            part cas : CAS;
            connect fmc.alertOut to cas.alertIn;
            flow badAlertFlow of FailureAlert from fmc.alertOut.alert to cas.alertIn.alert;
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

package Broken_MH04_PayloadMismatch {
    doc /* Fault Injection MH-04: Flow declares incompatible payload type WrongTelemetry over FailureAlert ports. */

    private import ScalarValues::*;
    private import AvionicsLibrary::*;
    private import TraceabilityLibrary::*;

    package Requirements {
        requirement def AlertReq { doc /* FMC transmits alert to CAS. */ }
        requirement <'SYS-B04-001'> alertReq : AlertReq;
    }

    package Physical {
        item def FailureAlert :> ARINC664Frame;
        item def WrongTelemetry;

        port def AlertPort :> ARINC664Port {
            out item alert : FailureAlert;
        }
        part def FMC :> LRU {
            port alertOut : AlertPort;
        }
        part def CAS :> LRU {
            port alertIn : ~AlertPort;
        }
        part alertAssembly {
            part fmc : FMC;
            part cas : CAS;
            connect fmc.alertOut to cas.alertIn;
            /* DEFECT: Flow payload WrongTelemetry does not match port item type FailureAlert */
            flow mismatchedFlow of WrongTelemetry from fmc.alertOut.alert to cas.alertIn.alert;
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

package Broken_MH07_FloatingConstraint {
    doc /* Fault Injection MH-07: Declares floating unbound constraint def never bound to any part/action/flow. */

    private import ScalarValues::*;
    private import AvionicsLibrary::*;
    private import TraceabilityLibrary::*;

    package Requirements {
        requirement def LatencyReq { doc /* Latency shall stay bounded. */ }
        requirement <'SYS-B07-001'> latReq : LatencyReq;
    }

    package Physical {
        /* DEFECT: Floating constraint def never bound via assert constraint or usage */
        constraint def FloatingUnboundLatency {
            in actualLatency : DurationValue;
            in maxLatency : DurationValue;
            actualLatency <= maxLatency
        }

        part def FMC :> LRU {
            attribute :>> processingLatency = 40 [ms];
        }
        part system {
            part fmc : FMC;
            satisfy Requirements::latReq by fmc;
        }
    }

    package Verification {
        verification def VerifyLat {
            @VerificationSpec { method = "Analysis"; dal = "DAL-A"; }
            objective { verify Requirements::latReq; }
        }
        verification verifyLat : VerifyLat;
    }
}

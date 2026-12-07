package Broken_MH10_MixedUnitsExceeded {
    doc /* Fault Injection MH-10 (Unit Conversion): 0.15 [s] + 60 [ms] + 20 [ms] = 230 ms > 200 ms (margin -30 ms). */

    private import ScalarValues::*;
    private import AvionicsLibrary::*;
    private import TraceabilityLibrary::*;

    package Requirements {
        requirement def LatencyReq { doc /* Alert latency across mixed SI units shall not exceed 200 ms. */ }
        requirement <'SYS-B10U-001'> latencyReq : LatencyReq;
    }

    package Physical {
        part def FMC :> LRU;
        part def Switch :> ACS;
        part def CAS :> LRU;

        constraint def AlertLatencyBudget {
            in actualLatency : DurationValue;
            in maxLatency : DurationValue;
            actualLatency <= maxLatency
        }

        part alertSystem {
            part fmc : FMC {
                /* 0.15 s = 150 ms */
                attribute :>> processingLatency = 0.15 [s];
            }
            part acsA : Switch {
                attribute :>> processingLatency = 60 [ms];
            }
            part cas : CAS {
                attribute :>> processingLatency = 20 [ms];
            }

            /* DEFECT: 150 ms + 60 ms + 20 ms = 230 ms > 200 ms (margin: -30 ms) */
            assert constraint mixedUnitLatency : AlertLatencyBudget {
                in actualLatency = fmc.processingLatency + acsA.processingLatency + cas.processingLatency;
                in maxLatency = 200 [ms];
            }

            satisfy Requirements::latencyReq by fmc;
        }
    }

    package Verification {
        verification def VerifyLatency {
            @VerificationSpec { method = "Analysis"; dal = "DAL-A"; }
            objective { verify Requirements::latencyReq; }
        }
        verification verifyLatency : VerifyLatency;
    }
}

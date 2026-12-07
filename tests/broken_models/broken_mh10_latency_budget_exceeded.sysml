package Broken_MH10_LatencyExceeded {
    doc /* Fault Injection MH-10: End-to-end latency 40 ms + 60 ms + 120 ms = 220 ms > 200 ms (margin -20 ms). */

    private import ScalarValues::*;
    private import AvionicsLibrary::*;
    private import TraceabilityLibrary::*;

    package Requirements {
        requirement def LatencyReq { doc /* Alert end-to-end latency shall not exceed 200 ms. */ }
        requirement <'SYS-B10-001'> latencyReq : LatencyReq;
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
                attribute :>> processingLatency = 40 [ms];
            }
            part acsA : Switch {
                attribute :>> processingLatency = 60 [ms];
            }
            part cas : CAS {
                attribute :>> processingLatency = 120 [ms];
            }

            /* DEFECT: 40 ms + 60 ms + 120 ms = 220 ms > 200 ms -> VIOLATED (margin: -20 ms) */
            assert constraint fmcToCasLatency : AlertLatencyBudget {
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

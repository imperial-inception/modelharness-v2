package Broken_MH05_UnsatisfiedReq {
    doc /* Fault Injection MH-05: Requirement has no satisfy relationship. */

    private import ScalarValues::*;
    private import AvionicsLibrary::*;
    private import TraceabilityLibrary::*;

    package Requirements {
        requirement def UnsatisfiedReq { doc /* Unsatisfied requirement. */ }
        requirement <'SYS-B05-001'> orphanSatReq : UnsatisfiedReq;
    }

    package Physical {
        part def FMC :> LRU;
        part system {
            part fmc : FMC;
            /* DEFECT: Missing satisfy Requirements::orphanSatReq by fmc; */
        }
    }

    package Verification {
        verification def VerifyOrphan {
            @VerificationSpec { method = "Test"; dal = "DAL-A"; }
            objective { verify Requirements::orphanSatReq; }
        }
        verification verifyOrphan : VerifyOrphan;
    }
}

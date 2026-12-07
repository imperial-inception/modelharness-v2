package Broken_MH12_MissingProvenance {
    doc /* Fault Injection MH-12: Hand-written Cameo-style model without @Provenance (PASS in general, FAIL MH-12 in strict). */

    private import ScalarValues::*;
    private import RequirementDerivation::*;
    private import AvionicsLibrary::*;
    private import TraceabilityLibrary::*;

    package Requirements {
        requirement def ParentReq { doc /* Top-level alert requirement. */ }
        requirement def ChildReq { doc /* Derived alert requirement without @Provenance metadata. */ }

        requirement <'SYS-ALERT-001'> sysAlertReq : ParentReq;
        requirement <'REQ-FMC-001'> fmcAlertReq : ChildReq;

        #derivation connection {
            end #original ::> sysAlertReq;
            end #derive ::> fmcAlertReq;
        }
    }

    package Physical {
        part def FMC :> LRU;
        part system {
            part fmc : FMC;
            satisfy Requirements::sysAlertReq by fmc;
            satisfy Requirements::fmcAlertReq by fmc;
        }
    }

    package Verification {
        verification def VerifyParent {
            @VerificationSpec { method = "Test"; dal = "DAL-A"; }
            objective { verify Requirements::sysAlertReq; }
        }
        verification def VerifyChild {
            @VerificationSpec { method = "Test"; dal = "DAL-A"; }
            objective { verify Requirements::fmcAlertReq; }
        }
        verification verifyParent : VerifyParent;
        verification verifyChild : VerifyChild;
    }
}

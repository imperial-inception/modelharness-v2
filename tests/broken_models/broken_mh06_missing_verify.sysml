package Broken_MH06_MissingVerify {
    doc /* Fault Injection MH-06: Satisfied requirement is missing V-Model verify link. */

    private import ScalarValues::*;
    private import AvionicsLibrary::*;
    private import TraceabilityLibrary::*;

    package Requirements {
        requirement def UnverifiedReq { doc /* Requirement satisfied but never verified. */ }
        requirement <'SYS-B06-001'> unverifiedReq : UnverifiedReq;
    }

    package Physical {
        part def FMC :> LRU;
        part system {
            part fmc : FMC;
            satisfy Requirements::unverifiedReq by fmc;
        }
    }

    package Verification {
        /* DEFECT: Missing verification case verifying Requirements::unverifiedReq */
    }
}

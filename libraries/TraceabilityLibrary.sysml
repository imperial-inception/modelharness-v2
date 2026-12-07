package TraceabilityLibrary {
    doc /* Governed traceability, provenance, verification, and assurance metadata definitions for ModelHarness v2. */

    private import ScalarValues::*;

    metadata def Provenance {
        doc /* Mandatory governance provenance metadata attached to traced requirements and baseline elements. */
        attribute req_id : String;
        attribute req_version : String;
        attribute source_text_hash : String;
        attribute rule_id : String;
        attribute approver_id : String;
        attribute approval_timestamp : String;
        attribute rationale : String;
    }

    metadata def VerificationSpec {
        doc /* V-Model verification specification binding IADT method and Design Assurance Level (DAL). */
        attribute method : String;
        attribute dal : String;
    }

    metadata def FlowAssurance {
        doc /* Assurance and switch-routing metadata for DAL-gated redundancy verification (MH-09). */
        attribute dal : String;
        attribute ChannelA : Boolean;
        attribute ChannelB : Boolean;
        attribute switchA : String;
        attribute switchB : String;
    }

    metadata def TracedTo {
        doc /* Explicit AST traceability metadata linking flows, constraints, and allocations to requirements. */
        attribute req_id : String;
        attribute flow_id : String;
    }
}

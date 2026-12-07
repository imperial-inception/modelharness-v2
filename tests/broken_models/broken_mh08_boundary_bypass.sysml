package Broken_MH08_BoundaryBypass {
    doc /* Fault Injection MH-08: External AirDataSensor wires directly to internal alertSystem.fmc bypassing SoI boundary port. */

    private import ScalarValues::*;
    private import AvionicsLibrary::*;
    private import TraceabilityLibrary::*;

    package Requirements {
        requirement def BoundaryReq { doc /* Sensor input shall cross SoI boundary port. */ }
        requirement <'SYS-B08-001'> boundaryReq : BoundaryReq;
    }

    package Physical {
        item def SensorFaultSignal;
        port def SensorFaultPort {
            out item fault : SensorFaultSignal;
        }
        part def AirDataSensor :> ExternalActor {
            port faultOut : SensorFaultPort;
        }
        part def FMC :> LRU {
            port faultIn : ~SensorFaultPort;
        }
        part def AlertSystem :> SystemOfInterest {
            part fmc : FMC;
        }
        part systemContext {
            part airDataSensor : AirDataSensor;
            part alertSystem : AlertSystem;

            /* DEFECT: External actor bypasses AlertSystem boundary port and wires directly into internal fmc! */
            connect airDataSensor.faultOut to alertSystem.fmc.faultIn;
            flow bypassFlow of SensorFaultSignal from airDataSensor.faultOut.fault to alertSystem.fmc.faultIn.fault;

            satisfy Requirements::boundaryReq by alertSystem;
        }
    }

    package Verification {
        verification def VerifyBoundary {
            @VerificationSpec { method = "Inspection"; dal = "DAL-A"; }
            objective { verify Requirements::boundaryReq; }
        }
        verification verifyBoundary : VerifyBoundary;
    }
}

package AvionicsAlertSmokeModel {
    private import ScalarValues::*;
    private import SI::*;

    item def FailureAlert;

    port def AlertPort {
        out item alert : FailureAlert;
    }

    part def FMC {
        port alertOut : AlertPort;
    }

    part def CAS {
        port alertIn : ~AlertPort;
    }

    part def AlertSystem {
        part fmc : FMC;
        part cas : CAS;

        connect fmc.alertOut to cas.alertIn;
        flow of FailureAlert from fmc.alertOut.alert to cas.alertIn.alert;
    }
}

package AvionicsLibrary {
    doc /* Reusable aerospace and Integrated Modular Avionics (IMA / ARINC 664 Part 7) base library for ModelHarness v2. */

    private import ScalarValues::*;
    private import MeasurementReferences::*;
    private import SIPrefixes::*;
    public import SI::*;
    public import ISQ::*;

    /* Standard SI prefixed units omitted from OMG SI.sysml */
    attribute <ms> millisecond : DurationUnit {
        :>> unitConversion : ConversionByPrefix {
            :>> prefix = milli;
            :>> referenceUnit = s;
        }
    }

    attribute <us> microsecond : DurationUnit {
        :>> unitConversion : ConversionByPrefix {
            :>> prefix = micro;
            :>> referenceUnit = s;
        }
    }

    attribute <mW> milliwatt : PowerUnit {
        :>> unitConversion : ConversionByPrefix {
            :>> prefix = milli;
            :>> referenceUnit = W;
        }
    }

    /* System Boundary Base Definitions */
    part def SystemOfInterest {
        doc /* Root System-of-Interest (SoI) boundary container. */
    }

    part def ExternalActor {
        doc /* External actor outside the System-of-Interest boundary. */
    }

    /* Avionics & IMA Hardware Base Definitions */
    part def LRU {
        doc /* Line Replaceable Unit with quantitative timing, mass, and power attributes. */
        attribute processingLatency : DurationValue;
        attribute mass : MassValue;
        attribute powerDraw : PowerValue;
    }

    part def CCR :> LRU {
        doc /* Common Computing Resource cabinet hosting IMA modules and network fabric. */
    }

    part def GPM :> LRU {
        doc /* General Processing Module executing hosted avionics functions. */
    }

    part def ACS :> LRU {
        doc /* Avionics Core Switch (ARINC 664 Part 7 / AFDX core network switch). */
        attribute switchId : String;
        attribute ChannelA : Boolean;
        attribute ChannelB : Boolean;
    }

    part def ARS :> LRU {
        doc /* Avionics Remote Switch (ARINC 664 Part 7 / AFDX remote network switch). */
        attribute switchId : String;
        attribute ChannelA : Boolean;
        attribute ChannelB : Boolean;
    }

    part def RDC :> LRU {
        doc /* Remote Data Concentrator interfacing external sensors to the IMA fabric. */
    }

    /* ARINC 664 Part 7 Communication Definitions */
    item def ARINC664Frame {
        doc /* Base deterministic ARINC 664 Part 7 message payload. */
        attribute virtualLinkId : Integer;
        attribute dal : String;
    }

    port def ARINC664Port {
        doc /* Base ARINC 664 Part 7 network port definition carrying channel attributes. */
        attribute ChannelA : Boolean;
        attribute ChannelB : Boolean;
        attribute virtualLinkId : Integer;
    }

    connection def VirtualLink {
        doc /* ARINC 664 Part 7 Virtual Link with DAL and dual-channel switch routing metadata. */
        attribute virtualLinkId : Integer;
        attribute dal : String;
        attribute ChannelA : Boolean;
        attribute ChannelB : Boolean;
        attribute switchA : String;
        attribute switchB : String;
        attribute transportLatency : DurationValue;
    }
}

package Broken_MH02_UnresolvedRef {
    private import AvionicsLibrary::*;

    part def BrokenFMC :> LRU {
        port badPort : NonExistentAvionicsPortDef;
    }
}

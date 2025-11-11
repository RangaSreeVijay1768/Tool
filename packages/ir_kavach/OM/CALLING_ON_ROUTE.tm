PiSPEC 3.0

// Copyright (C) 2014 Prover Technology, All Rights Reserved


class CALLING_ON_ROUTE {
inherit ROUTE;

"""
Class CALLING_ON_ROUTE.
"""


Variables:
  crt, crt1, crt2;

Parameters:


Inputs:

Functions: // Constants

  bool start_signal(SIGNAL si) :=
    same_direction(si, SELF) &
    SOME si_c:SELF.node_start_obj (si_c=si);
}

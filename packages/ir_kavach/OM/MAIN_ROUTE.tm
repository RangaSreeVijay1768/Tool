PiSPEC 3.0

// Copyright (C) 2014 Prover Technology, All Rights Reserved


class MAIN_ROUTE {
inherit ROUTE;
"""
Class MAIN_ROUTE.
"""


Variables:
  mrt, mrt1, mrt2;


Functions: // Public

  """ The start signal and end signal of a route must be functional for
  a route to be usable. """
  bool signals_ok;

Functions: // Constants

  bool start_signal(SIGNAL si) :=
    same_direction(si, SELF) &
    SOME msi:SELF.node_start_obj (msi=si);

  """ Tracks to reserve for main route when this route is used. """
  bool paths_to_main_reserve(TRACK_CIRCUIT_PATH tc_pt) :=
    superpaths(tc_pt, SELF);
}

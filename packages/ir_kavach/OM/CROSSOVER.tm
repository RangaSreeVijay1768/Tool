PiSPEC 3.0

// Copyright (C) 2014 Prover Technology, All Rights Reserved


class CROSSOVER {
inherit AREA;
"""
Represents a crossover.

A crossover is a pair of points that connects two parallel rail tracks.
"""

Variables:
 v_co, v_co1, v_co2, co;

Parameters:

  POINT_LOGIC logic_par;

  set<POINT> points;

Functions:
  bool tracks(TRACK_CIRCUIT tc) :=
    SOME po:SELF.points track(po, tc);


}

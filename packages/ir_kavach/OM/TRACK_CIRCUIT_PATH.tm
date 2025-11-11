PiSPEC 3.0

// Copyright (C) 2014 Prover Technology, All Rights Reserved


class TRACK_CIRCUIT_PATH {
inherit PATH;

"""
Object model class TRACK_CIRCUIT_PATH, representing a
path in a set of paths, which in turn represents a directed
"lock" over a track circuit.
"""

Variables:

  tc_pt, tc_pt2, tc_pt3;

Equations:
  """ The track circuit path is locked. """
  Locked := false;

  """
  This path is reserved for a train.
  """
  MainReserved := false;

  """ The track circuit path is reserved for shunting. """
  ShuntingReserved := false;

Functions: // Public:

  bool superpaths(PATH pt) :=
    SOME rt (rt=pt & component_paths(rt, SELF));

  bool main_reserved := SELF.MainReserved;

  bool shunting_reserved := SELF.ShuntingReserved;

  bool lock_point(POINT po);

  bool reserved;

  bool locked := SELF.Locked;

  bool release_conditions;

  bool vacant;

  bool occupied;
}

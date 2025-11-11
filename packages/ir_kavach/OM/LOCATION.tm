PiSPEC 3.0

// Copyright (C) 2014 Prover Technology, All Rights Reserved


class LOCATION {
inherit AREA;

"""
Class LOCATION.
"""

Variables:
  v_location, v_location1;

Functions:
  bool alive;

  int id := SUM loc:SELF.obj_inside loc.id;

  bool is_main :=
    SOME loc (obj_inside(SELF, loc) & loc.is_main);
}

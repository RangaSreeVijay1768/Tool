PiSPEC 3.0

// Copyright (C) 2014 Prover Technology, All Rights Reserved


class LOCATION_OBJECT {


"""
Object model class LOCATION_OBJECT.

Instances of this class originate from objects in the
railyard (of type 'g_obj_location').
"""

Variables:
  loc;

Parameters:
  int id;

Functions:
  bool is_main := SOME ssec obj_inside(ssec, SELF);
}

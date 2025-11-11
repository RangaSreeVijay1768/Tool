PiSPEC 3.0

// Copyright (C) 2014 Prover Technology, All Rights Reserved


class DIRECTED_OBJECT {


"""
Low level type to represent an object with a direction.
"""


Variables:
  v_directed_object, v_directed_object1, v_directed_object2;

Parameters:

  """ The direction of this object. """
  DIRECTION directed_to;

Functions: // Constants

  """ This object is positively directed. """
  bool positive_direction :=
    SOME dir:SELF.directed_to dir.positive;

  """ This object is negatively directed. """
  bool negative_direction :=
    SOME dir:SELF.directed_to dir.negative;

  """ This object is directed as these objects. """
  bool same_direction(DIRECTED_OBJECT v_directed_object) :=
    SOME dir:SELF.directed_to directed_to(v_directed_object, dir);

}

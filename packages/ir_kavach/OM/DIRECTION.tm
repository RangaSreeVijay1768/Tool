PiSPEC 3.0

// Copyright (C) 2014 Prover Technology, All Rights Reserved


class DIRECTION {

"""
Object model class DIRECTION.

Instances of this class originate from objects in the
railyard (of type 'g_direction').

There are exactly two directions.
"""

Variables:
  dir;

Parameters:

  """ The direction is positive. """
  bool positive;

Functions: // Constants

  """ The direction is negative. """
  bool negative := ~SELF.positive;

}

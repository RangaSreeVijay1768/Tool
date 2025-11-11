PiSPEC 3.0

// Copyright (C) 2025 Prover Technology, All Rights Reserved


abstract class DISTANCE_OBJECT {

"""
Parent class for all objects having a distance value in the input files.
"""


Parameters:

  """
  The position of the object on the line. Should be populated from the
  "Dist (mtr)- Drone" row in the input files. Measured in cm to account
  for precision.
  """
  int distance;


}

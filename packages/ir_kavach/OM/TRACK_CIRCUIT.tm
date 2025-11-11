PiSPEC 3.0

class TRACK_CIRCUIT {
inherit AREA;
"""
Object model class TRACK_CIRCUIT.

Instances of this class originate from objects in the
railyard (of type 'g_area_track_circuit').
"""

Variables:
  tc, tc1, tc2;


Parameters:

  """ The points in this track. """
  set<POINT> points;

  set<TRACK_CIRCUIT> adjacent;

Inputs:

  """ The track circuit is detected vacant. """
  DetectedVacant;

Equations:

  """ The track circuit is indicated vacant. """
  IndicatedVacant := SELF.DetectedVacant;

Functions: // Public

  bool vacant := SELF.DetectedVacant;

  bool occupied := ~SELF.vacant;

  """ This track is reserved for a train or for shunting. """
  bool reserved;

Functions: // Normal values

  bool normal__DetectedVacant := true;

Attributes:

  VerifierInitialValue: DetectedVacant["Free"];


}

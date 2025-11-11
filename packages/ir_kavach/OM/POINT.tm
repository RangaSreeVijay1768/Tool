PiSPEC 3.0

// Copyright (C) 2023 Prover Technology, All Rights Reserved


class POINT {
inherit DIRECTED_OBJECT DISTANCE_OBJECT;

"""
Object model class POINT.

Instances of this class originate from objects in the
railyard (of type 'GPOINT').
"""

Parameters:


  POINT_LOGIC logic_par;

Variables:
  po, po1, po2;

Inputs:

  """ FEC PT Supervised in Normal position. """
  DetectedNormal;

  """ FEC PT Supervised in Reverse position. """
  DetectedReverse;

Outputs:

  MoveNormal;

  MoveReverse;

Equations:

  """ Normal detection indication. """
  IndicatedNormal := SELF.DetectedNormal;

  """ Reverse detection indication. """
  IndicatedReverse := SELF.DetectedReverse;

  """ The output to move this point normal. """
  MoveNormal := false;

  """ The output to move this point reverse. """
  MoveReverse := false;

  """ This point is currently placed in normal position. """
  PlacedNormal := false;

  """ This point is currently placed in the reverse position. """
  PlacedReverse := false;

  """ This point is thrown to the normal. """
  ThrowNormal:= false;
  """ This point is thrown to the reverse. """
  ThrowReverse := false;

Functions: // Public

  bool crossover(CROSSOVER co) :=
    points(co, SELF);

  bool other_crossover_end(POINT po) :=
    SOME co:SELF.crossover (points(co, po) & ~(po=SELF));

  bool logic(POINT_LOGIC po_logic) :=
    logic_par(SELF, po_logic) #
    SOME co:SELF.crossover logic_par(co, po_logic);

  bool placed_normal := SELF.PlacedNormal;

  bool placed_reverse := SELF.PlacedReverse;

  bool detected_normal :=
    SELF.DetectedNormal;

  bool detected_reverse :=
    SELF.DetectedReverse;

  bool normal_correspondence :=
    SOME po_logic:SELF.logic po_logic.NormalCorrespondence;

  bool reverse_correspondence :=
    SOME po_logic:SELF.logic po_logic.ReverseCorrespondence;

  bool move_normal_output := SELF.MoveNormal;

  bool move_reverse_output := SELF.MoveReverse;

  bool locked :=
    SOME po_logic:SELF.logic po_logic.Locked;

  bool normal_request_hmi :=
    SOME po_logic:SELF.logic po_logic.NormalRequest_HMI;
  bool reverse_request_hmi :=
    SOME po_logic:SELF.logic po_logic.ReverseRequest_HMI;

  """ This point is currently ordered and detected in the normal position. """
  bool confirmed_normal :=
    SELF.PlacedNormal &
    SELF.DetectedNormal;

  """ This point is currently ordered and detected in the reverse position. """
  bool confirmed_reverse :=
    SELF.PlacedReverse &
    SELF.DetectedReverse;

Parameters:

  """
  The point connected directly to the common leg of this point, if any.
  """
  POINT prev_po;

  """
  The point connected directly to the left leg of this point, if any.
  """
  POINT left_po;

  """
  The point connected directly to the right leg of this point, if any.
  """
  POINT right_po;

Functions: // Constants

  bool track(TRACK_CIRCUIT tc) :=
    points(tc, SELF);

  bool group(POINT po) :=
    po=SELF #
    SOME co:SELF.crossover points(co, po);

  """ The point shall be thrown to the normal because of a route request. """
  bool normal_by_route :=
      SOME rt throw_normal(rt, SELF);

  """ The point shall be thrown to the reverse because of a route request. """
  bool reverse_by_route :=
    SOME rt throw_reverse(rt, SELF);

Functions: // Normal values

  bool normal__DetectedNormal := SELF.placed_normal;
  bool normal__DetectedReverse := SELF.placed_reverse;
}

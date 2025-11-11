PiSPEC 3.0

// Copyright (C) 2023 Prover Technology, All Rights Reserved


class POINT_LOGIC {
Variables:
  po_logic;


Functions:

  bool points(POINT po) := logic(po, SELF);

Inputs:

  NormalRequest_HMI;
  ReverseRequest_HMI;

Equations:

  """ The point locks when it could be dangerous to throw it. """
  Locked := false;

  NormalCorrespondence := false;

  ReverseCorrespondence := false;
}
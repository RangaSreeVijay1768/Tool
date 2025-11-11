PiSPEC 3.0

// Copyright (C) 2014 Prover Technology, All Rights Reserved


class ORDINAL {



"""
Class ORDINAL.
"""


Variables:
  ordinal, ordinal1, ordinal2;

Parameters[Generated]:

  set<ORDINAL> next_ordinal;

Functions: // Constants

  bool previous_ordinal(ORDINAL ordinal) :=
    next_ordinal(ordinal, SELF);

  bool first := ~SOME ordinal:SELF.previous_ordinal true;

}

PiSPEC 3.0

// Copyright (C) 2014 Prover Technology, All Rights Reserved


class DISTANT_PATH {
inherit PATH;


Variables:
  d_pt, d_pt1, d_pt2;

Functions:
  bool is_main := false;
  bool is_calling_on := false;
  bool is_shunt := false;

  bool start_signal(SIGNAL_YGY si_ygy) :=
    same_direction(si_ygy, SELF) &
    node_start_obj(SELF, si_ygy);

  """ The end signal of this route, if any. """
  bool end_signal(MAIN_SIGNAL msi) :=
    node_end_obj(SELF, msi) & si_facing(SELF, msi);
}

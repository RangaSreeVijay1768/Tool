PiSPEC 3.0

// Copyright (C) 2014 Prover Technology, All Rights Reserved


class APPROACH_PATH_BASE {
inherit PATH;

Variables:
  ap_bpt, ap_bpt1, ap_bpt2;
}

class APPROACH_PATH {
inherit APPROACH_PATH_BASE;

Variables:
  ap_pt, ap_pt1, ap_pt2;
}

class APPROACH_PATH_SHUNT {
inherit APPROACH_PATH_BASE;

Variables:
  ap_spt, ap_spt1, ap_spt2;
}

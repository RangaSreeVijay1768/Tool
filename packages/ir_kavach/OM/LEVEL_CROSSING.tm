PiSPEC 3.0

// Copyright (C) 2020 Prover Technology, all rights reserved


class LEVEL_CROSSING {
inherit AREA;
"""
Represents a level crossing area, that can extend over multiple tracks
"""

Variables:
 lcra;

}

class LEVEL_CROSSING_TRACK {
inherit DISTANCE_OBJECT;
"""
Represents an individual track + level_crossing combination.
"""

Variables:
  lx, lx1;

}

class LEVEL_CROSSING_DIRECTION {
"""
Represents an individual direction of a level crossing track
"""

}

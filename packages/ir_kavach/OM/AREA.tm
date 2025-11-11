PiSPEC 3.0

// Copyright (C) 2014 Prover Technology, All Rights Reserved


class AREA {
"""
Object model class AREA, representing an area.

Being the railyard a graph, an area is any subgraph (included the whole
railyard). An area is delimited by 2 or more AREA_DELIM(iters).
"""


Variables:
  v_area;

Parameters[Generated]:

 """ Objects on border of this area. """
 set<OBJECT> obj_border;

 """ Objects inside this area. """
 set<OBJECT> obj_inside;

 """ Objects that are both inside and outside of this area. """
 set<OBJECT> obj_inside_outside;

 """ Blocks (of area type) inside this area. """
 set<TRACK_CIRCUIT> block_inside;

 """ Blocks (of area type) that are both inside and outside of this area. """
 set<OBJECT> block_inside_outside;

}

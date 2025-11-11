PiSPEC 3.0

// FILE: PATH_OBJECT.tm
// CODE: PiSPEC
//
// Copyright (C) 2010-2014 Prover Technology, All Rights Reserved
//


class PATH_OBJECT {
inherit DIRECTED_OBJECT;
"""
Represents a path from an object to another object.
"""

Variables:
 v_path, v_path_1, v_path_2;

Parameters[Generated]:
 """ Block objects (of type area) in this path. """
 set<TRACK_CIRCUIT> block;

 """ Objects in the start node (in iLock_Geography sense) of this path. """
 set<OBJECT> node_start_obj;

 """ Objects in the end node (in iLock_Geography sense) of this path. """
 set<OBJECT> node_end_obj;

 """
 Objects (of any type) in this path.
 """  
 set<OBJECT> objects_in_path;

 """ Facing objects of type signal in this path. """
 set<SIGNAL> si_facing;

 """ Trailing objects of type signal in this path. """
 set<SIGNAL> si_trailing;

 """ Facing points that this path traverses. """
 set<POINT> po_facing;

 """ Trailing points that this path traverses. """
 set<POINT> po_trailing;

//  """
//  Switches that this path traverses over the normal leg.
//  """
//  set<POINT> po_normal;

//  """ Switches that this path traverses over the reverse leg. """
//  set<POINT> po_reverse;


Functions:
 bool signals(SIGNAL si) :=
   si_facing(SELF, si) #
   si_trailing(SELF, si);

 bool points(POINT po) :=
   po_facing(SELF, po) #
   po_trailing(SELF, po);
}


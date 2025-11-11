PiSPEC 3.0

// Copyright (C) 2014 Prover Technology, All Rights Reserved


class PATH {
inherit PATH_OBJECT DIRECTED_OBJECT;


"""
Object model class PATH, representing a path.

"""


Variables:
  pt, pt1, pt2, path, path1, path2;


Parameters:
  """ The next path. """
  set<PATH> next_path;

  """
  Paths that are contained in this path (SELF). Note:

  * Disregards direction
  * Non-strict (paths may have exactly same extent)
  """
  set<PATH> containing_path;

  """ Paths that start at the same point as this one and
  are part of this one. """
  set<PATH> prefix_path;

  """ The points, if any, required to be in the normal position."""
  set<POINT> po_normal;

  """ The points, if any, required to be in the reverse position."""
  set<POINT> po_reverse;

  """ The track tc1 is immediately followed by tc2 in this path. """
  bool follows_tc_tc(TRACK_CIRCUIT, TRACK_CIRCUIT);

  """ The track tc1 is followed by tc2 in this path (possibly with other
  track circuits between tc1 and tc2 on the path) . """
  bool follows_tc_tc_transitive(TRACK_CIRCUIT, TRACK_CIRCUIT);

  """
  Areas (of any type) in this path.
  """
  set<AREA> area_in_path;
Functions: // Constants

  """ Track circuits between the start signal and the end signal of the
  route."""
  bool contains_track(TRACK_CIRCUIT tc) :=
    block(SELF, tc) ;
    

  bool previous_path(PATH path) := next_path(path, SELF);

  """ The facing points, if any, required to be in the normal position. """
  bool po_facing_normal(POINT po) :=
    po_normal(SELF, po) & po_facing(SELF, po);

  """ The facing points, if any, required to be in the reverse position. """
  bool po_facing_reverse(POINT po) :=
    po_reverse(SELF, po) & po_facing(SELF, po);

  """ The track of the path. """
  bool last_track(TRACK_CIRCUIT tc) :=
    contains_track(SELF, tc) &
    ~SOME tc1 follows_tc_tc(SELF, tc, tc1);

  """ The paths which are superpaths of this path, i.e. this path is
  completely contained in it, and both paths face the same direction."""
  bool superpaths(PATH path) :=
    same_direction(SELF, path) &
    containing_path(path, SELF);

  """
  The paths which are subpaths of this path, i.e. the opposite to
  superpaths.
  """
  bool subpaths(PATH path) := superpaths(path, SELF);

  """ The last subpath of this path. """
  bool suffix_path(PATH path) :=
    subpaths(SELF, path) &
    ~SOME path1:path.next_path subpaths(SELF, path1);

  """ The paths which share track circuits with this one. """
  bool circuit_sharing(PATH path) :=
    SOME tc:SELF.contains_track contains_track(path, tc);

  bool track_before_si_on_path(TRACK_CIRCUIT tc, SIGNAL si) :=
    block(SELF, tc) &
    (si_facing(SELF, si) & berth_track(si, tc) #
     si_trailing(SELF, si) & advance_track(si, tc));

  bool follows_si_si_transitive(SIGNAL si1, SIGNAL si2) :=
    SOME tc1 (
      track_before_si_on_path(SELF, tc1, si1) &
      SOME tc2 (
        track_before_si_on_path(SELF, tc2, si2) &
        follows_tc_tc_transitive(SELF, tc1, tc2)
      )
    );

  bool last_signal(SIGNAL si) :=
    signals(SELF, si) &
    ~SOME si1 follows_si_si_transitive(SELF, si, si1);
}

PiSPEC 3.0

// Copyright (C) 2019 Prover Technology, All Rights Reserved

class CONTROL_TABLE_ROW {

Variables:
  ctrow, ctrow1;

Parameters:

  """ @@col: SIGNAL No. """
  SIGNAL start_signal;
  """ @@col: TO DESTINATION """
  bool destination;
  """ @@col: SELECT ROUTE.SIGNAL BUTTON """
  SIGNAL signal_button;
  """ @@col: SELECT ROUTE.ROUTE BUTTON """
  ROUTE_BUTTON route_button;

  """ @@col:  IN ROUTE.POINT.NOR. """
  set<POINT> route_normal_points;
  """ @@col:  IN ROUTE.POINT.REV. """
  set<POINT> route_reverse_points;
  """ @@col:  IN ROUTE.TRACK CIRCUIT """
  set<TRACK_CIRCUIT> route_tracks;

  """ @@col: OVERLAP.POINT.NOR. """
  set<POINT> overlap_normal_points;
  """ @@col: OVERLAP.POINT.REV. """
  set<POINT> overlap_reverse_points;
  """ @@col: OVERLAP.TRACK CIRCUIT """
  set<TRACK_CIRCUIT> overlap_tracks;

  """ @@col: ISOLATION POINT.NOR. """
  set<POINT> isolation_normal_points;
  """ @@col: ISOLATION POINT.REV. """
  set<POINT> isolation_reverse_points;

  """ @@col: APPROACH LOCK BY TRACK CIRCUITS """
  set<TRACK_CIRCUIT> approach_tracks;
  """ @@col: BACK LOCK BY TRACK CIRCUITS """
  set<TRACK_CIRCUIT> back_lock_tracks;
  """ @@col: SIGNAL REPLACED BY TRACK CIRCUITS """
  set<TRACK_CIRCUIT> replacement_tracks;

  """ @@col: OVERLAP RELEASES AFTER 120 SEC BY.OCCUPIED BY TRACK CIRCUITS """
  set<TRACK_CIRCUIT> overlap_release_occupied_tracks;
  """ @@col: OVERLAP RELEASES AFTER 120 SEC BY.CLEARANCE OF TRACK CIRCUIT """
  TRACK_CIRCUIT overlap_release_clearance_track;

  """ @@col: LOCKS ROUTES """
  set<ROUTE> locks_routes;

Functions:

  """ The route corresponding to this control table row. """
  bool route(ROUTE rt) :=
    SOME si:rt.start_signal start_signal(SELF, si) &
    SOME rb:rt.route_button route_button(SELF, rb) &
    ALL po:SELF.route_normal_points (
      po_normal(rt, po) #
      parallel_crossovers_normal(rt, po)
    ) &
    ALL po:SELF.route_reverse_points (
      po_reverse(rt, po) #
      parallel_crossovers_reverse(rt, po)
    );

  bool normal_points(POINT po) :=
    route_normal_points(SELF, po) #
    overlap_normal_points(SELF, po) #
    isolation_normal_points(SELF, po);

  bool reverse_points(POINT po) :=
    route_reverse_points(SELF, po) #
    overlap_reverse_points(SELF, po) #
    isolation_reverse_points(SELF, po);

  bool conflicting_pointes(CONTROL_TABLE_ROW ctrow) :=
    SOME po:SELF.normal_points reverse_points(ctrow, po) #
    SOME po:SELF.reverse_points normal_points(ctrow, po);
}

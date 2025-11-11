PiSPEC 3.0

// Copyright (C) 2014 Prover Technology, All Rights Reserved


class ROUTE {
inherit PATH;


"""
Class ROUTE.
"""


Variables:
  rt, rt1, rt2, ov, ov1, ov2;

Parameters:

  set<POINT> isolation_point_normal;
  set<POINT> isolation_point_reverse;

  ROUTE overlap_cfg;

  ROUTE_BUTTON route_button;

Parameters:
  """ The track immediately before the start signal of this route.

  Cardinality: 0..1
  """
  TRACK_CIRCUIT start_track;

  """ The track immediately before the end signal of this route. """
  TRACK_CIRCUIT destination_track;

  """ The track immediately after the end signal of this route. """
  TRACK_CIRCUIT leaving_track;

  """ The point po1 is followed by po2 in this route (possibly with other
  points between po1 and po2 on the route) . """
  bool follows_po_po_transitive(POINT, POINT);

  """ Subpaths that are the lockable components of this path. """
  set<PATH> component_paths;

  """
  Support for iteration over the tracks in the route,
  only used in GTS
  """
  bool gts_route_iter(TRACK_CIRCUIT, ORDINAL);

Functions: // Constants

  bool next_route_diverging(ROUTE rt) :=
    next_path(SELF, rt) &
    SOME po:rt.po_facing_reverse true;

  bool next_route_default(ROUTE rt) :=
    next_path(SELF, rt) &
    (~SOME rt1:SELF.next_path ~SOME po:rt1.po_facing_reverse true #
     ~SOME po:rt.po_facing_reverse true);

  bool first_part(PATH path) :=
    component_paths(SELF, path) &
    prefix_path(SELF, path);

  bool last_part(PATH path) :=
    component_paths(SELF, path) &
    suffix_path(SELF, path);

  bool flank_tracks(TRACK_CIRCUIT tc) :=
    ~contains_track(SELF, tc) &
    SOME po:SELF.points SOME co (
      points(co, po) &
      tracks(co, tc)
    );

  bool tracks_checked_in_route(TRACK_CIRCUIT tc) :=
    contains_track(SELF, tc) & 
    ~SOME po obj_inside(tc, po) & 
    ~SOME si:SELF.start_signal berth_track(si,tc);

  // """ The route button of this route. """
  // bool route_button(ROUTE_BUTTON rb) :=
  //   ~SOME s_n_rb (s_n_rb=rb) &
  //   (// After the last track circuit of the route
  //    objects_in_path(SELF, rb) & ~SOME tc obj_inside(tc, rb) #
  //    // The last RB on a track circuit of the route
  //    ~SOME rb1 (objects_in_path(SELF, rb1) &
  //               ~SOME s_n_rb (s_n_rb=rb1) &
  //               ~SOME tc obj_inside(tc, rb1)) &
  //    SOME tc:SELF.contains_track (
  //      obj_inside(tc, rb) &
  //      ~SOME tc1:SELF.contains_track (
  //        SOME rb1 (obj_inside(tc1, rb1) & ~SOME s_n_rb (s_n_rb=rb1)) &
  //        follows_tc_tc_transitive(SELF, tc, tc1)
  //      )
  //    )
  //   );

  """ The start signal of this route. """
  bool start_signal(SIGNAL si); // defined in subclasses

  """ The end signal of this route, if any. """
  bool end_signal(SIGNAL si) :=
    node_end_obj(SELF, si) & si_facing(SELF, si);

  """ The track immediately after the start signal. """
  bool first_track(TRACK_CIRCUIT tc) :=
    contains_track(SELF, tc) &
    ~SOME tc1 follows_tc_tc(SELF, tc1, tc);

  """ Tracks to reserve for main route when this route is used. """
  bool paths_to_main_reserve(TRACK_CIRCUIT_PATH tc_pt) :=
    false; // defined in subclasses

    """ Tracks to reserve for shunting route when this route is used. """
  bool paths_to_shunting_reserve(TRACK_CIRCUIT_PATH tc_pt) :=
    false; // defined in subclasses

  bool parallel_crossovers_normal(POINT po) :=
    ~points(SELF, po) &
    SOME v_co (
      points(v_co, po) &
      SOME po1:SELF.po_normal points(v_co, po1)
    );

  bool parallel_crossovers_reverse(POINT po) :=
    ~points(SELF, po) &
    SOME v_co (
      points(v_co, po) &
      SOME po1:SELF.po_reverse points(v_co, po1)
    );

  bool is_parallel(ROUTE rt) :=
    ~SOME tc:SELF.contains_track contains_track(rt, tc);

Inputs:

  """ HMI POC. The request to lock this route. """
  Request_HMI;

Equations:

  """ All sections of the route are locked. """
  AllPartsLocked := false;

  """ This route is being requested and points are confirmed. """
  Lock := false;

Functions: // Public

  bool start_signal_route(SIGNAL si) :=
    start_signal(SELF, si) & SOME rb:SELF.route_button true;

  """ The first facing point required reverse. """
  bool po_first_facing_reverse(POINT po) :=
    po_facing_reverse(SELF, po) &
    ~SOME po1:SELF.po_facing_reverse follows_po_po_transitive(SELF, po1, po);

  bool po_last_trailing_reverse(POINT po) :=
    po_trailing(SELF, po) & po_reverse(SELF, po) &
    ~SOME po1:SELF.po_trailing (po_reverse(SELF, po) & follows_po_po_transitive(SELF, po, po1));

  bool po_in_route(POINT po) :=
    po_normal(SELF, po) # po_reverse(SELF, po);
    
  bool is_main := SOME msi:SELF.start_signal true;
  bool is_shunt := SOME ssi:SELF.start_signal true;
  bool is_calling_on := SOME si_c:SELF.start_signal true;

  bool all_normal_pos(POINT po1);
  bool all_reverse_pos(POINT po1);

  bool po_normal_all(POINT po) :=
    po_normal(SELF, po) #
    SOME co (
      points(co, po) &
      SOME po1:co.points po_normal(SELF, po1)
    ) #
    // SOME tc:SELF.block (
    //   track(po, tc) & ~po_reverse(SELF, po)
    // ) #
    ~SOME mrt po_reverse(mrt, po) &
    SOME mrt SOME msi (
      end_signal(mrt, msi) & start_signal(SELF, msi)
    ) &
    ALL mrt (
      SOME msi (end_signal(mrt, msi) & start_signal(SELF, msi)) ->
        po_normal(mrt, po)
    );

  bool po_reverse_all(POINT po) :=
    po_reverse(SELF, po) #
    SOME co (
      points(co, po) &
      SOME po1:co.points po_reverse(SELF, po1)
    ) #
    isolation_point_reverse(SELF, po) & ~SOME rt:SELF.overlap po_normal_all(rt, po);

  bool po_normal_all_w_isolation(POINT po) :=
  po_normal_all(SELF, po) # isolation_point_normal(SELF, po);

  bool po_reverse_all_w_isolation(POINT po) :=
  po_reverse_all(SELF, po) # isolation_point_reverse(SELF, po);

  bool sub_path(ROUTE rt) :=
    ALL tc:rt.block block(SELF, tc) &
    ALL po:rt.po_normal po_normal(SELF, po) &
    ALL po:rt.po_reverse po_reverse(SELF, po);

  """
  A main route can have at most one overlap associated.
  """
  bool overlap(ROUTE rt) :=
    if SOME rt1:SELF.overlap_cfg true then
      overlap_cfg(SELF, rt)
    else
      SOME mrt (mrt=rt) &
      SOME si_gyr:SELF.start_signal true &
      (SOME msi:SELF.end_signal start_signal(rt, msi) #
      SOME ssi:SELF.end_signal start_signal(rt, ssi) &
      ~SOME mrt sub_path(mrt, rt));

  bool ol_release_clearance_track(TRACK_CIRCUIT tc) :=
    block(SELF, tc) &
    SOME po track(po, tc) &
    SOME tc1 (follows_tc_tc(SELF, tc, tc1) & ~SOME po track(po, tc1)) &
    ~SOME tc1 (
      follows_tc_tc_transitive(SELF, tc, tc1) &
      SOME po track(po, tc1) &
      SOME tc2 (follows_tc_tc(SELF, tc1, tc2) & ~SOME po track(po, tc2))
    );

  bool ol_release_occupied_track(TRACK_CIRCUIT tc) :=
    SOME tc1:SELF.ol_release_clearance_track follows_tc_tc_transitive(SELF, tc1, tc);
/*
  bool isolation_point_normal(POINT po) :=
    ~po_normal_all(SELF, po) &
    ~points(SELF, po) &
    SOME path (po_reverse(path, po) & SOME tc:SELF.block block(path, tc)) &
    SOME srt (
      po_reverse(srt, po) &
      SOME tc:srt.block SOME tc1:SELF.block SOME tc_delim:tc.obj_border obj_border(tc1, tc_delim) &
      (SOME tc:srt.first_track ~SOME mrt block(mrt, tc) #
       ~SOME mrt po_reverse(mrt, po)) &
      ~SOME po1:SELF.po_normal po_reverse(srt, po1) &
      ~SOME po1:SELF.po_reverse po_normal(srt, po1) &
      SOME mrt points(mrt, po)
    );

  bool isolation_point_reverse(POINT po) :=
    ~points(SELF, po) &
    ~SOME co (point(co, po) & SOME po1:co.point points(SELF, po1)) &
    SOME srt (
      po_normal(srt, po) &
      SOME tc:srt.block SOME tc1:SELF.block SOME tc_delim:tc.obj_border obj_border(tc1, tc_delim) &
      SOME tc:srt.first_track ~SOME mrt block(mrt, tc) &
      ~SOME po1:SELF.po_normal po_reverse(srt, po1) &
      ~SOME po1:SELF.po_reverse po_normal(srt, po1) &
      SOME mrt points(mrt, po)
    );
*/
  // The conflicting routes, without conflicting point positions,
  // corresponding to the 'LOCKS ROUTES' column in the control table
  bool locks_routes2(ROUTE rt, ROUTE ov, ROUTE ov1) :=
    //overlaps(SELF, ov) & overlaps(rt, ov1) &
    ~(rt=SELF) &
    ~(ov1=SELF) &
    SOME rb:rt.route_button true &
    (overlap(rt, ov1) # ~SOME rt1:rt.overlap true & ov1=rt) &
    ~(SOME mrt (mrt=SELF) & SOME msi:SELF.end_signal start_signal(rt, msi)) &
    // No point conflicts
    ~SOME po:SELF.po_reverse_all_w_isolation (
      po_normal_all_w_isolation(rt, po) #
      po_normal_all_w_isolation(ov1, po)) &
    ~SOME po:SELF.po_normal_all_w_isolation (
      po_reverse_all_w_isolation(rt, po) #
      po_reverse_all_w_isolation(ov1, po)) &
    ~SOME po:ov.po_reverse_all_w_isolation (
      po_normal_all_w_isolation(rt, po) #
      po_normal_all_w_isolation(ov1, po)) &
    ~SOME po:ov.po_normal_all_w_isolation (
      po_reverse_all_w_isolation(rt, po) #
      po_reverse_all_w_isolation(ov1, po)) &
    // Conflicting
    (
      SOME tc:SELF.start_track (
        start_track(rt, tc) &
        ~(SOME srt (srt=SELF) & SOME srt (srt=rt))
      ) #
      SOME tc:SELF.contains_track (
        contains_track(rt, tc) #
        contains_track(ov1, tc)
      ) #
      SOME rb:SELF.route_button route_button(rt, rb) # // Special case for shunt areas without track circuts
      SOME tc:ov.contains_track (
        contains_track(rt, tc) #
        contains_track(ov1, tc)
      ) #
      ~SOME srt (srt=SELF) &
      SOME ssi:rt.start_signal (
        ~signals(SELF, ssi) &
        ~signals(ov, ssi) &
        SOME tc_delim:rt.objects_in_path (SOME tc:SELF.contains_track obj_border(tc, tc_delim))
      ) #
      SOME si_c:rt.start_signal (
        ~signals(SELF, si_c) &
        ~signals(ov, si_c) &
        SOME tc_delim:rt.objects_in_path objects_in_path(SELF, tc_delim)
      )
    );

  // The conflicting routes, without conflicting point positions,
  // corresponding to the 'LOCKS ROUTES' column in the control table
  bool locks_routes(ROUTE rt, ROUTE ov, ROUTE ov1) :=
    //    overlaps(SELF, ov) & overlaps(rt, ov1) &
(
      locks_routes2(SELF, rt, ov, ov1) #
      SOME srt (srt=rt & srt=ov1) &
      SOME ssi:rt.end_signal SOME srt1 (
        start_signal(srt1, ssi) &
        locks_routes2(SELF, srt1, ov, srt1) &
        ~SOME po:rt.po_reverse true &
        ~SOME tc:rt.contains_track (
          contains_track(SELF, tc) # contains_track(ov, tc)) &
        ~SOME po:SELF.po_reverse_all_w_isolation (
          po_normal_all_w_isolation(rt, po)) &
        ~SOME po:SELF.po_normal_all_w_isolation (
          po_reverse_all_w_isolation(rt, po)) &
        ~SOME po:ov.po_reverse_all_w_isolation (
          po_normal_all_w_isolation(rt, po)) &
        ~SOME po:ov.po_normal_all_w_isolation (
          po_reverse_all_w_isolation(rt, po))
      )
    );

  bool on_first_po_facing_part(TRACK_CIRCUIT tc) :=
    SOME po:SELF.po_facing (
      SOME tc1:po.track (
        ~SOME po1:SELF.po_facing SOME tc2:po1.track follows_tc_tc_transitive(SELF, tc2, tc1) &
        follows_tc_tc_transitive(SELF, tc, tc1) # (tc=tc1)
      )
    ) #
    ~SOME po:SELF.po_facing true &
    SOME tc_pt:SELF.first_part contains_track(tc_pt, tc);

  // Corresponds to the 'BACK LOCK TRACK CIRCUITS' column in the
  // control table.
  bool back_lock_track_circuits(TRACK_CIRCUIT tc) :=
    on_first_po_facing_part(SELF, tc) #
    contains_track(SELF, tc) &
    SOME rt1 (
      contains_track(SELF, tc) &
      on_first_po_facing_part(SELF, tc)
    );

  """
  This route have been requested but not treated in the present or in the
  past, without cancellation.
  """
  bool stored_request := false;

  bool stored_request_hmi := false;

  bool lock := SELF.Lock;

  bool all_parts_locked := SELF.AllPartsLocked;
  bool overlap_locked;

  """ All sections of the route are unlocked. """
  bool all_parts_released;

  """ This route fulfills the conditions for a permissive start signal. """
  bool clear;

  """
  The points which are moved to the left position when this route
  is being locked.
  """
  bool throw_normal(POINT po);

  """
  The points which are moved to the right position when this route
  is being locked.
  """
  bool throw_reverse(POINT po);

  """ The end signal displays a permissive aspect. """
  bool end_signal_permissive;

  """ The end signal displays an unrestrictive aspect. """
  bool end_signal_permissive_unrestricted;

  """ The start signal is at stop. """
  bool start_signal_at_stop;

  """
  This route does not contain any points required to be in the
  reverse position. Currently simplified to no reverse points in route.
  """
  bool permits_unrestricted_speed;

  """
  Conditions for using the route are fulfilled.
  """
  bool usable;

  bool vacant;

  """ The conditions to lock this route are fulfilled. """
  bool locking_conditions;

Attributes:

  InteractiveType : Request_HMI["Pulse 0.5"];

StaticInvariants:

  // at_most_one_overlap :=
  //   ALL rt ALL rt1 (
  //     overlap(SELF, rt) &
  //     overlap(SELF, rt1) ->
  //       rt=rt1
  //   );

}

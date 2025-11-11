PiSPEC 3.0

// Copyright (C) 2014 Prover Technology, All Rights Reserved


class SHUNTING_ROUTE {
inherit ROUTE;

"""
Class SHUNTING_ROUTE.
"""


Variables:
  srt, srt1, srt2;

Parameters:


Inputs:

Functions: // Constants

  bool start_signal(SIGNAL si) :=
    same_direction(si, SELF) &
    SOME ssi:SELF.node_start_obj (ssi=si);

  """ Tracks to reserve for shunting route when this route is used. """
  bool paths_to_shunting_reserve(TRACK_CIRCUIT_PATH tc_pt) :=
    superpaths(tc_pt, SELF);

  // """ The route button of this route. """
  // bool route_button(ROUTE_BUTTON rb) :=
  //   // After the last track circuit of the route
  //   objects_in_path(SELF, rb) & ~SOME tc obj_inside(tc, rb) #
  //   // The last RB on a track circuit of the route
  //   ~SOME rb1 (objects_in_path(SELF, rb1) & ~SOME tc obj_inside(tc, rb1)) &
  //   SOME tc:SELF.contains_track (
  //     obj_inside(tc, rb) &
  //     ~SOME tc1:SELF.contains_track (
  //       SOME rb1 obj_inside(tc1, rb1) &
	//       follows_tc_tc_transitive(SELF, tc, tc1)
  //      )
    //  );

  bool isolation_point_normal(POINT po) := false;
  bool isolation_point_reverse(POINT po) := false;

  bool tracks_checked_in_route(TRACK_CIRCUIT tc) :=
    contains_track(SELF, tc) &
    ~SOME si:SELF.last_signal (
      SOME tc1 (
        track_before_si_on_path(SELF, tc1, si) &
        follows_tc_tc_transitive(SELF, tc1, tc)
      )
    );

}

PiSPEC 3.0

// Copyright (C) 2014 Prover Technology, All Rights Reserved

class SIGNAL {
inherit DIRECTED_OBJECT DISTANCE_OBJECT;

"""
Class SIGNAL.
"""

Variables:
  si, si1, si2;

Inputs:
  Cancel_HMI;

Parameters:
  """
  Tag which is placed in the same node as the signal.
  """
  RFID coplaced_tag;
  bool is_home_signal;

Attributes:
  InteractiveType : Cancel_HMI["Pulse 0.5"];


Functions: // Public

  bool stop_confirmed := false;
  bool permissive_confirmed := false;

Functions: // Constants
  bool is_main := SOME msi (SELF=msi);
  bool is_shunt_signal := SOME ssi (SELF=ssi);
  bool is_distant_signal := SOME si_ygy (SELF=si_ygy);
  bool is_calling_on_signal := SOME si_c (SELF=si_c);

  // TODO: implement this function.
  bool is_inner_distant_signal := false;

  bool dead_approach := SELF.is_home_signal # SELF.is_calling_on_signal;
  bool has_approach_locking :=
    SOME tc:SELF.approach_tracks true #
    SELF.dead_approach;

  bool advance_track(TRACK_CIRCUIT tc) :=
    SOME rt:SELF.begins_route (
      first_track(rt, tc) & ~start_track(rt, tc) #
      SOME tc1:rt.first_track (
         start_track(rt, tc1) & follows_tc_tc(rt, tc1, tc)
      )
    );

  bool berth_track(TRACK_CIRCUIT tc) :=
    SOME rt:SELF.begins_route start_track(rt, tc);

  // Corresponds to the 'SIGNAL REPLACED BY TRACK CIRCUIT'
  // column in the control table
  bool signal_replaced_by_tc(TRACK_CIRCUIT tc) :=
    ~SELF.is_distant_signal &
    SOME rt:SELF.begins_route first_track(rt, tc);

  // Corresponds to the 'APPROACH LOCKED BY TRACK CIRCUITS'
  // column in the conrol table
  bool approach_tracks(TRACK_CIRCUIT tc) :=
    SOME ap_bpt:SELF.approach_path block(ap_bpt, tc);

  bool approach_path(APPROACH_PATH_BASE ap_bpt) :=
    (is_shunt_signal(SELF) <-> SOME ap_spt (ap_bpt=ap_spt)) &
    node_start_obj(ap_bpt, SELF) &
    si_trailing(ap_bpt, SELF) &
    ~SOME po:ap_bpt.po_reverse true;

  bool begins_route(ROUTE rt) :=
    start_signal(rt, SELF);

  bool paths(PATH_OBJECT v_path) :=
    node_start_obj(v_path, SELF);

Functions: // Data for the TOC table

  """
  True if the block is automatic; otherwise, it is absolute.
  """
  bool section_type_auto_block :=
    SOME bsec 
    SOME tc:SELF.advance_track (
      ~is_absolute(bsec) &
      block_inside(bsec, tc)
    );

  bool section_type_station :=
    SOME ssec (
      obj_inside(ssec, SELF) #
      obj_border(ssec, SELF) &
      ~section_type_auto_block(SELF)
    );
  
  bool line(LINE line) :=
    objects_in_path(line, SELF);
  
  bool same_line(MAIN_SIGNAL msi) :=
    SOME line:SELF.line line(msi, line);
  
}

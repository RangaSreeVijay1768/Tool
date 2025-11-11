class RFID {
inherit DISTANCE_OBJECT;

"""
Represents a RFID tag.
"""

Variables:
rf, rf1, rf2;

Parameters:
  int id;

Functions:
  int version := 1;
  int absolute_loc := SELF.distance;
  bool is_directed := false;

  bool within_boundary :=
    SOME v_location (
      v_location.is_main &
      (obj_inside(v_location, SELF) #
       SOME tc (
         (block_inside(v_location, tc) # block_inside_outside(v_location, tc)) &
         obj_inside(tc, SELF)
       )
      )
    );
}

class DIRECTED_RFID {
inherit RFID DIRECTED_OBJECT;

"""
Represents a directed RFID tag.
"""

Variables:
drf, drf1, drf2;

Parameters:
  """ The areas after the tag. """
  set<AREA> area_after;
  """ The areas before the tag. """
  set<AREA> area_before;

Functions:

  bool is_directed := true;
  bool is_nominal := SELF.positive_direction;
  bool is_reverse := ~SELF.is_nominal;

  int tin_in_nominal_direction :=
    if is_nominal(SELF)
    then SUM ti:SELF.area_after ti.id
    else SUM ti:SELF.area_before ti.id;

  int tin_in_reverse_direction :=
    if is_reverse(SELF)
    then SUM ti:SELF.area_after ti.id
    else SUM ti:SELF.area_before ti.id;

  int station_id_in_nominal_direction :=
    if is_nominal(SELF)
    then SUM v_location:SELF.area_after v_location.id
    else SUM v_location:SELF.area_before v_location.id;

  int station_id_in_reverse_direction :=
    if is_reverse(SELF)
    then SUM v_location:SELF.area_after v_location.id
    else SUM v_location:SELF.area_before v_location.id;

  int section_type_in_nominal_direction :=
  if (is_nominal(SELF) & SOME bsec:SELF.area_after true #
      is_reverse(SELF) & SOME bsec:SELF.area_before true
     ) then 2 else 0;

  int section_type_in_reverse_direction :=
     if (is_reverse(SELF) & SOME bsec:SELF.area_after true #
         is_nominal(SELF) & SOME bsec:SELF.area_before true
     ) then 2 else 0;

  int communication_in_nominal_direction := 0;
  int communication_in_reverse_direction := 0;

}

class NORMAL_TAG {
inherit DIRECTED_RFID;

Functions:
  int type_of_tag := 9;
  int tag_placement := 0;

}

class SIGNAL_FOOT_TAG {
inherit NORMAL_TAG;

Functions:
  int type_of_tag := 9;
  int tag_placement := if SELF.positive_direction then 1 else 2;

}

class ADJACENT_LINE_TAG {
inherit DIRECTED_RFID;

Functions:
  int type_of_tag := 11;
  bool adjacent_line_tins(TIN ti) :=
    SOME ti1 (
      obj_inside(ti1, SELF) &
      SOME sb:ti1.obj_inside (
        SOME v_location (
          obj_inside(v_location, SELF) & obj_border(v_location, sb) &
          SOME v_location1 (
            ~v_location=v_location1 & obj_border(v_location1, sb) &
            SOME sb1 (
              ~sb=sb1 &
              obj_border(v_location, sb1) &
              obj_border(v_location1, sb1) &
              obj_inside(ti, sb1)
            )
          )
        )
      )
    );
  int adjacent_line_1 :=
    SUM ti:SELF.adjacent_line_tins (
      ti.id
    );

}

class STOP_TAG {
inherit NORMAL_TAG;

}

class EXIT_TAG {
inherit DIRECTED_RFID;

Variables: rfx;


Functions:
  int type_of_tag := 9;
  int tag_placement := if SELF.is_nominal then 4 else 5;

  """ TODO: turn this into a parameter defining the exit tag pair. """
  bool is_second_exit :=
    SELF.is_nominal & SOME rfx (rfx.distance + 1000 == SELF.distance) #
    SELF.is_reverse & SOME rfx (rfx.distance - 1000 == SELF.distance);

  int communication_in_nominal_direction :=
    if SELF.is_nominal # SELF.is_second_exit then 1 else 0;

  int communication_in_reverse_direction :=
      if SELF.is_reverse # SELF.is_second_exit then 1 else 0;

}

class UNDIRECTED_RFID {
inherit RFID;

"""
Represents a undirected RFID tag.
"""

Variables:
urf, urf1, urf2;
}

class TURNOUT_TAG {
inherit UNDIRECTED_RFID;

Functions:

  int type_of_tag := 9;
  int tag_placement := 3;

  bool location(LOCATION v_location) := obj_inside(v_location, SELF);

  bool crossover(CROSSOVER co) := obj_inside(co, SELF);

  bool nominal_end(POINT po) :=
    SOME co:SELF.crossover (
        points(co, po) &
        SOME po1:po.other_crossover_end (distance(po) > distance(po1))
    );

  bool reverse_end(POINT po) :=
    SOME co:SELF.crossover (
        points(co, po) &
        SOME po1:po.other_crossover_end (distance(po) < distance(po1))
    );

  bool nominal_tin(TIN ti) :=
    SOME po:SELF.nominal_end obj_inside(ti, po);

  bool reverse_tin(TIN ti) :=
    SOME po:SELF.reverse_end obj_inside(ti, po);

  int tin_in_nominal_direction := SUM ti:SELF.nominal_tin ti.id;
  int tin_in_reverse_direction := SUM ti:SELF.reverse_tin ti.id;

  int station_id_in_nominal_direction := SUM v_location:SELF.location v_location.id;
  int station_id_in_reverse_direction := SUM v_location:SELF.location v_location.id;

  int section_type_in_nominal_direction := 0;
  int section_type_in_reverse_direction := 0;

  int communication_in_nominal_direction := 0;
  int communication_in_reverse_direction := 0;
}

class ADJUSTMENT_TAG {
inherit UNDIRECTED_RFID;

Functions:
  int type_of_tag := 12;

  int tin_id :=
    SUM ti (
      if obj_inside(ti, SELF)
      then ti.id
      else 0
    );

  bool advance_starter_si(MAIN_SIGNAL msi) :=
    is_advanced_starter(msi) &
    SOME rt (start_signal(rt, msi) & objects_in_path(rt, SELF));

  bool is_up_line := SOME msi:SELF.advance_starter_si msi.positive_direction;
}

class GATE_TAG {
inherit DIRECTED_RFID;

Functions:
  int type_of_tag := -1;
  int tag_placement := 0;

}

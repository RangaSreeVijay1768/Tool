class TIN {
inherit AREA;

"""
Represents a TIN.
"""

Variables:
  ti, ti1, ti2;

Parameters:
  int id;

Functions:

  bool is_auto_block :=
    SOME tc:SELF.block_inside SOME rt (
        contains_track(rt, tc) &
        SOME si:rt.start_signal si.section_type_auto_block
    );
}

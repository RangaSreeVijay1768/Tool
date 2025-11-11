PiSPEC 3.0

// Copyright (C) 2025 Prover Technology, All Rights Reserved

class BLOCK_SECTION {
inherit AREA;

Variables:
  bsec;


Functions: 
  
  """
  Absolute if the relevant home or advance starter signal is absolute; 
  otherwise, it is automatic.

  https://github.com/BHEPL/ir_kavach/issues/5
  """
  bool is_absolute := 
    SOME msi:SELF.obj_border (
      is_absolute(msi) &
      (is_home_signal(msi) # is_advance_starter_signal(msi))
    ) & 
    ~SOME msi obj_inside(SELF, msi);

}

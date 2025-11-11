PiSPEC 3.0

// Copyright (C) 2014 Prover Technology, All Rights Reserved


class MAIN_SIGNAL {
inherit SIGNAL;

"""
"""

Variables:
  msi, msi1, msi2;

Parameters:
  """
  The signal is the stop signal facing the beginning of the block section.
  """
  bool is_advanced_starter;

  bool has_route_indicator_1;
  bool has_route_indicator_2;
  bool has_route_indicator_3;
  bool has_route_indicator_4;
  bool has_route_indicator_5;
  bool has_route_indicator_6;

  bool is_automatic;
  bool is_modified_semi_automatic;
  bool is_semi_automatic;  

Functions:

  bool proceed;
  bool permissive_confirmed := SELF.proceed;
  bool stop_confirmed := SELF.red1 # SELF.red2 # SELF.red3;

  bool green1 := false;
  bool yellow1 := false;
  bool red1 := false;

  bool green2 := false;
  bool yellow2 := false;
  bool red2 := false;

  bool green3 := false;
  bool yellow3 := false;
  bool red3 := false;

  """
  TODO: implement the funtions.
  They are mentioned in the "Override Scenarios of Signals" table. 
  """
  bool is_mid_section_gate := false;
  bool is_modified_semi_automatic_gate := false;  

  bool is_absolute := 
    ~SELF.is_automatic & 
    ~SELF.is_modified_semi_automatic & 
    ~SELF.is_semi_automatic;
  
  """
  A starter signal is the first main signal positioned immediately after the 
  berthing line section and before the advance starter signal.
  
  Reference: Signal_Definitions_IR_v1.docx
  """
  bool is_starter_signal := 
    SOME ssec obj_inside(ssec, SELF) & 
    SOME mrt (
      end_signal(mrt, SELF) &
      SOME b_line_sect area_in_path(mrt, b_line_sect)
    );

  """
  An intermediate signal is a main signal positioned after the starter 
  signal and before the advance starter signal.
  
  Reference: Signal_Definitions_IR_v1.docx
  """
  bool is_intermediate_starter_signal := 
    SOME mrt
    SOME msi:mrt.start_signal (
      ~is_advanced_starter(SELF) &
      (is_starter_signal(msi) # is_intermediate_starter_signal(msi)) &
      end_signal(mrt, SELF)
    );
    
  bool is_advance_starter_signal := SELF.is_advanced_starter;

  int line_number :=
    SUM line:SELF.line line.line_number;

  int num_route_indicators := 
    (if SELF.has_route_indicator_1 then 1 else 0) +
    (if SELF.has_route_indicator_2 then 1 else 0) +
    (if SELF.has_route_indicator_3 then 1 else 0) +
    (if SELF.has_route_indicator_4 then 1 else 0) +
    (if SELF.has_route_indicator_5 then 1 else 0) +
    (if SELF.has_route_indicator_6 then 1 else 0);

  """
  The line number of the relevant end signals.
  """
  int end_signal_line(MAIN_SIGNAL msi) :=
    if (SOME mrt:SELF.begins_route end_signal(mrt, msi))
    then SUM line:msi.line line.line_number
    else -1;
    
StaticInvariants:

  """
  The number of routes starting from the signal must equal the number of route 
  indicators + 1, except for border signals.
  """
  CHECK_indicators :=  
    SUM mrt:SELF.begins_route 1 == SELF.num_route_indicators + 1 # 
    ~SOME mrt:SELF.begins_route true;


}

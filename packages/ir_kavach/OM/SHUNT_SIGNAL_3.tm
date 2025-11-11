PiSPEC 3.0

// Copyright (C) 2014 Prover Technology, All Rights Reserved


class SHUNT_SIGNAL_3 {
inherit SIGNAL;

"""
Object model class SHUNT_SIGNAL_3.

Instances of this class originate from objects in the
railyard (of type 'g_sig_shunt_3').
"""


Variables:
  ssi, ssi1, ssi2;

Functions: // Public

  bool permissive_confirmed;
  bool stop_confirmed := false;

  bool permissive_output := SELF.Permissive;

  bool yellowU;
  bool yellowR;
  bool yellowL;

Equations:

  """ The signal is displaying the permissive aspect. """
  Permissive := false;

Functions: // Constants

   """
   This shunting signal is used as an end signal also for main routes.
   """
  bool main_route_end :=
    SOME mrt end_signal(mrt, SELF);

}

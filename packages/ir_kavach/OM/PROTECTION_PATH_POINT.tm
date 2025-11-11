PiSPEC 3.0

// Copyright (C) 2014 Prover Technology, All Rights Reserved

class PROTECTION_PATH_POINT {
 inherit PATH_OBJECT;

"""
Represents a path from an object to a point protection object.
"""

Variables:
 v_path_prot_to_po,
 v_path_prot_to_po_1,
 v_path_prot_to_po_2;

Parameters:
 """
 True iff point object is required in left position to
 provide protection.
 """
 set<OBJECT> required_left;

 """
 True iff point object is required in right position to
 provide protection.
 """
 set<OBJECT> required_right;

}

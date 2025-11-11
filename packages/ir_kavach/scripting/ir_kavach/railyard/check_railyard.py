#
#
# Copyright (C) 2014 Prover Technology, All Rights Reserved
#

"""
Generic checks of a railyard model.
"""

import UtilityAPI

from geotypes import (
    RY_AREA_TYPES,
    RY_DELIMITER_TYPES,
    RY_DIRECTION_TYPES,
    RY_SIGNAL_TYPES)


# ------------------------------------------
# Interface
# ------------------------------------------

def all_checks(ryd):
    """
    Check that the layout is ok w.r.t. various consistency rules.
    Returns True iff all checks passed.
    If some check failed, a note/warning/error message is raised.
    """
    # removed dependency on prot_area
    # assert isinstance(ryd, RailyardProcessing)
    notes, warnings, errors = [], [], []

    passed, msg = ryd.check_oriented()
    if not passed:
        errors.append(msg)

    passed, msg = ryd.check_two_directions(
        types=RY_DIRECTION_TYPES)
    if not passed:
        warnings.append(msg)

    passed, msg = ryd.check_coplaced_with_delim(
        obj_types=RY_SIGNAL_TYPES,
        delim_types=RY_DELIMITER_TYPES)
    if not passed:
        warnings.append(msg)

    passed, msg = ryd.check_blocks_dont_intersect(
        block_types=RY_AREA_TYPES)
    if not passed:
        errors.append(msg)

    passed, msg = ryd.check_areas_contained_in_block(
        block_types=RY_AREA_TYPES)
    if not passed:
        warnings.append(msg)

    if len(notes) > 0:
        for msg in notes:
            UtilityAPI.LogNote(msg)

    if len(warnings) > 0:
        for msg in warnings:
            UtilityAPI.LogWarning(msg)

    if len(errors) > 0:
        for msg in errors:
            UtilityAPI.LogError(msg)

    return len(errors) == 0

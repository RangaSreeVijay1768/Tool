# -*- coding: utf-8 -*-
# Copyright (C) 2025 Prover Technology, all rights reserved

from .paths import is_siding_line
from iLock_Geography.geo_algorithms import (
    ObjectIter, SwitchIter, DirObjectIter)
from ir_kavach.lcf.geotypes import RY_MAIN_SIGNAL_TYPES
from ir_kavach import common
import UtilityAPI

def get_home_and_advanced_signals(path):
    """
    Finds Home and Advanced Starter signals from both ends of a line.
    The search extends from each end only up to the first switch encountered.
    It identifies the first inward-facing (Home) and outward-facing
    (Advanced Starter) signal. Signal names must not start with 'A'.
    """
    home_signals = []
    advanced_starter_signals = []

    home_signal_found = False
    advanced_found = False

    # from the beginning of the path
    for obj in ObjectIter(path):
        if obj.Subtype == "g_point":
            break
        # Find home signal
        if (obj.Subtype in RY_MAIN_SIGNAL_TYPES and
            not obj.Name.upper().startswith("A")
            and obj in DirObjectIter(path, facing=True) and
            not home_signal_found):

            home_signals.append(obj)
            home_signal_found = True

        # Find advanced starter signal
        if (obj.Subtype in RY_MAIN_SIGNAL_TYPES and
            not obj.Name.upper().startswith("A")
            and obj in DirObjectIter(path, facing=False) and
            not advanced_found):

            advanced_starter_signals.append(obj)
            advanced_found = True

    home_signal_found = False
    advanced_found = False

    # From the end of the path
    for obj in reversed(list(ObjectIter(path))):
        if obj.Subtype == "g_point":
            break
        # Find facing home signal
        if (obj.Subtype in RY_MAIN_SIGNAL_TYPES and
            not obj.Name.upper().startswith("A")
            and obj in DirObjectIter(path, facing=False) and
            not home_signal_found):

            home_signals.append(obj)
            home_signal_found = True

        # Find advanced starter signal
        if (obj.Subtype in RY_MAIN_SIGNAL_TYPES and
            not obj.Name.upper().startswith("A")
            and obj in DirObjectIter(path, facing=True) and
            not advanced_found):
            advanced_starter_signals.append(obj)
            advanced_found = True

    return home_signals, advanced_starter_signals


def generate(railyard, table_storage):
    signals = []
    for path in railyard.Paths:
        # Skip siding lines and loop lines
        if ((path.Subtype != "g_line" or
             is_siding_line(path) or
             "LOOP" in path.Name.upper())):
            continue

        h_signals, adv_signals = get_home_and_advanced_signals(path)
        if not h_signals:
            UtilityAPI.LogNote(
                "No home signal found in line %s." % path.Name)
        else:
            signals.extend(h_signals)
            for signal in h_signals:
                signal["is_home"] = "True"

        if not adv_signals:
            UtilityAPI.LogNote(
                "No advanced starter signal found in line %s." % path.Name)
        else:
            signals.extend(adv_signals)
            for signal in adv_signals:
                signal["is_advanced_starter"] = "True"

    return signals

#
# Copyright (C) 2014 Prover Technology, All Rights Reserved
#

"""
Creates crossover and diamond crossover objects,
(GenericOutside objects).
"""

from ..lcf.geotypes import (
    RY_POINT_TYPES,
    RY_SIGNAL_TYPES,
    RY_CROSSOVER_TYPE,
)
from PredefinedAttributes import (
    ATTRIBUTE_PROJECT_TREE_PATH,
    ATTRIBUTE_HIGHLIGHTING_COLOR,
    ATTRIBUTE_BENT_LEG,
    ATTRIBUTE_INTERACTIVE_OBJECT,
)
from iLock_Geography.geo_algorithms import (
    DirObj2DirObjPaths,
    createArea)
import UtilityAPI

# ------------------------------------------
# Utility functions
# ------------------------------------------

def acceptable_crossover_name_pair(name1, name2):
    """
    The names are acceptable as a crossover pair.
    """
    ok = (name1[:-1] == name2[:-1] and
          name1[-1].lower() in ['a', 'b'] and
          name2[-1].lower() in ['a', 'b'])
    return ok


def naming_crossover(po1, po2):
    """
    Return the name of the crossover instance to be created for
    points po1 and po2.

    :param po1: railyard object instance
    :param po2: railyard object instance
    :rtype: str
    """
    return "%s:CO" % po1.Name[:-1]


def __crossover_path_triple_condition(po1, po2, pt):
    """
    Only keep paths if they both are reverse/normal,
    and if both are left/right.
    """
    start_ni, edges, end_ni = pt
    start_i, end_i = start_ni.Index, end_ni.Index
    same_leftright = start_i == end_i

    start_reverse = int(po1[ATTRIBUTE_BENT_LEG]) == start_i
    end_reverse = int(po2[ATTRIBUTE_BENT_LEG]) == end_i
    same_reverse = start_reverse == end_reverse
    return same_leftright and same_reverse


def __crossover_path_edge_condition(processedNodeIndex, newNodeIndex, railyard):
    """
    When searching for crossovers, do not go past signals.
    """
    for obj in newNodeIndex.Node:
        if obj.Subtype in RY_SIGNAL_TYPES:
            return False
    return True


def build_crossovers(railyard):
    # Crossovers are generated from paths from bent leg to bent leg
    pathgen = DirObj2DirObjPaths(
        railyard,
        branch=True,
        noSuffix=False,
        beginFacing=True,
        endFacing=False,
        gType=RY_POINT_TYPES,
        edgeCondition=__crossover_path_edge_condition)
    done = set()
    crossovers = list()
    for path_triple in pathgen.generate():
        start_ni, edges, end_ni = path_triple
        po1 = next(pathgen.startObjects(start_ni))
        po2 = next(pathgen.endObjects(end_ni))
        if po1 in done or po2 in done:
            continue
        if (not acceptable_crossover_name_pair(po1.Name, po2.Name) or
            not __crossover_path_triple_condition(po1, po2, path_triple)):
            # Crossovers are only supposed to be generated for specially
            # named point pairs.
            UtilityAPI.LogNote("crossovers.py: Skipping %s, %s"
                               % (po1.Name, po2.Name))
            continue

        # Create crossover area
        area = createArea(RY_CROSSOVER_TYPE,
                          naming_crossover(po1, po2),
                          edges=edges)
        area[ATTRIBUTE_PROJECT_TREE_PATH] = "Design/Crossovers"
        area[ATTRIBUTE_HIGHLIGHTING_COLOR] = "Red"
        area[ATTRIBUTE_INTERACTIVE_OBJECT] = ", ".join((po1.Name, po2.Name))
        area["points"] = ", ".join((po1.Name, po2.Name))
        railyard.Areas.Add(area)
        crossovers.append(area)
        done.add(po1)
        done.add(po2)

    if len(crossovers) > 0:
        UtilityAPI.LogNote(
            "Created %s crossover object(s): \n  %s" % (
                len(crossovers),
                '\n  '.join(sorted([obj.Name for obj in crossovers]))))
    return crossovers

# ------------------------------------------
# Interface
# ------------------------------------------


def generate(ryd, table_storage):
    """
    Build crossovers and diamond crossovers
    """
    build_crossovers(ryd)

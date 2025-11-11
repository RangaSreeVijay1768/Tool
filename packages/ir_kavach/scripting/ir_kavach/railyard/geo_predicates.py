#
# Copyright (C) 2017 Prover Technology, All Rights Reserved
#

"""
Compute geo predicates
"""

# --------------------------------------------------------
# Imports
# --------------------------------------------------------

from iLock_Geography.geo_algorithms import DirObj2DirObjPaths
from iLock_Geography.geo_util import (stringIterable2set, stringIterable2tuple)
from iLock_Geography.geo_algorithms import nodeBoundaryIter
from lcf_utils.tables import make_lcf_table


import ir_kavach.railyard.crossovers
import ir_kavach.lcf.geotypes as geotypes


# --------------------------------------------------------
# Interface
# --------------------------------------------------------

def register_table_predicates(lcf2pis):
    """
    Compute geo predicates

    @type lcf2pis: LCFWorkflow
    """
    railyard = lcf2pis.modifyRailyard(lambda r: r)
    _register_table_predicates_location_area(lcf2pis, railyard)
    # _register_table_predicates_crossovers(lcf2pis, railyard)


def _register_table(lcf2pis, name, py_rows):
    description = "Generated in '%s'." % __file__
    table = make_lcf_table(name, py_rows, description)
    lcf2pis.addPrimaryTable(table)


# --------------------------------------------------------
# Location area predicates
# --------------------------------------------------------


def _register_table_predicates_location_area(lcf2pis, railyard):
    block_geo_types = set(geotypes.RY_AREA_TYPES)

    areas = set([area for area in railyard.Areas])

    blocks = set([area for area in railyard.Areas if
                  area.Subtype in block_geo_types])

    obj_border = []
    obj_inside = []
    obj_inside_outside = []
    block_inside = []
    block_inside_outside = []

    for area in areas:
        block_inside0 = [
            (area, block) for block in blocks if area.Contains(block)]
        block_inside_outside0 = set()
        for edge in area.Edges:
            block_inside_outside0 |= set(
                block for block in railyard.EdgeToAreas(edge) if
                block in blocks)
        tmp = set(block for block in block_inside_outside0 if
                  (not block <= area))

        block_inside_outside += [(area, block) for block in tmp]
        block_inside += block_inside0
        border_nodes = set(nodeBoundaryIter(area))
        nodes = set(area.Nodes)
        inner_nodes = nodes - border_nodes
        for node in inner_nodes:
            for obj in node:
                obj_nodes = railyard.RailyardObjectToNodes(obj)
                if len([tmp_node for tmp_node in obj_nodes if
                        tmp_node not in nodes]) > 0:
                    obj_inside_outside.append((area, obj))
                else:
                    obj_inside.append((area, obj))

        for node in border_nodes:
            for obj in node:
                obj_border.append((area, obj))

    _register_table(lcf2pis, "t_obj_border", obj_border)
    _register_table(lcf2pis, "t_obj_inside", obj_inside)
    _register_table(lcf2pis, "t_obj_inside_outside", obj_inside_outside)
    _register_table(lcf2pis, "t_block_inside_outside", block_inside_outside)


# --------------------------------------------------------
# Crossover predicates
# --------------------------------------------------------

def _register_table_predicates_crossovers(lcf2pis, railyard):
    def _pick(node, types):
        """
        Return an object in node whose type is in the set
        types. Return None if there is no such object in node.
        """
        for obj in node:
            if obj.Subtype in types:
                return obj
        return None

    pointTypes = geotypes.RY_POINT_TYPES
    pointTypesS = stringIterable2set(pointTypes)
    pointTypesT = stringIterable2tuple(pointTypes)
    cb_path_ok = crossovers.crossover_path_ok
    naming_fun = crossovers.naming_crossover

    crossover_points = []
    done = set()
    for path_triple in DirObj2DirObjPaths(railyard).generate(
            pointTypesT, endFacing=False):
        start_ni, _, end_ni = path_triple
        po1 = _pick(start_ni.Node, pointTypesS)
        po2 = _pick(end_ni.Node, pointTypesS)
        if (po1 is None or
            po2 is None or
            start_ni in done or
                not cb_path_ok(railyard, path_triple, po1, po2)):
            continue

        done.add(start_ni)
        done.add(end_ni)

        crossover = railyard.getRailyardComponent(naming_fun(po1, po2))

        crossover_points.append((crossover, po1))
        crossover_points.append((crossover, po2))

    _register_table(lcf2pis, "t_point", crossover_points)

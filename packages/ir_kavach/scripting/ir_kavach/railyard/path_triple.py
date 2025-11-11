#
#
# Copyright (C) 2014 Prover Technology, All Rights Reserved
#

"""
Utility functions for path triples.
"""

# --------------------------------------------------------
# Imports
# --------------------------------------------------------

from collections.abc import Iterator
from typing import Tuple
import RailyardFactory as RF

from iLock_Geography.geo_algorithms import (
    areaIter,
    isPositive,
    isSwitch,
    objectConnectorIter,
    SwitchIter)
import UtilityAPI
from ir_kavach.lcf.geotypes import (RY_TRACK_CIRCUIT_TYPE)
from ir_kavach.lcf.geotypes import (
    RY_AREA_TYPES
)

DUMMY_TYPE = 'g_sig2sig'
DUMMY_NAME = 'DUMMY'

# --------------------------------------------------------
# Interface functions
# --------------------------------------------------------


def dummy_path_from_triple(path_triple):
    start_ni, edges, _ = path_triple
    return RF.Path(DUMMY_TYPE, DUMMY_NAME, start_ni.Node, edges)


def path_dir_is_pos(path_triple, railyard):
    """
    Return True iff path_triple has positive direction
    in the railyard.
    """
    start_ni, edges, _ = path_triple
    dpath = RF.Path(DUMMY_TYPE, DUMMY_NAME, start_ni.Node, edges)
    return isPositive(dpath, railyard)


def covered_by_area_types(railyard, path_triple_set, area_types):
    """
    Return True iff all edges of the path triples
    (can be seen as an area) are covered by
    an area of a type in area_types.
    """
    assert type(area_types) == list
    for item in area_types:
        assert type(item) == str

    edges = set()
    for path_triple in path_triple_set:
        _, edges, _ = path_triple
        for edge in edges:
            tracks = set(
                a for a in railyard.EdgeToAreas(edge) if
                a.Subtype in area_types)
            if len(tracks) == 0:
                return False
    return True


def path_triple_is_minimal(railyard, path_triple, path_triples):
    """
    Return true iff `path_triple` is minimal
    in the sense that there exists no other element `path_triple_min`
    in `path_triples` such that:
      - it has the start and end signal as `path_triple`, and
      - the sequence of switches where `path_triple_min` traverses the reverse leg
        is a subsequence of the set of switches where `path_triple` traverses
        the reverse leg
    """
    def is_subsequence(list1, list2):
        iter2 = iter(list2)
        return all(el1 in iter2 for el1 in list1)

    def reverse_switches(path_triple) -> Tuple[Iterator, Iterator]:
        path = dummy_path_from_triple(path_triple)
        return SwitchIter(path, diverging=True)

    def partial_order_leq(path_triple1, path_triple2):
        """ path_triple1 <= path_triple2 """
        start_ni1, _, end_ni1 = path_triple1
        start_ni2, _, end_ni2 = path_triple2
        if start_ni1 != start_ni2 or end_ni1 != end_ni2:
            return False
        r_switches1 = reverse_switches(path_triple1)
        r_switches2 = reverse_switches(path_triple2)
        return is_subsequence(r_switches1, r_switches2)
    
    for path_triple2 in path_triples:
        if path_triple2 == path_triple:
            continue
        if partial_order_leq(path_triple2, path_triple):
            return False
    return True


def intersects_at_most_once(railyard, path_triple, block_types):
    """
    Return true iff the path triple intersect
    a block of the provided block_types at most once.
    """
    assert type(block_types) == list
    for item in block_types:
        assert type(item) == str

    start_ni, edges, _ = path_triple
    path = RF.Path(DUMMY_TYPE, DUMMY_NAME, start_ni.Node, edges)
    tracks = []
    for area in areaIter(path, railyard, block_types):
        area = list(area)
        tracks.append(area[0].Name)
    if len(tracks) == len(set(tracks)):
        return True
    return False


def points_left_right(path_triple):
    """
    Return (left, right) where left/right are the points traversed
    left/right in the provided path triple.
    """
    start_ni, edges, _ = path_triple
    dpath = RF.Path(DUMMY_TYPE, DUMMY_NAME, start_ni.Node, edges)
    left, right = set(), set()
    for in_index, obj, out_index in objectConnectorIter(dpath):
        if isSwitch(obj):
            if in_index == 0 and out_index == 1:
                left.add(obj)
            elif in_index == 0 and out_index == 2:
                right.add(obj)

    return left, right


def path_triple_ok_1(path_triple, left, right):
    """
    Return True iff that path triple does not traverse
    a point in violation of the provided point positions:

    * the path_triple does not traverse a point left,
      while that point is in `rigth`
    * the path_triple does not traverse a point right,
      that point is in `left`
    """
    left0, right0 = points_left_right(path_triple)
    if any([obj in right for obj in left0]):
        return False
    elif any([obj in left for obj in right0]):
        return False
    return True

def _nodes_in_path_triple_ordered(path_triple):
    """
    Return list of nodes in path triple.
    The list is ordered.

    Copied from iLock_prot_area.common
    """
    start_ni, edges, _ = path_triple
    nodes = []
    for i, edge in enumerate(edges):
        ni1, ni2 = edge.NodeIndices
        if i == 0:
            if ni1 == start_ni:
                nodes.append(ni1.Node)
                nodes.append(ni2.Node)
            else:
                nodes.append(ni2.Node)
                nodes.append(ni1.Node)
        else:
            if ni1.Node == nodes[-1]:
                nodes.append(ni2.Node)
            else:
                nodes.append(ni1.Node)
    return nodes

def objects_in_path_ordered(path_triple, types):
    objs = []
    nodes = _nodes_in_path_triple_ordered(path_triple)
    for i, node in enumerate(nodes):
        for obj in node:
            if obj.Subtype in types:
                objs.append(obj)
    return objs


def area_of_node(ry, node, area_types):

    for area in ry.Areas:
        if area.Subtype not in area_types:
            continue
        if node in area.Nodes:
            return area


def last_objects_in_path(ry, path_triple, types):
    objs = []
    nodes = _nodes_in_path_triple_ordered(path_triple)
    area_last_obj = None
    for i, node in enumerate(reversed(nodes)):
        for obj in node:
            if obj.Subtype in types:
                if area_last_obj is None:
                    area_last_obj = area_of_node(ry, node, RY_AREA_TYPES)
                    objs.append(obj)
                elif area_of_node(ry, node, RY_AREA_TYPES) != area_last_obj:
                    return objs
                else:
                    objs.append(obj)
    return objs

def objects_in_path_last_track(ry, path_triple, types):
    """Find the object of give types in the last track of the path triple (its end node).
    """
    start_ni, _, end_ni = path_triple
    start_n, end_n = start_ni.Node, end_ni.Node

    a = area_of_node(ry, end_n, RY_AREA_TYPES)
    objs = []
    if a is not None:
        for n in a.Nodes:
            for obj in n.Objects:
                if obj.Subtype in types:
                    objs.extend(n.Objects)
    return objs

def without_facing_object(railyard, path_triple, types):
    """
    Callback used in "via path" generation.

    Returns False iff the path contains a facing object
    of a type in `types`  (excluding the 1st and last
    nodes in the path, however).
    """
    start_ni, edges, _ = path_triple
    nodes = _nodes_in_path_triple_ordered(path_triple)
    for i, node in enumerate(nodes):
        if i == 0 or i == len(nodes) - 1:
            continue
        for obj in node:
            if obj.Subtype in types:
                path = RF.Path(DUMMY, DUMMY, start_ni.Node, edges)
                if (isPositive(obj, railyard) == isPositive(path, railyard)):
                    return False
    return True

def without_object(railyard, path_triple, types):
    """
    Returns False iff the path contains an object
    of a type in `types`.
    """
    start_ni, edges, _ = path_triple
    nodes = _nodes_in_path_triple_ordered(path_triple)
    for i, node in enumerate(nodes):
        for obj in node:
            if obj.Subtype in types:
                return False
    return True

from collections import defaultdict
import math
import os
from iLock_Geography.geo_algorithms import edgeIter
from iLock_Geography.geo_algorithms.pathiter import nodeConnectorIter
from lcf_utils import tables
import UtilityAPI
import RailyardFactory as RF
from PredefinedAttributes import (
    ATTRIBUTE_PROJECT_TREE_PATH)

from ir_kavach.lcf.geotypes import (
    RY_SWITCH_TYPE,
    resolve_union_type,
)
from ir_kavach.common import ATTRIBUTE_LENGTH

SEGMENT_TYPE = "g_distance_path"


def get_segments(railyard):
    """
    Get all "segment" paths. These are paths that cover the (relevant
    part of the) railyard and are supposed to have a length. Segments
    can be used to give precise railyard positions as a segment and an
    offset from the start of the segment.
    """
    segments = []
    for path in railyard.Paths:
        if path.Subtype == SEGMENT_TYPE:
            segments.append(path)
    return segments


def get_end_node_to_segments_dict(railyard):
    """
    Dictionary (INode -> list(IPath)) from nodes to segments ending in that node.
    """
    segs = get_segments(railyard)
    result = defaultdict(list)
    for seg in segs:
        result[seg.End].append(seg)
    return result


def get_start_node_to_segments_dict(railyard):
    """
    Dictionary (INode -> list(IPath)) from nodes to segments starting in that node.
    """
    segs = get_segments(railyard)
    result = defaultdict(list)
    for seg in segs:
        result[seg.Start].append(seg)
    return result


def euclidean_distance(n1, n2):
    """
    Compute the pixel distance between a pair of nodes.
    """
    return math.sqrt((n1[0] - n2[0]) ** 2 + (n1[1] - n2[1])**2)


def path_length(path):
    """
    Compute the pixel length of a path.
    """
    return distance_along_path(path, path.End)


def distance_along_path(path, node):
    """
    Get the pixel distance to a given node along the given path.
    """
    if node == path.Start:
        return 0
    length = 0
    for edge in edgeIter(path):
        n1 = edge[0].Node
        n2 = edge[1].Node
        length += euclidean_distance((n1.X, n1.Y), (n2.X, n2.Y))
        if n2 == node:
            return length
    assert False, "Node %s not in path %s." % (node.Name, path.Name)


def get_edge_at_offset(path, offset):
    """
    Find the edge that holds the position that is 'offset' pixels from
    the start of the path.
    """
    length = offset
    for npair, edge in zip(edgeIter(path), path.Iterator):
        n1 = npair[0].Node
        n2 = npair[1].Node
        l = euclidean_distance((n1.X, n1.Y), (n2.X, n2.Y))
        length -= l
        if length <= 0:
            return edge
    # Offset is outside the path; return last edge seen
    return edge


def __get_nedge_at_offset(path, offset):
    """
    Helper function for finding a position along a path.

    Returns a tuple consisting of
      - the two nodes of the edge where the target lives
      - their distance, and
      - the remaining distance from the first node to reach the target position.
    """
    length = offset
    for npair in edgeIter(path):
        n1 = npair[0].Node
        n2 = npair[1].Node
        l = euclidean_distance((n1.X, n1.Y), (n2.X, n2.Y))
        length -= l
        if length <= 0:
            return n1, n2, l, length + l
    # Offset is outside the path; return last edge seen
    return n1, n2, l, length + l


def get_position_at_offset(path, offset):
    """
    Gets the (x, y) position that is 'offset' pixels
    from the beginning of the given 'path'.
    """
    x = 0
    y = 0
    n1, n2, length, noffset = __get_nedge_at_offset(path, offset)
    x = n1.X + (n2.X - n1.X) * noffset/length
    y = n1.Y + (n2.Y - n1.Y) * noffset/length
    return (x, y)


def get_rotation_at_offset(path, offset):
    """
    Gets the appropriate angle (0-360) of rotation for an
    object 'offset' pixels from the beginning of the given
    'path'.
    """
    n1, n2, length, noffset = __get_nedge_at_offset(path, offset)
    if n1.Y == n2.Y:
        return 0
    if n1.X == n2.X:
        return -90
    if n2.X < n1.X:
        n1, n2 = n2, n1

    # n1 is to the left, n2 is to the right
    dy = abs(n1.Y - n2.Y)
    dx = n2.X - n1.X
    angle = math.degrees(math.atan(dy/dx))
    if n1.Y < n2.Y:
        return angle
    else:
        return 360 - angle


def equal_paths(path1, path2):
    """
    Check if two paths are equal (same type, same nodes and edges, in same order).
    """
    if (path1.Subtype != path2.Subtype or
        path1.Start != path2.Start or
        path1.End != path2.End):
        return False

    list1 = [e for e in path1.Iterator]
    list2 = [e for e in path2.Iterator]
    return list1 == list2


def split_edges(old_railyard, edge_splits, dimension_nodes, dimension_edges):
    """
    Split edges in railyard by inserting nodes in existing edges.

    @param edge_splits: a list of (edge, node) pairs each such pair
      contains an edge and a node that splits the edge in two (or more
      if there are more pairs with nodes for the same edge).
    @return IRailyard: An updated railyard
    """
    old_graph = old_railyard.Graph
    new_graph = RF.Graph(old_graph.Subtype, old_graph.Name)
    for n in old_graph.Nodes:
        new_graph.Nodes.Add(n)
    for e in old_graph.Edges:
        new_graph.Edges.Add(e)

    # Add edges for creating dimension lines
    for n in dimension_nodes:
        new_graph.Nodes.Add(n)
    for e in dimension_edges:
        new_graph.Edges.Add(e)

    # Adjust graph
    replacements = defaultdict(list)
    edge_to_nodes = defaultdict(list)
    for edge, node in edge_splits:
        edge_to_nodes[edge].append(node)
    for edge in edge_to_nodes:
        nodes = edge_to_nodes[edge]
        # Remove old edge from graph
        new_graph.Edges.Remove(edge)

        # Sort nodes left to right
        n_list = sorted(nodes + [ni.Node for ni in edge.NodeIndices],
                        key=lambda x: x.X)
        ni_pairs = list()
        last_ni = edge.NodeIndex(n_list[0])
        for n in n_list[1:-1]:
            ni_pairs.append((last_ni, RF.NodeIndex(n, 0)))
            last_ni = RF.NodeIndex(n, 1)
        ni_pairs.append((last_ni, edge.NodeIndex(n_list[-1])))

        # Add new nodes to graph
        for node in nodes:
            new_graph.Nodes.Add(node)

        # Add new edges to graph
        for ni1, ni2 in ni_pairs:
            e = RF.Edge(ni1, ni2)
            e.Positive = ni2
            new_graph.Edges.Add(e)
            replacements[edge].append(e)

    # Create new railyard
    railyard = RF.Railyard(new_graph, unlock=True)

    # Modify areas in the old railyard by subsituting new edges
    for area in old_railyard.Areas:
        if not any(e in replacements for e in area.Edges):
            # Unchanged area
            railyard.Areas.Add(area)
        else:
            edges = list()
            for e in area.Edges:
                if e in replacements:
                    for re in replacements[e]:
                        edges.append(re)
                else:
                    edges.append(e)
            nodes = set()
            for e in edges:
                for ni in e.NodeIndices:
                    if ni.Node not in nodes:
                        nodes.add(ni.Node)

            # Create new area
            new_area = RF.Graph(area.Subtype, area.Name)
            for n in nodes:
                new_area.Nodes.Add(n)
            for e in edges:
                new_area.Edges.Add(e)
            for kvp in area.Attributes:
                new_area[kvp.Key] = kvp.Value
            railyard.Areas.Add(new_area)

    # Modify paths in the old railyard by subsituting new edges
    for path in old_railyard.Paths:
        if not any(e in replacements for e in path.Iterator):
            # Unchanged path
            railyard.Paths.Add(path)
        else:
            edges = list()
            last_node = path.Start
            for e in path.Iterator:
                if e in replacements:
                    res = replacements[e]
                    if any(last_node == ni.Node for ni in res[0].NodeIndices):
                        pass
                    elif any(last_node == ni.Node for ni in res[-1].NodeIndices):
                        res.reverse()
                    else:
                        assert False, (
                            "Bad replacement of edge " + repr(e) + " " +
                            repr(replacements[e]) + " " +
                            repr(last_node))
                    for re in res:
                        edges.append(re)
                        last_node = re.Other(re.NodeIndex(last_node)).Node
                else:
                    edges.append(e)
                    last_node = e.Other(e.NodeIndex(last_node)).Node

            # Create new path
            new_path = RF.Path(path.Subtype, path.Name, path.Start, edges)
            for kvp in path.Attributes:
                new_path[kvp.Key] = kvp.Value
            railyard.Paths.Add(new_path)

    # Add the auxiliary objects of the old railyard to the new one
    for o in old_railyard.AuxiliaryObjects:
        railyard.AuxiliaryObjects.Add(o)

    # Done
    return railyard

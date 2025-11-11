#! /usr/bin/env python
# -*- coding: latin-1 -*-
#
# FILE: end_nodes.py
# CODE: Python
#
# Copyright (C) 2013-2014 Prover Technology, All Rights Reserved

"""
Generate end nodes
"""

# ----------------------------------------------------
# Imports
# ----------------------------------------------------
import UtilityAPI

import RailyardFactory as RF

from PredefinedAttributes import (
    ATTRIBUTE_PROJECT_TREE_PATH)

from iLock_Geography.geo_algorithms import DirObj2DirObjPaths

from iLock_prot_area.common import PREFIX


# ----------------------------------------------------
# Constants
# ----------------------------------------------------

GEO_END_NODE_SAFE = 'g_end_safe'
GEO_END_NODE_UNSAFE = 'g_end_unsafe'


# ----------------------------------------------------
# Functionality related to layout end nodes
# ----------------------------------------------------
class End2FirstNodePaths(DirObj2DirObjPaths):
    """
    Path generator for paths from an end node
    to the next (closest) node.
    """
    def __init__(self, railyard, node):
        DirObj2DirObjPaths.__init__(self, railyard)
        self.node = node
        assert node.Degree == 1

    def generate(self, g_type):
        """ Return iterator for the generated paths. """
        return DirObj2DirObjPaths.generate(self, g_type)


def get_safe_end_nodes(railyard, obj_types):
    """
    Return the set of "safe" end nodes; an end node is
    "safe" if the node(-s) closest to the end node (generated
    with End2FirstNodePaths) contains an object of a type
    in obj_types (a set of strings, each string being a
    type name).

    Note: implementation below supports multiple paths from
    end node, whereas this cannot be the case for railyards
    created with Prover iLock.
    """
    assert type(obj_types) == set
    safe_end_nodes = set()
    for node in railyard.Graph.Nodes:
        if not (node.Degree == 1):
            continue
        path_gen = End2FirstNodePaths(railyard, node)
        path_iter = list(path_gen.generate(g_type="*"))
        no_safe_paths = 0
        for path_triple in path_iter:
            start_ni, _, end_ni = path_triple
            if any([obj.Subtype in obj_types for obj in end_ni.Node]):
                no_safe_paths = no_safe_paths + 1

        if no_safe_paths > 0 and \
           no_safe_paths == len(path_iter):
            safe_end_nodes.add(node)

    return safe_end_nodes


def get_end_nodes(railyard, types):
        """
        Return railyard's end nodes partitioned into two equivalence classes:

        * nodes that can delimit a protection area ("safe")
        * nodes that cannot delimit a protection area ("unsafe").

        An end node is classified "safe" iff the railyard node closest
        to the end node contains an object of a type in `obj_types`.

        "safe" and "Unsafe" end nodes affect protection area generation.

        :param set types: set of strings
        :type types: set(str)
        :return: A tuple of safe end nodes and unsafe end nodes, respectively
        :rtype: tuple(list, list)
        """
        assert type(types) == set
        for item in types:
            assert type(item) == str

        safe_end_nodes = get_safe_end_nodes(railyard, types)
        unsafe_end_nodes = [node for node in railyard.Graph.Nodes if
                            node.Degree == 1 and
                            node not in safe_end_nodes]

        return safe_end_nodes, unsafe_end_nodes


class EndNodes:

    def __init__(self):
        self._railyard = None
        self.registered_end_nodes = False
        self.end_node_obj_type_safe = 'None'
        self.end_node_obj_type_unsafe = 'None'

    def pip_end_node_objects(self, safe, unsafe):
        """
        Add objects of type GEO_END_NODE_SAFE and
        END_NODES_UNSAFE to the end nodes safe
        and unsafe, respectively.
        """
        for node in sorted(safe, key=lambda x: x.Name):
            assert node not in unsafe
            assert node.Degree == 1
        for node in sorted(unsafe, key=lambda x: x.Name):
            assert node not in safe
            assert node.Degree == 1

        attributes = [
            (ATTRIBUTE_PROJECT_TREE_PATH,
             "%s" % '/'.join([PREFIX, 'Components', 'End nodes']))]

        safe_objects = []
        cnt = 0
        for node in sorted(safe, key=lambda x: x.Name):
            obj = RF.GenericInsideObject(
                GEO_END_NODE_SAFE,        # geo_type
                '$g_end_safe-%s' % cnt)  # name
            for attr, val in attributes:
                obj[attr] = val
            node.Objects.Add(obj)
            safe_objects.append((obj.Name,))
            cnt = cnt + 1
        cnt = 0
        for node in sorted(unsafe, key=lambda x: x.Name):
            obj = RF.GenericInsideObject(
                GEO_END_NODE_UNSAFE,        # geo_type
                '$g_end_unsafe-%s' % cnt)  # name
            for attr, val in attributes:
                obj[attr] = val
            node.Objects.Add(obj)
            cnt = cnt + 1

# ----------------------------------------------------
# Interface
# ----------------------------------------------------

    def pip_end_nodes(self, nodes_safe, nodes_unsafe):
        """
        "Unsafe" end nodes are registered, so that they cannot
        delimit protection areas.

        An object is added to each safe and unsafe end node.

        Returns tuple (safe object type, unsafe object type).
        """
        assert type(nodes_safe) == list
        assert type(nodes_unsafe) == list

        # Add an object to each end node
        self.pip_end_node_objects(nodes_safe, nodes_unsafe)

        return GEO_END_NODE_SAFE, GEO_END_NODE_UNSAFE

    def generate(self, railyard):
        """
        Register unsafe end nodes. Returns tuple of
        (safe_t, unsafe_t) : the object type indicating
        the safe and unsafe object, respectively.
        """
        safe, unsafe = get_end_nodes(railyard,
                                     set(['non_existing_obj_type_name']))
        safe, unsafe = unsafe, safe
        # Unsafe end nodes are registered (by adding objects
        # of a certain type t osuch end nodes).
        safe_type, unsafe_type = self.pip_end_nodes(
            sorted(list(safe), key=lambda x: x.Name),
            sorted(list(unsafe), key=lambda x: x.Name))

        # Remember that we've registered..
        self.registered_end_nodes = True

        # Remember the safe and unsafe object types
        self.end_node_obj_type_safe = safe_type
        self.end_node_obj_type_unsafe = unsafe_type

        UtilityAPI.LogNote(
            'There are %s/%s "safe"/"unsafe " layout end nodes' % (
                len(safe), len(unsafe)))

        return safe_type, unsafe_type

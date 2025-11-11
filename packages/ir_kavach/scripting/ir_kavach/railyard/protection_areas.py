# -*- coding: utf-8 -*-
# Copyright (C) 2022 Prover Technology, all rights reserved

"""
Generate protection areas; representing sets of protection paths.
"""

# --------------------------------------------------------
# Imports
# --------------------------------------------------------

try:
    from itertools import zip_longest
except ImportError:
    # Python2
    from itertools import izip_longest as zip_longest

from collections import defaultdict

from itertools import permutations

import prover.specification.types as T

import UtilityAPI

from PredefinedAttributes import (
    ATTRIBUTE_PROJECT_TREE_PATH,
    ATTRIBUTE_DIRECTION_LEG,
    ATTRIBUTE_HIGHLIGHTING_COLOR)

from lcf_utils.tables import make_lcf_table

from iLock_Geography.geo_algorithms import (
    generateArea,
    createArea)

from ir_kavach.lcf.geotypes import resolve_union_type


# Helpers


def __prefix_path(path_a, path_b):
    """
    True if path A contains path B as a strict subpath starting
    in the same node.
    """
    if path_a.Start != path_b.Start:
        return False
    for ea, eb in zip_longest((e for e in path_a.Iterator),
                              (e for e in path_b.Iterator)):
        if ea is None:
            # A has ended before B
            return False
        if eb is None:
            # B has ended before A without diffs
            return True
        if ea != eb:
            # Diff Found
            return False
    # Paths must have been equal if no diff has been found; strict so False
    return False


# --------------------------------------------------------
# Interface
# --------------------------------------------------------


def generate(railyard, table_storage):
    # Collection of primary table data
    table_rows = list()

    # Collect protection paths per protection object
    name_to_paths = defaultdict(list)
    paths = list()
    for p in railyard.Paths:
        if p.Subtype != "g_protection_path":
            continue
        paths.append(p)
        edges = list((e for e in p.Iterator))

        # Start object is either a main signal (for front protection),
        # or a point or track crossing (for flank protection)
        for o in p.Start.Objects:
            # Facing signal with front protection paths
            if (o.Subtype in resolve_union_type("RY_MAIN_SIGNAL") and
                o[ATTRIBUTE_DIRECTION_LEG] == str(
                    edges[0].NodeIndex(p.Start).Index)):
                name_to_paths["front_" + o.Name].append(p)
            # Facing point with flank protection paths
            elif (o.Subtype in resolve_union_type("RY_POINT") or
                  o.Subtype in resolve_union_type("RY_TRACK_CROSSING")):
                leg = str(edges[0].NodeIndex(p.Start).Index)
                name_to_paths["flank_" + o.Name + "leg" + leg].append(p)

    # Find collections of protection paths that together
    # make up consistent protection areas
    sub_to_super_dict = defaultdict(set)
    super_to_sub_dict = defaultdict(set)
    for p1, p2 in permutations(paths, 2):
        if __prefix_path(p1, p2):
            sub_to_super_dict[p2].add(p1)
            super_to_sub_dict[p1].add(p2)
    def minimize(path_set):
        """ Remove prefix paths; only keeping the longest paths. """
        result = set()
        for p in path_set:
            if ((p not in sub_to_super_dict or
                 not sub_to_super_dict[p].intersection(path_set))):
                # Only add paths that are not prefixes of other paths
                result.add(p)
        return result
    def inconsistent(path_set):
        """
        The path set does not represent a proper protection area
          1. one path ends in a point that is also in another path but
             in a different position
          2. one path ends in a point inside another path, but not in the
             last node
        """
        for p in path_set:
            if p.End.Degree == 3:
                edges = [e for e in p.Iterator]
                last = edges[-1]
                lastNi = last.NodeIndex(p.End)
                if lastNi.Index == 0:
                    continue
                for other_p in path_set:
                    if other_p == p:
                        continue
                    other_a = other_p.AsArea()
                    # 1
                    if lastNi in other_a.BorderIterator:
                        return True
                    # 2
                    if ((lastNi.Node in other_a.Nodes and not
                         lastNi.Node == other_p.End)):
                        return True
        return False
    def get_protection_path_sets(path_set):
        """
        Generator over path sets that constitute valid protection
        areas (assuming the path_set contains valid protection paths
        covering all branches).
        """
        # Remove redundant prefixes
        mini = minimize(path_set)
        # Skip inconsistent areas
        if not inconsistent(mini):
            yield mini
        # Recurse by removing longest paths one at a time along with
        # other paths with the same prefix up until the next possible
        # protection
        for p in mini:
            subs = super_to_sub_dict[p]
            super_dicts = [sub_to_super_dict[sub]
                           for sub in subs]
            if len(super_dicts) == 0:
                # This path cannot be removed or the protection area breaks
                continue
            elif len(super_dicts) == 1:
                # This path can be removed without any other paths
                cut_branches = super_dicts[0]
            else:
                # This path needs to be removed along with some others
                cut_branches = set.intersection(*super_dicts)
            # Recurse after removing some branches in order to find smaller areas
            for ps in get_protection_path_sets(
                    path_set.difference(cut_branches)):
                yield ps

    # Create area objects...
    for name, path_list in name_to_paths.items():
        # Set of path sets where each path set shall become an area
        path_sets = list()
        for ps in get_protection_path_sets(set(path_list)):
            if ps not in path_sets:
                path_sets.append(ps)
        # Sort by number of edges in area first and by name second
        path_sets.sort(key=lambda ps:
                       (sum((len(set([e for e in p.Iterator])) for p in ps)),
                        sorted([p.Name for p in ps])))

        # Create one area per set
        for i, path_set in enumerate(path_sets):
            # Create area
            edges = set(e for p in path_set for e in p.Iterator)
            if len(path_sets) > 0:
                area_name = name + ":" + str(i+1)
            else:
                area_name = name
            area = createArea("g_protection_area", area_name, edges=edges)
            area[ATTRIBUTE_HIGHLIGHTING_COLOR] = path_list[0][
                ATTRIBUTE_HIGHLIGHTING_COLOR]
            folder = '/'.join(path_list[0][
                ATTRIBUTE_PROJECT_TREE_PATH].split("/")[:3] +
                              ["Protection areas"])
            area[ATTRIBUTE_PROJECT_TREE_PATH] = folder
            railyard.Areas.Add(area)

            # Create primary LCF table data
            for path in path_set:
                table_rows.append((area.Name, path.Name))

    # Primary table data ready
    table_storage.append(
        make_lcf_table("t_protection_area_paths", table_rows,
                       "protection area is based on the given "
                       "protection paths"))
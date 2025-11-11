# ---------------------------------------------------------------------------
# Imports
# ---------------------------------------------------------------------------

import RailyardFactory as RF

from PredefinedAttributes import (
    ATTRIBUTE_HIGHLIGTING_COLOR,
    ATTRIBUTE_PROJECT_TREE_PATH)
from PredefinedAttributes import ATTRIBUTE_DIRECTION_LEG

from iLock_Geography.geo_algorithms import (
    inObjIter,
    isPositive,
    DirObj2DirObjPaths)

from iLock_Geography.type_manager import (
    ALL_TYPE_C,
    PATH_TYPE)


def from_facing_to_facing(railyard, from_obj, end_types,
                          begin_facing=True, end_facing=True,
                          path_restriction=None,
                          point_optimization=(None, None)):
    """
    Return tuple: (iterator, path generator) for the set of
    paths from the facing Geo object 'from_obj' to the next
    facing Geo object of type in the set 'end_types'.
    """
    # --------------------------------------------------------
    # Prepare and check point_optimization arguments
    # --------------------------------------------------------
    assert len(point_optimization) == 2
    assert type(point_optimization) == tuple
    for item in point_optimization:
        assert (item is None or type(item) == list)


    left, right = point_optimization
    if left is None:
        left = []
    if right is None:
        right = []

    # Node indices edges cannot start/end in, based on points
    # required left/right: used for optimizing path generation,
    nis_not_from, nis_not_to = get_forbidden_from_to_nis(
        railyard, left, right)

    # --------------------------------------------------------
    # Path generation
    # --------------------------------------------------------
    start_cond = lambda obj, index, railyard: obj == from_obj
    start_dir = None if begin_facing is None else isPositive(
        from_obj, railyard) if begin_facing else not isPositive(
            from_obj, railyard)
    path_gen = DirObj2DirObjPaths(
        railyard,
        posOrient=start_dir,
        # search within restriction only: Path, Area or None
        restriction=path_restriction,
        # search forbids certain edges based on provided node indices
        edgeCondition=lambda ni0, ni1, ry: is_edge_wrt_forbidden_nis(
            ni0, ni1, nis_not_from, nis_not_to),
        startCondition=start_cond)
    path_iter = path_gen.generate(gType=from_obj.Subtype,
                                  gTypeEnd=end_types,
                                  endFacing=end_facing,
                                  beginFacing=begin_facing)

    return list(path_iter), path_gen


def create_path(railyard, path_triple, name, geo_type, folder,
                pip_start_end=(None, None), finish_path_cb=None, attributes=None):
    """ Create and return a path. """

    assert folder is not None
    atts = {
        ATTRIBUTE_HIGHLIGTING_COLOR : "Green",
        ATTRIBUTE_PROJECT_TREE_PATH : "%s" % ('/'.join(
            folder)),
        'path_start' : pip_start_end[0],
        'path_end' : pip_start_end[1]
    }
    if attributes:
        for k, v in attributes:
            atts[k] = v
    return add_path_to_ry(
        railyard, path_triple, geo_type, name, atts, finish_path_cb)


def highest_prio_obj(objs, types):
    """
    Return the objects in list objs that are of the first
    type in types. Returns empty list if no object in objs
    are of a type in types.

    objs: list of objects.
    types: list of geo type names (strings).
    """
    tmp = dict()
    for obj in objs:
        add2dict_list(tmp, obj.Subtype, obj)
    for type_ in types:
        if type_ in tmp:
            prio_objs = tmp[type_]
            if len(prio_objs) == 0:
                assert False, 'Should not happen'
            # Any object of highest prio type in via node will do..
            obj = prio_objs[0]
            return obj

    assert False, 'Should not happen'


# --------------------------------------------------------
# Utility functions for path search restriction based on
# node indices that cannot be used as start/end of an edge
# --------------------------------------------------------

def get_forbidden_from_to_nis(railyard, left, right):
    """
    Based on points required left and right, return
    sets of node indices that cannot be the start/end
    of a path that respects the point positions.
    """
    nis_not_from = set()
    nis_not_to = set()
    for obj in left:
        nodes = railyard.RailyardObjectToNodes(obj)
        assert len(nodes) == 1
        nis_not_from.add(RF.NodeIndex(nodes[0], 2))
        nis_not_to.add(RF.NodeIndex(nodes[0], 2))

    for obj in right:
        nodes = railyard.RailyardObjectToNodes(obj)
        assert len(nodes) == 1
        nis_not_from.add(RF.NodeIndex(nodes[0], 1))
        nis_not_to.add(RF.NodeIndex(nodes[0], 1))

    return nis_not_from, nis_not_to



# ----------------------------------------------------
# Functions adding flank areas and paths to railyard.
# ----------------------------------------------------

def add_path_to_ry(railyard, path_triple, path_type, name, attributes,
                   finish_path_cb=None):
    """
    Add path_triple as a path with the provided type, name
    and attributes to the railyard.
    """
    start_ni, edges, _ = path_triple
    path = RF.Path(path_type, name, start_ni.Node, edges)
    for attr, val in attributes.items():
        path[attr] = val
    path_dir = "1" if start_ni != edges[0].Positive else "0"
    path[ATTRIBUTE_DIRECTION_LEG] = path_dir

    if finish_path_cb != None:
        finish_path_cb(path)
    railyard.Paths.Add(path)
    return path


# ----------------------------------------------------
#
# ----------------------------------------------------

def get_path_triple_dir(railyard, path_triple):
    """
    Return the direction of path triple in the railyard:
    - None: the railyard is not oriented.
    - True: path triple has positive orientation
    - False: path triple has negative orientation
    """
    if not railyard.Graph.Oriented:
        return None
    start_ni, edges, _ = path_triple
    dummy = "__DUMMY__"
    path = RF.Path(dummy, dummy, start_ni.Node, edges)
    return isPositive(path, railyard)


def add2dict_list(the_dict, key, val):
    """
    Add key, val to dictionary d.

    type(d[key]) == list
    """
    if key not in the_dict:
        the_dict[key] = []
    the_dict[key].append(val)


def is_edge_wrt_forbidden_nis(processed_ni, new_ni, not_from, not_to):
    """
    Return False for edges that should not be used.
    """
    if processed_ni in not_from:
        return False
    elif new_ni in not_to:
        return False
    else:
        return True

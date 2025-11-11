#
#
# Copyright (C) 2014 Prover Technology, All Rights Reserved
#

"""
Utility functions for naming of paths (used as callback functions,
typically).
"""

# --------------------------------------------------------
# Imports
# --------------------------------------------------------

from Prover.iLock.Scripting.Exceptions import (
    UnknownArgumentException)

from .path_triple import (
    objects_in_path_ordered,
    objects_in_path_last_track,
    last_objects_in_path
)
from ..lcf.geotypes import RY_ROUTE_BUTTON_TYPES

# --------------------------------------------------------
# Interface functions
# --------------------------------------------------------

def path_name_1(railyard, start_obj, path_type):
    """
    Return a name to use for a path to be registered in the
    railyard, using the following naming pattern, where index
    is the smallest natural number possible:

    "%s:%s-%s" % (start_obj.Name, path_type, index)
    """
    assert type(path_type) == str
    i = 0
    while True:
        name = "%s:%s-%s" % (
            str(start_obj.Name), str(path_type), i)
        try:
            _ = railyard.getRailyardComponent(name)
        except UnknownArgumentException:
            break
        i += 1

    return name


def path_name_2(railyard, start_obj, end_obj, path_type=None):
    """
    Return a name to use for a path to be registered in the
    railyard, using the following naming pattern, where index
    is the smallest natural number possible:

    "%s.%s:%s-%s" % (start_obj.Name, end_obj.Name, path_type, index)
    """
    if path_type is None:
        path_type = 'None'
    assert type(path_type) == str
    path_type = ':%s' % path_type
    i = 0
    while True:
        name = start_obj.Name + '.' + end_obj.Name + '%s-%s' % (path_type, i)
        try:
            _ = railyard.getRailyardComponent(name)
        except UnknownArgumentException:
            break
        i += 1

    return name

def rename_until_unqiue(ry, name, unique_names):
    i = 0
    while name in unique_names or existing_railyard_component(ry, name):
        name = name + "_" + str(i)
        i += 1
    return name

def existing_railyard_component(railyard, name):
    try:
        _ = railyard.getRailyardComponent(name)
    except UnknownArgumentException:
        return False
    return True

def path_name_si_mrb(ry,
                    path_triple,
                    start_obj,
                    end_obj,
                    path_type,
                    unique_names):
    rb_types = ["g_route_button"]

    rbs = last_objects_in_path(ry, path_triple, rb_types)
    if rbs:
        # Support the case with two route buttons
        names = []
        for rb in rbs:
            names.append("%s-%s" % (start_obj.Name, rb.Name))
        i = 0
        for x, name in enumerate(names):
            name = rename_until_unqiue(ry, name, unique_names)
            names[x] = name
        for name in names:
            unique_names.append(name)
        return names, [b.Name for b in rbs]

    return path_name_si_si(ry, start_obj, end_obj, path_type, unique_names)

def path_name_si_srb(ry,
                    path_triple,
                    start_obj,
                    end_obj,
                    path_type,
                    unique_names):

    rbs = objects_in_path_last_track(ry, path_triple, RY_ROUTE_BUTTON_TYPES)
    if rbs:
        rb = sorted(rbs, key=lambda o: o.Name)[0]
        name = "%s-%s" % (start_obj.Name, rb.Name)
        name = rename_until_unqiue(ry, name, unique_names)
        assert name not in unique_names, name
        unique_names.append(name)
        return [name], [rb.Name]
    return path_name_si_si(ry, start_obj, end_obj, path_type, unique_names)


def path_name_si_si(railyard, start_obj, end_obj, path_type, unique_names):
    """
    Return a name (as a list) to use for a path to be registered in the
    railyard, using the following naming pattern if it is unique:

    "%s-%s" % (start_obj.Name, end_obj.Name)

    if more than one path exits between start and end, adds a suffix _index
    where index starts at 1.
    """
    assert type(path_type) == str
    name = "%s-%s" % (start_obj.Name, end_obj.Name)
    name = rename_until_unqiue(railyard, name, unique_names)
    unique_names.append(name)

    rb = end_obj.Name if path_type.lower() == "shunting_route" else None
    return [name], [rb]


def crossover_name_1(railyard, po1, po2, sep='-'):
    """
    Return a name to use for a crossover to be registered in the
    railyard, using the following naming pattern:

    "%s-%s" % (po1.Name, po2.Name)

    The '-' is the default separator (`sep`).
    If this name already exists, a suffix is added, where index
    in this pattern is the smallest natural number possible:

    "%s-%s:%s" % (po1.Name, po2.Name, index)

    :param str sep: Separator ('-' by default)
    """
    names = sorted([po1.Name, po2.Name])
    name = "%s%s%s" % (names[0], sep, names[1])
    try:
        _ = railyard.getRailyardComponent(name)
    except UnknownArgumentException:
        return name

    i = 0
    while True:
        name = "%s%s%s:%s" % (names[0], sep, names[1], i)
        try:
            _ = railyard.getRailyardComponent(name)
        except UnknownArgumentException:
            break
        i += 1

    return name

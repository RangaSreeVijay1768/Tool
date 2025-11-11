#
# Copyright (C) 2018 Prover Technology, All Rights Reserved
#
# @TEMPLATE_PKG_REMOVE_BEGIN@

"""
Defines ir_demo specific table methods.
"""
# ------------------------------------------------------------------------------
# Imports
# ------------------------------------------------------------------------------
from iLock_Geography.geo_attributes import (
    RY_PATH_START_OBJECT,
    RY_PATH_END_OBJECT)
from iLock_Geography.lcf.table_methods import (
    arguments,
    opt,
    GeoPredBasedTableMethod,
    CustomTableMethodImplementation
)
from iLock_Geography.predicate_library import (
    AreaAfterAreaInPath,
    AreaAfterArea,
    AreaAfterPath,
    AreaBeforePath,
    LeftInPath,
    OrdinalSuccessor,
    PathIntersectsIndexedArea,
    RightInPath,
    Transitive)
from itertools import chain

# ------------------------------------------------------------------------------
# Table methods
# ------------------------------------------------------------------------------

@arguments()
class NodeStartObjectT(CustomTableMethodImplementation):
    def rows(self):
        tabRows = set()
        for p in self.railyard.Paths:
            for obj in p.Start:
                start_obj = p[RY_PATH_START_OBJECT]
                if start_obj is not None and start_obj != obj.Name:
                    continue
                tabRows.add((p, obj))

        return tabRows

    def arity(self):
        return 2


@arguments()
class NodeEndObjectT(CustomTableMethodImplementation):
    def rows(self):
        tabRows = set()
        for p in self.railyard.Paths:
            for obj in p.End:
                end_obj = p[RY_PATH_END_OBJECT]
                if end_obj is not None and end_obj != obj.Name:
                    continue
                tabRows.add((p, obj))

        return tabRows

    def arity(self):
        return 2


@arguments(areaUserTypes=opt(list))
class AreaAfterAreaInPathT(GeoPredBasedTableMethod):
    def __init__(self, areaUserTypes):
        pred = AreaAfterAreaInPath(areaUserTypes)
        GeoPredBasedTableMethod.__init__(self, pred)

    def arity(self):
        return 3

@arguments(areaUserTypes=opt(list))
class AreaAfterAreaInPathTransitiveT(GeoPredBasedTableMethod):
    def __init__(self, areaUserTypes):
        pred = Transitive(AreaAfterAreaInPath(areaUserTypes), args=(1,2))
        GeoPredBasedTableMethod.__init__(self, pred)

    def arity(self):
        return 3
    

@arguments(ordinalUserType=str)
class OrdinalSuccessorT(GeoPredBasedTableMethod):
    def __init__(self, ordinalUserType):
        pred = OrdinalSuccessor(ordinalUserType)
        GeoPredBasedTableMethod.__init__(self, pred)

    def arity(self):
        return 2


@arguments(ordinalUserType=str, areaUserTypes=opt(list))
class PathIntersectsIndexedAreaT(GeoPredBasedTableMethod):
    def __init__(self, ordinalUserType, areaUserTypes):
        pred = PathIntersectsIndexedArea(ordinalUserType, areaUserTypes)
        GeoPredBasedTableMethod.__init__(self, pred)

    def arity(self):
        return 3


@arguments()
class LeftInPathT(GeoPredBasedTableMethod):
    def __init__(self):
        GeoPredBasedTableMethod.__init__(self, LeftInPath())

    def arity(self):
        return 2


@arguments()
class RightInPathT(GeoPredBasedTableMethod):
    def __init__(self):
        GeoPredBasedTableMethod.__init__(self, RightInPath())

    def arity(self):
        return 2

@arguments()
class AreaAfterAreaT(GeoPredBasedTableMethod):
    def __init__(self):
        GeoPredBasedTableMethod.__init__(self, AreaAfterArea())

    def arity(self):
        return 2

@arguments()
class AreaAfterPathT(GeoPredBasedTableMethod):
    def __init__(self):
        GeoPredBasedTableMethod.__init__(self, AreaAfterPath())

    def arity(self):
        return 2


@arguments()
class AreaBeforePathT(GeoPredBasedTableMethod):
    def __init__(self):
        GeoPredBasedTableMethod.__init__(self, AreaBeforePath())

    def arity(self):
        return 2

@arguments(attribute=str, subtype=opt(str, None), boolean=opt(bool, False), integer=opt(bool, False))
class AttributeT(CustomTableMethodImplementation):
    """
    Produces a table of two columns [object, value], where "value" is the
    value of the named attribute in object. The value can be e.g. the name
    of an object or an enum or integer value, depending on the declaration
    in the Types file. If argument 'boolean' is set, the produced table will
    have a single column with a row for each object with value "True". If this
    table method is used to produce a table with integer values, the argument
    'boolean' must not be set and the argument 'integer' must be set. In this
    case the value of the attribute will be converted to int.

    :param attribute: The name of the attribute to be read.
    :param subtype: Only set the attribute in objects with this subtype
    :param boolean: If true, only value "True" is interpreted, producing a
       table with a single column.
    :param integer: If true, convert "value" to int.
    """
    def __init__(self, attribute, subtype, boolean, integer):
        self.attribute = attribute
        self.subtype = subtype
        self.boolean = boolean
        self.integer = integer

    def rows(self):
        tabRows = set()
        for o in chain(
                (o for o in self.railyard.AuxiliaryObjects),
                (o for n in self.railyard.Graph.Nodes for o in n.Objects),
                (a for a in self.railyard.Areas),
                (p for p in self.railyard.Paths)):
            if self.subtype and not o.Subtype == self.subtype:
                continue
            val = o[self.attribute]
            if self.boolean:
                if val == "True":
                    tabRows.add((o, ))
            else:
                if val is not None and val != "None":
                    if self.integer:
                        val = int(val)
                    if isinstance(val, str):
                        for inst in val.split(','):
                            tabRows.add((o, inst.strip()))
                    else: tabRows.add((o, val))

        return tabRows

    def arity(self):
        if self.boolean:
            return 1
        else:
            return 2

# ------------------------------------------------------------------------------
# Public functions
# ------------------------------------------------------------------------------
def register_table_methods(lcf2pis):
    lcf2pis.addTableMethod("NodeStartObjectT", NodeStartObjectT)
    lcf2pis.addTableMethod("NodeEndObjectT", NodeEndObjectT)
    lcf2pis.addTableMethod("AreaAfterAreaInPathT", AreaAfterAreaInPathT)
    lcf2pis.addTableMethod("AreaAfterAreaInPathTransitiveT",
                           AreaAfterAreaInPathTransitiveT)
    lcf2pis.addTableMethod("OrdinalSuccessorT", OrdinalSuccessorT)
    lcf2pis.addTableMethod("PathIntersectsIndexedAreaT",
                           PathIntersectsIndexedAreaT)
    lcf2pis.addTableMethod("LeftInPathT", LeftInPathT)
    lcf2pis.addTableMethod("RightInPathT", RightInPathT)
    lcf2pis.addTableMethod("AreaAfterPathT", AreaAfterPathT)
    lcf2pis.addTableMethod("AreaBeforePathT", AreaBeforePathT)
    lcf2pis.addTableMethod("AreaAfterAreaT", AreaAfterAreaT)
    lcf2pis.addTableMethod("AttributeT", AttributeT)
# @TEMPLATE_PKG_REMOVE_END@

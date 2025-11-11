# Copyright (C) 2018 Prover Technology, All Rights Reserved

"""
Package entry point: create railyard entities and PiSPEC instantiation rules.
"""

# ------------------------------------------------------------------------------
# Standard libraries imports
# ------------------------------------------------------------------------------
import os.path
import sys
# import clr

# ------------------------------------------------------------------------------
# Prover iLock imports
# ------------------------------------------------------------------------------
import LCFTableAPI
import ProjectAPI
import UtilityAPI

# ------------------------------------------------------------------------------
# Package imports
# ------------------------------------------------------------------------------
from iLock_Geography.geo_algorithms import inObjIter
from iLock_Geography.geo_error import GeoError
from lcf_utils.tables import make_lcf_table
import area_delim
import crossovers
from end_nodes import (EndNodes)
import fringe_end_nodes
import location_area
import ordinals
import paths
from geotypes import (
    RY_AREA_TYPES,
    RY_DELIMITER_TYPES)

# @TEMPLATE_PKG_REMOVE_BEGIN@
import table_methods
# @TEMPLATE_PKG_REMOVE_END@
import geo_predicates

from typecheck import typedoc

# ------------------------------------------------------------------------------
# Public functions
# ------------------------------------------------------------------------------
@typedoc
def setup(lcf2pis, instantiate_pispec):
    """
    LCF setup. Adds railyard objects and LCF configuration.

    @param instantiate_pispec: If false, no instantiation rules are added.
      This is useful when a design package implementes the OM.
    @type instantiate_pispec: bool
    @type lcf2pis: LCFWorkflow
    """
    pack = ProjectAPI.PackageLocation("ir_demo_om")
    conf = os.path.join(pack, "Prover-iLock-config")
    proj = ProjectAPI.Location
    table_file = os.path.join(proj, "config", "tables.lcf")

    try:
        # 1. Extend railyard
        predicates = lcf2pis.modifyRailyard(_complete_railyard)

        # 2. Configure PiSPEC instantiation
        # Setup instantiation rules
        lcf2inst = os.path.join(conf, "LCF2Inst.lmc")
        lcf2pis.addInstanceValidationRules(lcf2inst)
        if instantiate_pispec:
            lcf2pis.addLCF2Inst(lcf2inst)

        # 3. Build primary tables from calculated predicates
        # @TEMPLATE_PKG_REMOVE_BEGIN@
        # Not including this in the template as the template has an
        # empty Types.lcf, which would cause addPrimaryTable to fail
        for name, rows in predicates.items():
            table = make_lcf_table(name, rows, name)
            lcf2pis.addPrimaryTable(table)
        # @TEMPLATE_PKG_REMOVE_BEGIN@

        # @TEMPLATE_PKG_REMOVE_BEGIN@
        table_methods.register_table_methods(lcf2pis)
        # @TEMPLATE_PKG_REMOVE_END@
        # 4. Register table calculation rules
        lcf2pis.addLCF2Tab(os.path.join(conf, "LCF2Tab.lmc"))

        # 5. Setup parameter rules
        lcf2pis.addLCF2Par(os.path.join(conf, "LCF2Par.lmc"))
    except GeoError as e:
        UtilityAPI.LogError(
            "Object model package LCF setup failed:%s" % e.message)
        sys.exit()


@typedoc
def parse_tables(path):
    """
    Parse primary LCF tables. Returns two lists; one list with primary tables
    and one list with extra tables.

    @param path: Path to lcf file with primary tables (in SA config).
    @type path: string
    @rtype: ([Table], [ExtraTable])
    """
    if not os.path.exists(path):
        return (list(), list())
    import System
    try:
        parsed_result = LCFTableAPI.ParseTables([path])
    except System.Exception as e:
        UtilityAPI.LogError("Error when parsing tables from %s:\n%s"
                            % (path, e.ShowError))
        sys.exit()
    return ([tab
             for table_struct in parsed_result
             for tab in table_struct.Tables],
            [tab
             for table_struct in parsed_result
             for tab in table_struct.ExtraTables])

# ------------------------------------------------------------------------------
# Private functions
# ------------------------------------------------------------------------------


@typedoc
def _complete_railyard(railyard):
    """
    Add automatically generated railyard objects.
    Returns a dict of computed predicates for the generated objects.

    @type railyard: IRailyard
    @rtype: dict(string,list(vtuple(IRailyardComponent)))
    """
    _rename_railyard_objects(railyard)
    return _generate_railyard_objects(railyard)


@typedoc
def _rename_railyard_objects(railyard):
    """
    Apply standard object and node renamings.

    @type railyard: IRailyard
    """
    area_types = RY_AREA_TYPES
    area_delim_types = RY_DELIMITER_TYPES
    delim_types = RY_DELIMITER_TYPES

    for item in [area_types, area_delim_types, delim_types]:
        assert type(item) == list

    objs_delim = [s for s in inObjIter(railyard) if
                  s.Subtype in delim_types]
    if any(obj.Name.startswith("__") for obj in objs_delim):
        # Rename the automatically named delimiters
        _rename_nodes_and_objects(
            railyard,
            area_types=area_types,
            area_delim_types=area_delim_types)


@typedoc
def _rename_nodes_and_objects(railyard, area_types,
                              area_delim_types):
    """
    Apply standard renaming of railyard objects that have
    auto-generated names (names not provided by the user).

    @param area_types: list of area types
    @type area_types: list(str)
    @param area_delim_types: ...
    @type area_delim_types: list(str)
    """
    cnt = 0
    for node in sorted(sorted(
            [node for node in railyard.Graph.Nodes],
            key=lambda x: x.Name)):
        if node.Subtype == 'EndNode':
            continue
            #new_name = '$end-%s' % (cnt)
            #cnt = cnt + 1
            #node.Name = new_name

    # Set of new names created for delimiter objects
    # in nodes with more than 1 adjacent areas of a type
    # in area_types
    new_names = set()
    cnt = 0
    for node in [n for n in railyard.Graph.Nodes if
                 n.Subtype == 'PassageNode']:
        for obj in [o for o in node.Objects if o.Subtype in
                    area_delim_types]:
            areas = [a for a in railyard.NodeToAreas(node) if
                     a.Subtype in area_types]
            if len(areas) == 0:
                obj.Name = "Unknown%s" % cnt
                cnt = cnt + 1
            elif len(areas) == 1:
                obj.Name = '|'.join(
                    sorted([a.Name for a in areas] + ["None"])
                ) + "_%s" % cnt
                cnt += 1
            else:
                # Name track circuit delimiter objects based on
                # the connecting areas; if there's already an object
                # with that name, add a suffix
                new_name = '|'.join(
                    sorted([a.Name for a in areas]))
                if new_name in new_names:
                    new_name = new_name + "_%s" % cnt
                    cnt += 1
                else:
                    new_names.add(new_name)
                    obj.Name = new_name


@typedoc
def _generate_railyard_objects(railyard):
    """
    Generate non-user railyard objects

    Create all those railyard objects not directly drawn by the user.
    Returns a dict with predicates defining relationships between
    those objects.

    @param railyard: the railyard
    @type railyard: IRailyard
    @rtype: dict(string,list(vtuple(IRailyardComponent)))
    """
    end_nodes = EndNodes()
    end_nodes.generate(railyard)
#    fringe_end_nodes.generate(railyard)
    area_delim.generate(railyard)
    location_area.generate(railyard)
    paths.generate(railyard)
    crossovers.generate(railyard)
    ordinals.generate(railyard)
#    return branch_flank_areas.generate(railyard)
    return {}

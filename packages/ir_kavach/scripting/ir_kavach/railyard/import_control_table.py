import os
import xlrd
#import configuration_tables

import prover.specification.types as T
import prover.specification.parameters as P

import ProjectAPI
import GeneratorAPI
import PiSpecAPI
import UtilityAPI
from PredefinedAttributes import (ATTRIBUTE_PROJECT_TREE_PATH)

###############################################
# GENERIC FUNCTIONALITY
# To be moved to configuration_tables package

def merge_header(sheet, rows):
    """ Returns a merged header, a "."-separated list of the headers, including merged cells. """
    res = dict()
    for rlo, rhi, clo, chi in sheet.merged_cells:
        for rowx in xrange(rlo, rlo+1):
            for colx in xrange(clo, chi):
                # cell (rlo, clo) (the top left one) will carry the data
                # and formatting info; the remainder will be recorded as
                # blank cells
                res[(rowx, colx)] = (rlo, clo)
    header = list()
    for col in xrange(sheet.ncols):
        vals = list()
        for row in xrange(0, 8):
            if (row, col) in res:
                _row, _col = res[(row, col)]
                val = unicode(sheet.cell_value(_row, _col)).strip()
            else:
                val = unicode(sheet.cell_value(row, col)).strip()
            vals.append(val)
        header.append(".".join(val for val in vals if val))
    return header

def read_control_table(filename, header_rows):
    wb = xlrd.open_workbook(filename, formatting_info=True)
    name = wb.sheet_names()[0]
    sheet = wb.sheet_by_name(name)
    rows = []
    header = []

    # Process header by merging
    header = merge_header(sheet, header_rows)

    for row in xrange(header_rows, sheet.nrows):
        values = {}
        for col in xrange(sheet.ncols):
            val = unicode(sheet.cell_value(row, col)).strip()
            if sheet.cell_type(row, col) == 2 and val.endswith(".0"):
                val = val[:-2]
            values[header[col]] = val
        rows.append(values)

    return header, rows

########################################
# RailTel-specific

def import_file():
    # Find file
    config_dir = os.path.join(ProjectAPI.Location, "config")
    if not os.path.exists(config_dir):
        UtilityAPI.LogWarning("No control table file exists in %s." %
                              config_dir)
        return
    matching_files = list()
    for filename in os.listdir(config_dir):
        if filename.endswith("xls"):
            matching_files.append(os.path.join(config_dir, filename))
    if len(matching_files) == 0:
        UtilityAPI.LogWarning("No control table file exists in %s." %
                              config_dir)
        return
    if len(matching_files) > 1:
        UtilityAPI.LogError("Multiple control table file exists in %s." %
                            config_dir)
        return

    filename = matching_files[0]
    header, rows = read_control_table(filename, 8)

    try:
        GeneratorAPI.CreateNewAttribute("Remark")
    except:
        pass

    # Read column names from @@col tag in PiSPEC
    par_to_col = dict()
    row_class = PiSpecAPI.GetClass("CONTROL_TABLE_ROW")
    def get_col_name(descr):
        return descr[descr.find("@@col:") + 6:].strip()
    for par in row_class.Predicates:
        col_name = get_col_name(par.Description)
        par_to_col[eval("P.%s" % par.Name)] = col_name

    print par_to_col

    # The instantiation should go via LCF but this is just a prototype
    for row in rows:
        row_name = row["SNo."]
        row_remark = row["REMARKS"]
        inst = GeneratorAPI.CreateInstance(T.CONTROL_TABLE_ROW, row_name)
        inst.SetAttribute(ATTRIBUTE_PROJECT_TREE_PATH, "Control table")
        inst.SetAttribute("Remark", row_remark)
        for p in par_to_col:
            col_name = par_to_col[p]
            val = row[col_name]
            if not val or val=="-":
                continue

            def get_objects(val):
                objects = list()
                for name in (v.strip() for v in val.split(". ")):
                    try:
                        obj = GeneratorAPI.GetInstance(name)
                    except:
                        obj = None

                    if not obj or obj.Type.IsTransitiveSubtypeOf(T.AREA_DELIM):
                        if "POINT" in col_name:
                            try:
                                obj = GeneratorAPI.GetInstance(name + "a")
                                objects.append(obj)
                                obj = GeneratorAPI.GetInstance(name + "b")
                                objects.append(obj)
                                continue
                            except:
                                pass
                        UtilityAPI.LogWarning(
                            "Instance %s, mentioned in %s, SNo. %s does not exist." %
                            (name, filename, row_name))
                        continue
                    objects.append(obj)
                return objects

            objects = get_objects(val)
            for obj in objects:
                p.SetValue(True, (inst, obj))

        gts_inst = GeneratorAPI.CreateInstance(T.GTS_CONTROL_TABLE_ROW, row_name + "@gts")
        gts_inst.SetAttribute(ATTRIBUTE_PROJECT_TREE_PATH, "Simulation/Control table")
        P.gds_inst.SetValue(True, gts_inst, inst)

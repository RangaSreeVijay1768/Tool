# System libs
import os
from collections import OrderedDict

# iLock API modules
import ProjectAPI
import GeneratorAPI
import UtilityAPI
from prover.specification import types as T
from prover.specification import parameters as P
from prover.specification import functions as F

# iLock packages
import xlsxwriter

from .doc import Doc, cell


GIT = GeneratorAPI.GetAllInstancesTransitive

def normal_tags():
    tags = [tag for tag in GIT(T.NORMAL_TAG) if F.within_boundary.GetValue(tag)]
    tags += list(GIT(T.EXIT_TAG))
    tags += list(GIT(T.TURNOUT_TAG))
    return tags

def gen_TD(dir_table):
    filename = "TD_%s.xlsx" % ProjectAPI.Name.replace(" ", "_")
    full_filename = os.path.join(dir_table, filename)
    workbook = xlsxwriter.Workbook(full_filename)
    formats = Fmt(workbook)
    ncols = 2 * len(normal_tags()) + 5
    table = TD(ncols)
    table.create_table(workbook, formats)
    workbook.close()

    # Open file
    os.startfile(full_filename)


class Fmt:
    def __init__(self, workbook):
        self.header_ver = workbook.add_format({
            'align': 'center',
            'valign': 'vcenter',
            'rotation': 0,
            'font_name': 'Calibri',
            'font_size': 10,
            'bold': True,
            'text_wrap': True,
            'border': 1,
            'bg_color': "#A8A8A8"
        })

        self.header_hor = workbook.add_format({
            'align': 'center',
            'valign': 'vcenter',
            'rotation': 0,
            'font_name': 'Calibri',
            'font_size': 10,
            'bold': False,
            'text_wrap': True,
            'border': 1,
            'bg_color': "#A8A8A8"
        })

        self.normal = workbook.add_format({
            'align': 'center',
            'valign': 'vcenter',
            'font_name': 'Calibri',
            'font_size': 9,
            'bold': False,
            'border': 1
        })

        self.normal_cc = workbook.add_format({
            'align': 'center',
            'valign': 'vcenter',
            'font_name': 'Calibri',
            'font_size': 9,
            'text_wrap': True,
            'bold': True,
            'border': 1
        })


class TD(Doc):
    def __init__(self, ncols):
        Doc.__init__(self, ncols)

    def create_NT_headers(self, formats):

        self.area((0, 'A'), (0, 'O'), "NORMAL TAG", formats.normal_cc)
        self.area((1, 'A'), (1, 'A'), "FIELD NAME / DESCRIPTION",
                  formats.header_ver)
        self.area((1, 'B'), (1, 'B'), "BIT POSITION", formats.header_ver)
        self.area((1, 'C'), (1, 'C'), "Size (Bits)", formats.header_ver)

        col1 = ["Type of Tag "
                "(9- Normal, 10 - LC, 11- Adj.Line ,12-Junction)",
                "Version(As per Spec 4.0)",
                "Unique ID of RFID Tag Set",
                "Absolute Loc In  meters",
                "TIN in Nominal Direction",
                "TIN in Reverse Direction",
                "Station ID in Nominal Direction",
                "Station ID in Reverse Direction",
                "Section type in Nominal Direction "
                "( 0-Station, 1- Abs Blk, 2-Auto, 3- VBlk)",
                "Section type in Reverse Direction "
                "( 0-Station, 1- Abs Blk, 2-Auto, 3- VBlk)",
                "Tag Placement(0-InL, 1- SIG(N), 2-SIG(R), 3-Tout, 4-Exit(N),"
                "5-Exit(R), 6-SIG(N/R),7-exit tag both directions, 8-Dead stop"
                "in Nominal,9- Dead stop in Reverse)",
                "Tag Duplication (0-Main tag,1-Dup tag)",
                "Communication in Nominal Direction  "
                "(0- Required, 1- Not Required).",
                "Communication in Reverse Direction. "
                "(0- Required, 1- Not Required)."
                ]
        for i, r in enumerate(col1):
            self.add_data((2 + i, 0), r, formats.normal_cc)

        bit_pos_col = ["X3 - X0",
                       "X5 - X4",
                       "X15 - X6",
                       "X38 - X16",
                       "X46 - X39",
                       "X54 - X47",
                       "Y6 - Y0 & X63 - X55",
                       "Y22 - Y7",
                       "Y24 - Y23",
                       "Y26 - Y25",
                       "Y30 - Y27",
                       "Y31",
                       "Y32",
                       "Y33"
                       ]
        for i, r in enumerate(bit_pos_col):
            self.add_data((2 + i, 1), r, formats.normal_cc)

        bit_size_col = [4,
                        2,
                        10,
                        23,
                        8,
                        8,
                        16,
                        16,
                        2,
                        2,
                        4,
                        1,
                        1,
                        1
                        ]
        for i, r in enumerate(bit_size_col):
            self.add_data((2 + i, 2), r, formats.normal_cc)

    def create_AlineT_headers(self, formats):

        self.area((0, 'A'), (0, 'O'), "ADJACENT LINE TAG", formats.normal_cc)
        self.area((1, 'A'), (1, 'A'), "FIELD NAME / DESCRIPTION",
                  formats.header_ver)
        self.area((1, 'B'), (1, 'B'), "BIT POSITION", formats.header_ver)
        self.area((1, 'C'), (1, 'C'), "Size (Bits)", formats.header_ver)

        col1 = ["Type of Tag "
                "(9- Normal, 10 - LC, 11- Adj.Line ,12-Junction)",
                "Version(As per Spec 4.0)",
                "Unique ID of RFID Tag Set",
                "Absolute Loc In  meters",
                "TIN in Nominal Direction",
                "TIN in Reverse Direction",
                "Adjacent Line-1 TIN",
                "Adjacent Line-2 TIN",
                "Adjacent Line-3 TIN",
                "Adjacent Line-4 TIN",
                "Adjacent Line-5 TIN",
                "Tag Duplication (0-Main tag,1-Dup tag)",
                "Fill Zeros"
                ]
        for i, r in enumerate(col1):
            self.add_data((2 + i, 0), r, formats.normal_cc)

        bit_pos_col = ["X3 - X0",
                       "X5 - X4",
                       "X15 - X6",
                       "X38 - X16",
                       "X46 - X39",
                       "X54 - X47",
                       "X62 - X55",
                       "Y6 - Y0 & X63",
                       "Y14 - Y7",
                       "Y22 - Y15",
                       "Y30 - Y23",
                       "Y31",
                       "Y33 - Y32"
                       ]
        for i, r in enumerate(bit_pos_col):
            self.add_data((2 + i, 1), r, formats.normal_cc)

        bit_size_col = [4,
                        2,
                        10,
                        23,
                        8,
                        8,
                        8,
                        8,
                        8,
                        8,
                        8,
                        1,
                        2
                        ]
        for i, r in enumerate(bit_size_col):
            self.add_data((2 + i, 2), r, formats.normal_cc)

    def create_AdjT_headers(self, formats):

        self.area((0, 'A'), (0, 'O'), "ADJUSTMENT TAG", formats.normal_cc)
        self.area((1, 'A'), (1, 'A'), "FIELD NAME / DESCRIPTION",
                  formats.header_ver)
        self.area((1, 'B'), (1, 'B'), "BIT POSITION", formats.header_ver)
        self.area((1, 'C'), (1, 'C'), "Size (Bits)", formats.header_ver)

        col1 = ["Type of Tag "
                "(9- Normal, 10 - LC, 11- Adj.Line ,12-Junction)",
                "Version(As per Spec 4.0)",
                "Unique ID of RFID Tag Set",
                "Absolute Loc In  meters-1",
                "TIN 1",
                "TIN 2",
                "Absolute Loc In  meters-2",
                "Direction reset absolute location-1",
                "Direction reset absolute location-2",
                "Location Correction Type",
                "Reserved",
                "Section type in nominal direction",
                "Section type in reverse direction",
                "Reserved",
                "Tag type",
                "Communication in nominal direction",
                "Communication in reverse direction"
                ]
        for i, r in enumerate(col1):
            self.add_data((2 + i, 0), r, formats.normal_cc)

        bit_pos_col = ["X3 - X0",
                       "X5 - X4",
                       "X15 - X6",
                       "X38 - X16",
                       "X46 - X39",
                       "X54 - X47",
                       "Y3 - Y0 & X63 - X55",
                       "Y16 - Y14",
                       "Y19 - Y17",
                       "Y20",
                       "Y22 - Y21",
                       "Y24 - Y23",
                       "Y26 - Y25",
                       "Y30 - Y27",
                       "Y31",
                       "Y32",
                       "Y33"
                       ]
        for i, r in enumerate(bit_pos_col):
            self.add_data((2 + i, 1), r, formats.normal_cc)

        bit_size_col = [4,
                        2,
                        10,
                        23,
                        8,
                        8,
                        23,
                        3,
                        3,
                        1,
                        2,
                        2,
                        2,
                        4,
                        1,
                        1,
                        1
                        ]
        for i, r in enumerate(bit_size_col):
            self.add_data((2 + i, 2), r, formats.normal_cc)

    def create_table(self, workbook, formats):

        # NT SHEET
        # Headers
        self.create_NT_headers(formats)
        # Data
        self.add_normal_tags(formats)
        # Create Normal Tag sheet
        NT_sheet = workbook.add_worksheet("NT")
        self.set_sheet_options(NT_sheet)
        # Adjust cell sizes
        NT_sheet.set_row(0, 20)
        NT_sheet.set_row(15)
        NT_sheet.set_column(0, 0, 35)
        NT_sheet.set_column(1, 2, 20)
        # Write data to sheet
        self.write_to_sheet(NT_sheet)

        # AlineT SHEET
        self.data = {}
        self.areas = []
        # Headers
        self.create_AlineT_headers(formats)
        # Data
        self.add_adjacent_tags(formats)
        # Create AlineT sheet
        AlineT = workbook.add_worksheet("AlineT")
        self.set_sheet_options(AlineT)
        # Adjust cell sizes
        AlineT.set_row(0, 20)
        AlineT.set_row(15)
        AlineT.set_column(0, 0, 35)
        AlineT.set_column(1, 2, 20)
        # Write data to sheet
        self.write_to_sheet(AlineT)

        # AdjT SHEET
        self.data = {}
        self.areas = []
        # Headers
        self.create_AdjT_headers(formats)
        # Data
        self.add_adjustment_tags(formats)
        # Create AdjT sheet
        AdjT = workbook.add_worksheet("AdjT")
        self.set_sheet_options(AdjT)
        # Adjust cell sizes
        AdjT.set_row(0, 20)
        AdjT.set_row(15)
        AdjT.set_column(0, 0, 35)
        AdjT.set_column(1, 2, 20)
        # Write data to sheet
        self.write_to_sheet(AdjT)

    def write_to_sheet(self, sheet):
        # First transfer data and areas to intermediate grid
        cols = [[("", None) for c in range(20)]
                for r in range(self.numcols)]
        for area in self.areas:
            row, col = cell(area.pos1)
            cols[col][row] = (area.text, area.format)
        for pos, (text, fmt) in self.data.items():
            row, col = cell(pos)
            _, fmt1 = cols[col][row]
            if fmt1 is not None:
                fmt = fmt1
            cols[col][row] = (text, fmt)

        # Insert data and header text
        for c, col in enumerate(cols):
            for r, (text, fmt) in enumerate(col):
                if fmt:
                    sheet.write(r, c, text, fmt)
                else:
                    sheet.write(r, c, text)

        # Merge areas
        for area in self.areas:
            if area.pos1 == area.pos2:
                continue
            (r1, c1) = cell(area.pos1)
            (r2, c2) = cell(area.pos2)
            fmt = area.format
            if area.by_row:
                # merge each row
                for rr in range(r1, r2 + 1):
                    if fmt is not None:
                        sheet.merge_range(rr, c1, rr, c2, area.text, fmt)
                    else:
                        sheet.merge_range(rr, c1, rr, c2, area.text)
            else:
                # merge block
                if fmt is not None:
                    sheet.merge_range(r1, c1, r2, c2, area.text, fmt)
                else:
                    sheet.merge_range(r1, c1, r2, c2, area.text)

    def add_normal_tags(self, formats):
        for i, tag in enumerate(normal_tags()):
            # add main tag column
            tag_id = tag.GetIntParameter('id')
            if tag.GetIntParameter('distance') == -1:
                tag_distance = 'UNKNOWN'
            else:
                # convert to meters
                tag_distance = round(tag.GetIntParameter('distance') / 100)
            self.add_data((1, 3 + 2 * i), str(tag_id) + '/M',
                          formats.normal_cc)
            tag_col = OrderedDict([
                ("type", tag.GetIntParameter('type_of_tag')),
                ("version", 1),
                ("id", tag_id),
                ("abs_loc", tag_distance),
                ("tin_nom_dir",
                 tag.GetIntParameter('tin_in_nominal_direction')),
                ("tin_rev_dir",
                 tag.GetIntParameter('tin_in_reverse_direction')),
                ("station_nom_dir",
                 tag.GetIntParameter('station_id_in_nominal_direction')),
                ("station_rev_dir",
                 tag.GetIntParameter('station_id_in_reverse_direction')),
                ("section_nom_dir",
                 tag.GetIntParameter('section_type_in_nominal_direction')),
                ("section_rev_dir",
                 tag.GetIntParameter('section_type_in_reverse_direction')),
                ("placement", tag.GetIntParameter('tag_placement')),
                ("duplication", 0),
                ("communication_nom_dir",
                 tag.GetIntParameter('communication_in_nominal_direction')),
                ("communication_rev_dir",
                 tag.GetIntParameter('communication_in_reverse_direction')),
                 ])
            for j, r in enumerate(tag_col.values()):
                self.add_data((2 + j, 3 + 2 * i), r, formats.normal)
            # add duplicate tag column
            self.add_data((1, 4 + 2 * i), str(tag_id) + '/D',
                          formats.normal_cc)
            duplicate_tag_col = tag_col
            if duplicate_tag_col["abs_loc"] != 'UNKNOWN' and F.is_directed.GetValue(tag):
                if F.is_nominal.GetValue(tag):
                    duplicate_tag_col["abs_loc"] = duplicate_tag_col["abs_loc"] + 4
                else:
                    duplicate_tag_col["abs_loc"] = duplicate_tag_col["abs_loc"] - 4
            duplicate_tag_col["duplication"] = 1
            for j, r in enumerate(duplicate_tag_col.values()):
                self.add_data((2 + j, 4 + 2 * i), r, formats.normal)

    def add_adjacent_tags(self, formats):
        for i, tag in enumerate(GIT(T.ADJACENT_LINE_TAG)):
            # add main tag column
            tag_id = tag.GetIntParameter('id')
            if tag.GetIntParameter('distance') == -1:
                tag_distance = 'UNKNOWN'
            else:
                # convert to meters
                tag_distance = round(tag.GetIntParameter('distance') / 100)
            self.add_data((1, 3 + 2 * i), str(tag_id) + '/M',
                          formats.normal_cc)
            tag_col = OrderedDict([
                ("type", tag.GetIntParameter('type_of_tag')),
                ("version", 1),
                ("id", tag_id),
                ("abs_loc", tag_distance),
                ("tin_nom_dir",
                 tag.GetIntParameter('tin_in_nominal_direction')),
                ("tin_rev_dir",
                 tag.GetIntParameter('tin_in_reverse_direction')),
                ("adj_line_1", tag.GetIntParameter('adjacent_line_1')),
                ("adj_line_2", 0),
                ("adj_line_3", 0),
                ("adj_line_4", 0),
                ("adj_line_5", 0),
                ("duplication", 0),
                ("zeros", 0)
                 ])
            for j, r in enumerate(tag_col.values()):
                self.add_data((2 + j, 3 + 2 * i), r, formats.normal)
            # add duplicate tag column
            self.add_data((1, 4 + 2 * i), str(tag_id) + '/D',
                          formats.normal_cc)
            duplicate_tag_col = tag_col
            if duplicate_tag_col["abs_loc"] != 'UNKNOWN':
                if F.is_nominal.GetValue(tag):
                    duplicate_tag_col["abs_loc"] = duplicate_tag_col["abs_loc"] + 4
                else:
                    duplicate_tag_col["abs_loc"] = duplicate_tag_col["abs_loc"] - 4
            duplicate_tag_col["duplication"] = 1
            for j, r in enumerate(duplicate_tag_col.values()):
                self.add_data((2 + j, 4 + 2 * i), r, formats.normal)

    def add_adjustment_tags(self, formats):
        for i, tag in enumerate(GIT(T.ADJUSTMENT_TAG)):
            # add main tag column
            tag_id = tag.GetIntParameter('id')
            if tag.GetIntParameter('distance') == -1:
                tag_distance = 'UNKNOWN'
            else:
                # convert to meters
                tag_distance = round(tag.GetIntParameter('distance') / 100)
            self.add_data((1, 3 + 2 * i), str(tag_id) + '/M',
                          formats.normal_cc)
            # TODO: somehow the fields marked _2 have to be filled in with
            # the second coordinate location of the tag
            tag_col = OrderedDict([
                ("type", tag.GetIntParameter('type_of_tag')),
                ("version", 1),
                ("id", tag_id),
                ("abs_loc_1", tag_distance),
                ("tin_1", tag.GetIntParameter('tin_id')),
                ("tin_2", tag.GetIntParameter('tin_id')),
                ("abs_loc_2", tag_distance),
                ("direction_reset_1", 1 if F.is_up_line.GetValue(tag) else 4),
                ("direction_reset_2", 4 if F.is_up_line.GetValue(tag) else 1),
                ("correction_type", 0),
                ("reserved_1", 0),
                ("section_nom_dir", 2),
                ("section_rev_dir", 2),
                ("reserved_2", 0),
                ("tag_type", 0),
                ("comm_nom", 0),
                ("comm_rev", 0)
                 ])
            for j, r in enumerate(tag_col.values()):
                self.add_data((2 + j, 3 + 2 * i), r, formats.normal)
            # add duplicate tag column
            self.add_data((1, 4 + 2 * i), str(tag_id) + '/D',
                          formats.normal_cc)
            duplicate_tag_col = tag_col
            duplicate_tag_col["tag_type"] = 1
            for j, r in enumerate(duplicate_tag_col.values()):
                self.add_data((2 + j, 4 + 2 * i), r, formats.normal)

    def set_sheet_options(self, sheet):
        sheet.set_landscape()
        sheet.set_print_scale(51)


def main():
    dir_project = os.path.dirname(os.path.join(ProjectAPI.Location,
                                               ProjectAPI.Name))
    dir_table_str = "tables/"
    dir_table = os.path.dirname(os.path.join(dir_project, dir_table_str))

    if not os.path.isdir(dir_project):
        UtilityAPI.LogError("Project directory '%s' does not exist!" %
                            dir_project)
        return

    if not os.path.isdir(dir_table):
        os.mkdir(dir_table)
        UtilityAPI.LogNote("Created directory %s" % dir_table)

    print("Destination folder for table files:\n  ", dir_table)
    gen_TD(dir_table)


main()

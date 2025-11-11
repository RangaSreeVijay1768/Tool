# System libs
from collections import defaultdict
import math
import os
import re
import itertools
import xlrd

print(os.getcwd())
# iLock API modules
import ProjectAPI
import CodeAPI
import GeneratorAPI
import PiExpressionFactory
import UtilityAPI
from prover.specification import types as T
from prover.specification import parameters as P
from prover.specification import functions as F
import inspect

ALLINSTANCES = GeneratorAPI.GetAllInstancesTransitive
# iLock packages
from excel.XSheet import XSheet, XWorkbook, XCell, XCellFormat
import excel.XPalette as XPalette
import xlsxwriter

from ir_kavach.lcf.tables import getRowsAsDicts
from ir_kavach import common
from .doc import Doc, Area, cell
# Necessary change to adjust Python 2.7 code to 3.4
from functools import cmp_to_key
INPUT_DIR = os.path.join(ProjectAPI.Location, "inputs")

PROJECT_ROUTE_DISPLAY_ORDER = {
    "Malwan station": {
        # (start_signal, end_signal): section_no
        ("A519", "A521"): 1,
        ("A521", "S1"): 2,
        ("C1", "S13"): 3,
        ("C1", "S11"): 4,
        ("S1", "S13"): 5,
        ("S1", "S11"): 6,
        ("S13", "S17"): 7,
        ("S11", "S17"): 8,
        ("S11", "S15"): 9,
        ("S17", "S19"): 10,
        ("S15", "S19"): 11,
        ("S19", "A517"): 12,
        ("A517", "A519(FOG)"): 13,
        ("A506", "A504"): 14,
        ("A504", "A502"): 15,
        ("A502", "S20"): 16,
        ("S20", "S4"): 17,
        ("S20", "S6"): 18,
        ("C20", "S4"): 19,
        ("C20", "S6"): 20,
        ("S4", "S2"): 21,
        ("S6", "S2"): 22,
        ("S2", "A510"): 23,
        ("A510", "A508"): 24,
    }
}

# Signal aspect constants
GREEN = "GREEN"
DOUBLE_YELLOW = "DOUBLE YELLOW"
YELLOW = "YELLOW"
RED = "RED"

def get_mps_from_excel():
    """
    Read MPS from file Station Info.xlsx, sheet 'Station Info Config'.
    - Keep xlrd
    - Prefer exact match of station name before partial match
    """
    station_name = ProjectAPI.Name.strip().lower().replace("station", "")
    excel_path = INPUT_DIR + "/Station Info.xlsx"

    try:
        book = xlrd.open_workbook(excel_path)
        try:
            sheet = book.sheet_by_name("Station Info Config")
        except xlrd.biffh.XLRDError:
            UtilityAPI.LogWarning("Could not find sheet 'Station Info Config' in %s." % excel_path)
            return 0

        header_row = None
        mps_col_idx = None
        name_col_idx = None

        # Scan the first few rows to locate headers (the file uses row index 1)
        for hdr in range(min(4, sheet.nrows)):
            tmp_mps = None
            tmp_name = None
            for col_idx in range(sheet.ncols):
                val = str(sheet.cell_value(hdr, col_idx)).strip().upper()
                if val == "MPS" or val.replace(" ", "") in ("MPS(KM/H)", "MPSKM/H"):
                    tmp_mps = col_idx
                if val == "STATION NAME":
                    tmp_name = col_idx
            if tmp_mps is not None:
                header_row = hdr
                mps_col_idx = tmp_mps
                name_col_idx = tmp_name if tmp_name is not None else 0
                break

        if mps_col_idx is None:
            UtilityAPI.LogWarning("Could not find MPS column in %s." % excel_path)
            return 0

        target = station_name.strip().lower()

        for row_idx in range(header_row + 1, sheet.nrows):
            name_cell = str(sheet.cell_value(row_idx, name_col_idx)).strip().lower()
            if name_cell == target and name_cell != "":
                mps_cell = sheet.cell_value(row_idx, mps_col_idx)
                try:
                    return int(float(mps_cell))
                except (TypeError, ValueError):
                    UtilityAPI.LogWarning("Invalid MPS value for station %s." % station_name)
                    return 0
        UtilityAPI.LogWarning("Station '%s' not found in %s." % (station_name, excel_path))
        return 0
    except Exception as e:
        UtilityAPI.LogWarning(f"Could not read MPS from {excel_path}: {e}")
        return 0


def get_signal_aspects(si):
    """Get the list of all possible aspects for a signal."""
    if si.Type == T.SIGNAL_YGYR:
        return [GREEN, DOUBLE_YELLOW, YELLOW, RED]
    elif si.Type == T.SIGNAL_YGY:
        return [GREEN, DOUBLE_YELLOW, YELLOW]
    elif si.Type == T.SIGNAL_GYR:
        return [GREEN, YELLOW, RED]
    elif si.Type == T.SIGNAL_YR:
        return [YELLOW, RED]
    else:
        return []


def get_route_indicators(si):
    ris = []
    for i in range(1, 7):
        if si.GetBoolParameter(f"has_route_indicator_{i}"):
            ris.append(i)
    return ris


def get_end_lines(signal):
    """
    Retrieve all line numbers in which the end signals of the routes originating 
    from the given signal are located.
    """
    end_lines = []
    for sig1 in ALLINSTANCES(T.MAIN_SIGNAL):
        end_line = signal.GetIntParameter("end_signal_line", sig1)
        if (end_line != -1 and 
            signal.GetIntParameter("line_number") != sig1.GetIntParameter("line_number")):
            end_lines.append(end_line)
    return end_lines


def expand_yellow_with_route_indicators(end_list, end_signal):
    """ Add 'YELLOW WITH ROUTE INDICATOR R<i>' for each RI if 'YELLOW' is present. """
    end_lines = get_end_lines(end_signal)
    if not end_lines or "YELLOW" not in [item.upper() for item in end_list]:
        return end_list
    
    out = []
    for item in end_list:
        if item.upper() == "YELLOW":
            out.extend([f"YELLOW WITH ROUTE INDICATOR R{l}" for l in end_lines])
            out.append(item)
        else:
            out.append(item)
    return out


def filter_by_end_capability(candidates, end_aspects_list, end_signal):
    """Filter candidates based on end signal capabilities."""
    allowed = end_aspects_list.copy() if end_aspects_list else []
    kept = [c for c in candidates if c in allowed or c == "-"]

    # RED *(AUTO) if the end signal is an advance starter.
    if F.is_advance_starter_signal.GetValue(end_signal):
        kept = ["RED*(AUTO)" if item == "RED" else item for item in kept]

    if get_route_indicators(end_signal):
        kept = expand_yellow_with_route_indicators(kept, end_signal)
    return kept


def compute_signal_aspects(start_signal, end_signal):
    """
    Compute the mapping from aspects of the start signal to the required
    aspects of the end signal.

    Based on:
    - number of aspects of the start signal
    - number of aspects of the end signal
    - whether the two signals are on the same line
    - calling-on signals (miniature)

    Rules:
    1) Calling-on signals
    If the start signal is calling-on, return:
        {"CALLING-ON": ["<end signal name> BLANK/RED"]}

    2) Signals on different lines
    - Start Signal Aspect: Can only be YELLOW or RED.
        - The YELLOW aspect must show which line the end signal located.
        - Example: "YELLOW (ROUTE POSITION INDICATOR R4)"
    - Required end Signal Aspects: Shows all aspects the end signal is capable of.
        - A plain "Y" is always shown if the end signal can be yellow.
        - All possible route indicators are also shown with "Y".
        - Example: "G / YY / Y / Y R3 / Y R4 / R"
    3) Signals on the same line
    - Use the standard 4/3/2-aspect mappings for the start signal, filtered 
        by what the end signal can actually show.
    - If the end signal can show YELLOW and has route indicators, 
        expand the YELLOW entry to all available indicators, e.g.:
        ["YELLOW WITH ROUTE INDICATOR R1", "YELLOW WITH ROUTE INDICATOR R2", ...]
    """
    # Calling-on
    if F.is_calling_on_signal.GetValue(start_signal):
        return {"MINIATURE": [f"{end_signal.Name} BLANK/RED"]}

    start_aspects = get_signal_aspects(start_signal)
    end_aspects   = get_signal_aspects(end_signal)

    line1 = int(start_signal.GetIntParameter("line_number"))
    line2 = int(end_signal.GetIntParameter("line_number"))
    same_line = (line1 == line2)

    # Different line: start capped at YELLOW, handle all possible Route Indicators
    if not same_line:
        # Correctly determine the key for the yellow aspect
        if get_route_indicators(start_signal):
            yellow_ri_key = f"YELLOW (ROUTE POSITION INDICATOR R{line2})"
        else:
            yellow_ri_key = "YELLOW"

        notation_parts = []
        if GREEN in end_aspects: notation_parts.append("G")
        if DOUBLE_YELLOW in end_aspects: notation_parts.append("YY")
        if YELLOW in end_aspects:
            notation_parts.append("Y")
            lines = get_end_lines(end_signal)
            if lines and get_route_indicators(end_signal):
                notation_parts.extend(["YU"])
        if RED in end_aspects: notation_parts.append("R")
        
        notation = "/".join(notation_parts)
        return {
            yellow_ri_key: [notation],
            "RED": ["-"]
        }

    # Same line 
    start_set = set(start_aspects)
    aspect_map = {}

    if GREEN in start_set:
        aspect_map[GREEN] = filter_by_end_capability(
            [GREEN, DOUBLE_YELLOW], end_aspects, end_signal
        )

    if DOUBLE_YELLOW in start_set:
        aspect_map[DOUBLE_YELLOW] = filter_by_end_capability(
            [GREEN, DOUBLE_YELLOW, YELLOW], end_aspects, end_signal
        )

    if YELLOW in start_set:
        aspect_map[YELLOW] = filter_by_end_capability(
            [GREEN, DOUBLE_YELLOW, YELLOW, RED], end_aspects, end_signal
        )
    if RED in start_set:
        aspect_map[RED] = filter_by_end_capability(
            ["-"], end_aspects, end_signal
        )

    if not aspect_map:
        UtilityAPI.LogNote(f"No signal aspect mapping for {start_signal.Name} -> {end_signal.Name}")
    return aspect_map
    

def signal_name(si):
    return si.Name

def cmp_ols(ol1, ol2):
    # If one overlap ends at a dead end this is the first...
    si1 = None
    si2 = None
    for _,si1 in F.end_signal.GetMatches(True, ol1, T.SIGNAL):
        break
    for _,si2 in F.end_signal.GetMatches(True, ol2, T.SIGNAL):
        break
    if si1 is None and si2 is not None:
        return -1
    elif si1 is not None and si2 is None:
        return 1
    # Otherwise the one with the fewest reverse switches is the first
    r_sws1 =[sw for _, sw in P.sw_reverse.GetMatches(True, ol1, T.SWITCH)]
    r_sws2 =[sw for _, sw in P.sw_reverse.GetMatches(True, ol2, T.SWITCH)]
    return len(r_sws1) - len(r_sws2)

# Compare two routes on first type [MAIN, SHUNT, CALLING_ON], then name
def cmp_rts(rt1, rt2):
    def natural_key(s):
        return [int(c) if c.isdigit() else c for c in re.split(r'(\d+)', s)]
    # Special case for distant signals
    if (rt1.Type == T.DISTANT_PATH and
        F.is_main.GetValue(rt2) and
        rt2.Type != T.DISTANT_PATH):
        n1 = rt1.Name.split("-")[0]
        n2 = rt2.Name.split("-")[0]
        if n1[1] == "A":
            n1 = n1[:1] + n1[2:]
            if natural_key(n1) <= natural_key(n2):
                return 1
            else:
                return -1
    elif (rt2.Type == T.DISTANT_PATH and
          F.is_main.GetValue(rt1) and
          rt1.Type != T.DISTANT_PATH):
        n1 = rt1.Name.split("-")[0]
        n2 = rt2.Name.split("-")[0]
        if n2[1] == "A":
            n2 = n2[:1] + n2[2:]
            if natural_key(n2) <= natural_key(n1):
                return 1
            else:
                return -1
    # Compare on name when type is equal
    if (F.is_main.GetValue(rt1) and F.is_main.GetValue(rt2) or
        F.is_calling_on.GetValue(rt1) and F.is_calling_on.GetValue(rt2) or
        F.is_shunt.GetValue(rt1) and F.is_shunt.GetValue(rt2)):
        if natural_key(rt1.Name) < natural_key(rt2.Name):
            return -1
        elif natural_key(rt1.Name) > natural_key(rt2.Name):
            return 1
        return 0
    # Compare on type
    elif F.is_main.GetValue(rt1):
        return -1
    elif F.is_calling_on.GetValue(rt1):
        return 1
    elif F.is_main.GetValue(rt2):
        return 1
    else:
        return -1


def gen_TOC(dir_table):
    filename = "TOC_%s.xlsx" % ProjectAPI.Name.replace(" ", "_")
    full_filename = os.path.join(dir_table, filename)
    workbook = xlsxwriter.Workbook(full_filename)
    formats = Fmt(workbook)
    table = TOC()
    table.create_table(workbook, formats)
    try:
        workbook.close()
    except xlsxwriter.exceptions.FileCreateError:
        UtilityAPI.LogError(f"Failed to create the file '{full_filename}'.\nTip: Make sure to not have it opened in Excel or any other program.")
        return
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
            'bold': True,
            'text_wrap': True,
            'border': 1,
            'bg_color': "#A8A8A8"
        })

        self.normal = workbook.add_format({
            'align': 'left',
            'valign': 'vcenter',
            'font_name': 'Calibri',
            'font_size': 9,
            'bold': False,
            'text_wrap': True,
            'border': 1
        })

        self.normal_cc = workbook.add_format({
            'align': 'center',
            'valign': 'vcenter',
            'font_name': 'Calibri',
            'font_size': 9,
            'bold': False,
            'text_wrap': True,
            'border': 1
        })


class TOC(Doc):
    def __init__(self):
        Doc.__init__(self, 22)
        self.headers = [("SNo.", 12.0),
                        ("Entry Signal", 12.0),
                        ("Exit Signal", 10.0),
                        ("Section Type", 10.0),
                        ("Line", 16.0),
                        ("Signal Type", 20.0),
                        ("Aspect of Entry Signal", 20.0),
                        ("Requires Aspects of Exit Signal", 20.0),
                        # Requires Points in Route
                        ("Normal", 10.0),
                        ("Reverse", 10.0),
                        # End Requires Points in Route
                        ("Requires Track Ckt Up in Route", 18.0),
                        ("Minimum Requires Track Ckt Up in Overlap (Only For Auto Section)", 13.0),
                        ("TINs (Track Identification Number) Requires Free", 13.0),
                        ("TINs requires Free in Overlap (Only For Starter)", 13.0),
                        # Check RFID  Sequence
                        ("Entry Signal Foot Tag", 10.0),
                        ("(Linking Distance, En-Route Tag)", 20.0),
                        # End Check RFID  Sequence
                        ("Distance between Entry & Exit Signal [m]", 10.0),
                        ("Movement Authority From Foot of Entry Signal (in Sections & in Meters)", 15.0),
                        # Second subcolumn of Movement authority, should not
                        # be used as a header
                        ("Movement Authority 2", 15.0),
                        ("Authorized Speed (kmph) in OS", 15.0)
                        ]

        self.cols = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K',
                     'L', 'M', 'N', 'O', 'P', 'Q', 'R', 'S', 'T']

        self.routes = []
        self.blocks = []
        for si in ALLINSTANCES(T.SIGNAL):
            for _, rt in F.begins_route.GetMatches(True, si, T.MAIN_ROUTE):
                self.routes.append((si, rt))
        for si in ALLINSTANCES(T.CALLING_ON):
            for _, rt in F.begins_route.GetMatches(True, si, T.CALLING_ON_ROUTE):
                self.routes.append((si, rt))
        self.routes.sort(key=cmp_to_key(lambda x, y: cmp_rts(x[1], y[1])))

        self.block_headers = [("Last Stop Signal for entering into Block Section.", 5.0),
                        (" Distance from LSS to Next Approaching Stop Signal in meter", 10.0),
                        ("Block Section TIN", 10.0),
                        ("Movement UP/Down", 10.0),
                        ("Adjacent Line TINs", 16.0),
                        ("Next Station ID", 20.0),
                        ("Next Station Border RFID with Location", 20.0),
                        ("Start Distance to Absolute Location Reset [m] ", 20.0),
                        ("Absolute Location Correction [m]", 10.0),
                        ("Loco Direction after Adjustment", 10.0)
                        ]

        self.shunting_headers = [("Adjacent Station Name", 5.0),
                                 ("Direction", 10.0),
                                 ("RFID Tag No", 10.0),
                                 ("TIN", 10.0),
                                 ("Absolute Location in meter", 16.0)]

    def create_shunting_headers(self,formats):
        i = 5
        h = i+5
        self.area((i, 'A'), (h, 'A'), self.shunting_headers[0][0], formats.header_ver)
        self.area((i, 'B'), (h, 'B'), self.shunting_headers[1][0], formats.header_ver)
        self.area((i, 'C'), (h, 'C'), self.shunting_headers[2][0], formats.header_ver)
        self.area((i, 'D'), (h, 'D'), self.shunting_headers[3][0], formats.header_ver)
        self.area((i, 'E'), (h, 'E'), self.shunting_headers[4][0], formats.header_ver)
        self.update_offset(h+1)

    def create_block_headers(self,formats):

        i = 5
        h = i+5
        self.area((i, 'A'), (h, 'A'), self.block_headers[0][0], formats.header_ver)
        self.area((i, 'B'), (h, 'B'), self.block_headers[1][0], formats.header_ver)
        self.area((i, 'C'), (h, 'C'), self.block_headers[2][0], formats.header_ver)
        self.area((i, 'D'), (h, 'D'), self.block_headers[3][0], formats.header_ver)
        self.area((i, 'E'), (h, 'E'), self.block_headers[4][0], formats.header_ver)
        self.area((i, 'F'), (h, 'F'), self.block_headers[5][0], formats.header_ver)
        self.area((i, 'G'), (h, 'G'), self.block_headers[6][0], formats.header_ver)
        self.area((i, 'H'), (h, 'H'), self.block_headers[7][0], formats.header_ver)
        self.area((i, 'I'), (h, 'I'), self.block_headers[8][0], formats.header_ver)
        self.area((i, 'J'), (h, 'J'), self.block_headers[9][0], formats.header_ver)
        self.update_offset(h+1)

    def create_headers(self, formats):
        h = 5
        self.area((0, 'A'), (h, 'A'), self.headers[0][0], formats.header_ver)
        self.area((0, 'B'), (h, 'B'), self.headers[1][0], formats.header_ver)
        self.area((0, 'C'), (h, 'C'), self.headers[2][0], formats.header_ver)
        self.area((0, 'D'), (h, 'D'), self.headers[3][0], formats.header_ver)
        self.area((0, 'E'), (h, 'E'), self.headers[4][0], formats.header_ver)
        self.area((0, 'F'), (h, 'F'), self.headers[5][0], formats.header_ver)
        self.area((0, 'G'), (h, 'G'), self.headers[6][0], formats.header_ver)
        self.area((0, 'H'), (h, 'H'), self.headers[7][0], formats.header_ver)
        self.area((0, 'I'), (2, 'J'), "Requires Points in Route", formats.header_hor)
        self.area((3, 'I'), (h, 'I'), self.headers[8][0], formats.header_ver)
        self.area((3, 'J'), (h, 'J'), self.headers[9][0], formats.header_ver)
        self.area((0, 'K'), (h, 'K'), self.headers[10][0], formats.header_ver)
        self.area((0, 'L'), (h, 'L'), self.headers[11][0], formats.header_ver)
        self.area((0, 'M'), (h, 'M'), self.headers[12][0], formats.header_ver)
        self.area((0, 'N'), (h, 'N'), self.headers[13][0], formats.header_ver)
        self.area((0, 'O'), (2, 'P'), "Check RFID  Sequence", formats.header_hor)

        self.area((3, 'O'), (h, 'O'), self.headers[14][0], formats.header_ver)
        self.area((3, 'P'), (h, 'P'), self.headers[15][0], formats.header_ver)
        self.area((0, 'Q'), (h, 'Q'), self.headers[16][0], formats.header_ver)
        self.area((0, 'R'), (h, 'S'), self.headers[17][0], formats.header_ver)
        self.area((0, 'T'), (h, 'T'), self.headers[19][0], formats.header_ver)
        self.update_offset(h+1)

    def create_gradient_headers(self, formats):
        h = 3
        self.area((h, 'A'), (h + 5, 'A'), 'S.NO.', formats.header_ver)
        self.area((h, 'B'), (h + 5, 'B'), 'Entry Signal', formats.header_ver)
        self.area((h, 'C'), (h + 5, 'C'), 'Exit Signal', formats.header_ver)
        self.area((h, 'D'), (h + 5, 'D'), 'Line', formats.header_ver)

        self.area((h, 'E'), (h + 2, 'G'), 'Turnout Speed', formats.header_ver)
        self.area((h + 3, 'E'), (h + 5, 'E'), 'Speed Value (kmph)', formats.header_ver)
        self.area((h + 3, 'F'), (h + 5, 'F'), 'Start Distance (m)', formats.header_ver)
        self.area((h + 3, 'G'), (h + 5, 'G'), 'Length (m)', formats.header_ver)

        self.area((h, 'H'), (h + 2, 'H'), 'Permament Speed Restriction', formats.header_ver)
        self.area((h + 3, 'H'), (h + 5, 'H'), 'Static Speed Type, Speed Value (kmph) , Length(m)', formats.header_ver)

        self.area((h, 'I'), (h + 2, 'K'), 'Gradient', formats.header_ver)
        self.area((h + 3, 'I'), (h + 5, 'I'), 'Engineering Gradient', formats.header_ver)
        self.area((h + 3, 'J'), (h + 5, 'J'), 'Average Gradient Value', formats.header_ver)
        self.area((h + 3, 'K'), (h + 5, 'K'), 'Length (m)', formats.header_ver)

        self.area((h, 'L'), (h + 2, 'P'), 'LC Gate', formats.header_ver)
        self.area((h + 3, 'L'), (h + 5, 'L'), 'LC distance (m)', formats.header_ver)
        self.area((h + 3, 'M'), (h + 5, 'M'), 'LC ID', formats.header_ver)
        self.area((h + 3, 'N'), (h + 5, 'N'), 'LC Manning Type', formats.header_ver)
        self.area((h + 3, 'O'), (h + 5, 'O'), 'LC Class', formats.header_ver)
        self.area((h + 3, 'P'), (h + 5, 'P'), 'LC Auto Whistling', formats.header_ver)

        self.area((h, 'Q'), (h + 2, 'S'), 'Track Condition', formats.header_ver)
        self.area((h + 3, 'Q'), (h + 5, 'Q'), 'Track Condition Type', formats.header_ver)
        self.area((h + 3, 'R'), (h + 5, 'R'), 'Start Distance (m)', formats.header_ver)
        self.area((h + 3, 'S'), (h + 5, 'S'), 'Length (m)', formats.header_ver)
        self.update_offset(h + 6)

    def create_table(self, workbook, formats):
        # Headers
        self.create_headers(formats)

        # Data
        self.add_routes(formats)

        # Create Sheet
        sheet = workbook.add_worksheet("TOC")
        self.set_sheet_options(sheet)
        for i, (_, width) in enumerate(self.headers):
            if width > 0:
                sheet.set_column(i, i, width)

        def write_rows_to_sheet(rows):
            # First transfer data and areas to intermediate grid
            for area in self.areas:
                row, col = cell(area.pos1)
                rows[row][col] = (area.text, area.format)
            for pos, (text, fmt) in self.data.items():
                row, col = cell(pos)
                _, fmt1 = rows[row][col]
                if fmt1 is not None:
                    fmt = fmt1
                rows[row][col] = (text, fmt)

            # Insert data and header text
            for r, row in enumerate(rows):
                for c, (text, fmt) in enumerate(row):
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

            # Reset data for next write
            self.data = {}
            self.areas = []

        route_rows = [[("", None) for c in range(self.numcols)]
                      for r in range(len(self.routes)+self.offset)]

        write_rows_to_sheet(route_rows)

        # Block section details
        self.create_block_headers(formats)
        self.add_blocks(formats)
        block_rows = [[("", None) for c in range(self.numcols)]
                      for r in range(len(self.blocks)+self.offset)]
        write_rows_to_sheet(block_rows)

        # Shunting limits
        self.create_shunting_headers(formats)
        self.add_shunting(formats)
        shunting_rows = [[("", None) for c in range(self.numcols)]
                      for r in range(self.offset)]
        write_rows_to_sheet(shunting_rows)

        # gradient details
        self.create_gradient_headers(formats)
        self.add_route_gradients(formats)
        gradient_rows = [[("", None) for c in range(self.numcols)]
                         for r in range(self.offset)]
        write_rows_to_sheet(gradient_rows)

    def add_blocks(self, formats):
        checked_si = []
        for si, rt in self.routes:
            try:
                if si not in checked_si and P.is_advanced_starter.GetValue(si):
                    checked_si.append(si)
                    self.blocks.append(si)
            except:
                pass
        for si in self.blocks:
            self.add_block(si,formats)

    def add_shunting(self, formats):
        super_row = self.SuperRow()
        locations = []
        for loc in ALLINSTANCES(T.LOCATION_OBJECT):
            for area, _ in P.obj_inside.GetMatches(True, T.LOCATION, loc):
                if not F.is_main.GetValue(area):
                    locations.append((loc, area))
        locations.sort(key=lambda x: int(x[0].GetAttribute("LabelX")))
        tins_done = set()
        for loc, area in locations:
            blocks = [tc for _, tc in P.block_inside.GetMatches(True, area, T.TRACK_CIRCUIT)]
            blocks += [tc for _, tc in P.block_inside_outside.GetMatches(True, area, T.TRACK_CIRCUIT)]
            for bl in blocks:
                for tin, _ in P.block_inside.GetMatches(True, T.TIN, bl):
                    break
                if tin in tins_done:
                    continue
                tins_done.add(tin)
                for _, tag in P.obj_border.GetMatches(True, tin, T.DIRECTED_RFID):
                    direction = "NOMINAL"
                    if tag.GetIntParameter("tin_in_reverse_direction") == tin.GetIntParameter("id"):
                        direction = "REVERSE"
                    super_row['A'] = loc.Name
                    super_row['B'] = direction
                    super_row['C'] = tag.Name
                    super_row['D'] = tin.Name
                    super_row['E'] = round(int(tag.GetAttribute("Distance")) / 100)

                    super_row.add_areas(self, formats)
                    for col in self.cols:
                        if col == 'S':
                            continue
                        self.merge_down(self.offset, col)
                    self.update_offset(super_row.height())


    def add_routes(self, formats):
        self.rt_nr = 0
        project = ProjectAPI.Name
        try:
            sec_no_per_start_end_signal = PROJECT_ROUTE_DISPLAY_ORDER[project]
        except KeyError as e:
            UtilityAPI.LogWarning(f"When creating TOC: {str(e).rstrip('.')}. Section numbers are set arbitrarily.")
            self.routes.sort(key=lambda rt_pair: rt_pair[1].Name)
        else:
            to_remove = []
            def sortKey(si, rt):
                end_si = list(F.end_signal.GetMatches(True, rt, T.MAIN_SIGNAL))[0][1]
                try:
                    return sec_no_per_start_end_signal[(si.Name, end_si.Name)]
                except KeyError:
                    UtilityAPI.LogWarning(f"Section number not found for start signal '{si.Name}' and"
                                        f" end signal '{end_si.Name}' in PROJECT_ROUTE_DISPLAY_ORDER.")
                    to_remove.append(0)
                    return 0

            self.routes.sort(key=lambda rt_pair: sortKey(*rt_pair))

            self.routes = self.routes[len(to_remove):]
        for si, rt in self.routes:
            self.add_route(si, rt, formats)


    def add_block(self,si,formats):
        super_row = self.SuperRow()

        #self.update_offset += 1
        super_row['A'] = signal_name(si)

        try:
            for _, rt in F.begins_route.GetMatches(True,si,T.ROUTE):
                for _, end_si in F.end_signal.GetMatches(True,rt,T.SIGNAL):
                    distance = abs(int(end_si.GetAttribute("Distance")) - int(si.GetAttribute("Distance")))/100
                    continue
                continue
            super_row['B'] = round(distance)
        except:
            super_row['B'] = '-'

        # Find the TIN
        tin = None
        for _, tc in F.advance_track.GetMatches(True, si, T.TRACK_CIRCUIT):
            for tin, _ in P.block_inside.GetMatches(True, T.TIN, tc):
                break
        super_row['C'] = tin.Name

        # Find the location
        loc = None
        for loc in ALLINSTANCES(T.LOCATION_OBJECT):
            if F.is_main.GetValue(loc):
                break
        loc_area = None
        for loc_area, _ in P.obj_inside.GetMatches(True, T.LOCATION, loc):
            break

        # Find the adjacent location
        adj_loc_area = None
        for tmp in ALLINSTANCES(T.LOCATION):
            if tmp == loc_area:
                continue
            if adj_loc_area is not None:
                break
            for _, tc in P.block_inside.GetMatches(True, tin, T.TRACK_CIRCUIT):
                if P.block_inside.GetValue(tmp, tc) or P.block_inside_outside.GetValue(tmp, tc):
                    adj_loc_area = tmp
                    break
        
        if adj_loc_area:
            for _, adj_loc in P.obj_inside.GetMatches(True, adj_loc_area, T.LOCATION_OBJECT):
                break

            for _, updown in P.directed_to.GetMatches(True, si, T.DIRECTION):
                super_row['D'] = updown.Name.upper()

            # Find the adjacent line TIN
            adj_tin = None
            blocks = [tc for _, tc in P.block_inside.GetMatches(True, adj_loc_area, T.TRACK_CIRCUIT)]
            blocks += [tc for _, tc in P.block_inside_outside.GetMatches(True, adj_loc_area, T.TRACK_CIRCUIT)]
            adj_tin = None
            for bl in blocks:
                if adj_tin is not None:
                    break
                for tmp, _ in P.block_inside.GetMatches(True, T.TIN, bl):
                    if tin != tmp:
                        adj_tin = tmp
                        break
            super_row['E'] = adj_tin.Name
            super_row['F'] = int(adj_loc.GetAttribute("ID"))

        else:
            super_row['D'] = ''
            super_row['E'] = ''
            super_row['F'] = ''

        super_row['G'] = '-'
        super_row['H'] = '-'
        super_row['I'] = '-'
        super_row['J'] = '-'

        super_row.add_areas(self, formats)
        for col in self.cols:
            if col == 'S':
                continue
            self.merge_down(self.offset, col)
        self.update_offset(super_row.height())

    def add_route(self, si, rt, formats):
        if F.is_distant_signal.GetValue(si):
            self.add_route_ol(si, rt, None, None, formats)
            return
        ols = [ol for _, ol in F.overlap.GetMatches(True, rt, T.MAIN_ROUTE)]

        if len(ols) == 1:
            self.add_route_ol(si, rt, ols[0], formats)
        if len(ols) == 0:
            self.add_route_ol(si, rt, None, formats)

    def remove_extra_chs_char(self, chs_str):
        temp = 0
        for chr in chs_str:
            # checking if character is numeric,
            # saving index
            if chr.isdigit():
                temp = chs_str.index(chr)+1

        return str(chs_str[0 : temp])


    def format_chs(self,chs):
        format_chs_li = []
        for i in chs:
            delimiter = "CH"
            st = ''
            s = []
            s = [delimiter+e for e in i.split(delimiter) if e]
            res= []
            out = ''
            for j in s:
                if j.isalnum():
                    st = j
                else:
                    temp = ''.join(filter(str.isalnum, j))
                    chs_str = self.remove_extra_chs_char(temp)
                    st = chs_str
                res.append(st)
            out = ','.join(list(res))
            format_chs_li.append(out)
        dup_rem_chs_li = list(dict.fromkeys(format_chs_li))
        return dup_rem_chs_li

    class SuperRow:
        """
        A SuperRow is a row in the TOC that can contain sub-rows, allowing for hierarchical data representation.
        The top level data of a SuperRow (i.e. exluding the data in the sub-rows) is stored as a dictionary in self.data,
        giving for each column name the value that the row has there.

        The max_depth and min_depth parameters found in some methods were thought to be needed at one point for merging
        functionality, but this is currently done in another way.
        """
        def __init__(self, data=None, sub_rows=None):
            super().__init__()

            if (sub_rows is not None
                and not (
                    isinstance(sub_rows, list)
                    and all(isinstance(sr, TOC.SuperRow) for sr in sub_rows)
                )):
                raise TypeError("sub_rows must be a list of SuperRow instances.")
            self.sub_rows: list[TOC.SuperRow] = sub_rows or []

            self.data = dict()
            if data is not None:
                if not isinstance(data, dict):
                    raise TypeError(f"Data must be a dictionary, not {type(data).__name__}.")
                self.update(data)

        def __getitem__(self, key):
            return self.get_at_depth(key)

        def __setitem__(self, key, value):
            if isinstance(value, list):
                raise TypeError("Value must be a single value or a list of tuples.")
            if key not in self.data and key in self:
                raise KeyError(f"Key '{key}' already exists in a sub_row. Overriding it this way is currently not supported.")
            self.data[key] = value

        def __contains__(self, key):
            try:
                self.__getitem__(key)
                return True
            except KeyError:
                return False

        def get(self, key, default=None):
            return self.get_at_depth(key, default=default)

        def get_at_depth(self, key, default=None, min_depth=0, max_depth=math.inf):
            all_values = []
            foundKey = False
            target_col = key

            if min_depth <= 0 and 0 <= max_depth:
                if target_col in self.data:
                    return self.data[target_col]

            if max_depth > 0:
                for sub_row in self.sub_rows:
                    try:
                        value_or_values = sub_row.get_at_depth(target_col, default=default, min_depth=min_depth-1, max_depth=max_depth-1)
                        foundKey = True
                    except KeyError:
                        continue
                    if isinstance(value_or_values, list):
                        # values
                        all_values.extend(value_or_values)
                    else:
                        # value
                        all_values.append(value_or_values)

            if not foundKey:
                if default is not None:
                    return default
                raise KeyError(f"Key '{key}' not found in SuperRow, when searching from min_depth {min_depth} to max_depth {max_depth}.")
            return all_values

        def update(self, other):
            for key, value in other.items():
                self[key] = value

        def items(self):
            return ((c, self[c]) for c in self.keys())

        def keys(self, min_depth=0, max_depth=math.inf):
            all_keys = set()

            if min_depth <= 0 and 0 <= max_depth:
                all_keys.update(self.data.keys())

            if max_depth > 0:
                for sub_row in self.sub_rows:
                    all_keys.update(sub_row.keys(min_depth=min_depth-1, max_depth=max_depth-1))

            return sorted(all_keys)

        def __repr__(self):
            indent = "  "
            sub_rows_repr = ",\n".join(["\n".join(f"{indent*2}{l}" for l in str(sr).split("\n")) for sr in self.sub_rows])
            if sub_rows_repr:
                sub_rows_repr = f"[\n{sub_rows_repr}\n{indent}]"
            else:
                sub_rows_repr = "[]"
            return (
                f"SuperRow(\n"
                f"{indent}data={self.data},\n"
                f"{indent}sub_rows={sub_rows_repr}\n"
                f")"
            )

        def height(self):
            return max(1, sum(sr.height() for sr in self.sub_rows))

        def add_areas(self, toc, formats, start_row=0, min_depth=0, max_depth=math.inf):
            """Add areas to the TOC for all columns in this SuperRow."""
            self_height = self.height()
            if min_depth <= 0 and 0 <= max_depth:
                for col_name, value in self.data.items():
                    toc.area(
                        (start_row, col_name),
                        (start_row+self_height-1, col_name),
                        str(value),
                        formats.normal_cc
                    )

            if max_depth <= 0:
                return

            new_start_row = start_row
            for sub_row in self.sub_rows:
                sub_row.add_areas(toc, formats, start_row=new_start_row, min_depth=min_depth-1, max_depth=max_depth-1)
                new_start_row += sub_row.height()

    def add_route_ol(self, si, rt, ol, formats):
        super_row = self.SuperRow()

        self.rt_nr += 1
        super_row['A'] = self.rt_nr
        super_row['B'] = signal_name(si)
        for _, end_si in F.end_signal.GetMatches(True, rt, T.MAIN_SIGNAL):
            super_row['C'] = signal_name(end_si)

        if F.section_type_station.GetValue(si):
            super_row['D'] = "STATION SECTION"
        elif F.section_type_auto_block.GetValue(si):
            super_row['D'] = "AUTO BLOCK"
        else:
            super_row['D'] = "ABSOLUTE BLOCK"

        start_lines = list(F.line.GetMatches(True, si, T.LINE))
        if len(start_lines) != 1:
            UtilityAPI.LogWarning("Start signal %s has %d lines, expected 1." % (si.Name, len(start_lines)))
        start_line_name = ", ".join(sl[1].Name for sl in start_lines)
        end_lines = list(F.line.GetMatches(True, end_si, T.LINE))
        if len(end_lines) != 1:
            UtilityAPI.LogWarning("End signal %s has %d lines, expected 1." % (end_si.Name, len(end_lines)))
        end_line_name = ", ".join(el[1].Name for el in end_lines)
        if start_line_name == end_line_name:
            super_row['E'] = start_line_name
        else:
            super_row['E'] = f"{start_line_name} to {end_line_name}"

        super_row['F'] = self.get_signal_type(rt,si)

        rfid_start = self.get_rfids_start(si)
        try:
            super_row['O'] = rfid_start.Name
            rfid_link = self.get_rfids_link(rt,si)
            super_row['P'] = rfid_link
        except:
            super_row['O'] = 'UNDEFINED'
            super_row['P'] = 'UNDEFINED'


        def distance_in_meters(start_si, end_si):
            start_distance = start_si.GetAttribute("Distance")
            end_distance = end_si.GetAttribute("Distance")
            try:
                return round(abs(int(end_distance) - int(start_distance)) / 100)
            except TypeError:
                return "UNDEFINED"

        super_row['Q'] = distance_in_meters(si, end_si)

        computed_map = compute_signal_aspects(si, end_si)
        if not computed_map:
            UtilityAPI.LogError(f"No aspect mapping for {si.Name} -> {end_si.Name}.")
        start_ind_end_inds_pairs = computed_map.items()

        def indSortKey(start_ind, end_inds):
            return {
                "GREEN": 0,
                "DOUBLE YELLOW": 1,
                "YELLOW": 3,
                "RED": 10,
            }.get(start_ind, 2)

        for start_ind, end_inds in sorted(start_ind_end_inds_pairs, key=lambda pair: indSortKey(*pair)):
            sub_row = TOC.SuperRow({'G': start_ind})
            if start_ind == "RED":
                # Special case: Add a single subrow where every value should be '-'
                sub_row.sub_rows.append(TOC.SuperRow({
                    c: '-' for c in "HIJKLMNRS"
                }))
                end_inds = []
                has_sw = len(list(F.po_in_route.GetMatches(True, rt, T.POINT))) > 0                                
                is_automatic = si.GetBoolParameter("is_automatic")
                is_semi_automatic = si.GetBoolParameter("is_semi_automatic")
                is_mod_semi_auto = si.GetBoolParameter("is_modified_semi_automatic")
                is_mod_semi_auto_gate = si.GetBoolParameter("is_modified_semi_automatic_gate")
                is_adv_starter = si.GetBoolParameter("is_advance_starter_signal")
                is_home_signal = si.GetBoolParameter("is_home_signal")
                mid_section_gate = si.GetBoolParameter("is_mid_section_gate")
                
                # 1. When point involved in the route
                # Override speed is: OVERRIDE SPEED MAX X KMPH. it is a default rule.
                # 2. For all remaining cases follow the override ride scenario table.
                ov_speed = ''
                if is_automatic or is_semi_automatic or is_mod_semi_auto:
                    if is_mod_semi_auto_gate or is_adv_starter or is_mod_semi_auto:
                        ov_speed = 'OVERRIDE SPEED A LIT/EXT MAX 15/10 KMPH'
                    elif is_automatic:
                        ov_speed = 'OVERRIDE SPEED MAX 15 KMPH'
                    else:
                        ov_speed = 'OVERRIDE SPEED A LIT/EXT MAX 15 KMPH'
                else:
                    if is_adv_starter or mid_section_gate:
                        ov_speed = 'MPS'
                    else:
                        ov_speed = 'OVERRIDE SPEED MAX 15 KMPH'
                
                if has_sw:
                    ov_speed = ov_speed.replace("A LIT/EXT ","")
                sub_row.sub_rows[-1]['T'] = ov_speed       

            for end_ind in end_inds:
                sub_sub_row = TOC.SuperRow({'H': end_ind})

                swn = self.get_normal_sws(rt)
                swr = self.get_reverse_sws(rt)
                if swn!=[]:
                    sub_sub_row['I'] = ','.join(swn)
                else:
                    sub_sub_row['I'] = '-'
                if swr!=[]:
                    sub_sub_row['J'] = ','.join(swr)
                else:
                    sub_sub_row['J'] = '-'

                tc_req = self.get_tracks_required(si, rt)
                if tc_req != []:
                    sub_sub_row['K'] = ','.join(tc_req)
                else:
                    sub_sub_row['K'] = '-'

                if F.section_type_auto_block.GetValue(si):
                    sub_sub_row['L'] = self.get_auto_minimum_tc_overlap(rt)
                else:
                    sub_sub_row['L'] = '-'

                tin_req = self.get_tins_required(rt)
                if F.is_calling_on.GetValue(rt) or F.section_type_auto_block.GetValue(si):
                    sub_sub_row['M'] = '-'
                    sub_sub_row['N'] = '-'
                elif tin_req != []:
                    tinstr = ''
                    for i in range(len(tin_req)):
                        tinstr += tin_req[i] + ','
                    sub_sub_row['M'] = tinstr[:-1]
                    overlap_tins = self.get_overlap_tins(rt)
                    if overlap_tins != None:
                        sub_sub_row['N'] = overlap_tins
                    else:
                        sub_sub_row['N'] = '-'
                else:
                    sub_sub_row['M'] = '-'
                    sub_sub_row['N'] = '-'
                ma_section_count = { # Movement authority section count
                    "GREEN": 4,
                    "DOUBLE YELLOW": 3,
                    "YELLOW": 2,
                    "RED": 1,
                }.get(end_ind, None)
                if ma_section_count is None:
                    if end_ind.startswith("YELLOW"):
                        ma_section_count = 2
                    elif "RED" in end_ind:
                        ma_section_count = 1
                    elif end_ind == "-":
                        sub_sub_row['R'] = '-'
                        sub_sub_row['S'] = '-'
                        sub_row.sub_rows.append(sub_sub_row)
                        continue
                    else:
                        UtilityAPI.LogWarning(f"Could not determine movement authority section count for end indicator '{end_ind}'. Using the number '1'.")
                        ma_section_count = 1

                def get_ma_end_signals(start_section, following_sections_count):
                    if following_sections_count <= 0:
                        for _, _end_si in F.end_signal.GetMatches(True, start_section, T.SIGNAL):
                            return set([_end_si])
                        raise ValueError(f"Could not find end signal for start section {start_section.Name}.")
                    
                    # Find the next route/section based on the route indicator.
                    # Since the number of sections = 2, there is only one subsequent route to be considered.
                    if "ROUTE INDICATOR" in end_ind:
                        match = re.search(r'R(\d+)', end_ind)
                        if match:
                            indicator_number = int(match.group(1))
                            routes = F.next_route_diverging.GetMatches(True, start_section, T.MAIN_ROUTE)
                            for _, route in routes:
                                end_si_matches = list(F.end_signal.GetMatches(True, route, T.SIGNAL))
                                if not end_si_matches:
                                    continue
                                end_signal = end_si_matches[0][1]
                                line_number = end_signal.GetIntParameter("line_number")
                                if line_number == indicator_number:
                                    return {end_signal}
                        else:
                            UtilityAPI.LogError(f"Could not parse route indicator from end_ind '{end_ind}'.")
                            return set()
                    # Only cosider the straight routes.
                    else: 
                        end_signals = set().union(*[
                            get_ma_end_signals(section, following_sections_count-1)
                            for _, section in itertools.chain(
                                F.next_route_default.GetMatches(True, start_section, T.MAIN_ROUTE))
                        ])
                    return end_signals

                end_signals = get_ma_end_signals(rt, ma_section_count-1)
                if len(end_signals) == 0:
                    UtilityAPI.LogWarning(f"Could not find {ma_section_count-1} routes after route {rt.Name}. Setting column 'S' in the TOC to '-'.")
                    distance = '-'
                else:
                    # end_signals contains only one end signal.
                    distance = distance_in_meters(si, next(iter(end_signals)))
                sub_sub_row['R'] = ma_section_count
                sub_sub_row['S'] = distance

                # Start and end signals on a main line.
                if any(k == "GREEN" for k, _ in start_ind_end_inds_pairs):
                    sub_sub_row['T'] = 'MPS'
                # Start signal is call on or route from one loop line to another.
                elif (
                    any(k == "MINIATURE" for k, _ in start_ind_end_inds_pairs)
                    or ("LOOP" in start_line_name.upper() and "LOOP" in end_line_name.upper()
                    and start_lines[0][1].GetIntParameter("line_number") !=
                    end_lines[0][1].GetIntParameter("line_number"))
                ):
                    sub_sub_row['T'] = '15'
                else:
                    sub_sub_row['T'] = '30'

                sub_row.sub_rows.append(sub_sub_row)

            super_row.sub_rows.append(sub_row)

        super_row.add_areas(self, formats)
        for col in self.cols:
            if col == 'S':
                continue
            self.merge_down(self.offset, col)
        self.update_offset(super_row.height())

    def add_route_gradients(self, formats):
        
        MPS = get_mps_from_excel()
        def distance_in_meters(start_si, end_si):
            start_distance = start_si.GetAttribute("Distance")
            end_distance = end_si.GetAttribute("Distance")
            try:
                return round(abs(int(end_distance) - int(start_distance))
                             / 100)
            except TypeError:
                return "UNDEFINED"

        h = 0
        for i, (si, rt) in enumerate(self.routes):
            start_si_dist = round(si.GetIntParameter('distance') / 100)
            end_si = list(F.end_signal.GetMatches(True, rt, T.SIGNAL))[0][1]
            end_si_dist = round(end_si.GetIntParameter('distance') / 100)
            start_line = list(F.line.GetMatches(True, si, T.LINE))[0][1]
            end_line = list(F.line.GetMatches(True, end_si, T.LINE))[0][1]
            if start_line.Name == end_line.Name:
                line_name = start_line.Name
            else:
                line_name = f"{start_line.Name} to {end_line.Name}"
            start_main = start_line.Name.find("MAIN") >= 0
            end_main = end_line.Name.find("MAIN") >= 0
            main_line = start_main and end_main
            # TODO: hardcoded gradient values for malwan
            # https://github.com/BHEPL/ir_kavach/issues/16
            gradient = '-'  # Default value
            for _, dir in P.directed_to.GetMatches(True, rt, T.DIRECTION):
                if dir.Name == 'up':
                    gradient = 'R 1 IN 3608'
                elif dir.Name == 'down':
                    gradient = 'F 1 IN 3608'
            length = distance_in_meters(si, end_si)
            facing_switches = list(P.po_facing.GetMatches(True, rt, T.POINT))
            reverse_switches = list(P.po_reverse.GetMatches(True, rt, T.POINT))
            if F.is_calling_on.GetValue(rt):
                speed = 15
            elif not main_line and len(facing_switches) == 1:
                speed = 30
            elif not main_line and len(facing_switches) > 1:
                speed = 15
            else:
                speed = MPS

            start_distance = "-"
            turnout_length = "-"
            speed_str = "(U, %s, %s)" % (speed, length)
            if start_main and not end_main:
                for _, po in F.po_first_facing_reverse.GetMatches(True, rt, T.POINT):
                    break
                if F.is_calling_on.GetValue(rt):
                    turnout_length = length + 30
                else:
                    start_distance = distance_in_meters(si, po)
                    turnout_length = distance_in_meters(po, end_si) + 30
                    speed_str = "(U, %s, %s)\n(U, %s, %s)" % (MPS,
                                                              start_distance,
                                                              speed,
                                                              distance_in_meters(po, end_si))
            elif main_line and F.is_calling_on.GetValue(rt):
                turnout_length = length + 30
            else:
                for _, po in F.po_last_trailing_reverse.GetMatches(True, rt, T.POINT):
                    turnout_length = distance_in_meters(si, po) + 10
                    speed_str = "(U, %s, %s)\n(U, %s, %s)" % (speed,
                                                              distance_in_meters(si, po),
                                                              MPS,
                                                              length - distance_in_meters(si, po))

            self.add_data((h, 'A'), str(i + 1), formats.normal_cc)
            self.add_data((h, 'B'), "%s (%s)" % (signal_name(si), start_si_dist),
                          formats.normal_cc)
            self.add_data((h, 'C'), "%s (%s)" % (signal_name(end_si), end_si_dist),
                          formats.normal_cc)
            self.add_data((h, 'D'), line_name, formats.normal_cc)

            if speed == MPS or (len(reverse_switches) == 0 and not F.is_calling_on.GetValue(rt)):
                self.add_data((h, 'E'), '-', formats.normal_cc)
                self.add_data((h, 'F'), '-', formats.normal_cc)
                self.add_data((h, 'G'), '-', formats.normal_cc)
            else:
                self.add_data((h, 'E'), str(speed), formats.normal_cc)
                self.add_data((h, 'F'), start_distance, formats.normal_cc)
                self.add_data((h, 'G'), str(turnout_length), formats.normal_cc)

            self.add_data((h, 'H'), speed_str, formats.normal_cc)

            self.add_data((h, 'I'), "%s, %s" % (gradient, length),
                          formats.normal_cc)
            self.add_data((h, 'J'), gradient, formats.normal_cc)
            self.add_data((h, 'K'), str(length), formats.normal_cc)

            for col in 'LMNOPQRS':
                self.add_data((h, col), '-', formats.normal_cc)

            self.update_offset(1)

    def set_sheet_options(self, sheet):
        # xsheet.setPaperSizeCode(9)
        sheet.set_landscape()
        sheet.set_print_scale(51)
        # xsheet.setPagePreview(True)
    def sw_name(self, sw):
        if sw.Name[-1] in ["a", "b"]:
            return sw.Name[:-1]
        return sw.Name

    def check_height_needed(self,si):
        height_req = 1
        return height_req

    def get_normal_sws(self, rt):
        sws = []
        used_points = []
        for x, sw in P.po_normal.GetMatches(True, rt, T.POINT):
            if sw.Name[:-1] in used_points:
                continue
            used_points.append(sw.Name[:-1])
            sws.append(sw.Name[:-1])
        return sws

    def get_signal_type(self,rt,si):
        if F.is_calling_on.GetValue(rt):
            return "CALLING ON"
        elif F.is_main.GetValue(rt):
            prefix = ''
            for _, updown in P.directed_to.GetMatches(True, si, T.DIRECTION):
                if updown.Name == "down":
                    prefix = "DOWN "
            if P.is_home_signal.GetValue(si):
                signal_str = prefix + "HOME SIGNAL"
                for _, end_si in F.end_signal.GetMatches(True,rt,T.SIGNAL):
                    for updnline in ALLINSTANCES(T.LINE):
                        if "LOOP LINE" in updnline.Name:
                            sig_list = []
                            for _, sig in F.signals.GetMatches(True, updnline, T.SIGNAL):
                                sig_list.append(sig)
                            if end_si in sig_list:
                                signal_str += " WITH ROUTE INDICATOR"
                                return signal_str
                return signal_str + " WITHOUT ROUTE INDICATOR"
            else: 
                if prefix == '':
                   prefix = "UP "
                for updnline in ALLINSTANCES(T.LINE):
                    if ("LOOP LINE" in updnline.Name and updnline.GetBoolParameter("signals", si)):
                           prefix = prefix + "LOOP LINE "
                           break
                if prefix == "UP ":
                    prefix = "UP MAIN LINE " 
                if F.is_starter_signal.GetValue(si):
                    return prefix + "STARTER"
                elif F.is_intermediate_starter_signal.GetValue(si):
                    return prefix + "INTERMEDIATE STARTER"
                elif F.is_advance_starter_signal.GetValue(si):
                    return prefix + "ADVANCE STARTER"      
                elif si.GetBoolParameter("is_automatic"):
                    return "FULLY AUTOMATIC SIGNAL"   
                elif si.GetBoolParameter("is_modified_semi_automatic"):
                    return "MODIFIED SEMI-AUTOMATIC SIGNAL"          
                elif si.GetBoolParameter("is_semi_automatic"):
                    return "SEMI-AUTOMATIC SIGNAL"
                elif si.GetBoolParameter("is_absolute"):
                    return "ABSOLUTE SIGNAL"
                else:
                    UtilityAPI.LogWarning(f"Cannot determine signal type for {si.Name}.")
                    return '_'
        else:
            UtilityAPI.LogWarning(f"Route {rt.Name} is not a main route or a calling-on route. Signal type cannot be determined.")
            return '_'


    def get_reverse_sws(self, rt):
        sws = []
        used_points = []
        for x, sw in P.po_reverse.GetMatches(True, rt, T.POINT):
            if sw.Name[:-1] in used_points:
                continue
            used_points.append(sw.Name[:-1])
            sws.append(sw.Name[:-1])
        return sws

    def get_block_section_track_circuits(self):
        bstc_list = []
        for bs in ALLINSTANCES(T.BLOCK_SECTION):
            for _, tc in P.block_inside.GetMatches(True, bs, T.TRACK_CIRCUIT):
                bstc_list.append(tc.Name)
        return bstc_list

    def get_tracks_required(self, si, rt):
        tracks_req = []
        tcs_not_req = []
        for _, pt in F.points.GetMatches(True, rt, T.POINT):
            tcs_not_req.append(pt.Name + 'T')
            tcs_not_req.append(pt.Name[:-1] + 'T')
        if len(tcs_not_req) > 0:
            for _, tc in F.advance_track.GetMatches(True, si, T.TRACK_CIRCUIT):
                tcs_not_req.append(tc.Name)
        bstc_list = self.get_block_section_track_circuits()
        # TODO Block sections are implemented, though still being fixed to fully implement.
        # Currently unsure how they are used to exclude TCs, so for now leaving them empty.
        bstc_list = []
        if F.is_calling_on.GetValue(rt):
            for _, tc in F.first_track.GetMatches(True,rt,T.TRACK_CIRCUIT):
                tracks_req.append(tc.Name+'(OCCUPIED)')
            return tracks_req
        for x,tc in F.tracks_checked_in_route.GetMatches(True,rt,T.TRACK_CIRCUIT):
            if tc.Name not in (tcs_not_req or bstc_list):
                tracks_req.append(tc.Name)
        return tracks_req

    def get_tins_required(self,rt):
        tins_req = []
        for x,tin in P.area_in_path.GetMatches(True,rt,T.TIN):
            if not F.is_auto_block.GetValue(tin):
                tins_req.append(tin.Name)
        return tins_req

    def get_overlap_tins(self,rt):
        res = []
        tins = set()
        if self.get_tins_required(rt) != []:
            for _, rt1 in P.next_path.GetMatches(True, rt, T.ROUTE):
                tins_req = []
                for _,tin in P.area_in_path.GetMatches(True,rt1,T.TIN):
                    if not F.is_auto_block.GetValue(tin):
                        tins_req.append(tin)
                for tin_obj in tins_req:
                    for _, end_si in F.end_signal.GetMatches(True, rt, T.MAIN_SIGNAL):
                        break
                    if P.obj_border.GetValue(tin_obj, end_si):
                        if not tin_obj in tins:
                            res.append(tin_obj.Name)
                            tins.add(tin_obj)
                        # Add the other end of facing crossovers on the first TIN
                        for _, sw in F.po_facing_reverse.GetMatches(True, rt1, T.POINT):
                            if P.obj_inside.GetValue(tin_obj, sw):
                                for _, sw1 in F.other_crossover_end.GetMatches(True, sw, T.POINT):
                                    for tin_obj1 in tins_req:
                                        if P.obj_inside.GetValue(tin_obj1, sw1) and not tin_obj1 in tins:
                                            res.append("%s [WHEN PT-%s R]" % (tin_obj1.Name, sw.Name[:-1]))
                                            tins.add(tin_obj1)
        return ",".join(res)


    def get_auto_minimum_tc_overlap(self,rt):
        for _, rt1 in P.next_path.GetMatches(True, rt, T.ROUTE):
            for _, tc1, tc2 in P.follows_tc_tc.GetMatches(True,rt1,T.TRACK_CIRCUIT,T.TRACK_CIRCUIT):
                for _, first_tc in F.first_track.GetMatches(True,rt1,T.TRACK_CIRCUIT):
                    if first_tc == tc1:
                        return tc2.Name
            break
        # For end of stations there may be no next path
        for _, tc in F.last_track.GetMatches(True, rt, T.TRACK_CIRCUIT):
            for _, tc1 in P.adjacent.GetMatches(True, tc, T.TRACK_CIRCUIT):
                if not P.block.GetValue(rt, tc1):
                    return tc1
            for tc1, _ in P.adjacent.GetMatches(True, T.TRACK_CIRCUIT, tc):
                if not P.block.GetValue(rt, tc1):
                    return tc1
        return

    def get_rfids_start(self,si):
        rfids_req = []
        for _,rfid in P.coplaced_tag.GetMatches(True,si,T.RFID):
            rfids_req = rfid
        return rfids_req

    def get_rfids_link(self,rt,si):
        rfids_req = []
        rfid_start = self.get_rfids_start(si)
        start_dist = int(rfid_start.GetAttribute("Distance"))/100
        for _,rfid in P.objects_in_path.GetMatches(True,rt,T.RFID):
            try:
                rfid_distance = abs(int(rfid.GetAttribute("Distance")) / 100 - start_dist)
            except ValueError:
                rfid_distance = 0
            rfids_req.append([rfid.Name,rfid_distance])
        rfid_link = sorted(rfids_req, key=lambda x: x[1])
        rfidstr = ''
        for i in range(len(rfid_link)):
            if i == 0:
                rdn = '0'
            else:
                rdn = str(abs(round(rfid_link[i][1] - rfid_link[i-1][1])))
            rfidstr += "("+rdn+','+rfid_link[i][0]+'),'
        return rfidstr[:-1]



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
    gen_TOC(dir_table)

main()

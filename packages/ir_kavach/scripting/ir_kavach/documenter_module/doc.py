# Copyright (C) 2012 Prover Technology, All Rights Reserved

"""
Contains support library for creating excel documents.
"""

# System libs
import os
import re
import itertools

# iLock API modules
# import ParametersAPI
import ProjectAPI
import CodeAPI
import GeneratorAPI
import PiExpressionFactory
import UtilityAPI
from prover.specification import types as T
from prover.specification import parameters as P
from prover.specification import functions as F

# iLock packages and internal libs
from excel.XSheet import XSheet, XWorkbook, XCell, XCellFormat
import excel.XPalette as XPalette

# ----------------------------------------------------------------------


# Utilities to use column positions in alphabetic form

def cell(val):
    r, c = val
    return (r, col(c))


def col(val):
    if isinstance(val, str):
        return ord(val[0]) - 65
    else:
        return val


# Record type for specifying a grid area, possibly with a header
class Area:
    def __init__(self, pos1, pos2, text="", format=None, by_row=False):
        self.pos1 = pos1
        self.pos2 = pos2
        self.text = text
        self.format = format
        self.by_row = by_row


# Base class for building and creating excel documents
class Doc(object):

    def __init__(self, numcols):

        # Table data, dictionary (row,col) -> string
        self.data = {}

        # Defined grid areas with format info
        self.areas = []

        # Number of columns:
        self.numcols = numcols

        # First and last column
        self.col_first = 0
        self.col_last  = numcols-1

        # Current row
        self.offset = 0

    # Transfer data and formatting to given xls sheet
    def flush_to_sheet(self, xsheet):

        # First transfer data and areas to intermediate grid
        rows = [[("", None) for c in range(self.numcols)] \
                for r in range(self.offset)]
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
        for row in rows:
            xsheet.addRow([XCell(txt, fmt) for (txt, fmt) in row])

        # Merge areas
        for area in self.areas:
            if area.pos1 == area.pos2:
                continue
            (r1, c1) = cell(area.pos1)
            (r2, c2) = cell(area.pos2)
            if area.by_row:
                for r in range(r1, r2+1):
                    xsheet.mergeCells((r,c1), (r,c2), format=area.format)
            else:
                xsheet.mergeCells((r1,c1), (r2,c2), format=area.format)


    # Add grid area
    def area(self, pos1, pos2, text="", format=None, by_row=False):
        r1, c1 = cell(pos1)
        r2, c2 = cell(pos2)
        x = self.offset
        area = Area((r1+x, c1), (r2+x, c2), text, format, by_row)
        self.areas.append(area)

    # Merge consecutive cells with same data, for specified column starting at given row
    def merge_down(self, start_row, column_to_merge):
        # Extract all areas which are in the spec. column.
        areas_in_column = [
            a for a in self.areas
            if a.pos1[0] >= start_row and a.pos1[1] == col(column_to_merge)
        ]
        for area in areas_in_column:
            self.areas.remove(area)
            
        startRowNrFromArea = lambda area: cell(area.pos1)[0]
        areas_in_column.sort(key=startRowNrFromArea)
        
        for (text, fmt), areas_to_merge in itertools.groupby(areas_in_column, lambda area: (area.text, area.format)):
            areas_to_merge = list(areas_to_merge)
            if len(areas_to_merge) == 1:
                # No merging needed, just add the area
                self.areas.append(areas_to_merge[0])
            else:
                # Merge all areas in this group
                self.areas.append(Area(
                    areas_to_merge[0].pos1,
                    areas_to_merge[-1].pos2,
                    text,
                    fmt
                ))

    # Add data to specified cell
    def add_data(self, pos, text, fmt=None):
        r, c = cell(pos)
        self.data[(r + self.offset, c)] = (text, fmt)

    def update_offset(self, i):
        self.offset += i

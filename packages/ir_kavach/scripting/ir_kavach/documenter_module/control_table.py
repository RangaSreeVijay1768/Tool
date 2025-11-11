# -*- mode: python-mode; python-indent-offset: 2 -*-

import os
import xlsxwriter
import copy

import prover.specification.types as T
import prover.specification.parameters as P
import prover.specification.functions as F

from GeneratorAPI import (
  GetAllInstancesTransitive as GIT,
  GetInstance as GI
)


class CellFormats():
  def __init__(self, workbook):
    self.title=workbook.add_format({
      'text_wrap': True,
      #'bg_color': '#',
      'border': 2,
      'font_size': 18, 'align': 'center', 'valign': 'vcenter', 'bold': True})
    header_args={
      'text_wrap': True,
      'bg_color': '4682B4', 'font_color': "FFFFFF",
      'border': 2,
      'font_size': 13, 'align': 'left', 'valign': 'top', 'bold': True}
    self.header=workbook.add_format(header_args)
    headertop_args = copy.deepcopy(header_args)
    headertop_args['bottom']=0
    self.headertop=workbook.add_format(headertop_args)
    headerbottom_args = copy.deepcopy(header_args)
    headerbottom_args['top']=0
    self.headerbottom=workbook.add_format(headerbottom_args)
    self.normal=workbook.add_format({
      'text_wrap': True, 'border':1,
      'align': 'left', 'valign': 'top', 'bold': False})


class ControlTableExporter():

  def export(self, filename="tables/control_tables.xlsx"):
    """
    Exports control tables for routes and protection in xlsx format.
    """
    if not os.path.exists(os.path.dirname(filename)):
      os.mkdir(os.path.dirname(filename))
    workbook = xlsxwriter.Workbook(filename)
    self.formats = CellFormats(workbook)
    self.populate_route_worksheet(workbook.add_worksheet("Routes"))
    self.populate_protection_worksheet(workbook.add_worksheet("Protection"))
    workbook.close()

    # Ope file
    os.startfile(os.path.abspath(filename))

  def write_row(self, worksheet, row, content, format=None):
    for col, item in enumerate(content):
      worksheet.write_string(row, col, item, format)

  def get(self, pred, *args):
    values = list()
    for v in pred.GetMatches(True, *args):
      values.append(v[-1].Name)
    return ", ".join(sorted(values))

  def populate_route_worksheet(self, worksheet):
    """
    Route table contents:

    Route name, Start signal, End object, Route type,
    Normal points, Reverse points, Crossings,
    Track circuits, Replacement track circuit,
    Conflicting routes.
    """
    print("Generating route control table")
    row = 0
    self.write_row(worksheet, row, [""]*10, self.formats.headertop)
    worksheet.merge_range(0, 4, 0, 5, "Switches", self.formats.headertop)
    row += 1
    self.write_row(worksheet, row, [
      "Route", "Start", "End", "Type",
      "Normal", "Reverse",
      "Crossings", "Track circuits",
      "Replacement track",
      "Conflicting routes"
    ], self.formats.headerbottom)
    worksheet.set_column(6, 6, 12)
    worksheet.set_column(7, 9, 25)
    row += 1
    for rt in sorted(GIT(T.ROUTE), key=lambda x:x.Name):
      self.write_row(worksheet, row, [
        rt.Name,
        self.get(P.start_signal, rt, T.SIGNAL),
        self.get(P.end_object, rt, T.ROUTE_END),
        "Main",
        self.get(P.points_normal, rt, T.POINT),
        self.get(P.points_reverse, rt, T.POINT),
        self.get(P.objects, rt, T.TRACK_CROSSING),
        self.get(P.tracks, rt, T.TRACK_CIRCUIT),
        self.get(F.first_track, rt, T.TRACK_CIRCUIT),
        self.get(F.conflicting_route, rt, T.ROUTE),
      ], self.formats.normal)
      row += 1
    #worksheet.autofit()

  def populate_protection_worksheet(self, worksheet):
    """
    Protection table contents:

    Protected object, Normal points, Reverse points,
    Signals at stop, Obstacle tracks
    """
    print("Generating protection control table")
    row = 0
    self.write_row(worksheet, row, [""]*5, self.formats.headertop)
    worksheet.merge_range(0, 1, 0, 2, "Switches", self.formats.headertop)
    row += 1
    self.write_row(worksheet, row, [
      "Object", "Normal", "Reverse",
      "Signals at stop", "Obstacle tracks"
    ], self.formats.headerbottom)
    worksheet.set_column(2, 4, 25)
    row += 1
    for pa in sorted(GIT(T.PROTECTION_AREA), key=lambda x:x.Name):
      protects_si = self.get(F.protects_signal, pa, T.SIGNAL)
      if protects_si:
        protects_si = "Front " + protects_si
      protects_po_n = self.get(F.protects_po_normal, pa, T.POINT)
      if protects_po_n:
        protects_po_n = "Flank %s N" % protects_po_n
      protects_po_r = self.get(F.protects_po_reverse, pa, T.POINT)
      if protects_po_r:
        protects_po_r = "Flank %s R" % protects_po_r
      self.write_row(worksheet, row, [
        protects_si + protects_po_n + protects_po_r,
        self.get(F.required_normal, pa, T.POINT),
        self.get(F.required_reverse, pa, T.POINT),
        self.get(F.required_at_stop, pa, T.SIGNAL),
        self.get(F.tracks_clear, pa, T.TRACK_CIRCUIT),
      ], self.formats.normal)
      row += 1
    #worksheet.autofit()


ctx = ControlTableExporter()
ctx.export()
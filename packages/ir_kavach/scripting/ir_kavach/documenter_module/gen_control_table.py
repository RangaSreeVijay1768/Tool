# System libs
import os
import re
import itertools
import functools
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

ALLINSTANCES = GeneratorAPI.GetAllInstancesTransitive
# iLock packages
from excel.XSheet import XSheet, XWorkbook, XCell, XCellFormat
import excel.XPalette as XPalette
import xlsxwriter

from .doc import Doc, Area, cell
# Necessary change to adjust Python 2.7 code to 3.4
from functools import cmp_to_key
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
    r_sws1 =[sw for _, sw in P.po_reverse.GetMatches(True, ol1, T.POINT)]
    r_sws2 =[sw for _, sw in P.po_reverse.GetMatches(True, ol2, T.POINT)]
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


def gen_control_table(dir_table):
    filename = "RCT_%s.xlsx" % ProjectAPI.Name.replace(" ", "_")
    full_filename = os.path.join(dir_table, filename)
    workbook = xlsxwriter.Workbook(full_filename)
    formats = Fmt(workbook)
    table = ControlTable()
    table.create_table(workbook, formats)
    workbook.close()

    # Open file
    os.startfile(full_filename)


class Fmt:
    def __init__(self, workbook):
        self.header_ver = workbook.add_format({
            'align': 'center',
            'valign': 'bottom',
            'rotation': 90,
            'font_name': 'Calibri',
            'font_size': 10,
            'bold': False,
            'text_wrap': True,
            'border': 1
        })

        self.header_hor = workbook.add_format({
            'align': 'center',
            'valign': 'vcenter',
            'rotation': 0,
            'font_name': 'Calibri',
            'font_size': 10,
            'bold': False,
            'text_wrap': True,
            'border': 1
        })

        self.normal = workbook.add_format({
            'align': 'left',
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
            'bold': False,
            'border': 1
        })


class ControlTable(Doc):
    def __init__(self):
        Doc.__init__(self, 22)
        self.headers = [("SNo.", 3.0),
                        ("SIGNAL No.", 5.0),
                        ("TO DESTINATION", 12.0),
                        ("SIGNAL BUTTON", 5.0),
                        ("ROUTE BUTTON", 5.0),
                        # Route
                        ("NOR.", 4.0),
                        ("REV.", 4.0),
                        ("TRACK CIRCUIT", 10.0),
                        # Overlap
                        ("NOR.", 4.0),
                        ("REV.", 4.0),
                        ("TRACK CIRCUIT", 10.0),
                        # Isolation Point
                        ("NOR.", 4.0),
                        ("REV.", 4.0),
                        ("APPROACH LOCK BY TRACK CIRCUITS", 10.0),
                        ("BACK LOCK BY TRACK CIRCUITS", 10.0),
                        ("SIGNAL REPLACED BY TRACK CIRCUITS", 5.0),
                        # Overlap release
                        ("OCCUPIED BY TRACK CIRCUITS", 5.0),
                        ("CLEARANCE OF TRACK CIRCUIT", 5.0),
                        ("LOCKS ROUTES", 12.0),
                        ("REMARKS", 14.0),
                        ("CRANK HANDLE", 5.0),
                        ("LC GATE", 5.0)]

        self.cols = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K',
                     'L', 'M', 'N', 'O', 'P', 'Q', 'R', 'S', 'T', 'U', 'V']
        self.routes = []
        for si in ALLINSTANCES(T.SIGNAL):
            for _, rt in F.begins_route.GetMatches(True, si, T.ROUTE):
                self.routes.append((si, rt))
            if F.is_distant_signal.GetValue(si):
                for d_pt, _ in F.start_signal.GetMatches(True, T.DISTANT_PATH, si):
                    #self.routes.append((si, d_pt))
                    pass
        self.routes.sort(key=cmp_to_key(lambda x, y: cmp_rts(x[1], y[1])))
        #self.routes.sort(cmp=lambda x,y: cmp_rts(x[1], y[1]))

    def create_headers(self, formats):
        h = 7
        self.area((0, 'A'), (h, 'A'), self.headers[0][0], formats.header_ver)
        self.area((0, 'B'), (h, 'B'), self.headers[1][0], formats.header_ver)
        self.area((0, 'C'), (h, 'C'), self.headers[2][0], formats.header_ver)
        self.area((0, 'D'), (1, 'E'), "SELECT ROUTE", formats.header_hor)
        self.area((0, 'F'), (1, 'H'), "IN ROUTE", formats.header_hor)
        self.area((2, 'F'), (2, 'G'), "POINT", formats.header_hor)
        self.area((0, 'I'), (1, 'K'), "OVERLAP", formats.header_hor)
        self.area((2, 'I'), (2, 'J'), "POINT", formats.header_hor)
        self.area((0, 'L'), (2, 'M'), "ISOLATION POINT", formats.header_hor)
        self.area((0, 'N'), (h, 'N'), self.headers[13][0], formats.header_ver)
        self.area((0, 'O'), (h, 'O'), self.headers[14][0], formats.header_ver)
        self.area((0, 'P'), (h, 'P'), self.headers[15][0], formats.header_ver)
        self.area((0, 'Q'), (1, 'R'), "OVERLAP RELEASES AFTER 120 SEC BY",
                  formats.header_hor)
        self.area((0, 'S'), (h, 'S'), self.headers[18][0], formats.header_ver)
        self.area((0, 'T'), (h, 'T'), self.headers[19][0], formats.header_hor)
        self.area((0, 'U'), (h, 'U'), self.headers[20][0], formats.header_ver)
        self.area((0, 'V'), (h, 'V'), self.headers[21][0], formats.header_ver)

        for i, (title, _) in enumerate(self.headers):
            if i in [0,1,2,13,14,15,18,19,20,21]:
                continue
            if title in ["NOR.", "REV."]:
                fmt = formats.header_hor
                r = 3
            else:
                r = 2
                fmt = formats.header_ver
            self.area((r, i), (h, i), self.headers[i][0], fmt)

        self.update_offset(h+1)

    def create_table(self, workbook, formats):
        # Headers
        self.create_headers(formats)

        # Data
        self.add_routes(formats)

        # Create Sheet
        sheet = workbook.add_worksheet("Control Table")
        self.set_sheet_options(sheet)
        for i, (_, width) in enumerate(self.headers):
            if width > 0:
                sheet.set_column(i, i, width)

        # Write rows to sheet
        # First transfer data and areas to intermediate grid
        rows = [[("", None) for c in range(self.numcols)]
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

    def add_routes(self, formats):
        self.rt_nr = 0
        for si, rt in self.routes:
            self.add_route(si, rt, formats)

    def add_route(self, si, rt, formats):
        if F.is_distant_signal.GetValue(si):
            self.add_route_ol(si, rt, None, None, formats)
            return
        rbs = [rb for _,rb in P.route_button.GetMatches(True, rt, T.ROUTE_BUTTON)]
        rbs.sort(key=functools.cmp_to_key(lambda x:x.Name))
        # Skip routes without route buttons, they are for overlaps only
        if rbs == []:
            return
        # Add a row for each overlap, with a corresponding route button
        # It is ensured that one main route has one overlap
        ols = [ol for _, ol in F.overlap.GetMatches(True, rt, T.ROUTE)]
        # print("add_route: %s %s %s" % (rt.Name, ols, [a.Name for a in rbs]))

        if len(ols) == 1:
            self.add_route_ol(si, rt, ols[0], rbs[0], formats)
        if len(ols) == 0:
            self.add_route_ol(si, rt, None, rbs[0], formats)

    def remove_extra_chs_char(self, chs_str):
        temp = 0
        for chr in chs_str:
            # checking if character is numeric,
            # saving index
            if chr.isdigit():
                temp = chs_str.index(chr)+1

            # printing result
            #print("Extracted String : " + str(chs_str[0 : temp]))
        return str(chs_str[0 : temp])


    def format_chs(self,chs):
        format_chs_li = []
        for i in chs:
            delimiter = "CH"
            st = ''
            s = []
            s = [delimiter+e for e in i.split(delimiter) if e]
            #print(s)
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
        #print(format_chs_li)
        dup_rem_chs_li = list(dict.fromkeys(format_chs_li))
        #print("Removed duplicates"+str(dup_rem_chs_li))
        return dup_rem_chs_li

    def add_route_ol(self, si, rt, ol, rb, formats):
        # Start with a row of only '-' so we only have to add actual data
        for c in self.cols:
            self.add_data((0, c), "-", formats.normal_cc)

        self.rt_nr += 1
        self.add_data((0, 'A'), "%d." % self.rt_nr, formats.normal)
        self.add_data((0, 'B'), si.Name, formats.normal)
        self.add_data((0, 'C'), "-", formats.normal_cc)
        if F.is_distant_signal.GetValue(si):
            self.update_offset(1)
            return
        self.add_data((0, 'D'), si.Name, formats.normal)
        # Route button
        self.add_data((0, 'E'), rb.Name, formats.normal_cc)
        # Route
        sws = self.get_normal_sws(rt)
        if sws:
            self.add_data((0, 'F'), ". ".join(sws), formats.normal)
        sws = self.get_reverse_sws(rt)
        if sws:
            self.add_data((0, 'G'), ". ".join(sws), formats.normal)
        if F.is_calling_on_signal.GetValue(si):
            tcs = ["%s occupied." % tc.Name for _, tc in F.berth_track.GetMatches(True, si, T.TRACK_CIRCUIT)]
        else:
            tcs = [tc.Name for tc in self.get_track_circuits(rt)]
        if tcs:
            self.add_data((0, 'H'), ". ".join(tcs), formats.normal)
        # Overlap
        if ol is not None:
            sws = self.get_normal_sws(ol)
            sws = [sw for sw in sws
                   if sw not in self.get_normal_sws(rt)]
            if sws:
                self.add_data((0, 'I'), ". ".join(sws), formats.normal)
            sws = self.get_reverse_sws(ol)
            sws = [sw for sw in sws
                   if sw not in self.get_reverse_sws(rt)]
            if sws:
                self.add_data((0, 'J'), ". ".join(sws), formats.normal)
            tcs = [tc.Name for tc in self.get_track_circuits(ol)]
            if tcs:
                self.add_data((0, 'K'), ". ".join(tcs), formats.normal)
        # Isolation point
        sws = self.get_isolation_points_normal(rt, ol)
        if sws:
            self.add_data((0, 'L'), ". ".join(sws), formats.normal)
        sws = self.get_isolation_points_reverse(rt, ol)
        if sws:
            self.add_data((0, 'M'), ". ".join(sws), formats.normal)
        # Approach lock
        if P.is_home_signal.GetValue(si):
            self.add_data((0, 'N'), "DEAD APPROACH", formats.normal_cc)
        elif not (si.Type.IsTransitiveSubtypeOf(T.MAIN_SIGNAL) and
                  P.is_advanced_starter.GetValue(si)):
            tcs = [tc.Name for tc in self.get_approach_tracks(si)]
            if tcs:
                self.add_data((0, 'N'), ". ".join(tcs), formats.normal)
            elif F.is_shunt_signal.GetValue(si):
                self.add_data((0, 'N'), "DEAD APPROACH", formats.normal_cc)
        # Back lock track circuits
        elif not (si.Type.IsTransitiveSubtypeOf(T.MAIN_SIGNAL) and
                  P.is_advanced_starter.GetValue(si)):
            tcs = [tc.Name for tc in self.get_back_lock_track_circuits(rt)]
            if tcs:
                self.add_data((0, 'O'), ". ".join(tcs), formats.normal)

        # Crank Handle
        chs = [ch.Name
              for _, ch in P.objects_in_path.GetMatches(True, rt, T.CRANK_HANDLE)]
        if chs:
            format_chs_li = self.format_chs(chs)
            self.add_data((0, 'U'), ". ".join(format_chs_li), formats.normal)

        # LC gate
        lxs = [lx.Name
              for _, lx in P.objects_in_path.GetMatches(True, rt, T.LEVEL_CROSSING_TRACK)]
        if lxs:
            lxs_format_li = []
            for i in lxs:
                lxs_format_li.append(i.split('-')[0])
            self.add_data((0, 'V'), ". ".join(lxs_format_li), formats.normal)

        # Signal replaced by track circuit
        for _, tc in F.signal_replaced_by_tc.GetMatches(True,
                                                        si, T.TRACK_CIRCUIT):
            self.add_data((0, 'P'), tc.Name, formats.normal)

        # Locks routes
        rts = self.get_locks_routes(rt, ol)
        if rts:
            self.add_data((0, 'S'), ". ".join(rts), formats.normal)

        # Overlap release occupied
        if ol is not None:
            ol_release_occupied = [tc.Name
                              for tc in self.get_overlap_release_occupied(rt)]
            self.add_data((0, 'Q'), ". ".join(ol_release_occupied), formats.normal)

        # Overlap release clear
        if ol is not None:
            ol_release_clear= [tc.Name
                              for tc in self.get_overlap_release_clear(rt)]
            self.add_data((0, 'R'),(ol_release_clear[0]), formats.normal)
        self.update_offset(1)

    def po_name(self, sw):
        if sw.Name[-1] in ["a", "b"]:
            return sw.Name[:-1]
        return sw.Name

    def get_normal_sws(self, rt):
        sws = set()
        for _, sw in F.po_normal_all.GetMatches(True, rt, T.POINT):
            sws.add(self.po_name(sw))
        return sws

    def get_reverse_sws(self, rt):
        sws = set()
        for _, sw in P.po_reverse.GetMatches(True, rt, T.POINT):
            sws.add(self.po_name(sw))
        return sws

    def get_isolation_points_normal(self, rt, ol):
        sws = set()
        for _, sw in F.isolation_point_normal.GetMatches(True, rt, T.POINT):
            if ol is None or (not F.po_normal_all.GetValue(ol, sw) and not F.po_reverse_all.GetValue(ol, sw)):
                sws.add(self.po_name(sw))
        return sws

    def get_isolation_points_reverse(self, rt, ol):
        sws = set()
        for _, sw in F.isolation_point_reverse.GetMatches(True, rt, T.POINT):
            if ol is None or (not F.po_normal_all.GetValue(ol, sw) and not F.po_reverse_all.GetValue(ol, sw)):
                sws.add(self.po_name(sw))
        return sws

    def get_track_circuits(self, rt):
        tcs = []
        tp = T.TRACK_CIRCUIT
        for _, tc in F.first_track.GetMatches(True, rt, tp):
            tcs.append(tc)
            break
        if tcs:
            while not F.last_track.GetValue(rt, tc):
                for _, _, tc in P.follows_tc_tc.GetMatches(True, rt, tc, tp):
                    if F.tracks_checked_in_route.GetValue(rt, tc):
                        tcs.append(tc)
        return tcs

    def get_approach_tracks(self, si):
        pt = None
        if F.is_shunt_signal.GetValue(si):
            pts = [pt for _, pt in F.approach_path.GetMatches(True, si, T.APPROACH_PATH_SHUNT)]
        else:
            pts = [pt for _, pt in F.approach_path.GetMatches(True, si, T.APPROACH_PATH)]
        if pts != []:
            pt = pts[0]
        def tc_cmp(tc1, tc2):
            if P.follows_tc_tc_transitive.GetValue(pt, tc1, tc2):
                return -1
            if P.follows_tc_tc_transitive.GetValue(pt, tc2, tc1):
                return 1
            return 0
        tcs = [tc for _, tc
               in F.approach_tracks.GetMatches(True, si, T.TRACK_CIRCUIT)]
        if pt is not None:
            tcs.sort(key=functools.cmp_to_key(tc_cmp))
        return tcs

    def get_back_lock_track_circuits(self, rt):
        tcs = self.get_track_circuits(rt)
        return [tc for tc in tcs
                if F.back_lock_track_circuits.GetValue(rt, tc)]

    def get_overlap_release_occupied(self, rt):
        def tc_cmp(tc1, tc2):
            if P.follows_tc_tc_transitive.GetValue(rt, tc1, tc2):
                return -1
            if P.follows_tc_tc_transitive.GetValue(rt, tc2, tc1):
                return 1
            return 0

        tcs = [tc for _, tc in F.ol_release_occupied_track.GetMatches(True, rt, T.TRACK_CIRCUIT)]
        tcs.sort(key=functools.cmp_to_key(tc_cmp))
        return tcs

    def get_overlap_release_clear(self, rt):
        tcs = [tc for _, tc in F.ol_release_clearance_track.GetMatches(True, rt, T.TRACK_CIRCUIT)]
        return tcs

    # TODO: Check this one, looks strange...
    def get_rt_ol_name(self, rt, ol):
        rbs = [rb for _, rb in P.route_button.GetMatches(
            True, rt, T.ROUTE_BUTTON)]
        rbs.sort(key=functools.cmp_to_key(lambda x:x.Name))
        assert rbs != [], rt.Name + " "  + ol.Name
        for _, si in F.start_signal.GetMatches(True, rt, T.SIGNAL):
            break
        if ol==rt:
            return "%s-%s" % (si.Name, rbs[0].Name)
        ols = [ol1 for _, ol1 in F.overlap.GetMatches(True, rt, T.ROUTE)]
        ols.sort(key=functools.cmp_to_key(cmp_ols))
        obs = [rb for _, rb in P.route_button.GetMatches(
            True, ol, T.ROUTE_BUTTON)]
        if obs == []:
            return "%s-%s" % (si.Name, rbs[0])
        return "%s-%s-%s" % (si.Name, rbs[0], obs[0])

    def get_locks_routes(self, rt, ol):
        if ol is None:
            rts = [(rt1, ol1) for _, rt1, _, ol1 in F.locks_routes.GetMatches(True, rt, T.ROUTE, rt, T.ROUTE)]
        else:
            rts = [(rt1, ol1) for _, rt1, _, ol1 in F.locks_routes.GetMatches(True, rt, T.ROUTE, ol, T.ROUTE)]
        rts.sort(key=functools.cmp_to_key(lambda x,y:cmp_rts(x[0], y[0])))
        return [self.get_rt_ol_name(rt1, ol1) for rt1, ol1 in rts]

    def set_sheet_options(self, sheet):
        # xsheet.setPaperSizeCode(9)
        sheet.set_landscape()
        sheet.set_print_scale(51)
        # xsheet.setPagePreview(True)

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
    gen_control_table(dir_table)

main()

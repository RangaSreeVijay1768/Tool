import os
import xlrd
import sys
import UtilityAPI
import ProjectAPI
from iLock_Geography.geo_algorithms import ObjectIter
from ..lcf.geotypes import (
    RY_MAIN_SIGNAL_TYPES
)
from PredefinedAttributes import (
    ATTRIBUTE_X,
    ATTRIBUTE_DIRECTION_LEG)
from collections import OrderedDict
from . import_survey_data import normalize_name

CONFIG_DIR = "config"
DIFF_THRESHOLD = 500  # = 5 meters


def signal_side(railyard, signal):
    """
    Determine if the signal is on the UP or DOWN side of the station.
    Returns "UP" or "DOWN".
    """
    up_is_left = False
    for obj in railyard.AuxiliaryObjects:
        if (obj.Subtype == "g_direction" and
            "UP" in obj.Name.upper() and
            obj["Positive"] == "False"):
            up_is_left = True
            break

    vdu_panel = next((obj for obj in railyard.AuxiliaryObjects
                      if obj.Subtype == 'g_vdu_panel'), None)
    if vdu_panel is None:
        UtilityAPI.LogError("No VDU panel found in railyard.")
        return None

    center_x = int(vdu_panel[ATTRIBUTE_X])
    sig_node = railyard.RailyardObjectToNodes(signal)[0]

    if up_is_left:
        return "UP" if sig_node.X < center_x else "DOWN"
    else:
        return "UP" if sig_node.X > center_x else "DOWN"


def is_exit_signal(railyard, signal):
    """
    Determine if the given boundary signal is an exit signal.
    Returns True if exit signal, False otherwise.
    """
    vdu_panel = next((obj for obj in railyard.AuxiliaryObjects
                      if obj.Subtype == 'g_vdu_panel'), None)

    center_x = int(vdu_panel[ATTRIBUTE_X])
    sig_node = railyard.RailyardObjectToNodes(signal)[0]
    if (signal[ATTRIBUTE_DIRECTION_LEG] == "0" and sig_node.X < center_x or
        signal[ATTRIBUTE_DIRECTION_LEG] == "1" and sig_node.X > center_x):
        return True


def get_neighboring_station_id(railyard, sname_to_id, signal):
    """
    Determine neighboring station ID based on the side left or right
    of the railyard.
    """
    side = signal_side(railyard, signal)

    if side == "UP":
        return list(sname_to_id.values())[0]
    elif side == "DOWN":
        return list(sname_to_id.values())[2]
    else:
        UtilityAPI.LogError(f"Unexpected signal side: {side}")
        return None

def get_signal(railyard, line_name, signal_name):
    for line in railyard.Paths:
        if line.Subtype == "g_line" or line.Name == line_name:
            for obj in ObjectIter(line):
                if obj.Subtype in RY_MAIN_SIGNAL_TYPES and obj.Name == signal_name:
                    return obj
    UtilityAPI.LogError(f"Could not find signal {signal_name} in line {line_name}.")
    return None

def read_signal_info(railyard):
    for filename in os.listdir(CONFIG_DIR):
        if "Station_Info" in filename and filename.endswith(".xlsx"):
            file = os.path.join(CONFIG_DIR, filename)
            break
    else:
        UtilityAPI.LogError("Could not find Station_Info*.xlsx.")
        return OrderedDict()

    sheet = xlrd.open_workbook(file).sheet_by_index(0)
    sname_to_id = OrderedDict()  # station name -> id

    for row in range(1, sheet.nrows):
        station_name = sheet.cell_value(row, 1)
        if station_name:
            station_name = normalize_name(station_name)
            station_id = round(sheet.cell_value(row, 0))
            if station_name not in sname_to_id:
                sname_to_id[station_name] = station_id

    return sname_to_id


def get_boundary_signals(railyard):
    station_boundary_signals = []
    for node in railyard.Graph.Nodes:
        # Check if node has station boundary
        station_boundary_obj = None
        for obj in node.Objects:
            if obj.Subtype == "g_station_boundary":
                station_boundary_obj = obj
                break
        
        if station_boundary_obj:
            # Look for main signals on the same node
            has_signal = False
            for obj in node.Objects:
                if obj.Subtype in RY_MAIN_SIGNAL_TYPES:
                    station_boundary_signals.append(obj)
                    has_signal = True
            
            if not has_signal:
                UtilityAPI.LogError(
                    f"No main signal found for boundary station signal marker '{station_boundary_obj.Name}' "
                    f"at node {node.Name}.")
    
    return station_boundary_signals


def compute_boundary_differences(railyard, current_positions,
                                 sname_to_id):
    """
    Compute absolute location differences (in cm) for boundary signals
    between the current station and its neighboring stations.
    """
    neighbor_files = []
    station_name = normalize_name(ProjectAPI.Name)
    station_ids = [str(sid) for sid in sname_to_id.values()]

    # get_boundary_signals() now returns a flat list of signal names
    station_boundary_signals = get_boundary_signals(railyard)
    signal_neighbor_ids = {}
    for sig in station_boundary_signals:
        neighbor_id = get_neighboring_station_id(railyard, sname_to_id, sig)
        if neighbor_id:
            signal_neighbor_ids[sig] = str(neighbor_id)

    # Collect neighbor station files (skip current)
    for filename in os.listdir(CONFIG_DIR):
        if str(sname_to_id[station_name]) in filename:
            continue
        elif any(sid in filename for sid in station_ids):
            neighbor_files.append(os.path.join(CONFIG_DIR, filename))

    boundary_signal_positions = station_boundary_signals[:]
    results = {sig: {"other": None} for sig in station_boundary_signals}

    # Read location data from neighbor stations
    for boundary_signal in boundary_signal_positions:
        neighbor_id = signal_neighbor_ids.get(boundary_signal)
        if not neighbor_id:
            continue
        for neighbor_file in neighbor_files:
            if str(neighbor_id) not in neighbor_file:
                continue
            sheet = xlrd.open_workbook(neighbor_file).sheet_by_index(0)
            for row_idx in range(sheet.nrows - 1):
                for col_idx in range(sheet.ncols):
                    cell_val = str(sheet.cell_value(row_idx, col_idx)).strip()
                    if cell_val == boundary_signal.Name:
                        try:
                            abs_val = round(
                                float(sheet.cell_value(row_idx + 1, col_idx)) *
                                100)
                            results[boundary_signal]["other"] = abs_val
                            UtilityAPI.LogNote(
                                f"Found neighboring position for signal "
                                f"{boundary_signal.Name}: {abs_val} cm, in "
                                f"file {neighbor_file}")
                        except (ValueError, TypeError):
                            continue
                        # stop early if all found
                        if all(v["other"] is not None for v in results.values()):
                            break
                if all(v["other"] is not None for v in results.values()):
                    break

    for sig, vals in results.items():
        abs_cur = current_positions.get(sig.Name)
        abs_other = vals["other"]
        if abs_cur is None:
            UtilityAPI.LogNote(
                f"Missing current position data for signal: {sig.Name}")
            continue
        if abs_other is None:
            UtilityAPI.LogNote(
                f"Missing neighbor distance data for signal: {sig.Name}")
            continue

        diff = abs(abs_cur - abs_other)
        if diff > DIFF_THRESHOLD:
              if is_exit_signal(railyard, sig):
                sig["distance_difference"] = str(diff)
                sig["neighboring_position"] = str(abs_other)

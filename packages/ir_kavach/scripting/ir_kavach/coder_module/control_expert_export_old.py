#! /usr/bin/env python

from __future__ import absolute_import
from __future__ import print_function

import os
import shutil

import ProjectAPI

from control_expert import (
    build_xpg_from_zef,
    build_xef)
from control_expert.utils.utils_misc import merge_lists
from lcf_utils.parse import try_parse_rjson

# from .opcua_tools import (
#     get_opcua_ios,
#     get_mqtt_opcua_pairs,
#     mqtt_out_name_map,
#     mqtt_in_name_map,
#     export_mqtt_opcua_bridge_mapping,
# )

from ..common import (
    get_main_program,
)


def load_program_vars_from_rjson(file_path: str):
    rjson_variables = try_parse_rjson(file_path)
    inputs = sorted(
        set(
            merge_lists(
                [
                    [input[0] for input in io["inbound"]]
                    for io in rjson_variables["io"]
                    if "inbound" in io
                ]
            )
        )
    )

    outputs = sorted(
        set(
            merge_lists(
                [
                    [output[0] for output in io["outbound"]]
                    for io in rjson_variables["io"]
                    if "outbound" in io
                ]
            )
        )
    )

    return {"inputs": inputs, "outputs": outputs}


def control_expert_name_fun(var):
    name = var.Name
    if name[0].isdigit():
        name = "v" + name
    name = name.replace("-", "_")
    return name


def main():
    prog = get_main_program()
    if prog is None:
        return

    output_folder = os.path.join(
        ProjectAPI.Location, "control_expert")
    if not os.path.exists(output_folder):
        os.mkdir(output_folder)
    output_file_path = os.path.join(output_folder, "output.XPG")
    output_doc_path = os.path.join(output_folder, "doc.html")

    # Find set of physical i/os
    physical_inputs = list() # No physical i/os here
    physical_outputs = list() # No physical i/os here
    ins = 0
    outs = 0

    # Template ZEF project
    template = "innotrans"
    #template = "small"
    zef_file_path = os.path.join(
        ProjectAPI.PackageLocation(ProjectAPI.TopPackage),
        "control_expert",
        template + ".ZEF",
    )

    # Build XPG logic file
    # build_xpg_from_zef(
    #     prog,
    #     physical_inputs,
    #     physical_outputs,
    #     zef_file_path,
    #     output_file_path,
    #     output_doc_path,
    #     use_test_vars=False,
    #     task="SAFE",
    # )
    shutil.copy(zef_file_path, output_folder)
    output_file_path = os.path.join(output_folder, "output.XEF")
    build_xef(
        prog,
        physical_inputs,
        physical_outputs,
        plc_pn="BMEP582040S",
        input_module_pn=None,
        output_module_pn=None,
        output_file_path=output_file_path,
        output_doc_path=output_doc_path,
        use_test_vars=False,
        task="SAFE",
    )

    # Get mqtt-opcua pairs
    # opc_inputs, opc_outputs = get_opcua_ios(prog, also_vital=True)
    # mqtt_opc_in, mqtt_opc_out = get_mqtt_opcua_pairs(
    #     opc_inputs,
    #     opc_outputs,
    #     mqtt_out_name_map,
    #     mqtt_in_name_map,
    #     control_expert_name_fun)
    # mapping_file = os.path.join(output_folder, "opcua_mapping.m580.csv")
    # print("\nGenerating configuration for the OPCUA MQTT bridge")
    # export_mqtt_opcua_bridge_mapping(
    #     mapping_file, mqtt_opc_in, mqtt_opc_out,
    #     input_namespace_prefix="2:DA/2:M580",
    #     output_namespace_prefix="2:DA/2:M580")

    os.startfile(output_folder)

    print("")
    print("The project logic has been exported to file in XPG format but")
    print("needs to be imported into a Control Expert project using the")
    print("tool Control Expert Classic.")
    print("  - Open the template ZEF file")
    print("  - Right-click on the 'Programs' icon in the tree and choose")
    print("    'Import' and select the generated XPG file")

main()
# {copyright_header}

"""
Setup script for code_export.py
"""


import ir_kavach.code_lib as code_lib
import ParametersSpecAPI as psAPI


def set_code_export_params():
    # The Structured text exporter has its own setup script
    if code_lib.is_structured_text():
        import iLock_structured_text.st_export_setup as setup
        setup.setup_parameters(
            path_default="st_code_generated")
        return

    # Other exporters have their parameters defined by this script...
    pars = psAPI.Parameters
    # Standard settings
    std = [
        psAPI.NewScriptParameter(
            "DumpCPath",
            psAPI.Directory,
            "Export C code to",
            "c_code_generated"),
        psAPI.NewBoolScriptParameter(
            "GenerateInputs",
            "Generate HMI and Wayside inputs",
            False),
        psAPI.NewBoolScriptParameter(
            "CreateWayside",
            "Create the wayside project",
            False),
    ]
    if code_lib.is_c():
        # For C code generation there is also a simulator option
        std.insert(1,
                   psAPI.NewBoolScriptParameter(
                       "DumpSimulator",
                       "Dump simulation environment",
                       False))
    # Add parameters to GUI
    for par in std:
        par.MaybeGroup = "Settings"
        pars.Add(par)

    # The above parameters are for the C code export
    if code_lib.is_c():
        return

    # Modify the default parameters (from above) for the other output formats
    path_param = None
    for tmp in psAPI.Parameters:
        if tmp.Name == "DumpCPath":
            path_param = tmp
    if path_param is None:
        return

    val = path_param.DefaultValue
    label = path_param.Label
    if code_lib.is_microlok():
        val = val.replace("c_code", "mlok_code")
        label = "Export Microlok II code to"
    elif code_lib.is_ivpi():
        val = val.replace("c_code", "ivpi_code")
        label = "Export iVPI code to"
    elif code_lib.is_westrace():
        val = val.replace("c_code", "wr2_code")
        label = "Export Westrace Mk II code to"
    path_param.DefaultValue = val
    path_param.Label = label


set_code_export_params()
# {copyright_header}

"""
Prover iLock Coder top level script
"""

from __future__ import print_function

import os
import sys
import shutil

import CodeAPI
import ProjectAPI
import ir_kavach.code_lib as code_lib


from prover.types import code_types
from prover.utils.compatibility import typecast
from Prover.iLock.Scripting.Model.Code import (
    ExpressionType as ExpressionType,
    PiOperation as PiOperation,
    PiVariable as PiVariable)


FOLDER_IL = "/il"
FOLDER_INCLUDE = "/include"
FOLDER_SIM = "/sim"
FOLDER_SRC = "/src"
FOLDER_TEST = "/test"
###############
FOLDER_INCLUDE_IL = FOLDER_INCLUDE + "/il"
FOLDER_INCLUDE_SIM = FOLDER_INCLUDE + "/sim"

FOLDER_SRC_IL = FOLDER_SRC + "/il"
FOLDER_SRC_SIM = FOLDER_SRC + "/sim"

FOLDER_TEST_IL = FOLDER_TEST + "/il"
FOLDER_TEST_SIM = FOLDER_TEST + "/sim"
###############
FOLDER_LEVEL_1 = [FOLDER_IL,
                  FOLDER_INCLUDE,
                  FOLDER_SIM,
                  FOLDER_SRC,
                  FOLDER_TEST]

FOLDER_LEVEL_2 = [FOLDER_INCLUDE_IL,
                  FOLDER_INCLUDE_SIM,
                  FOLDER_SRC_IL,
                  FOLDER_SRC_SIM,
                  FOLDER_TEST_IL,
                  FOLDER_TEST_SIM]

def _operands(expr):
    return list(typecast(expr, PiOperation).Operands)

def _mlok_get_expr(piExpr):
    from iLock_Microlok.data.expr import (lit, op, op_types, unop)

    if piExpr.IsType(ExpressionType.Constant_True):
        return lit(True)
    if piExpr.IsType(ExpressionType.Constant_False):
        return lit(False)
    if piExpr.IsType(ExpressionType.Variable):
        return lit(typecast(piExpr, PiVariable).Name)
    if piExpr.IsType(ExpressionType.Operation_And):
        return op(op_types.AND, *map(_mlok_get_expr, _operands(piExpr)))
    if piExpr.IsType(ExpressionType.Operation_Or):
        return op(op_types.OR, *map(_mlok_get_expr, _operands(piExpr)))
    if piExpr.IsType(ExpressionType.Operation_Not):
        return unop(op_types.NOT, *map(_mlok_get_expr, _operands(piExpr)))
    assert False, "Uknown expression %s." % str(piExpr)


def _mlok_add_equations(pi_prog, mlok_prog):
    from iLock_Microlok.data.program import logicAssignment

    # Outputs shall not be declared as boolean bits too
    outputs = set()
    for outp in pi_prog.Outputs:
        outputs.add(outp.Variable.Name)

    # Equations -> logicAssignments & booleanBits
    prev_eq_group = None
    for eq in pi_prog.Equations:
        mlok_prog.logic.append(
            logicAssignment(expr=_mlok_get_expr(eq.Expression),
                            identifierList=[eq.Variable.Name]))
        if eq.Variable.Name not in outputs:
            mlok_prog.booleanBits.append(eq.Variable.Name)


def _export_mlok(program, path):
    from iLock_Microlok.code_export.program_printer import ProgramPrinter
    from iLock_Microlok.data.program import Program
    from iLock_Microlok.data.enums import program_type
    mlok_prog = Program(name=program.Name,
                        program_type=program_type.MICROLOK_II)
    _mlok_add_equations(program, mlok_prog)
    mlok_printer = ProgramPrinter()
    mlok_file_path = os.path.join(path, program.Name + "ml2")
    mlok_printer.run(mlok_prog, mlok_file_path)


def _export_westrace(program, path):
    import iLock_Westrace_Generator.genladder as genladder
    from iLock_Westrace_Generator.config import ConfigParameters
    conf_pars = ConfigParameters()
    conf_pars.CODE_DIR_NAME = path
    genladder.main(conf_pars=conf_pars)


def _export_structured_text():
    import iLock_structured_text.st_export as st_export
    from iLock_structured_text.common import DIALECT_SILworX
    st_export.export_using_gui_parameters(dialect=DIALECT_SILworX)


def _export_ivpi(program, path):
    from iLock_iVPI_generator import (ivpi_gen, ivpi_link)
    link = ivpi_link.IVPILink("VSOE", [], [], 0, other_end_name="EXT")
    for inp in program.Inputs:
        link.add_input(inp.Variable.Name)
    for outp in program.Outputs:
        link.add_output(outp.Variable.Name)
    vp = ivpi_gen.Prog(program, [link], "", "", "", {})
    package_folder = ProjectAPI.PackageLocation(ProjectAPI.TopPackage)
    conf_folder = os.path.join(package_folder,
                               "config")
    aux_conf_file = os.path.join(conf_folder,
                                 "ivpi_code_export_aux.csv")
    linksblocks_conf_file = os.path.join(conf_folder,
                                         "ivpi_code_export_linksblocks.csv")
    ivpi_gen.export_ivpi_vital(vp,
                               None,
                               path,
                               aux_conf_file=aux_conf_file,
                               linksblocks_conf_file=linksblocks_conf_file)


def _export_c(program, path, dump_sim, generate_ins, create_ws, c_code_path):
    if os.path.exists(path):
        print("Path exists, deleting first...", file=sys.stderr)
        shutil.rmtree(path, ignore_errors=True)
    # shutil.copytree(c_code_path, path)

    # construct folder structure for generated c code files
    for folder1 in FOLDER_LEVEL_1:
        os.makedirs(c_code_path + folder1)

    for folder2 in FOLDER_LEVEL_2:
        os.makedirs(c_code_path + folder2)

    from iLock_C_Generator.main import main as c_main
    if dump_sim:
        c_main(program,
               path,
               CodeAPI.TestProgram,
               remove_unused=False)
    else:
        c_main(program, path, remove_unused=False)
    # generate inputs for the HMI and wayside clients
    if generate_ins:
        from ir_kavach.coder_module.gen_inputs import main as gen_inputs
        varmap_path = os.path.join(path, "il", 'var_map.txt')
        gen_inputs(varmap_path, program.Name)
    # genrate a wayside project
    if create_ws:
        top_package = ProjectAPI.TopPackage
        location = ProjectAPI.Location
        name = ProjectAPI.Name
        isy = os.path.join(location, name + ".isy")
        ws_isy = os.path.join(location, name + "_wayside.isy")
        if not os.path.exists(ws_isy):
            with open(isy) as infile, open(ws_isy, 'w') as outfile:
                for line in infile:
                    if line.startswith("PackageName"):
                        outfile.write(line.replace(
                            top_package, '{}_wayside'.format(top_package)))
                    else:
                        outfile.write(line)


def export_code():
    # The Structured text exporter has its own setup script
    if code_lib.is_structured_text():
        _export_structured_text()
        return

    progs = list(CodeAPI.Programs)
    program = progs[0]

    try:
        import ParametersAPI
        dump_path = ParametersAPI.Get("DumpCPath")
        dump_sim = ParametersAPI.Get("DumpSimulator")
        generate_inputs = ParametersAPI.Get("GenerateInputs")
        create_ws = ParametersAPI.Get("CreateWayside")
        open_folder = True
    # This exception is entered when this script is imported by batch.py
    except Exception:
        print("No dump path or boilerplate path found, using cwd/code.", file=sys.stderr)
        if code_lib.is_c():
            dump_path = "./c_code_generated"
        else:
            dump_path = "./code_generated"
        open_folder = False
        dump_sim = True
        generate_inputs = True
        create_ws = True

    # c_code_path = "../../tools/internal_tools/c_code/"
    c_code_path = dump_path

    real_path = os.path.realpath(dump_path)
    if not os.path.exists(real_path):
        os.mkdir(real_path)

    if code_lib.is_microlok():
        _export_mlok(program, real_path)
    elif code_lib.is_ivpi():
        _export_ivpi(program, real_path)
    elif code_lib.is_westrace():
        _export_westrace(program, real_path)
    else:
        _export_c(program, real_path, dump_sim, generate_inputs, create_ws,
                  c_code_path)

    if open_folder:
        os.startfile(real_path)

export_code()
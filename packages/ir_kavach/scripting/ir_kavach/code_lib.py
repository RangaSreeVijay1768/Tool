# {copyright_header}

"""
Library for code generation
"""

import GeneratorAPI
import UtilityAPI

import prover.specification.types as T


def _target_platform():
    # for loc in GeneratorAPI.GetAllInstancesTransitive(T.LOCATION_OBJECT):
    #     return loc.GetAttribute("code_generation_target")
    # UtilityAPI.LogWarning("Could not determine code generation target "
    #                       "platform as there are no location objects.")
    return "C"


def is_microlok():
    return _target_platform() == "MicrolokII"


def is_ivpi():
    return _target_platform() == "iVPI"


def is_westrace():
    return _target_platform() == "WestraceMkII"


def is_c():
    return _target_platform() == "C"


def is_structured_text():
    return _target_platform() == "Structured text"
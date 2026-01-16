"""Manage tasks related to the build environment"""

# pylint: disable=invalid-name,broad-except
import sys
import os.path as op
from collections import namedtuple
from typing import Dict

from scripts import utils

RequiredTool = namedtuple("RequiredTool", ["name", "get", "step"])


REQUIRED_TOOLS = [
    RequiredTool(name="dotnet", get="", step="build"),
    RequiredTool(name="msbuild", get="", step="build"),
    RequiredTool(name="go", get="", step="build"),
    RequiredTool(name="gcc", get="", step="build"),
    RequiredTool(
        name="iscc", get=r"C:\Program Files (x86)\Inno Setup 6", step="release"
    ),
    RequiredTool(name="certutil", get="", step="release"),
    RequiredTool(
        name="signtool",
        get=r"C:\Program Files (x86)\Windows Kits\10\bin\10.0.17763.0\x86",
        step="release",
    ),
    RequiredTool(name="nuget", get="", step="release"),
    RequiredTool(name="choco", get="", step="release"),
]


def install(_: Dict[str, str]):
    """Prepare build environment"""
    print("Preparing build environment")
    raise NotImplementedError()


def check(_: Dict[str, str]):
    """Check build environment"""
    all_pass = True
    # check required tools
    for rtool in REQUIRED_TOOLS:
        # Prefer explicit install path when provided, but fall back to PATH lookup
        explicit = op.join(rtool.get, rtool.name) if rtool.get else rtool.name
        has_tool = utils.where(explicit) or (rtool.get and utils.where(rtool.name))
        if has_tool:
            print(utils.colorize(f"[ <grn>PASS</grn> ]\t{rtool.name} is ready"))
        else:
            all_pass = False
            print(
                utils.colorize(
                    f"[ <red>FAIL</red> ]\t{rtool.name} is "
                    f"required for {rtool.step} step. "
                    f"see --help"
                )
            )

    if not all_pass:
        sys.exit(1)

    return all_pass


def get_tool(tool_name: str):
    """Get full path or command name of a required build tool

    Returns an explicit path if the expected install location exists,
    otherwise returns the bare tool name to rely on PATH resolution.
    """
    for rtool in REQUIRED_TOOLS:
        if rtool.name == tool_name:
            # if a fixed location is provided and exists, use it
            if rtool.get:
                explicit = op.join(rtool.get, rtool.name)
                if utils.where(explicit):
                    return explicit
            # otherwise rely on PATH
            if utils.where(rtool.name):
                return rtool.name
            raise RuntimeError(
                f"Required tool '{tool_name}' not found. Install it and/or add it to PATH."
            )

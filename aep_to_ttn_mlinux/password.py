##############################################################################
#
# Name: password.py
#
# Function:
#       Find the AEP administrator password without putting it on the
#       command line, where shell history and ps would show it.
#
# Copyright notice and license:
#       See LICENSE.md
#
# Author:
#       Terry Moore
#
##############################################################################

#### imports ####
import getpass
import os
import pathlib
import sys

ENV_VAR = "AEP_PASSWORD"

class Error(Exception):
    """ raised for a password file that others can read """
    pass

def default_env_file(environ=os.environ) -> pathlib.Path:
    """~/.config/aep_to_ttn_mlinux/env, or under $XDG_CONFIG_HOME if set."""
    base = environ.get("XDG_CONFIG_HOME") or str(pathlib.Path.home() / ".config")
    return pathlib.Path(base) / "aep_to_ttn_mlinux" / "env"

def read_env_file(path: pathlib.Path) -> dict[str, str]:
    """Read KEY=VALUE lines from a .env file.

    Blank lines and lines starting with # are skipped; an optional
    leading "export " is allowed, and one pair of matching quotes around
    the value is removed. A missing file gives an empty dict; a file
    that group or others can access raises Error.
    """
    result: dict[str, str] = {}
    try:
        mode = path.stat().st_mode
    except FileNotFoundError:
        return result
    if mode & 0o077:
        raise Error(f"{path} can be read by others; run: chmod 600 {path}")
    text = path.read_text()
    for line in text.splitlines():
        line = line.strip()
        if line == "" or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export "):].lstrip()
        key, sep, value = line.partition("=")
        if sep == "":
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
            value = value[1:-1]
        result[key.strip()] = value
    return result

def find_password(given: str | None, env_file: pathlib.Path,
                  environ=os.environ, stdin=sys.stdin, prompt=getpass.getpass) -> str | None:
    """Return the password from the first place that has one.

    In order: the command line (given), the AEP_PASSWORD environment
    variable, AEP_PASSWORD in env_file, and a prompt (no echo) if stdin
    is a terminal. None if there is none.
    """
    if given:
        return given
    if environ.get(ENV_VAR):
        return environ[ENV_VAR]
    value = read_env_file(env_file).get(ENV_VAR)
    if value:
        return value
    if stdin.isatty():
        value = prompt("AEP password: ")
        return value or None
    return None

### end of file ###

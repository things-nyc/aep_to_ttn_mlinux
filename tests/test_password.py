##############################################################################
#
# Name: test_password.py
#
# Function:
#       Tests for password.py.
#
# Copyright notice and license:
#       See LICENSE.md
#
# Author:
#       Terry Moore
#
##############################################################################

import io
import pathlib

import pytest

from aep_to_ttn_mlinux.password import Error, default_env_file, find_password, read_env_file

class Tty(io.StringIO):
    def isatty(self):
        return True

def no_prompt(_):
    raise AssertionError("prompted")

def test_read_env_file(tmp_path: pathlib.Path):
    f = tmp_path / ".env"
    f.write_text('# comment\n\nexport AEP_PASSWORD="a=b c"\nOTHER=x\nnot a pair\n')
    f.chmod(0o600)
    assert read_env_file(f) == {"AEP_PASSWORD": "a=b c", "OTHER": "x"}
    assert read_env_file(tmp_path / "missing") == {}

def test_order(tmp_path: pathlib.Path):
    f = tmp_path / ".env"
    f.write_text("AEP_PASSWORD=from-file\n")
    f.chmod(0o600)
    env = {"AEP_PASSWORD": "from-env"}
    tty = Tty()
    assert find_password("given", f, env, tty, no_prompt) == "given"
    assert find_password(None, f, env, tty, no_prompt) == "from-env"
    assert find_password(None, f, {}, tty, no_prompt) == "from-file"
    assert find_password(None, tmp_path / "none", {}, tty, lambda _: "typed") == "typed"

def test_no_terminal(tmp_path: pathlib.Path):
    assert find_password(None, tmp_path / "none", {}, io.StringIO(), no_prompt) is None

def test_readable_by_others(tmp_path: pathlib.Path):
    f = tmp_path / "env"
    f.write_text("AEP_PASSWORD=x\n")
    f.chmod(0o644)
    with pytest.raises(Error):
        read_env_file(f)

def test_default_env_file(tmp_path: pathlib.Path):
    assert default_env_file({"XDG_CONFIG_HOME": str(tmp_path)}) == tmp_path / "aep_to_ttn_mlinux" / "env"
    assert default_env_file({}) == pathlib.Path.home() / ".config" / "aep_to_ttn_mlinux" / "env"

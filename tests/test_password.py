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

from aep_to_ttn_mlinux.password import find_password, read_env_file

class Tty(io.StringIO):
    def isatty(self):
        return True

def no_prompt(_):
    raise AssertionError("prompted")

def test_read_env_file(tmp_path: pathlib.Path):
    f = tmp_path / ".env"
    f.write_text('# comment\n\nexport AEP_PASSWORD="a=b c"\nOTHER=x\nnot a pair\n')
    assert read_env_file(f) == {"AEP_PASSWORD": "a=b c", "OTHER": "x"}
    assert read_env_file(tmp_path / "missing") == {}

def test_order(tmp_path: pathlib.Path):
    f = tmp_path / ".env"
    f.write_text("AEP_PASSWORD=from-file\n")
    env = {"AEP_PASSWORD": "from-env"}
    tty = Tty()
    assert find_password("given", f, env, tty, no_prompt) == "given"
    assert find_password(None, f, env, tty, no_prompt) == "from-env"
    assert find_password(None, f, {}, tty, no_prompt) == "from-file"
    assert find_password(None, tmp_path / "none", {}, tty, lambda _: "typed") == "typed"

def test_no_terminal(tmp_path: pathlib.Path):
    assert find_password(None, tmp_path / "none", {}, io.StringIO(), no_prompt) is None

"""Runs skillxp.py with another demo folder's builds and data, in another review folder.

usage: skillxp_from.py <assembled demo folder> <review folder> unity|assemble|run|check [extra uzdoom args...]
(Sets SKILLXP_FROM, SKILLXP_REVIEW and SKILLXP_UZARGS, see skillxp.py.)
"""
import os
import runpy
import sys
from pathlib import Path

os.environ["SKILLXP_FROM"], os.environ["SKILLXP_REVIEW"] = sys.argv[1], sys.argv[2]
os.environ["SKILLXP_UZARGS"] = " ".join(sys.argv[4:])
sys.argv = [str(Path(__file__).with_name("skillxp.py")), sys.argv[3]]
runpy.run_path(sys.argv[0], run_name="__main__")

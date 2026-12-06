"""Runs look_label.py's paired `run` against the review\\look-registry folder with -ddlooktest <actors> added, so the
engine logs the look work per tic. usage: scale_run.py <run name> <actors> [--stock-mods]
The review folder holds an already staged build (a copy of an earlier review folder) with this checkout's uzdoom.exe."""
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
name, actors = sys.argv[1], sys.argv[2]
source = (here / "look_label.py").read_text()
source = source.replace("review\\look-label", "review\\look-registry")
source = source.replace('uz = SIZE + ["-ddqa"', 'uz = SIZE + ["-ddlooktest", "' + actors + '", "-ddqa"')
source = source.split("\nap = argparse.ArgumentParser()")[0]
stock = "--stock-mods" in sys.argv
sys.argv = ["look_label.py"]
ns = {"__file__": str(here / "look_label.py"), "__name__": "look_label_scaled"}
exec(compile(source, str(here / "look_label.py"), "exec"), ns)
ns["run"](name, stock)

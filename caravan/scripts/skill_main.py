"""Run a data-analytics-skills script's main() with the given CLI args.

12 of the 38 scripts in that repo end with `if __name__ == "__main__": _demo()` (or inline
demo code), so running them directly ignores every flag and prints demo data with exit 0.
Usage: python scripts/skill_main.py <script.py> [args...]
"""
import runpy
import sys

sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="skill")["main"]()

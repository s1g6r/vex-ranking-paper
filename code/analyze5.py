"""Runner for the frozen analyze.py on all five seasons (added after the second outside review).

analyze.py is a frozen, hashed file and is left unchanged. Its main() writes out/summary.json and then
draws its own diagnostic PNGs into figs/, which were written for the four seasons of the frozen plan:
SEASON_NAME has no entry for Tipping Point (154) and the bar chart has four colors, so with five seasons
the plotting step raises KeyError: 154 after summary.json has already been written. None of those PNGs
are used in the paper (paper/make_figs.py draws the paper figures).

This runner adds the Tipping Point name, then runs the same main() with the diagnostic plotting skipped.
Usage: python code/analyze5.py 197 190 181 173 154
"""
import os, sys

sys.path.insert(0, os.path.dirname(__file__))
import analyze

analyze.SEASON_NAME[154] = "Tipping Point 21-22"
analyze.figures = lambda *a, **k: print("(frozen four-season diagnostic PNGs skipped; paper figures: paper/make_figs.py)")

if __name__ == "__main__":
    analyze.main([int(s) for s in sys.argv[1:]])

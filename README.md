# How much of a VEX qualification ranking is the robot?

Partner luck and ranking accuracy in VEX V5 Robotics Competition qualification, measured on every
published V5RC event from four seasons.

- `PLAN.md` — the analysis plan, frozen before the confirmation seasons were opened
- `RESULTS.md` — every result, including failures and corrections, newest first
- `paper/` — manuscript (`main.tex`); numbers and figures are generated from `out/summary.json`
- `code/` — data download, analysis and simulation

## Reproduce

Needs a VEX Events API token in `.token` (not committed).

```
python code/fetch.py 197 190 181 173        # raw API responses into data/raw (rate limited, slow)
python code/build_dataset.py 197 190 181 173
python code/calibrate.py 197 190 181 173
python code/real.py main 197 190 181 173
python code/real.py next 197 190 181 173
python code/real.py split 197 190 181 173
REPS=2 python code/twin_matched.py <season>  # once per season
python code/sim_grid.py && python code/sim_fixes.py && python code/sim_defence.py
python code/analyze.py 197 190 181 173       # -> out/summary.json
python paper/make_numbers.py && python paper/make_figs.py
cd paper && latexmk -pdf main.tex
```

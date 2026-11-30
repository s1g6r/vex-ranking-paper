set -e
cd /home/claude/vexpaper
sha256sum -c out/freeze_hashes.txt > out/freeze_check_173.txt && cd code
python3 build_dataset.py 173
python3 calibrate.py 173 > ../out/calib_173.log
python3 real.py main 173
python3 real.py next 173
python3 real.py split 173
REPS=2 python3 twin_matched.py 173 > ../out/twinm_173.log
python3 analyze.py 197 190 181 173 > ../out/analyze_173.log 2>&1
python3 schedule_places.py 197 190 181 173 > ../out/schedule_places.log 2>&1
cd .. && python3 paper/make_numbers.py && python3 paper/make_figs.py
cd paper && latexmk -pdf -interaction=nonstopmode -quiet main.tex > build.log 2>&1 || true
echo DONE

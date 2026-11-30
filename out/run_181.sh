set -e
cd /home/claude/vexpaper/code
python3 build_dataset.py 181
python3 calibrate.py 181 > ../out/calib_181.log
python3 real.py main 181
python3 real.py next 181
python3 real.py split 181
REPS=2 python3 twin_matched.py 181 > ../out/twinm_181.log
python3 analyze.py 197 190 181 > ../out/analyze_181.log 2>&1
echo DONE

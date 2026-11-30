set -e
cd /home/claude/vexpaper
grep code/ out/freeze_hashes.txt | sha256sum -c - > out/freeze_check_154.txt
cd code
python3 build_dataset.py 154
python3 calibrate.py 154 > ../out/calib_154.log
python3 real.py main 154
python3 real.py next 154
python3 real.py split 154
REPS=2 python3 twin_matched.py 154 > ../out/twinm_154.log
cp ../out/summary.json ../out/summary_4seasons.json
python3 analyze.py 154 > ../out/analyze_154.log 2>&1 || true
cp ../out/summary.json ../out/summary_154_only.json
cp ../out/summary_4seasons.json ../out/summary.json
python3 - <<'PY'
import json
a = json.load(open('/home/claude/vexpaper/out/summary.json'))
b = json.load(open('/home/claude/vexpaper/out/summary_154_only.json'))
a['154'] = b['154']
json.dump(a, open('/home/claude/vexpaper/out/summary.json', 'w'), indent=2)
print('merged', list(a))
PY
python3 schedule_places.py 197 190 181 173 154 > ../out/schedule_places.log 2>&1
cd .. && python3 paper/make_numbers.py && python3 paper/make_figs.py
echo DONE

set -e
cd /home/claude/vexpaper/code
S="197 190 181 173 154"
python posthoc_elims2.py build $S
python posthoc_elims2.py score $S
python posthoc_timing.py $S
python posthoc_decompose.py real $S
python posthoc_decompose.py sim
python posthoc_summary.py
echo CHAIN DONE

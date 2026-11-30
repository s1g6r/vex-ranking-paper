Outputs replaced after the second outside review (30 Nov 2026), kept for comparison.

- `posthoc_twin_summary_awp_uncorrected.json`: calibrated simulations with the Autonomous Win Point
  intercept Phi^-1(p), which overstated the simulated rate. Replaced by `out/posthoc_twin_summary.json`.
- `posthoc_sim_decompose_default_pinv.csv`, `posthoc_sim_fixes_prev.csv`: WMPR computed with NumPy's
  default pseudo-inverse cutoff, which on this machine kept the zero eigenvalue of the singular signed
  design and collapsed the WMPR penalty to 0.25. All non-WMPR rows are identical to the current files.
- `posthoc_sim_grid_prev.csv`: identical to the current grid (WMPR is not in it); kept for the record.
- `wmpr_pinv/`: real-data outputs that used the same margin-model pseudo-inverse (WMPR log-loss and the
  exploratory split), before the fix.

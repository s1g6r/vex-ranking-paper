# Response to the pre-submission review (29 Nov 2026)

Thanks for the detailed review. Every point below was acted on or answered. New analyses are labeled in
the paper as added after the plan was frozen. Code for each is in `code/posthoc_*.py`; outputs in `out/`.
Page and section numbers refer to the new review copy (`paper/review.pdf`, 20 pages).

## Summary of what changed

- The paper now leads with the predictive result. New title: "What the Ranking Misses: Partner Luck and
  Score-Based Ratings in VEX Robotics Qualification". The abstract and conclusion use your suggested
  framing, adapted.
- The variance decomposition is out of the abstract, introduction and conclusion. It is now a short
  exploratory subsection (5.8) that says what is wrong with it and draws no conclusion from it.
- The simulator now uses the deployable penalty estimator. Results barely move (at most 0.01 teams).
- New checks: leagues, strictly prior strength and Elo, a tuned win-only baseline, WMPR, chronological
  validation, paired intervals, coefficients in win-rate units, aligned-record E2, event-level balance.

## Point by point

**1. Variance decomposition.** Agreed on all three problems. In particular, my simulation check used the
same component definitions as the estimator, so it could not test whether the definitions form a
partition. The numbers are removed from the headline. Section 5.8 and Appendix C now state the average-
strength baseline issue, the covariance problem, the Spearman-Brown assumption, and the proper estimand
(g_i = E_S E[W_i | i, S] with the law of total variance), which we have not implemented.

**2. Partner analysis.**
- Coefficients now reported in win-rate units with event-clustered SEs, predictor SDs and IQR effects
  (new Table 2). Own strength: 11-16 points per IQR; mean partner: 4-5; mean opponent: 5-7. The draw's
  SD is 0.62-0.68 of the own-strength SD. So "per unit equal" no longer reads as "equal in practice".
- Causal language narrowed: the partner coefficient is the association of assigned measured partner
  strength, read causally only as far as the schedule is unrelated to strength; the own coefficient is
  not causal (Section 4.2).
- H1 is described as "above 0.5", explicitly not an equivalence test (Section 5.2, Figure 1 caption).
- Schedule check: now "did not detect a strength-related draw". Per-event z: mean -0.04 to 0.01, SD
  1.06-1.09, |z| > 2 in 5.4-7.0% of events. Opponent and missing-strength balance reported (Appendix B).
- Equal-attenuation argument now states its conditions. The 20+ appearance restriction (68-76% of
  teams) is described as selection or measurement error, with no stronger claim (Appendix D).
- Outcome/exposure alignment: E2 restricted to team-events whose published record equals the record
  rebuilt from scores (81-89%) gives a ratio of 0.95-1.05.

**3. Time and preregistration.**
- "Known before the event's results" replaced by "estimated without using the target event's scores";
  the text says the measure is not prospective.
- Strictly prior strength (source events ended before the target started): ratio 0.92-1.10 on the
  300-event samples. Elo now uses the same strict rule; log-loss changed by under 0.006.
- Conclusion rewritten so only the frozen endpoints get confirmatory status. "All fifteen tests passed"
  replaced: H1-H4 passed in all three held-out seasons; H5 is a non-rejection diagnostic; P6 failed.
- Section 4.6 now says this is an internal freeze, not a public preregistration, on past seasons, and
  gives the commit timeline (US Central): exploration seasons downloaded 17:50-17:52 on 27 Nov; Over
  Under downloaded 19:54; plan committed 20:33; Spin Up downloaded 21:45; results committed 23:06 and
  00:44; Tipping Point addendum committed 00:45 on 28 Nov before its download. The contaminated
  randomization check was found and fixed during exploration, before the freeze (it is in the first
  committed ledger).

**4. Simulation.**
- Deployable penalty: rerun everything (`code/posthoc_sim.py`). Official ranking seeds 4.6-5.7 of the true
  top 8; ridge OPR 5.3-6.9; the oracle penalty changes this by at most 0.01.
- Two calibrations are now called sensitivity scenarios, not an interval; the failed event-level validity
  check is in Section 4.5 and Appendix A.
- Paired Monte Carlo SEs on Figures 4-5 and in the text.
- Information-loss claim: added a win-only logistic rating on the signed design, with its penalty tuned in
  its favor, plus WMPR. The win-only rating does worse than the official order (4.7 / 5.2 vs 5.0 / 5.6);
  ridge OPR adds 1.0 / 1.1 teams (SE about 0.05). The claim is now explicitly limited to the simulated
  setting.
- Top-16 reported for 32-team events. Policy language softened ("leaves the seeding formula unchanged,
  although a rating that selectors use could still change behavior"; balanced partners and Swiss limited
  to the variants tested).

**5. Prediction comparisons.**
- Published rank, average Win Points, raw win rate and the official-style order are named separately; the
  official-style order is described as an approximation that omits AWP, AP and the second-high-score tiebreak.
- Tied predicted sums: excluded, stated in Section 4.4.
- Paired event-bootstrap CIs for log-loss and Brier increments, including Elo + ridge (Table 4).
- Chronological check (first half of season's events to fit, second half to test): same ordering.
- Next-event difference CIs now in Table 3.
- Split-half ridge re-estimates its penalty in each half (it did already; now stated).

**6. Data and implementation.**
- Coverage wording: "we queried every V5RC event listed ... the analyses use event-divisions with usable
  match records"; API base URL and download dates given.
- Full flow table (Table 6) including the elimination waterfall: downloaded -> at target events -> not tied ->
  all four rated -> no method gives equal sums.
- 0-0 matches: 0-6% have a start time versus 89-97% of all qualification matches; described as an
  exclusion rule.
- Records: 81-88% of published records equal those rebuilt from scores; see the aligned E2 check above.
- Leagues: 67-105 per season, 1-4% of E2 targets. Without them: ratio 0.96-1.05, elimination gain 1.6-3.6.
- Ridge objective written out, including the shrinkage target, residual df, and the rule when the
  corrected variance is not positive. CCWM and WMPR written as different designs.
- Grade is labeled a download-time proxy.

**7. JQAS fit and presentation.** Literature claim narrowed to extending Lim et al. to VEX with this
evaluation design. E-codes defined in Section 3. Figure 1 caption states 0.5 is the frozen threshold and 1 a
reference; Figure 3 caption describes its interval. The blinded manuscript is 33 pages double-spaced; the
review copy is 20.

## Not done

- A properly defined variance decomposition (left as exploratory instead).
- Parent-event or league-level clustering beyond event-level bootstrap; a repeated-team dependence analysis.
- Season-specific registration grades (only download-time grade is available).
- Uncertainty for the "in ranking places" counterfactual (it is labeled exploratory).

# Reward & Punishment Learning

**How does feedback valence change early frontal midline theta (FMtheta) during reward learning and punishment avoidance?** This independent research project links public behavioral and EEG data, verifies selected computational and signal-processing methods, and estimates one prespecified cohort-level contrast.

[Final research report](docs/final_research_report.md) · [Methods and verification](docs/methods_mapping.md) · [Research status](ROADMAP.md)

## Main result

The negative-minus-positive feedback difference in early FMtheta was **0.612 dB larger in reward learning than in punishment avoidance** (95% CI **[0.297, 0.927] dB**, **t(22) = 4.034**, **p = .000555**, **n = 23**). The task-specific estimates were **+0.790 dB** for reward and **+0.178 dB** for punishment avoidance. The punishment-task interval spans zero (95% CI [−0.158, 0.514] dB). [Group estimates](results/stage7d-limited-valence-fmtheta/group_estimates.tsv) · [Prespecified test and provenance](results/stage7d-limited-valence-fmtheta/analysis.json)

![Participant mean early FMtheta with 95% confidence intervals for the four feedback conditions](results/stage7d-limited-valence-fmtheta/condition_means.png)

The positive interaction persisted in all five prespecified sensitivity analyses. The primary set included all **12,880** technically verified early trials. The QC sensitivity used **10,187** trials with an empty archived `signal_flags` field. The other four checks varied the frequency subset or baseline endpoint. [Sensitivity estimates](results/stage7d-limited-valence-fmtheta/sensitivity.tsv) · [Interaction sensitivity figure](results/stage7d-limited-valence-fmtheta/interaction_sensitivity.png) · [Paired participant differences](results/stage7d-limited-valence-fmtheta/paired_differences.png)

## Research workflow

| Work | Verified outcome |
| --- | --- |
| Link behavior and EEG | 23 of 26 recordings matched the behavioral release by complete feedback sequences and reaction-time cross-checks. The linked cohort contributes 560 feedback trials per person. [Linkage evidence](docs/methods_mapping.md#cohort-inventory-and-analysis-readiness) |
| Check reinforcement-learning models | Bounded model implementation and fits for one participant, 1,600 synthetic histories with parameter and model recovery, and a separate one-participant predictive check. Weak identification and model confusion remain documented. [Recovery audit](results/stage6-recovery-full/audit.json) · [Predictive check](results/stage7b-sub-s1-predictive-check/report.json) |
| Extract early FMtheta | Blockwise EEG processing, individually approved ICA component removal, feedback epochs and six-channel FMtheta scalars for 23 participants. Source hashes, coordinate checks and provisional QC are archived. [Cohort handoff](results/stage7c-qc-handoff-final/inventory.json) |
| Estimate the limited task-by-valence contrast | Equal-weight participant condition means, one primary test and five fixed sensitivities. Independent calculation and a public-input replay verified the saved results. [Analysis decision](docs/methods_mapping.md#approved-limited-valencefmtheta-comparison) · [Verification](results/stage7d-limited-valence-fmtheta/verification.json) |

The result agrees with the original study in direction. Effect-size estimates differ. This is a reanalysis of the same public data, with incomplete access to the original trial mask and differences in frequency-grid and baseline implementation. Residual ocular and recording artifacts remain possible with either trial rule. Human blinded pilot ratings, full manual artifact adjudication, cohort RL fitting, prediction-error analyses and individual-difference analyses are future work. [Interpretation and limitations](docs/final_research_report.md#8-discussion)

## Reproduce the public results

From the repository root, use Python 3.11 and uv. Choose a fresh output directory.

```bash
uv run --locked python scripts/analyze_stage7d.py --input results/stage7d-limited-valence-fmtheta/analysis_input.tsv --output-dir stage7d-replay
```

The command uses the shared trial TSV and the locked environment. Windows replay reproduced the seven analysis outputs byte for byte using the working project interpreter. Windows Application Control blocked launch from a newly created temporary environment. macOS execution remains untested. A verified lightweight archive preserves selected research evidence, diagnostics, ICA models and settings, and private study materials. Long-term preservation excludes continuous EEG, epoch and pointwise time–frequency arrays. A full EEG audit may require the original OpenNeuro data and regenerated derivatives, with no assurance of bitwise identity. [Public input](results/stage7d-limited-valence-fmtheta/analysis_input.tsv) · [Restore and audit guide](docs/restore.md#public-result-checks-and-full-eeg-audit)

## Sources and contributions

- **Original study** Stolz, C., Pickering, A. D., & Mueller, E. M. (2023). *Dissociable feedback valence effects on frontal midline theta during reward gain versus threat avoidance learning*. Psychophysiology, 60(5), e14235. [Paper DOI](https://doi.org/10.1111/psyp.14235)
- **Data and MATLAB source** OpenNeuro ds004295 v1.0.0, *Reward gain and punishment avoidance reversal learning* (CC0). [Versioned dataset](https://openneuro.org/datasets/ds004295/versions/1.0.0) · [Dataset DOI](https://doi.org/10.18112/openneuro.ds004295.v1.0.0)
- **Project roles** The researcher defined the project scope, reviewed methodological evidence and alternatives, and made decisions about analysis rules, ICA component removal, and the final scope of inference. AI assistance supported implementation, computational verification, and documentation.

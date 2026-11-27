# Feedback Valence and Frontal Midline Theta in Reward and Punishment Learning

*A Python-Based Technical Reproduction and Limited Reanalysis of Public Behavioral and EEG Data*

## Abstract

Feedback can carry different meanings in reward learning and punishment avoidance. This project reproduced selected technical steps from the public release of Stolz, Pickering, and Mueller (2023) and tested one prespecified task-by-valence contrast in early feedback-locked frontal midline theta (FMtheta). An audit linked 23 of 26 EEG recordings to 12,880 behavioral feedback trials. The project also implemented and checked Q-learning models, including synthetic recovery and a single-participant predictive check. In the EEG comparison, the negative-minus-positive difference was 0.612 dB larger in reward learning than in punishment avoidance (95% CI [0.297, 0.927] dB, t(22) = 4.034, p = .000555). The estimate remained positive in all five prespecified sensitivity analyses. This is a limited reanalysis of the original public dataset. Residual artifacts, an unresolved original rejection mask, and differences in wavelet and baseline implementation limit quantitative correspondence.

## 1. Research Background and Objectives

Stolz et al. asked whether the brain's response to positive versus negative feedback depends on the reinforcement context. In reward learning, favorable feedback signaled monetary gain. In punishment avoidance, favorable feedback signaled successful avoidance of an aversive noise. FMtheta refers here to baseline-normalized, feedback-locked power in an early frontocentral time-frequency window. The same distinction between favorable and unfavorable feedback therefore has different concrete consequences in the two tasks. [Original study, Sections 1, 2.5, and 4.1](https://onlinelibrary.wiley.com/doi/full/10.1111/psyp.14235)

The project had two objectives. The first was to document and verify the path from archived behavior and EEG to interpretable trial-level quantities. The second was to estimate how much larger or smaller the early FMtheta valence difference was in the reward task than in the punishment task. The second objective used the existing cohort measurements and the analysis plan approved before group results were computed. The Q-learning work constitutes a separate technical evaluation. [Methods Mapping](methods_mapping.md)

## 2. Original Study and Dataset

The source study used two counterbalanced probabilistic reversal-learning tasks with 280 main trials each. Participants selected between two shapes, rated their expectation of positive feedback, saw a visual feedback cue, and received its associated consequence. The two options had opposing 70/30 contingencies that reversed during each task on schedules tied to task order. A favorable reward outcome was a gain of €0.10, and an unfavorable one yielded €0.00. A favorable punishment-task outcome meant avoiding the noise burst, and an unfavorable one meant receiving it. The paper uses PUN− for successful avoidance and PUN+ for delivered punishment. The public analysis table uses the words *positive* and *negative* for feedback valence. [Original study, Section 2.5 and Figures 1–2](https://onlinelibrary.wiley.com/doi/full/10.1111/psyp.14235)

The CC0 OpenNeuro release **ds004295 v1.0.0** includes 26 EEG recordings. Exactly 23 recordings linked uniquely to the 23 paired behavioral cells and supplied 280 trials per task. The three unmatched recordings (sub-s5, sub-s7, and sub-s9) remain in the inventory. Their unmatched status is consistent with the source's recorded exclusions for technical loss in one case and muscle artifacts in two. The source records underpin this cohort definition. The local pipeline's provisional QC flags describe trial-level observations within the linked cohort. [Dataset snapshot](https://openneuro.org/datasets/ds004295/versions/1.0.0) · [Cohort inventory and analysis readiness](methods_mapping.md#cohort-inventory-and-analysis-readiness)

## 3. Behavioral Data Validation

The linkage read feedback markers in order within independently recorded task spans. Each 280-entry feedback sequence was matched against the supplied MATLAB cells. Both tasks had to give the same unique cell for a participant, and a cell could be assigned only once. Metadata mean reaction times corroborated the assignments, with a maximum difference of 4.30 × 10⁻¹¹ in the stored units. The processing handoff then verified the archived source event row, native sample, output coordinates, and the original participant/task/trial key. In total, **12,880 feedback trials** had unique, verified keys. The digital checks support sample alignment. Physical onset latency and exact cue-to-impact timing remain uncertain. [Linkage evidence](methods_mapping.md#cohort-inventory-and-analysis-readiness) · [Cohort processing handoff](../results/stage7c-qc-handoff-final/inventory.json)

The restricted models used the exported 1/2 action indices as anonymous A/B choices. A physical shape or a response button cannot be recovered from those indices alone. The source behavioral extraction and response-handling rules remain partly unresolved. The auxiliary exports corroborate ordering and content, and shared extraction assumptions can carry across exports. The cohort audit found 227 intervals lacking a unique selection followed by a rating under its marker-based rule, as well as task-order-dependent rating discrepancies. The feedback-valence join for this analysis relies on the verified feedback sequence. [Behavioral and event mapping](methods_mapping.md#behavioral-and-event-mapping) · [Action and response evidence](methods_mapping.md#action-practice-and-response-semantics)

## 4. Computational Modeling

The Python kernel followed the public `Q_learning.m` equations. The fitted candidates used a softmax choice rule and a prediction-error update to the chosen option. M1 updates the chosen option only. M2 also updates the unchosen option toward the opposite outcome, scaled by a dual-update parameter. M4 decays the unchosen option after positive feedback, and M5 applies decay every trial. The reward-side decay in the published MATLAB code differs from the printed equation (O3). The code equation was the target for the restricted fits. M3 was checked on synthetic inputs and held from empirical fitting and recovery because alpha and lambda enter its interval-dependent update only through their product. Response-interval provenance also limits empirical use. [Model specification and source equations](methods_mapping.md#rl-model-specification-and-implementation-gates) · [Implementation](../scripts/q_learning.py)

The implementation checked Q values, prediction errors, choice probabilities and likelihood against independent numerical calculations. Fitting used ten bounded L-BFGS-B starts over active parameters with deterministic seeds. The public MATLAB driver uses a different optimizer and includes a bound-vector dimensional mismatch. Python fit checks recorded termination, boundary solutions and feasible descent separately. Fits on observed choices were restricted to sub-s1 in both tasks, with the full exported histories preserved. The numerical target was the source equations. The validation used no MATLAB runtime. [Restricted fits](../results/stage6-sub-s1-trial-v2/summary.json) · [Optimization and numerical evidence](methods_mapping.md#restricted-sub-s1-fitting-and-optimizer-quality-review)

The frozen recovery design generated **1,600 synthetic histories** and completed **6,400 cross-fits** under its two-option outcome and reversal assumptions. Of the selected cross-fits, 6,302 passed the bounded quality diagnostics and 98 remained pending. Of the histories, 1,527 supported the primary model-recovery comparison and 73 remained pending. Recovery varied across the parameter grid. Learning-rate errors were larger at low choice sensitivity, and the decay variants were often confused or lost to the simpler model. These observations limit identification under the specified design. The Stage 7B fixed-parameter predictive check replayed the observed sub-s1 histories and simulated 1,000 replicates per model and task. It reproduced all eight archived likelihoods and showed that a low in-sample negative log likelihood can coexist with a poor match to feedback-specific stay and switch behavior. The FMtheta contrast in Section 6 uses the linked feedback labels and EEG scalars directly. [Recovery aggregate](../results/stage6-recovery-full/aggregate.json) · [Recovery audit](../results/stage6-recovery-full/audit.json) · [Predictive check](../results/stage7b-sub-s1-predictive-check/report.json)

## 5. EEG Processing and Feature Extraction

The linked recordings were resampled from 1,024 to 512 Hz within recorded processing blocks using a 161-tap polyphase filter. The ICA training branch used a 1 Hz high-pass filter. The analysis branch used a 0.1–100 Hz Butterworth bandpass. Both used a 50 Hz FIR notch and average reference across the 64 scalp-style channels. The two auxiliary channels were excluded from that reference. The Infomax ICA workflow checked training coverage, rank, convergence, reconstruction and reload. Candidate components were assessed using maps, waveforms, spectra, auxiliary correspondence and temporary-removal diagnostics. The researcher approved component removal per participant, with the decision tied to the fitted model's hash. [Cohort processing policy](methods_mapping.md#approved-cohort-eeg-processing-and-trial-use-policy) · [Participant-level validation and approvals](../results/stage7c-qc-handoff-final/inventory.json)

Feedback-locked epochs retained 2,305 samples from −1.5 to +3.0 s. The workflow subtracted each trial/channel's mean in the first 52 samples and applied a 20-sample cosine-square-equivalent taper at each epoch edge. The seven-cycle zero-mean complex Morlet transform used implicit zero extension. The primary FMtheta scalar averaged dB power across Fz, F1, F2, FCz, FC1 and FC2, 18 theta bins from 4.18 to 7.92 Hz, and 129 samples from 250 to 500 ms. At each trial/channel/frequency, the frequency-specific denominator was the mean power from the 51 samples inside −300 to −200 ms. The pipeline divided by that denominator and converted to dB before averaging the region. The six-bin coordinates used in the reported original workflow (O7) and the original baseline helper and endpoint conventions (O8) remain unresolved. [Exact calculation order and checks](methods_mapping.md#executed-configuration-and-calculation-order)

All 23 participants had finite early FMtheta measures and matched feedback coordinates. The workflow saved provisional amplitude, step, high-frequency, anterior, tail, edge and low-baseline flags where applicable, plus support checks. The archived masked review covers all 12,880 early trials and preserves separate status fields for late display. A blinded pilot packet contains 46 unique trials and six repeat presentations. Human pilot ratings and full-cohort manual artifact adjudication were deferred. [Cohort handoff and late support](methods_mapping.md#complete-cohort-technical-processing-and-qc-handoff) · [Cohort QC counts](../results/stage7c-qc-handoff-final/review_load_by_participant.tsv)

## 6. Limited Cohort-Level Analysis

At the cohort technical checkpoint (`51e4df95d30d9b03c6c136bada15139b5397ca22`), the researcher changed the primary set from a plan requiring manual, support-specific QC adjudication to all technically verified early measurements. This narrowed the analysis to a scope feasible with the available artifact adjudication resources. The execution record places the approval before the group contrast was computed or reviewed. The primary analysis used **12,880 trials**. The QC sensitivity used the **10,187** trials whose archived `signal_flags` field was exactly empty. That set includes 17 designated holds without a flag. In the same archive, 10,170 trials had a provisional early include recommendation. The analysis used the empty-field definition as approved. [Dated decision and analysis plan](methods_mapping.md#approved-limited-valencefmtheta-comparison) · [Input provenance](../results/stage7d-limited-valence-fmtheta/input_provenance.json)

For each participant, the pipeline averaged trials within REW positive, REW negative, PUN positive and PUN negative. Participants received equal weight at group level. The prespecified contrast was **(REW negative − REW positive) − (PUN negative − PUN positive)**. The group estimates use two-sided 95% Student t intervals across participants. One two-sided one-sample t test evaluated the primary interaction against zero. The remaining checks compare the same contrast and intervals for the empty-flag set, three interleaved O7 six-bin subsets and the O8 53-sample baseline. The O7/O8 runs used the full computable set. Each of the six analysis sets had the same 23 participants and populated cells throughout. [Participant counts and estimates](../results/stage7d-limited-valence-fmtheta/participants.tsv) · [Analysis specification and executed test](../results/stage7d-limited-valence-fmtheta/analysis.json)

## 7. Results

### Condition means and paired interaction

| Measure | Primary trials | Empty-flag trials | Primary mean dB [95% CI] |
| --- | ---: | ---: | ---: |
| REW positive (gain) | 3,885 | 3,119 | 2.082 [1.717, 2.446] |
| REW negative (no gain) | 2,555 | 2,029 | 2.872 [2.446, 3.298] |
| PUN positive (avoidance) | 3,892 | 3,078 | 2.304 [1.968, 2.640] |
| PUN negative (punishment) | 2,548 | 1,961 | 2.482 [2.112, 2.851] |
| REW negative minus positive | — | — | 0.790 [0.419, 1.162] |
| PUN negative minus positive | — | — | 0.178 [−0.158, 0.514] |
| REW difference minus PUN difference | — | — | 0.612 [0.297, 0.927] |

The interaction was **+0.612 dB** (95% CI **[0.297, 0.927]**), **t(22) = 4.034**, **p = .000555**, **n = 23**. The corresponding partial eta squared for the one-degree-of-freedom interaction was **.425**, calculated from t²/(t² + df). Nineteen participant contrasts were positive and four were negative. Their median was +0.630 dB, SD 0.728 dB and range −0.621 to +2.632 dB. [Group estimates](../results/stage7d-limited-valence-fmtheta/group_estimates.tsv) · [Test and distribution](../results/stage7d-limited-valence-fmtheta/analysis.json)

![Condition means by feedback outcome](../results/stage7d-limited-valence-fmtheta/condition_means.png)

*Figure 1. Equal-weight participant means and 95% confidence intervals for the four primary conditions.*

![Paired participant differences by task](../results/stage7d-limited-valence-fmtheta/paired_differences.png)

*Figure 2. Each light line connects one participant's negative-minus-positive differences. The dark points show group means and 95% confidence intervals.*

### Prespecified sensitivity analyses

| Sensitivity | Trials | Participants | Interaction dB [95% CI] |
| --- | ---: | ---: | ---: |
| QC, empty flags | 10,187 | 23 | 0.606 [0.213, 0.999] |
| O7, six-bin subset 1 | 12,880 | 23 | 0.601 [0.292, 0.910] |
| O7, six-bin subset 2 | 12,880 | 23 | 0.609 [0.293, 0.925] |
| O7, six-bin subset 3 | 12,880 | 23 | 0.626 [0.303, 0.950] |
| O8, 53-sample power baseline | 12,880 | 23 | 0.613 [0.298, 0.927] |

Every estimate was positive and each reported interval remained above zero. The empty-flag estimate was close to the primary estimate, with a wider interval. Per-cell trial counts and confidence intervals for every analysis set are available in the group estimates. [Sensitivity table](../results/stage7d-limited-valence-fmtheta/sensitivity.tsv) · [Comparison figure](../results/stage7d-limited-valence-fmtheta/interaction_sensitivity.png)

## 8. Discussion

The observed interaction was in the same direction as Stolz et al.'s result. The negative-minus-positive early FMtheta difference was larger in reward learning than in punishment avoidance. The source reported F(1, 22) = 5.38, p < .05 and partial eta squared = .20 for the interaction. The corresponding partial eta squared in this analysis was .425. Section 4.1 gives pooled means by valence and does not report an exact interaction estimate in dB. The magnitude comparison is therefore on the partial eta squared scale. Differences in trial retention, preprocessing and measurement constrain that comparison. [Original study, Section 4.1 and Figure 3](https://onlinelibrary.wiley.com/doi/full/10.1111/psyp.14235)

The five planned checks suggest that the observed direction is stable under the specific changes to flags, frequency subsets and baseline length. The punishment-task interval includes zero and is compatible with differences of either sign. These results characterize the early response for this measurement and linked cohort. The original participants' public data are reused, so independent-sample replication remains open. The larger observed effect-size estimate does not establish that the Python workflow is superior. The analysis does not address neural mechanism, prediction-error contributions or individual differences.

## 9. Limitations

- **Signal quality and selection.** The original procedure used trained manual artifact screening and trial rejection. The exact rejection mask remains unresolved because the supplied arrays lack verified participant and epoch-order correspondence. The current primary set includes every technically computable early trial. The empty-flag subset can still contain residual ocular activity or recording disturbance. Agreement across the reported subsets addresses only those particular changes.
- **Measurement.** Reader-scaled EEG units, the original acquisition reference and auxiliary wiring/polarity remain uncertain. Original behavioral event semantics and physical timing have narrower support than the digital feedback alignment. The O7 frequency subsets and O8 endpoint change probe specific implementation choices. The original MATLAB axes and normalization helper remain unresolved.
- **Computational models.** Stage 6 provides numerical checks and conditional synthetic recovery. The abstract action labels, optimization quality and model identification restrict psychological interpretation. The Stage 7B predictive check covers one participant. Cohort RL fitting, model and self-report PE–EEG analyses, and exploratory individual differences are deferred.
- **Generalization.** The analysis compares two task conditions within one public cohort and uses participant-based uncertainty. Independent data would be needed to assess reproducibility across cohorts. The task contrast alone does not identify a causal neural mechanism.

## 10. Reproducibility and Conclusion

Use Python 3.11 and the locked dependency specification. From the repository root, run the published scalar-input analysis into a fresh output directory.

```bash
uv run --locked python scripts/analyze_stage7d.py --input results/stage7d-limited-valence-fmtheta/analysis_input.tsv --output-dir stage7d-replay
```

The recorded Windows runtime used Python 3.11.17, NumPy 2.4.6, SciPy 1.17.1 and Matplotlib 3.11.2. The EEG feature implementation used MNE-Python 1.13.2. The Stage 7D verification checked 12,880 archived trial values, 138 participant rows and 42 group estimates. Independent numerical calculations agreed within 1.4 × 10⁻¹⁵ in absolute difference. An isolated temporary-folder execution reproduced seven saved analysis outputs byte for byte using the working project interpreter. Offline creation of the locked environment succeeded. Windows Application Control blocked the temporary interpreter's launcher. macOS execution remains untested. [Environment lock](../uv.lock) · [Replay and numerical checks](../results/stage7d-limited-valence-fmtheta/verification.json)

The public command reproduces Stage 7D from the published `analysis_input.tsv`. A separate lightweight archive was verified against its file hashes and preserves selected research evidence, detailed diagnostics, ICA models and settings, and private study materials. The long-term archive excludes continuous EEG, epochs and pointwise time–frequency arrays. Rebuilding the scalar input uses the pinned OpenNeuro event data, archived trial tables and local QC crosswalks. A full EEG audit or renewed processing may require reacquiring the original recordings and regenerating missing derivatives. Regenerated files may differ at the byte level. [Input assembly](../scripts/build_stage7d_input.py) · [Restore and audit guide](restore.md)

The completed scope establishes traceable technical reproduction and a bounded valence–FMtheta comparison. The result shows a larger early FMtheta valence difference in reward learning under the stated measurement and analysis. Future work can evaluate blinded artifact adjudication, reconcile the original mask and time-frequency details, and test generalization with an independent sample before extending to PE or individual differences. The researcher defined the project scope, reviewed methodological evidence and alternatives, and made decisions about analysis rules, ICA component removal, and the final scope of inference. AI assistance supported implementation, computational verification, and documentation.

## References

- Stolz, C., Pickering, A. D., & Mueller, E. M. (2023). Dissociable feedback valence effects on frontal midline theta during reward gain versus threat avoidance learning. *Psychophysiology*, 60(5), e14235. [DOI](https://doi.org/10.1111/psyp.14235)
- Stolz, C., Pickering, A., & Mueller, E. M. *Reward gain and punishment avoidance reversal learning* (v1.0.0). OpenNeuro. Dataset and MATLAB analysis code, including `Q_learning.m`, `RevEx1_modelfit.m`, and `singleTrial_RegressionAnalyses.m`. [Dataset DOI](https://doi.org/10.18112/openneuro.ds004295.v1.0.0) · [Source register](methods_mapping.md#source-register)
- Watkins, C. J. C. H., & Dayan, P. (1992). Q-learning. *Machine Learning*, 8, 279–292. [DOI](https://doi.org/10.1023/A:1022676722315)
- Bell, A. J., & Sejnowski, T. J. (1995). An information-maximization approach to blind separation and blind deconvolution. *Neural Computation*, 7(6), 1129–1159. [DOI](https://doi.org/10.1162/neco.1995.7.6.1129)
- Gramfort, A., et al. (2013). MEG and EEG data analysis with MNE-Python. *Frontiers in Neuroscience*, 7, 267. [DOI](https://doi.org/10.3389/fnins.2013.00267)
- Harris, C. R., et al. (2020). Array programming with NumPy. *Nature*, 585, 357–362. [DOI](https://doi.org/10.1038/s41586-020-2649-2)
- Virtanen, P., et al. (2020). SciPy 1.0—Fundamental algorithms for scientific computing in Python. *Nature Methods*, 17, 261–272. [DOI](https://doi.org/10.1038/s41592-019-0686-2)
- Hunter, J. D. (2007). Matplotlib—A 2D graphics environment. *Computing in Science & Engineering*, 9(3), 90–95. [DOI](https://doi.org/10.1109/MCSE.2007.55)

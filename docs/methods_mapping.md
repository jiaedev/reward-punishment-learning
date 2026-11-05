# Methods-to-Implementation Mapping

Last reviewed: 2026-11-05. Project baseline: `c0138ad` (`feat: add single-participant EEG loading check`).

## Purpose and evidence status

This is a living methodological verification document for replication of Stolz, Pickering, and Mueller (2023). The initial source review and mapping are documented; an analysis pipeline is not yet implemented. It connects paper locations and public source code to current project code, verification evidence, and unresolved decisions. Update the same rows as implementation and execution become available; do not replace unknown settings with library defaults without recording the deviation.

Evidence labels used below:

- **Paper:** explicitly stated in the main article; this is a replication target, not a verified property of every local record.
- **Metadata:** observed in local dataset metadata; declarations can contain errors.
- **Source:** observed by static inspection of the distributed MATLAB code; no MATLAB script was executed.
- **Executed:** an actual project check passed. The single-participant EEG loading results are historical evidence preserved in the [technical validation record](validation/initial_checks.md#single-participant-eeg-loading); neither the source review nor the documentation restructuring reran those checks.
- **Open:** unresolved interpretation, unavailable material, or a method not yet implemented/verified.

All dataset paths in this document are relative to the external `data_root`. All implementation paths are relative to the project root. Original data and distributed code remain read-only. No EEG signal, behavioral MAT array, saved fit, or EEG-event TSV was loaded during the paper/code source review. The subsequent documentation restructuring did not rerun research checks or modify analysis code or source data.

## Relationship to the research roadmap

The [research roadmap](../ROADMAP.md) owns the editable sequence, goals, completion criteria, and project-level status. Its [Methods review and mapping](../ROADMAP.md#3-methods-review-and-mapping) milestone covers the initial source review; this document remains active during behavioral linkage, EEG preprocessing, model validation, replication, and exploration.

Keep detailed source references, parameter choices, implementation paths, execution evidence, differences, and decision rationale here. Update the relevant B/M/E/S rows and O issue IDs when evidence changes, preserving the previous observation and explaining any resolution. A completed planning milestone does not resolve an open methodological issue. Record new checks only after execution; retain the historical verification dates and baseline commit above.

## Source register

| ID | Source and scope |
| --- | --- |
| P1 | Stolz, C., Pickering, A. D., & Mueller, E. M. (2023). *Psychophysiology, 60*(5), e14235. [DOI](https://doi.org/10.1111/psyp.14235); [publisher full text](https://onlinelibrary.wiley.com/doi/full/10.1111/psyp.14235). Methods sections 2.1-2.11, relevant Results, and footnotes inspected. The online-first date is December 2022; retain the 2023 volume citation. |
| P2 | [Goldsmiths institutional record](https://research.gold.ac.uk/id/eprint/33034/), which provides a published-version PDF with 20 numbered pages. Pages 6-7 were rendered and visually inspected to check equations and EEG methods; page numbers below refer to this version. No paper PDF is added to this repository. |
| P3 | Appendix S1, `psyp14235-sup-0001-AppendixS1.docx`, linked from P1. Retrieval from the publisher's download link and public direct URL returned HTTP 403. Contents and Tables S1-S7 remain unreviewed; references to them identify pending sources, not evidence inspected here. |
| D1 | [OpenNeuro ds004295, version 1.0.0](https://openneuro.org/datasets/ds004295/versions/1.0.0); [dataset DOI](https://doi.org/10.18112/openneuro.ds004295.v1.0.0). Local `dataset_description.json`, `README`, `participants.tsv`, `participants.json`, and `task-task_events.json` inspected. The OpenNeuro web page itself did not expose readable file content to the web tool. |
| D2 | `sub-s1/eeg/sub-s1_task-task_eeg.json` and `_channels.tsv`: inspected during the single-participant EEG loading check. The actual `.set`/`.fdt` loading result is preserved in the [technical validation record](validation/initial_checks.md#single-participant-eeg-loading). |
| C1 | `code/RevEx1_modelfit.m`: fitting driver; paths L24-34, settings L36-81, missing-response handling L83-88, optimizer calls L100 and L136, best negative objective storage L104 and L140. |
| C2 | `code/Q_learning.m`: parameter layout L21-25, initial values and punishment recoding L30-38, softmax/LLE L42-45, M1-M5 updates L48-145, negative LLE return L150. |
| C3 | `code/modeling_calculatePR.m`: fit loading L39-49; per-trial Q/PE generation L55-75. |
| C4 | `code/modeling_calcRSQ_AIC_BIC.m`: fixed trial count L28, free parameter counts L33-49, fit statistics L53-72, ranking L103-120. |
| C5 | `code/singleTrial_RegressionAnalyses.m`: required inputs and axes L45-109, ROI extraction L119-132, estimated-PE regression L139-261, self-report recoding L313-334 and regressions L403-525. These are examples using precomputed EEG power, not raw EEG preprocessing code. |

The paper's Data Availability Statement explicitly links **ds004295**. The local dataset DOI declares **v1.0.0** and its authors agree with P1. This establishes source correspondence at the publication/metadata level; it does not certify that every local file is identical to the published snapshot. No dataset-wide hash, download, or integrity validation was performed.

Local `dataset_description.json` declares the name "Reward gain and punishment avoidance reversal learning", a CC0 license, and BIDS version 1.1.1. These previously recorded metadata declarations are preserved here from README; they are not a BIDS validation result. No source material was re-inspected during this documentation reorganization.

## Participant reconciliation

P1 section 2.1 (PDF pp. 2-3) reports 26 recruited participants and a final sample of 23 after one technical exclusion and two punishment-task artifact exclusions. A read-only parse of `participants.tsv` found 26 rows with 26 unique IDs, three non-missing `Excluded` entries, and 23 rows without an exclusion entry.

| Participant | Local exclusion metadata | Correspondence / remaining limitation |
| --- | --- | --- |
| `sub-s5` | Technical EEG recording/saving issue; models not fit. `Comments` specifies 23 punishment trials not recorded and EEG-marker-derived feedback arrays. | Corresponds to the paper's single technical exclusion. Missing trials must not be fabricated or silently treated as normal trials. |
| `sub-s7` | Event-related muscle artifacts; models not fit. `Comments` notes acquisition at 512 Hz. | One of the two metadata artifact exclusions. Do not assume all dataset records were acquired at 1,024 Hz. |
| `sub-s9` | Event-related muscle artifacts; models not fit. | The other metadata artifact exclusion. |

The count and reason categories agree. The participant IDs come from metadata, not from an explicit ID list in the article. A replication cohort and a participant-ID-to-MAT-array-index map are **not yet implemented**. A missing exclusion entry is not an independent EEG quality assessment. `sub-s1` was a technical loading example, not a scientifically validated inclusion decision.

Metadata problems retained without correction:

- All 26 rows have numeric values under `Gender` and `F`/`M` under `Age`, contrary to `participants.json`. A swapped-column export is a plausible interpretation, not an authorized data correction.
- `participants.json` describes `PUN_RTs` as reward-task RTs. It also calls win-stay/lose-shift values percentages, while the inspected example rows contain fractions. Check definitions and units before rescaling.
- Existing `*_PES`/`*_PCS` columns are not accepted as reproduced after-minus-before measures solely because of their names. Establish their derivation before comparing them with P1 Table 3.

## Behavioral and event mapping

| ID | Original method / paper location | Available evidence | Current implementation and verification | Differences / open decisions |
| --- | --- | --- | --- | --- |
| B1 | Two counterbalanced tasks; 280 trials per task plus four practice trials. Sections 2.2 and 2.5, Figure 1, PDF pp. 3-5. | D1 `task_sequence`; event dictionary has separate REW/PUN start/end markers. | Not implemented; no trial reconstruction executed. | Establish practice handling, boundaries, pauses, missing responses, and participant-to-array ordering during behavioral-data / EEG-event linkage and variable verification. |
| B2 | Shape contingencies 70/30 versus 30/70; reversals after trials 82/150/225 in the first task and 86/160/223 in the second. Section 2.5, Figure 2. | D1 task-order declaration; C1 refers to action arrays, not a validated event-to-shape map. | Not implemented; no learning blocks assigned. | Left/right choices are not stable shape identities because positions were randomized. Reversal schedules depend on task order, not a fixed REW/PUN label. |
| B3 | Choice, self-paced positive-feedback expectation (0-3), visual feedback cue, and later reinforcer are distinct events. Section 2.5, Figure 1. | D1 marker dictionary below; C5 L317-326 recodes stored expectation codes 3-6 into 0, 1/3, 2/3, 1. | Not implemented; event TSVs/EEG annotations not linked. | Stored button/marker codes are not the same representation as subjective ratings. Identify feedback cue onset separately from noise/reinforcer onset. |
| B4 | Win-stay/lose-shift, pairwise RT changes around feedback, and perseverative errors after reversal. Section 2.7, PDF p. 7. | D1 participant summary columns; C1/C5 name trial-level behavioral arrays. | Not implemented; published participant summaries have not been independently reproduced. | Specify valid adjacent trials, shape identity, pause/block boundaries, RT units, PES/PCS sign convention, and the paper's more-than-two disadvantageous-choice rule before calculation. |
| B5 | Cue ratings (-4 to +4), consequence/unpleasantness ratings (0-4), and noise titration at 81/84/87/90 dB. Sections 2.3-2.4; footnote 4 reports mean imputation for missing cue ratings in two participants. | D1 declares some consequence ratings, noise intensity, and unpleasantness columns; complete rating/titration data have not been inspected. | Not implemented; no ratings imputed. | Do not equate consequence ratings with cue ratings or reconstruct missing ratings from unrelated columns. Identify original missingness/imputation before replication. |

### Feedback labels: keep experimental meaning separate from numeric coding

The following marker meanings are **dictionary declarations**, not validated observations in an event stream. P1 section 2.5 uses PUN- for successful avoidance and PUN+ for delivered punishment; these signs describe the presence of punishment, not positive/negative feedback valence.

| Task | Feedback valence | Experimental consequence | Paper notation | Declared marker | Paper reinforcement for Q fitting |
| --- | --- | --- | --- | --- | --- |
| Reward | Positive | Monetary gain, +10 cents | REW+ | `S_61` | 1 |
| Reward | Negative | Monetary non-reward, +0 cents | REW- | `S_60` | 0 |
| Punishment | Positive | Successful avoidance, no noise | PUN- | `S_81` | 0 |
| Punishment | Negative | Noise delivered | PUN+ | `S_80` | -1 |

D1 additionally declares `S_51`/`S_52` and `S_71`/`S_72` as left/right selections; `S_53`-`S_56` and `S_73`-`S_76` as expectation levels 0-3; `S100`/`S101` and `S200`/`S201` as task boundaries; and `S150`/`S151` as pause boundaries. Preserve exact spellings until behavioral-data / EEG-event linkage verifies the actual marker representations, time units, and sample indexing. The JSON `onset` description refers to an imaging volume, so it is not sufficient evidence of EEG timing conventions.

## Computational modeling mapping

| ID | Original method / paper location | Available evidence | Current implementation and verification | Differences / open decisions |
| --- | --- | --- | --- | --- |
| M1 | Per-participant, per-task Q learning; selected value updated by learning rate times PE; softmax inverse temperature beta. Sections 2.6.1-2.6.2, PDF pp. 5-6. | C2 initializes REW values at 0 and PUN at -1, computes choice probability before updating, and returns negative LLE. | No project model implementation, fitting, or parameter estimation. | Verify action/feedback coding and initialization; implement stable likelihood calculations when fitting is authorized. Distinguish choices, expectations, and PEs. |
| M2 | Five candidates: Vanilla (alpha, beta); DualUpdate (+kappa); Time (+lambda); Decay (+gamma, positive-feedback trials); DecayAll (+gamma, every trial). Section 2.6.3. | C2 model branches; C1 fits models 1-5. P1 section 3.2/Table 2 reports M5 as selected. | No candidates fitted or selected by this project. D1 `M5_*` columns are supplied estimates, not new fits. | Replication of model comparison requires more than loading supplied M5 parameters. Resolve O3-O5 before adopting code or paper equations. |
| M3 | Ten starts; 10,000 iteration cap; beta bounds 0-10 and alpha/gamma/kappa 0-1. Time-model lambda bounds 1 to infinity are specified separately in section 2.6.3. Section 2.6.1. | C1 L37-81 sets maxima, seed via `rng('default')`, starts, and interior-point optimization. | Not implemented or run; no MATLAB dependency introduced. | The generic bounds sentence and the special lambda range must not be conflated. C1 optimizer-bound dimensions require review (O5); MATLAB/Python optimizer behavior is not assumed equivalent. |
| M4 | Model PE = outcome minus pre-update chosen value; self-report PE = feedback minus normalized expectation. Section 2.6.2; footnote 3. | C3 replays fitted models; C5 L317-334 rescales expectation codes and forms self-report PEs. | Not implemented; saved Q/PE arrays not loaded. | C3 uses context 1 for both tasks, unlike C1. A consistent additive shift can preserve PEs/probabilities; verify the actual arrays before treating this as a bug or copying Q values (O6). |
| M5 | Pseudo-R-squared relative to random choice, AIC and BIC; M5 parameter/fit summary in section 3.2/Table 2. | C4 uses 280 trials and k=2 for M1, k=3 otherwise. C2/C1 objective sign differs from the sign assumed by C4 formulas. | Not implemented; no model comparison result reproduced. | Resolve likelihood sign, ranking convention, and effective trial count (O4). Separate source-compatible reported scores from conventional information criteria if both are later reported. |

## EEG mapping

| ID | Original method / paper location | Available evidence | Current implementation and verification | Differences / open decisions |
| --- | --- | --- | --- | --- |
| E1 | BioSemi ActiveTwo 64-channel acquisition at 1,024 Hz. Section 2.8, PDF p. 7. | D2 has 66 exported channels including EOG1/EOG2; sub-s7's D1 comment says 512 Hz. | [scripts/check_eeg_loading.py](../scripts/check_eeg_loading.py): explicit one-file selection, `read_raw_eeglab(..., preload=False)`. The single-participant loading check opened sub-s1 and read three 1-second blocks; 66 channels, 1,024 Hz, 4,702,208 samples, 4,592 seconds, 1,704 annotations; sampled values finite. Not rerun during the source review or documentation restructuring. | Exported channel count is not the paper's scalp-channel count. D2 types/units are `n/a`, and its EEG JSON says zero EOG. Channel types, units, reference, imported positions, and native acquisition/preprocessing history remain unvalidated. |
| E2 | ICA preparation: downsample to 512 Hz, 1 Hz high-pass, 50 Hz notch, average reference, manual muscle screening before/after infomax ICA; trained rater removes blink components. Section 2.8. | Paper method; no raw preprocessing script found in the inspected code locations. | Not implemented; no filtering, resampling, re-reference, ICA, or artifact marking run. | Filter design/order, notch implementation, resampling method, reference channel set, component decisions, and human ratings are not recoverable from method labels alone. Do not silently substitute an automated pipeline. |
| E3 | Apply saved artifact markers/ICA solution to a separately filtered 0.1-100 Hz analysis copy; reject marked trials; feedback epochs -1.5 to +3 seconds. Section 2.8. | `code/Data/RevEx1_BadEEGTrials.mat` exists; its contents and subject/trial ordering remain uninspected. | Not implemented; no epochs or rejected trials produced. | Establish compatibility and availability of original artifact markers/ICA matrices. The 1 Hz ICA branch and 0.1 Hz analysis branch must remain distinct. Notch handling and filter transfer details need explicit settings. |
| E4 | Time-domain baseline -1.5 to -1.4 seconds, 20-sample cosine-square taper, complex Morlet parameter f/sigma_f=7; reported frequencies 0.22-50 Hz in 0.22 Hz steps; then crop to -0.3 to +2 seconds. Section 2.9, PDF p. 7. | Paper method; C5 starts from precomputed power rather than generating wavelets. | Not implemented; no time-frequency transform executed. | Reconstruct the exact frequency vector, wavelet normalization/support, padding, taper placement, and edge handling. Do not assume an MNE argument alone reproduces the original transform. See O7 for the frequency-axis mismatch. |
| E5 | Frequency-wise dB normalization relative to mean -300 to -200 ms power; FMtheta ROI 4-8 Hz, 250-500 ms, averaged across Fz/F1/F2/FCz/FC1/FC2. Section 2.9. | C5 uses `10*log10(bslcorrWAMat_div(...))`, baseline indices 1:53, frequency indices 7:12, time indices 283:411. | Not implemented; no FMtheta value or figure produced. | Baseline helper and native axes are unavailable in inspected paths. Establish whether normalization is per trial or uses another averaging level. Do not copy one-based MATLAB indices into Python slices or treat comments as verified axes. |

## Statistics and replication targets

| ID | Original method / paper location | Available evidence | Current implementation and verification | Differences / open decisions |
| --- | --- | --- | --- | --- |
| S1 | Within-participant regressions at each channel/frequency/time point: standardized absolute ePE or sPE predicts standardized power; fit separately by task and feedback sign; average 6x6x129 slopes. Section 2.10, PDF pp. 7-8. | C5 standardizes within the selected subset, removes bad-trial indices, splits on feedback code, fits an intercept and slope, then averages coefficients. | Not implemented; original regressions not executed. | Validate trial pairing, PE sign/coding, bad-trial index base, physical axes, missing/constant predictors, and subset-wise standardization before reproducing slopes. Regressing ROI-averaged power is not automatically the same operation. |
| S2 | Two-factor task x feedback repeated-measures ANOVA; perseveration ANOVA task x reversal block; between-task t tests; one-sample slope tests; slope ANOVA task x sign x PE type. Section 2.11. | P1 names SPSS 25; no complete statistical syntax found in inspected code. | Not implemented; no hypothesis test or p value computed. | Specify contrasts, paired structure, degrees of freedom, missingness, effect-size conventions, and exact comparison families before execution. |
| S3 | Greenhouse-Geisser adjustment where applicable; Bonferroni threshold .05/4=.0125 for specified post hoc tests; Spearman correlations; partial eta squared and Cohen's d. Section 2.11. Bayes factors use the MATLAB bayesFactor toolbox. | Paper describes procedures, but BF priors and executable settings were not recovered. | Not implemented; no additional statistics package installed. | Do not apply a four-test family indiscriminately or infer a paired d definition/BF prior from a name. Report unavailable original settings and justify any later substitute. |
| S4 | Main FMtheta valence contrast and task x valence interaction: section 4.1/Figure 3. Original study's additional exploratory feedback-valence/unsigned-PE regressions: section 4.3/Figure 4. | P1 labels section 4.3 explicitly exploratory. C5 includes an example multiple regression rather than a complete Figure 4 workflow. | No original scientific result reproduced. | Retain the original exploratory status even when replicating it. Do not present a replication attempt as a new confirmatory test. |
| S5 | Early/late power, action-feedback interval, trial-in-block effects, subsequent RT/switching, baseline/ERP/delta checks are additional original-study analyses; sections 2.10, 4.1-4.4 and Appendix S1. | Some C5 comments/early-late output arrays exist; supporting tables are unreviewed. | Not implemented; scope and priority not finalized. | Use the primary FMtheta outcome and validated behavioral/model inputs before expanding. Document each additional target and its source separately. |

The main replication target is the original task-dependent feedback-valence effect in FMtheta, not a guarantee of the published result. Once scientific analysis is implemented, append the actual executable path/configuration, sample size, exclusions, output location, published comparison, numerical difference, and interpretation to the relevant row. Until then, no row marked not implemented has a reproduced result.

## Open issues and decision register

| ID | Evidence / issue | Current interpretation and required resolution |
| --- | --- | --- |
| O1 | `participants.tsv` has numeric `Gender` and F/M-valued `Age` in all 26 rows; JSON definitions say the reverse. | Confirm provenance before any analytical demographic use. If corrected later, transform only a derived representation and record the rule; leave source metadata intact. |
| O2 | 26 metadata rows minus exclusions sub-s5/sub-s7/sub-s9 equals the paper's 23. C1/C3 loop over MAT-array positions without an explicit BIDS ID crosswalk. | Count/reason reconciliation is complete at metadata level. Build and validate the ID/index and trial crosswalk before accepting saved behavioral/model arrays as matched observations. |
| O3 | P1 section 2.6.3, PDF p. 6, prints reward non-selected update `(1-gamma)*(1+Q)`. C2 L114/L138 instead uses `(1-decay)*Q`. The punishment expressions agree in form. Both publisher text and PDF were checked. | This is an observed equation/code discrepancy, not a resolved typo. Do not silently select a formula. Before modeling, establish a documented replication target and compare against saved fits/PEs or further author material as available. |
| O4 | C2 L150 returns negative LLE; C1 stores that objective. C4 L65-72 nevertheless uses `-2*stored_value + penalty` and L111-120 ranks absolute mean scores. It also fixes n=280. | Static inspection identifies an objective-sign/ranking inconsistency relative to conventional AIC/BIC. Its effect on supplied results is untested. Validate likelihood signs, retained trial counts, saved artifacts, and the reported score convention before comparison; do not silently flip reported numbers or declare the published ranking reproduced. |
| O5 | C1 L100/L136 supplies five starting values, eight lower-bound entries, and five upper-bound entries. The lambda lower bound described in P1 is not clearly represented at the fifth position. Actions are removed at L84-85 before the corresponding zero-action mask is used for feedback at L87-88; the time array is not filtered there. | Optimizer-bound dimensions and missing-trial alignment need explicit validation. No MATLAB behavior or occurrence of zero actions in the actual arrays was tested. Avoid claiming either that the distributed driver runs unchanged or that every supplied fit is invalid. |
| O6 | C1 fits punishment with context 2, whereas every punishment call in C3 L58/L61/L64/L67 uses context 1. C2 implements a reward/outcome shift and different initial values by context. | A consistent additive shift (`Q_shifted = Q_punishment + 1`, `R_shifted = R_punishment + 1`) preserves prediction errors and softmax probabilities; C2's reward and punishment decay updates also transform consistently. This is an algebraic inference conditional on consistent input coding. Verify with the actual input/saved arrays before accepting equivalence, comparing Q magnitudes, or calling it an error. |
| O7 | P1 reports a 0.22 Hz frequency step but a six-frequency ROI in section 2.10. C5 labels indices 7:12 as 4-8 Hz without supplying the input axes. | Exact frequency sampling is unresolved. Recover axes or transform settings before defining wavelets or reducing the ROI. Paper names/array indices alone do not establish identical physical frequency bins. |
| O8 | C5 expects `RevEx1_REW_FrontalChannel1..6.mat` and PUN equivalents under `code/Data/eeg`; the inspected folder contains only an empty placeholder. `bslcorrWAMat_div` was not found in the inspected code locations. C5 L83-84 references `kickers`, whose origin would have to be checked in loaded MAT variables; L288 clears variables before the self-report section later references `model` at L302. | Treat C5 as an incomplete reusable example, not a complete raw-to-statistics pipeline. Availability of required inputs/helper functions and standalone execution is unverified. Reconstruct only with documented methodological decisions; do not download or fabricate intermediates automatically. |
| O9 | Paper scalp-channel description and D2's exported 66 channels/EOG metadata differ; original human artifact/component decisions and exact digital filters are not recovered. | Resolve channel roles/reference and quantify unavoidable differences before preprocessing. A later Python implementation may be a documented method-level reproduction rather than an exact BrainVision rerun. |
| O10 | Appendix S1 could not be retrieved (HTTP 403); complete model comparison/supplementary tables and task permutations were not reviewed. | Keep those targets pending. Retry an authorized public source or user-provided copy when needed; never infer missing contents from table captions. This is a source-access limitation, not a failed project environment check. |

## Replication versus this project's additional exploration

Replication includes reproducing clearly identified original analyses, including those the authors themselves labeled exploratory. This project's separate individual-difference exploration remains unimplemented: no hypotheses, parameter-behavior correlations, parameter-FMtheta regressions, covariates, or multiplicity plan have been selected.

Before individual-difference exploration, verify model identifiability/reliability, trial and participant alignment, exclusions, EEG feature construction, and the small effective sample size. Supplied M5 parameters can be inspected as supplied estimates later, but are not proof of successful refitting or reliable individual differences. Interpret any later associations as exploratory and noncausal. New model development and game/NPC implementation remain outside scope.

## Verification performed and next work

The paper/code source review inspected P1/P2 and the five MATLAB source files, checked the small participant/event metadata, reconciled metadata exclusion counts/reasons, and documented source availability and discrepancies. It did not execute MATLAB, load MAT contents or EEG signals, reconstruct event trials, fit models, preprocess EEG, produce statistical results, or modify source data. Environment files and dependencies are unchanged.

The next planned work is [behavioral-data / EEG-event linkage and variable verification](../ROADMAP.md#4-behavioral-data-and-eeg-event-linkage), beginning with one participant. Establish the participant crosswalk, available trial-level arrays, marker representations, timestamps/sample bases, task/practice/pause boundaries, shape identity, expectation coding, and units. Update B1-B4, M4, S1, O1-O2, and any affected issue in this document with actual evidence. Do not advance automatically to preprocessing or whole-sample analysis.

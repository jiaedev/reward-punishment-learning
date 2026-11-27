# Research Roadmap

Plan reviewed: 2026-11-18.

## Purpose and maintenance

The eight milestones preserve the history of the research plan. The approved portfolio scope is complete with the limited Stage 7D comparison and the [final research report](docs/final_research_report.md). [README](README.md) introduces the research and execution setup; [Methods Mapping](docs/methods_mapping.md) owns methodological evidence, implementation details, verification and open decisions. Historical setup/loading evidence remains in [initial technical checks](docs/validation/initial_checks.md).

Update status from actual evidence. Dependencies apply to the analysis being attempted: EEG and modeling work can progress independently when their own prerequisites are met. Preserve the distinction between replication and additional exploration, including the original study's exploratory analyses. New model development and game/NPC implementation are outside scope. Keep source data read-only and the uv environment reproducible; follow [repository principles](AGENTS.md).

## Current status overview

| No. | Research milestone | Current status |
| --- | --- | --- |
| 1 | [Repository and Python environment](#1-repository-and-python-environment) | Initial setup complete; Pandas policy block recurred in the latest runtime check |
| 2 | [Minimal EEG loading](#2-minimal-eeg-loading) | Bounded technical check complete |
| 3 | [Methods review and mapping](#3-methods-review-and-mapping) | Initial review complete; ongoing maintenance |
| 4 | [Behavioral-data and EEG-event linkage](#4-behavioral-data-and-eeg-event-linkage) | Digital linkage verified for sub-s1; use-specific questions open |
| 5 | [Single-participant EEG preprocessing and quality review](#5-single-participant-eeg-preprocessing-and-quality-review) | Limited completion. Single-participant technical workflow verified. Stage 7C records the later cohort processing and the deferral of manual QC |
| 6 | [Reinforcement-learning model fitting and validation](#6-reinforcement-learning-model-fitting-and-validation) | Limited completion: restricted fits and full synthetic recovery executed; scientific-use limits retained |
| 7 | [Full-cohort core replication](#7-full-cohort-core-replication) | 23-participant technical EEG processing and the limited FMtheta comparison complete. Final report available |
| 8 | [Exploratory individual differences and interpretation](#8-exploratory-individual-differences-and-interpretation) | Deferred to future research |

## 1. Repository and Python environment

**Goal:** provide a minimal, reproducible research workspace with source data stored separately.

**Major work:** configure Git, Python 3.11, uv, locked dependencies, local/example configuration, path checking, exclusions and project documentation.

**Completion criteria:** interpreter and Python requirements agree; locking/synchronization, imports and data-path checks pass; private/environment/data files are excluded and instructions match verified commands.

**Current status:** initial setup and the 2026-11-09 CLI successes remain historically verified. The 2026-11-11 prepublication recheck again encountered a Pandas DLL policy block; the cause and remedy remain unverified ([runtime evidence](docs/methods_mapping.md#runtime-availability-on-2026-11-09)). Stage 5 saved-output verification passed independently; fresh linkage replay remains blocked in this environment.

## 2. Minimal EEG loading

**Goal:** confirm that one selected recording opens and bounded signal blocks can be read.

**Major work:** inspect format/sidecars, use lazy loading, compare dimensions and sample finite values; handle invalid paths explicitly.

**Completion criteria:** opening, sampled dimensions/finite values and sidecar comparisons pass, with scope and limitations recorded.

**Current status:** bounded sub-s1 check complete ([evidence](docs/validation/initial_checks.md#single-participant-eeg-loading)); channel roles, units, reference and scientific quality remain unvalidated.

## 3. Methods review and mapping

**Goal:** trace published methods and available source evidence to the project's implementation and validation.

**Major work:** review accessible paper/code, map behavioral/modeling/EEG/statistical methods, reconcile provenance/exclusions, and maintain issue IDs and decision rationales as work proceeds.

**Completion criteria:** the initial review records sources, implementation/execution gaps, historical evidence and unresolved questions; later methodological validation continues in the same mapping.

**Current status:** initial [review and mapping](docs/methods_mapping.md) complete; unavailable supporting material and methodological issues remain open.

## 4. Behavioral-data and EEG-event linkage

**Goal:** establish participant/trial/event correspondence and define supported variables and analysis-specific use restrictions.

**Major work:** begin with one participant; inspect array ordering, task/trial boundaries, actions versus button side, practice/missing responses, ratings, feedback meanings and timing conventions. Preserve matched, unmatched and ambiguous source records with provenance.

**Completion criteria:** reproducible linkage accounts for the inspected records; trial order and digital timing are checked; definitions, units, handling decisions and limits are evidenced for each proposed use. Unresolved fields carry explicit restrictions and downstream prerequisites instead of blocking unrelated work. Validate cohort and additional-array correspondence before those inputs are used; any later metadata correction belongs only in derivatives.

**Current status:** bounded sub-s1 verification and handoff are complete. Stage 7A later verified the cohort feedback crosswalk. Digital linkage is supported, while action/extraction semantics, physical timing and some artifact identities remain partial or unconfirmed. See the [four-domain status review](docs/methods_mapping.md#four-domain-verification-status) and [analysis-specific prerequisites](docs/methods_mapping.md#prerequisites-by-downstream-analysis).

### Linkage completion review

The detailed [criterion review](docs/methods_mapping.md#preserved-linkage-completion-review) and [downstream prerequisites](docs/methods_mapping.md#prerequisites-by-downstream-analysis) preserve the evidence and distinguish completed linkage from unresolved scientific uses. Whole-cohort execution is not required to close this bounded work.

## 5. Single-participant EEG preprocessing and quality review

**Goal:** establish a justified, inspectable EEG preprocessing procedure on one participant before expanding it.

**Major work:** verify channel roles, units, positions, reference, and acquisition history; specify digital filter/resampling settings; distinguish the ICA-preparation copy from the analysis copy; inspect artifacts and blink components; construct feedback epochs and review retained/rejected trials. Develop time-frequency, baseline, and FMtheta extraction only after the relevant source ambiguities are resolved or documented as deviations.

**Completion criteria:** settings and actual code are linked to mapping E1-E5; representative quality evidence and trial counts are available; artifact/component decisions and rejection rules are documented; time/frequency axes and baseline/ROI construction are checked when implemented. Any departure from original human ratings, filters, ICA, or wavelets is explicit. A successful import alone cannot satisfy these criteria.

**Current status: limited completion.** Work units 1-10 are accepted within their authorized technical/review scope, and the [completion review](docs/methods_mapping.md#single-participant-eeg-completion-review) is complete. The sub-s1 workflow and all-trial core FMtheta estimates are technically verified; manual artifact adjudication is deferred under the final scope. The later cohort technical processing and limited comparison are documented under Stage 7. Original-method, channel/reference and physical-timing uncertainties are documented use limits, not resolved findings.

### Stage 5 work units

These are the original eleven work units, distinct from the eight project milestones. Detailed execution evidence belongs in Methods Mapping; completion applies only to the stated scope.

| Unit | Completion focus | Current status |
| --- | --- | --- |
| 1. Channel, unit and reference review | Separate confirmed properties from assumptions and unresolved interpretation. | Bounded review complete; physical calibration/roles/reference unresolved. |
| 2. Recording continuity and boundaries | Record supported junctions, continuity limits and processing options. | Bounded review complete; nine-block policy is a trial assumption. |
| 3. Raw-signal quality baseline | Preserve representative quality evidence and distinguish candidates from exclusions. | Baseline and focused diagnostics complete; no channel/trial exclusions decided. |
| 4. Preprocessing settings and decisions | Specify the authorized settings and hold undecided choices. | Trial configuration approved; subsequent component decision recorded in unit 7. Final scientific adoption and trial rejection remain open. |
| 5. Two-branch implementation and validation | Preserve source data, trace both branches, compare signals/coordinates and review pre-ICA artifact candidates. | Trial implementation/technical validation complete and accepted; selected pre-ICA review complete. Final training eligibility and full human screening remain open ([outcome](docs/methods_mapping.md#work-unit-outcome-and-ica-handoff-gate)). |
| 6. ICA and component review | Check convergence and evidence for candidate components, including limits of reproducing trained-rater judgment. | Limited fit/component review and temporary comparisons complete; researcher selected four components for unit 7 ([evidence](docs/methods_mapping.md#saved-ica-physiology-review-and-temporary-removal-comparison)). |
| 7. Apply cleaning to analysis signal | Verify compatible transfer, intended removal and residual artifacts. | Approved IC04/05/07/15 joint removal and bounded checks complete; IC00/01 retained. Residual transient flagged ([evidence](docs/methods_mapping.md#authorized-four-component-removal-and-analysis-copy)). |
| 8. Feedback epoch construction and QC | Preserve trial correspondence, time axes and justified condition-wise retention/exclusions. | Planned technical construction/QC scope complete and accepted; all epochs archived without rejection. Final boundary/artifact retention remains undecided ([evidence](docs/methods_mapping.md#feedback-epoch-construction-and-quality-review)). |
| 9. Time-frequency and FMtheta setting validation | Define physical axes and calculation order; resolve/document O7/O8 differences. | Planned review/validation scope complete and accepted; trial configuration approved. Original-axis/helper uncertainty remains ([evidence](docs/methods_mapping.md#time-frequency-settings-and-support-validation)). |
| 10. Single-participant TFR and FMtheta | Validate axes, units, baseline/ROI and edge effects for retained trial-level measurements. | Planned real-data pilot and all-trial core computation technically complete and accepted; flags preserved, final inclusion undecided ([evidence](docs/methods_mapping.md#trial-fmtheta-computation-and-real-data-validation)). |
| 11. Stage 5 completion review | Integrate reproducibility, QC, retention, deviations and limits before cohort expansion. | Completion review complete; milestone judged limited completion. Final trial-use policy and cohort gates remain pending ([criteria](docs/methods_mapping.md#completion-criteria-and-reproducibility-assessment)). |

## 6. Reinforcement-learning model fitting and validation

**Goal:** obtain defensible fitted parameters and trial-level expectations/PEs from established models, with their numerical and inferential limits understood before individual-difference analysis.

**Major work:**

- Use validated behavioral inputs and a documented analysis cohort. Begin with one participant before expanding model fits.
- Resolve or explicitly document the paper/code decay-equation discrepancy, objective/fit-score conventions, optimizer bounds, missing-trial handling, punishment recoding, and initialization before adopting a model implementation (mapping M1-M5 and O3-O6).
- Implement the justified existing candidate models and likelihoods with reproducible seeds, parameter bounds, multiple starts, convergence checks, and a documented optimizer. No new model development is assumed.
- Examine convergence, boundary estimates, stability across starts, and model comparison using consistent likelihood signs and actual retained trial counts. Distinguish source-compatible score reproduction from conventional AIC/BIC if necessary.
- Design and run appropriate simulation-based checks of parameter recovery, identifiability, and model distinguishability to the extent needed for the selected models and individual-difference claims. Compare behavior simulated from fitted models with observed behavioral patterns.
- Compare validated fitted parameters and Q/PE outputs with available supplied estimates or original summaries only after participant/trial correspondence is established. Record differences and any untestable parts.

**Completion criteria:** the implemented model equations and coding choices are traceable; relevant numerical checks and fitting runs have actually passed or their failures/limits are documented; fit statistics use a stated convention; convergence/stability and selected recovery/behavioral-simulation checks are reported; parameters and trial-level Q/PEs preserve validated IDs and trial order. State which parameters/models are sufficiently supported for downstream use. A limited candidate set or weak recovery narrows the claims rather than being treated as complete model comparison or reliable individual differences.

**Current status: limited completion.** Synthetic kernel/optimizer checks and [restricted sub-s1 trial fits](docs/methods_mapping.md#restricted-sub-s1-fitting-and-optimizer-quality-review) for M1/M5/M2/M4 are complete within their approved scopes. All original trials/IDs were retained; software termination, feasible descent and boundary behavior were reviewed separately. Selected results passed bounded numerical checks but are not final scientific estimates. The [1600-history synthetic recovery study](docs/methods_mapping.md#full-synthetic-recovery-and-declared-domain-regression) is executed with quality-pending cases and region-dependent recovery. Final scientific adoption and milestone review remain pending; M3 actual fitting, physical action/extraction claims, saved-fit provenance and cohort readiness remain gated.

## 7. Full-cohort core replication

**Goal:** document the technical reproduction of public behavioral and EEG data and complete one limited group comparison of feedback valence and FMtheta across the two learning tasks.

**Major work:** preserve the cohort linkage and EEG measurements, then execute the approved task-by-valence comparison and its fixed QC and method sensitivity checks. Cohort RL fitting and both PE–EEG analyses are deferred.

**Completion criteria:** the actual cohort and retained-trial counts are justified; execution is reproducible from recorded inputs, environment, and settings; outputs and checks are linked to mapping rows; original-versus-reproduced estimates and methodological differences are reported with uncertainty and limitations. Do not require a matching p value or effect direction as a condition of an honest completed replication attempt. Claims cover only the analyses actually attempted and validated.

**Current status:** 7A inventory and digital feedback crosswalk assessed. The [cohort evidence](docs/methods_mapping.md#cohort-inventory-and-analysis-readiness) covers 26 recordings and 23 linked behavioral cells. Expectation correspondence depends on task order. The [sub-s1 predictive check](docs/methods_mapping.md#sub-s1-fitted-model-predictive-check) is complete within 7B. The approved scope defers cohort fitting and manual trial adjudication to future research. The limited Stage 7D comparison has been executed and independently verified. The [final report](docs/final_research_report.md) explains its evidential scope and limitations.

| Work unit | Inputs and work | Deliverable and completion criterion |
| --- | --- | --- |
| 7A. Inventory and correspondence | Compare events, metadata and candidate MAT cells by content. | Reproducible participant/task/feedback references and field-specific holds. Inventory complete within this scope. |
| 7B. Behavioral adequacy and fitting readiness | Use saved sub-s1 fits for a task-order-aware predictive check. Review anonymous action coding, model scope and optimizer-quality policy before cohort fitting. | Sub-s1 observed/simulated summaries executed. Review model use before approving cohort scope and quality-labeled, keyed fits. |
| 7C. EEG extension and QC | Use 7A feedback coordinates and participant-specific channel, block, ICA and artifact evidence. | [Metadata/epoch geometry preflight and QC plan](docs/methods_mapping.md#cohort-eeg-preprocessing-and-qc-readiness) complete. [Sub-s2 pre-ICA pilot](docs/methods_mapping.md#sub-s2-pre-ica-pilot) complete, including sub-s1 and sub-s8 regressions. [Sub-s2 training-window review](docs/methods_mapping.md#sub-s2-ica-training-data-review) complete. [Sub-s2 trial Infomax and component diagnostics](docs/methods_mapping.md#sub-s2-trial-infomax-and-component-diagnostics) complete. [Seed stability and temporary removal assessment](docs/methods_mapping.md#sub-s2-seed-stability-and-temporary-removal-assessment) complete. [Approved sub-s2 cleaning, epoch QC and pointwise FMtheta](docs/methods_mapping.md#sub-s2-approved-ica-cleaning-feedback-epochs-and-pointwise-fmtheta) technically verified. [Common processing and support-specific trial-use policy](docs/methods_mapping.md#approved-cohort-eeg-processing-and-trial-use-policy) approved. [First batch sub-s3 and sub-s8](docs/methods_mapping.md#first-cohort-batch-through-ica-removal-review) completed preparation, first ICA and temporary removal review. [Approved cleaning and endpoint QC](docs/methods_mapping.md#first-batch-cleaning-and-endpoint-qc) complete for sub-s3 and sub-s8. [Second batch sub-s4, sub-s11 and sub-s22](docs/methods_mapping.md#second-cohort-batch-through-ica-removal-review) completed through temporary removal comparisons. [Second-batch cleaning and grouped endpoint QC](docs/methods_mapping.md#second-batch-cleaning-and-endpoint-qc) complete for the three approved transfers. [Third batch sub-s6, sub-s13, sub-s19 and sub-s26](docs/methods_mapping.md#third-cohort-batch-through-ica-removal-review) completed through temporary removal review. [Third-batch cleaning and endpoint QC](docs/methods_mapping.md#third-batch-cleaning-and-endpoint-qc) complete for sub-s6, sub-s13 and sub-s19. [Sub-s26 approved transfer](docs/methods_mapping.md#sub-s26-approved-transfer-and-third-batch-completion) completed the third batch (eleven participants technically validated through that batch). [Fourth-batch ICA removal review](docs/methods_mapping.md#fourth-cohort-batch-through-ica-removal-review) complete for all four participants. [Fourth-batch approved transfers and focused review](docs/methods_mapping.md#fourth-batch-approved-transfers-and-focused-review) technically complete for sub-s10 and sub-s14. [Fourth batch completion and fifth batch approved transfers](docs/methods_mapping.md#fourth-batch-completion-and-fifth-batch-approved-transfers) complete for sub-s20, sub-s25, sub-s12 and sub-s16. [Fifth-batch ICA removal review](docs/methods_mapping.md#fifth-cohort-batch-through-ica-removal-review) complete for all four participants. [Sub-s15 and sub-s23 focused approval review](docs/methods_mapping.md#sub-s15-and-sub-s23-focused-approval-review) complete. [Final-batch ICA removal review](docs/methods_mapping.md#final-cohort-batch-through-ica-removal-review) complete for sub-s17, sub-s18, sub-s21 and sub-s24. [Endpoint QC handoff](docs/methods_mapping.md#cohort-endpoint-qc-handoff-readiness) checked initially with seventeen participants technically validated. [Final approved transfers and cohort QC handoff](docs/methods_mapping.md#final-batch-approved-transfers-and-cohort-qc-handoff) produced the initial 21 compatible masked reviews. [Complete cohort technical processing and QC handoff](docs/methods_mapping.md#complete-cohort-technical-processing-and-qc-handoff) verified 23 participants and 12,880 trials. Technical processing is complete. Human pilot ratings and final manual endpoint adjudication are deferred. |
| 7D. Limited valence–FMtheta comparison | Assemble the verified trial inputs and use the [approved analysis plan](docs/methods_mapping.md#approved-limited-valencefmtheta-comparison). | [Executed and verified](docs/methods_mapping.md#executed-limited-cohort-feedback-valence-comparison). The public input, participant-level interaction, confidence intervals, all fixed sensitivities and denominators are available. |

## 8. Exploratory individual differences and interpretation

**Goal:** explore how supported individual learning parameters relate to behavioral performance and feedback-related FMtheta, separately from original-study replication.

**Major work:** use what the replication and model validation establish to choose research questions, parameters, behavioral/EEG measures, and statistical methods. Document the exploratory analysis plan before executing those analyses; examine uncertainty, sample limitations, parameter reliability, exclusions, and multiplicity; interpret results in light of method and model limitations.

**Completion criteria:** the chosen exploratory questions and procedures are justified and clearly labeled; actual results and uncertainty are reported alongside null/inconclusive findings and sensitivity checks where warranted; replication and new exploration remain distinguishable; unsupported parameters are not treated as reliable individual traits. Associations are not interpreted as causal or confirmatory discoveries.

**Current status:** deferred to future research. Questions and statistical choices await reliable model estimates, usable EEG measures and an assessed effective sample size.

## Immediate next work and update rule

The portfolio README and final research report complete the approved scope. Stage 5 and Stage 6 retain limited completion. Manual artifact adjudication, cohort model fitting, PE–EEG and individual differences remain future research.

After each authorized work unit, record methods, executed checks and decisions in Methods Mapping, then update this roadmap's status and README's public instructions where affected.

# Research Roadmap

Plan reviewed: 2026-11-05.

## Purpose and maintenance

This is a revisable research plan, not a fixed schedule or a guarantee that every original analysis can be reproduced. It extends the original seven-part plan by making reinforcement-learning model fitting and validation an independent milestone before full-cohort core replication. No deadlines or durations are assigned.

The numbered order is a working guide. Progress depends on verified inputs and documented methodological decisions; return to earlier work when new evidence requires it. Behavioral modeling can proceed alongside EEG work once its own input requirements are met, without implying that EEG preprocessing or whole-cohort analysis is complete. Completing or editing this plan does not authorize automatic progression to another task.

Update this roadmap when scope, dependencies, completion criteria, or actual progress changes. Change a status only when supporting work has been performed and recorded. Planned validation is not a completed check; an unresolved issue may require a documented deviation or a narrower replication claim.

Document responsibilities:

- [README](README.md): research introduction, methodology overview, and setup/execution instructions.
- This roadmap: research goals, major work, completion criteria, dependencies, and current progress.
- [Historical technical validation](docs/validation/initial_checks.md): preserved environment and bounded EEG loading evidence; not a second progress tracker.
- [Methods-to-Implementation Mapping](docs/methods_mapping.md): the living record of paper/code evidence, actual settings and implementation paths, executed verification, differences, uncertainty, and decision rationale. Keep detailed methods and issue resolutions there rather than duplicating them in this plan.

Preserve the separation between replication and this project's additional exploration. Replicating an analysis the original authors labeled exploratory does not make it confirmatory. Treat original data and distributed code as read-only, retain a reproducible uv environment, and keep large data/intermediate artifacts outside Git. Developing a new learning model and game/NPC implementation are outside the research plan.

## Current status overview

| No. | Research milestone | Current status | Evidence or limitation |
| --- | --- | --- | --- |
| 1 | [Repository and Python environment](#1-repository-and-python-environment) | Initial setup complete | Environment, imports, path configuration, and Git exclusions verified; recorded in the [technical validation record](docs/validation/initial_checks.md#environment-and-data-access) and commit `13d364b`. |
| 2 | [Minimal EEG loading](#2-minimal-eeg-loading) | Bounded technical check complete | One sub-s1 recording opened and three short signal blocks read; recorded in the [technical validation record](docs/validation/initial_checks.md#single-participant-eeg-loading) and commit `c0138ad`. No EEG quality or scientific inclusion claim. |
| 3 | [Methods review and mapping](#3-methods-review-and-mapping) | Initial review and mapping complete; ongoing maintenance | Sources, current implementation gaps, and O1-O10 issues are documented. Open questions and unavailable material remain unresolved. |
| 4 | [Behavioral-data and EEG-event linkage](#4-behavioral-data-and-eeg-event-linkage) | Not implemented or executed | Metadata dictionary review and exclusion-count reconciliation do not establish participant/trial linkage. |
| 5 | [Single-participant EEG preprocessing and quality review](#5-single-participant-eeg-preprocessing-and-quality-review) | Not implemented or executed | Loading success does not establish artifact control, channel validity, or usable FMtheta features. |
| 6 | [Reinforcement-learning model fitting and validation](#6-reinforcement-learning-model-fitting-and-validation) | Not implemented or executed | Existing model source and supplied parameter columns have been reviewed; no project fits, recovery checks, or model comparison exist. |
| 7 | [Full-cohort core replication](#7-full-cohort-core-replication) | Not implemented or executed | No whole-cohort EEG processing or original scientific result has been reproduced. |
| 8 | [Exploratory individual differences and interpretation](#8-exploratory-individual-differences-and-interpretation) | Not implemented or executed | Specific exploratory hypotheses, metrics, and statistical procedures remain undecided. |

The recorded implementation commits are `13d364b` (`chore: initialize research environment`) and `c0138ad` (`feat: add single-participant EEG loading check`). The methodological mapping retains `c0138ad` as its source-review baseline. These identifiers document existing work; they do not imply that the mapping, this roadmap, or future analyses have been committed or executed. No commit or push is created automatically.

## 1. Repository and Python environment

**Goal:** provide a minimal, reproducible research workspace while keeping original data separate.

**Major work:** configure the local Git repository, Python 3.11 and a project-specific uv environment; declare and lock the necessary dependencies; provide local/example data configuration, a directory-existence check, Git exclusions, README, and agent working principles.

**Completion criteria:** Python requirements and interpreter agree; dependency locking/synchronization and required imports succeed; the configured dataset directory is accessible; the environment/local configuration are ignored while project files remain eligible for tracking; instructions reflect commands actually checked.

**Current status:** initial setup complete. The [technical validation record](docs/validation/initial_checks.md#environment-and-data-access) records successful `uv lock --check`, `uv sync --locked`, imports, directory validation, and Git-ignore checks on 2026-11-05. These historical checks were not rerun for this documentation change. Dataset-wide integrity and scientific validity are not established by environment setup.

## 2. Minimal EEG loading

**Goal:** establish that one selected recording can be opened and that small signal blocks can be read using the project environment.

**Major work:** inspect the selected recording's format and small sidecars, use a lazy reader without preprocessing, inspect dimensions, and read bounded intervals. Retain clear failure behavior for invalid file paths.

**Completion criteria:** the chosen file opens, expected block dimensions and finite values are checked, basic dimensions are compared with sidecar declarations, and the precise verification limits are documented. No cohort inclusion or signal-quality conclusion is implied.

**Current status:** bounded technical check complete for sub-s1 using [scripts/check_eeg_loading.py](scripts/check_eeg_loading.py). Recorded observations: 66 exported channels, 1,024 Hz, 4,702,208 samples per channel, 4,592 seconds, and 1,704 annotations whose meanings are unvalidated. Beginning/middle/end 1-second blocks were finite with shape `(66, 1024)`. No new signal reads were performed for this roadmap. Channel roles, physical units, reference, positions, and artifacts remain unverified; see mapping E1/O9.

## 3. Methods review and mapping

**Goal:** make the relationship between published methods, public source code, available data, and the project's actual implementation traceable.

**Major work:** inspect the paper and accessible supporting material; map behavioral, modeling, EEG, and statistical procedures to source locations; reconcile dataset provenance and participant exclusion metadata; record ambiguity and differences without silently resolving them.

**Completion criteria for the initial review:** relevant accessible sources and their locations are recorded; implementation/execution gaps are explicit; existing loading evidence is distinguished from scientific analysis; unresolved questions and source-access limitations have stable issue IDs. This does not require every issue to be resolved or mark later methodological validation complete.

**Current status:** the initial source review and [mapping](docs/methods_mapping.md) are complete as documentation. At metadata level, 26 participant rows and three exclusion entries agree with the paper's final count of 23; an analytical participant/index crosswalk is not implemented. Five MATLAB source files were inspected without execution. Appendix S1 retrieval returned HTTP 403, and demographic, modeling, and EEG-method issues remain open.

**Continuing responsibility:** update the same mapping rows and issue register before and after implementing each relevant method. Preserve original source references, commit context, historical observations, and the evidence behind any resolution or deviation. This responsibility continues through replication and exploration.

## 4. Behavioral-data and EEG-event linkage

**Goal:** establish the meaning and alignment of participant IDs, behavioral trials, and EEG events before fitting models or making epochs.

**Major work:** begin with one participant; identify available trial-level inputs and saved-array ordering; map participant IDs to array indices; inspect actual marker representations, timestamps, sample indexing, practice/task/pause boundaries, missing responses, shape identity, feedback valence, expectation codes, and RT units. Compare observed values with source definitions and preserve task-specific consequence meanings.

**Completion criteria:** a reproducible linkage procedure accounts for matched, missing, duplicate, or ambiguous records for the inspected participant; variable definitions and units are evidenced; trial order and timing conventions are checked; handling decisions and remaining limits are recorded. A cohort crosswalk must be validated for the participants used before any cohort fitting or replication. Metadata corrections, if justified later, apply only to derived representations.

**Current status:** not implemented or executed. Reading an event dictionary and counting participant exclusions did not validate event streams or MAT-array contents. Mapping B1-B4, M4, S1, and O1-O2 identify the immediate work; relevant modeling alignment concerns in O5-O6 also need resolution before use.

## 5. Single-participant EEG preprocessing and quality review

**Goal:** establish a justified, inspectable EEG preprocessing procedure on one participant before expanding it.

**Major work:** verify channel roles, units, positions, reference, and acquisition history; specify digital filter/resampling settings; distinguish the ICA-preparation copy from the analysis copy; inspect artifacts and blink components; construct feedback epochs and review retained/rejected trials. Develop time-frequency, baseline, and FMtheta extraction only after the relevant source ambiguities are resolved or documented as deviations.

**Completion criteria:** settings and actual code are linked to mapping E1-E5; representative quality evidence and trial counts are available; artifact/component decisions and rejection rules are documented; time/frequency axes and baseline/ROI construction are checked when implemented. Any departure from original human ratings, filters, ICA, or wavelets is explicit. A successful import alone cannot satisfy these criteria.

**Current status:** not implemented or executed. No filtering, resampling, re-referencing, ICA, epoching, or FMtheta extraction has run. Mapping O7-O9 records unresolved axes, missing intermediates/helpers, and channel/preprocessing questions. The missing original materials may constrain exact reproduction; do not fabricate them.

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

**Current status:** not implemented or executed. Supplied `M5_*` columns and static MATLAB source inspection are not new parameter estimation or model validation. No project model fits, simulations, recovery checks, or selected-model result exist. Exact validation procedures remain to be specified and justified in the mapping before execution.

## 7. Full-cohort core replication

**Goal:** reproduce the selected core behavioral, modeling-related, EEG, and statistical results across a justified analysis cohort, with transparent comparison to the original study.

**Major work:** expand validated linkage and EEG procedures to eligible participants; reuse validated model fitting/outputs; track participant/trial exclusions and QC; derive the specified FMtheta measures; run the selected original contrasts and regression/statistical procedures. Compare methods and numerical results with the paper and accessible original artifacts. Keep analyses originally labeled exploratory identifiable as such.

**Completion criteria:** the actual cohort and retained-trial counts are justified; execution is reproducible from recorded inputs, environment, and settings; outputs and checks are linked to mapping rows; original-versus-reproduced estimates and methodological differences are reported with uncertainty and limitations. Do not require a matching p value or effect direction as a condition of an honest completed replication attempt. Claims cover only the analyses actually attempted and validated.

**Current status:** not implemented or executed. The metadata target of 23 participants is not an independently validated cohort. No whole-cohort EEG pipeline, original statistical test, or scientific replication result has run. This work depends on validated linkage, EEG methods, and model outputs, with relevant unresolved mapping issues addressed or explicitly reflected in scope.

## 8. Exploratory individual differences and interpretation

**Goal:** explore how supported individual learning parameters relate to behavioral performance and feedback-related FMtheta, separately from original-study replication.

**Major work:** use what the replication and model validation establish to choose research questions, parameters, behavioral/EEG measures, and statistical methods. Document the exploratory analysis plan before executing those analyses; examine uncertainty, sample limitations, parameter reliability, exclusions, and multiplicity; interpret results in light of method and model limitations.

**Completion criteria:** the chosen exploratory questions and procedures are justified and clearly labeled; actual results and uncertainty are reported alongside null/inconclusive findings and sensitivity checks where warranted; replication and new exploration remain distinguishable; unsupported parameters are not treated as reliable individual traits. Associations are not interpreted as causal or confirmatory discoveries.

**Current status:** not implemented or executed. No specific hypotheses, correlation/regression procedure, covariate set, or multiplicity strategy has been selected or tested. Decisions remain contingent on verified data, defensible model estimates, usable EEG features, and the effective sample size.

## Immediate next work and update rule

The next planned research work is behavioral-data / EEG-event linkage and variable verification for one participant. Creating this roadmap performs none of that research work and changes no analysis code or original data.

After an authorized work unit, update the relevant mapping rows with actual methods, execution evidence, differences, and issue decisions; update this roadmap's status only to the extent that its criteria are met; and update README's public summary and execution instructions when needed. Preserve uncertainty instead of converting a planned check into a completed result. Commit only after an explicit user request, and never push automatically.

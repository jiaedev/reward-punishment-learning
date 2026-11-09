# Research Roadmap

Plan reviewed: 2026-11-09.

## Purpose and maintenance

This is a revisable eight-milestone research plan, not a fixed schedule. [README](README.md) introduces the research and execution setup; [Methods Mapping](docs/methods_mapping.md) owns methodological evidence, implementation details, verification and open decisions. Historical setup/loading evidence remains in [initial technical checks](docs/validation/initial_checks.md).

Update status from actual evidence. Dependencies apply to the analysis being attempted: EEG and modeling work can progress independently when their own prerequisites are met. Preserve the distinction between replication and additional exploration, including the original study's exploratory analyses. New model development and game/NPC implementation are outside scope. Keep source data read-only and the uv environment reproducible; follow [repository principles](AGENTS.md).

## Current status overview

| No. | Research milestone | Current status |
| --- | --- | --- |
| 1 | [Repository and Python environment](#1-repository-and-python-environment) | Initial setup complete; current CLI recheck passed |
| 2 | [Minimal EEG loading](#2-minimal-eeg-loading) | Bounded technical check complete |
| 3 | [Methods review and mapping](#3-methods-review-and-mapping) | Initial review complete; ongoing maintenance |
| 4 | [Behavioral-data and EEG-event linkage](#4-behavioral-data-and-eeg-event-linkage) | Digital linkage verified for sub-s1; use-specific questions open |
| 5 | [Single-participant EEG preprocessing and quality review](#5-single-participant-eeg-preprocessing-and-quality-review) | Not implemented or executed |
| 6 | [Reinforcement-learning model fitting and validation](#6-reinforcement-learning-model-fitting-and-validation) | Not implemented or executed |
| 7 | [Full-cohort core replication](#7-full-cohort-core-replication) | Not implemented or executed |
| 8 | [Exploratory individual differences and interpretation](#8-exploratory-individual-differences-and-interpretation) | Not implemented or executed |

## 1. Repository and Python environment

**Goal:** provide a minimal, reproducible research workspace with source data stored separately.

**Major work:** configure Git, Python 3.11, uv, locked dependencies, local/example configuration, path checking, exclusions and project documentation.

**Completion criteria:** interpreter and Python requirements agree; locking/synchronization, imports and data-path checks pass; private/environment/data files are excluded and instructions match verified commands.

**Current status:** initial setup remains historically verified. Current Pandas import and linkage/timing CLI rechecks passed; the earlier policy-block cause remains unidentified ([runtime evidence](docs/methods_mapping.md#runtime-availability-on-2026-11-09)).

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

**Current status:** bounded sub-s1 verification and handoff are complete; the broader milestone remains in progress pending research decisions. Digital linkage is supported; action/extraction semantics, physical timing and some artifact identities remain partial or unconfirmed. See the [four-domain status review](docs/methods_mapping.md#four-domain-verification-status) and [analysis-specific prerequisites](docs/methods_mapping.md#prerequisites-by-downstream-analysis).

### Linkage completion review

The detailed [criterion review](docs/methods_mapping.md#preserved-linkage-completion-review) and [downstream prerequisites](docs/methods_mapping.md#prerequisites-by-downstream-analysis) preserve the evidence and distinguish completed linkage from unresolved scientific uses. Whole-cohort execution is not required to close this bounded work.

## 5. Single-participant EEG preprocessing and quality review

**Goal:** establish a justified, inspectable EEG preprocessing procedure on one participant before expanding it.

**Major work:** verify channel roles, units, positions, reference, and acquisition history; specify digital filter/resampling settings; distinguish the ICA-preparation copy from the analysis copy; inspect artifacts and blink components; construct feedback epochs and review retained/rejected trials. Develop time-frequency, baseline, and FMtheta extraction only after the relevant source ambiguities are resolved or documented as deviations.

**Completion criteria:** settings and actual code are linked to mapping E1-E5; representative quality evidence and trial counts are available; artifact/component decisions and rejection rules are documented; time/frequency axes and baseline/ROI construction are checked when implemented. Any departure from original human ratings, filters, ICA, or wavelets is explicit. A successful import alone cannot satisfy these criteria.

**Current status:** not implemented or executed. Channel/preprocessing and epoch requirements remain open; see [EEG mapping](docs/methods_mapping.md#eeg-mapping) and [analysis prerequisites](docs/methods_mapping.md#prerequisites-by-downstream-analysis).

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

**Current status:** not implemented or executed. Supplied estimates are not validated project fits; behavioral inputs, modeling decisions and validation procedures remain pending ([model mapping](docs/methods_mapping.md#computational-modeling-mapping)).

## 7. Full-cohort core replication

**Goal:** reproduce the selected core behavioral, modeling-related, EEG, and statistical results across a justified analysis cohort, with transparent comparison to the original study.

**Major work:** expand validated linkage and EEG procedures to eligible participants; reuse validated model fitting/outputs; track participant/trial exclusions and QC; derive the specified FMtheta measures; run the selected original contrasts and regression/statistical procedures. Compare methods and numerical results with the paper and accessible original artifacts. Keep analyses originally labeled exploratory identifiable as such.

**Completion criteria:** the actual cohort and retained-trial counts are justified; execution is reproducible from recorded inputs, environment, and settings; outputs and checks are linked to mapping rows; original-versus-reproduced estimates and methodological differences are reported with uncertainty and limitations. Do not require a matching p value or effect direction as a condition of an honest completed replication attempt. Claims cover only the analyses actually attempted and validated.

**Current status:** not implemented or executed. Cohort correspondence, selected EEG/model procedures and scientific comparisons remain pending ([prerequisites](docs/methods_mapping.md#prerequisites-by-downstream-analysis)).

## 8. Exploratory individual differences and interpretation

**Goal:** explore how supported individual learning parameters relate to behavioral performance and feedback-related FMtheta, separately from original-study replication.

**Major work:** use what the replication and model validation establish to choose research questions, parameters, behavioral/EEG measures, and statistical methods. Document the exploratory analysis plan before executing those analyses; examine uncertainty, sample limitations, parameter reliability, exclusions, and multiplicity; interpret results in light of method and model limitations.

**Completion criteria:** the chosen exploratory questions and procedures are justified and clearly labeled; actual results and uncertainty are reported alongside null/inconclusive findings and sensitivity checks where warranted; replication and new exploration remain distinguishable; unsupported parameters are not treated as reliable individual traits. Associations are not interpreted as causal or confirmatory discoveries.

**Current status:** not implemented or executed. Questions and statistical choices await reliable model estimates, usable EEG measures and an assessed effective sample size.

## Immediate next work and update rule

With native window geometry checked, review EEG channel/acquisition, physical continuity and remaining epoch requirements independently of action semantics. In parallel planning, seek action/response provenance and assess unresolved handling choices before model use. Follow the [analysis-specific prerequisites](docs/methods_mapping.md#prerequisites-by-downstream-analysis); no correction, exclusion or restricted scientific use is selected by this plan.

After each authorized work unit, record methods, executed checks and decisions in Methods Mapping, then update this roadmap's status and README's public instructions where affected.

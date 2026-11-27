"""Produce participant-scoped ICA diagnostics and review temporary subtraction effects."""
import argparse
from pathlib import Path

import mne

from assess_sub_s2_removal import evaluate
from diagnose_sub_s2_ica import diagnostics
from fit_ica_trial import rows, write_json
from run_cohort_eeg import PROJECT
from validate_clean_epochs import digest, read


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage",choices=["diagnose","effects"])
    parser.add_argument("spec",type=Path)
    parser.add_argument("participant")
    parser.add_argument("--focused",action="store_true",help="Compare the documented conservative subset only.")
    args=parser.parse_args()
    spec=read(args.spec)[args.participant]
    base,out=(PROJECT/spec[k] for k in ("derivative","public"))
    stage=spec.get("ica_stage","ica")
    if Path(stage).name!=stage or not (stage=="ica" or stage.startswith("ica-")):
        raise ValueError("Invalid ICA attempt name")
    public=out/stage
    model_path=base/stage/"trial-ica.fif"
    fit=read(public/"fit_checks.json")
    assert fit["status"]=="complete" and digest(model_path)==fit["model_sha256"]
    if args.stage=="diagnose":
        settings=read(public/"settings.json")
        diagnostics(public,model_path,base/"prepare/ica_input.npy",args.participant,
                    [(h["start"],h["stop"]) for h in settings["held"]])
        write_json(public/"diagnostics_complete.json",dict(status="complete",
            model_sha256=fit["model_sha256"], review_state="participant review pending"))
        return
    proposal=read(out/("focused_proposal.json" if args.focused else "review_proposal.json"))
    assert proposal["model_sha256"]==fit["model_sha256"] and proposal["participant"]==args.participant
    components=rows(public/"components/components.tsv")
    ids=proposal["candidates"]
    if not ids:
        write_json(out/"review_ready.json",dict(status="awaiting_remove_none_approval",
            model_sha256=fit["model_sha256"], candidates=[]))
        return
    model=mne.preprocessing.read_ica(model_path,verbose="ERROR")
    assert all(isinstance(i,int) and 0<=i<model.n_components_ for i in ids) and len(set(ids))==len(ids)
    targets=list(dict.fromkeys(components[i]["peak_channel"] for i in ids))
    summary=read(out/"prepare/summary.json")
    assert digest(base/"prepare/analysis_input.npy")==summary["provenance"]["output_sha256"]["analysis_input.npy"]
    output=out/"focused" if args.focused else out
    if args.focused:
        output.mkdir(exist_ok=True)
    evaluate(output=output,prep=base/"prepare",pilot=out/"prepare",fit=public,model=model,ids=ids,
             targets=targets,historical_burst=False,individual=not args.focused)
    write_json(output/"review_ready.json",dict(status="awaiting_participant_removal_approval",model_sha256=fit["model_sha256"],
        candidates=ids,assessment_sha256=digest(output/"temporary_effects/assessment.json")))


if __name__=="__main__":
    main()


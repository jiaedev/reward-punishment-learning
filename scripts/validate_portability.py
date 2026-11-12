"""Small portability fixtures only: no optimizer, ICA, EEG or recovery study run."""
import argparse,csv,json,shutil,sys,tempfile,importlib.util
from pathlib import Path
import numpy as np
from backup_project import sha,verify,check_historical
import recovery_full as full
import audit_recovery_full as audit
from fit_q_learning import full_parameters,specification
from q_learning import q_learning
from recovery_pilot import save
ROOT=Path(__file__).resolve().parent.parent


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--report",type=Path,required=True)
    args=parser.parse_args()
    if args.report.exists():raise FileExistsError(args.report)
    checks={}
    for p in (ROOT/"scripts").glob("*.py"):compile(p.read_text(encoding="utf-8"),str(p),"exec")
    checks["all_scripts_compile"]=True
    with tempfile.TemporaryDirectory() as temporary:
        temp=Path(temporary);clone=temp/"clone";clone.mkdir()
        shutil.copytree(ROOT/"scripts",clone/"scripts",ignore=shutil.ignore_patterns("__pycache__"))
        for rel in ("results/stage6-sub-s1-trial-v2/summary.json","results/stage6-domain-regression/verification.json"):
            target=clone/rel;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/rel,target)
        spec=importlib.util.spec_from_file_location("portable_full",clone/"scripts/recovery_full.py")
        full=importlib.util.module_from_spec(spec);spec.loader.exec_module(full)
        full.configure(temp/"new-run",temp/"missing-pilot",False)
        contract=full.manifest()
        assert contract["pilot_manifest_sha256"] is None
        assert not (clone/"results/stage6-recovery-pilot").exists()
        # Exercise the real generation/checkpoint path but replace the optimizer.
        (temp/"new-run").mkdir()
        calls=[]
        def fake_fit(seq,model,a,f,true_nll,m1,out):
            calls.append(model)
            active=[2.,.5]+([.3] if model!=1 else [])
            nll=q_learning(full_parameters(active,model),model,a,f,seq["context"]).negative_log_likelihood
            return dict(model=model,status="finite_diagnostics_passed",
                selected=dict(parameters_active=active,nll=nll),successes=10,
                limited_restarts=[],boundary_parameters=[],checks=[],elapsed_seconds=0.,
                nll_spread=0.,aic=2*nll+2*len(active),bic=2*nll+len(active)*np.log(280))
        full.fit_one=fake_fit
        item=full.worker(full.design()[0],0)
        assert calls==[1,2,4,5] and not item["reused_pilot"]
        full.worker(full.design()[0],0)
        assert len(calls)==4
        checks["public_checkout_no_private_pilot_and_new_output"]=True
        checks["completed_fixture_resume_no_duplicate_fit"]=True
        checks["fixture_fitter_was_mocked_no_optimization"]=True

        project=temp/"restored";project.mkdir();external=temp/"raw";external.mkdir()
        (project/"config.local.json").write_text(json.dumps(dict(data_root=str(external))))
        payload=project/"data/derivatives/sub-s1/test.bin";payload.parent.mkdir(parents=True);payload.write_bytes(b"fixture")
        raw=external/"input.bin";raw.write_bytes(b"original")
        e=dict(project_path="data/derivatives/sub-s1/test.bin",original_absolute_path="Z:/old/project/test.bin",size=7,sha256=sha(payload),backup_path="01-eeg-derivatives/data/derivatives/sub-s1/test.bin")
        x=dict(external=True,dataset_path="input.bin",original_absolute_path="Z:/old/raw/input.bin",size=8,sha256=sha(raw))
        m=temp/"backup_manifest.json";m.write_text(json.dumps(dict(files=[e],external_inputs=[x])))
        before=m.read_bytes()
        assert verify(m,project,external)["files"]==1
        check_historical({e["original_absolute_path"]:[7,0],x["original_absolute_path"]:[8,0]},project,m)
        payload.write_bytes(b"tampered")
        try:check_historical({e["original_absolute_path"]:[7,0]},project,m)
        except AssertionError:pass
        else:raise AssertionError("Tampered content accepted")
        assert m.read_bytes()==before
        checks["relocated_paths_different_mtime_content_verified"]=True
        checks["tamper_rejected_historical_manifest_unchanged"]=True
        payload.write_bytes(b"fixture")
        e["project_path"]="../escape"
        m.write_text(json.dumps(dict(files=[e],external_inputs=[])))
        try:verify(m,project,external)
        except ValueError:pass
        else:raise AssertionError("Unsafe relative path accepted")
        checks["unsafe_manifest_path_rejected"]=True
        empty=temp/"audit-input";empty.mkdir()
        oldargs=sys.argv;sys.argv=["audit","--input-dir",str(empty)]
        try:audit.main()
        except FileNotFoundError as error:assert Path(error.filename).parent==empty
        else:raise AssertionError("Audit did not honor new input path")
        finally:sys.argv=oldargs
        checks["audit_input_directory_routing"]=True

    table=ROOT/"results/stage6-recovery-full/sequence_metrics.tsv"
    with table.open(encoding="utf-8",newline="") as stream:rows=list(csv.DictReader(stream,delimiter="\t"))
    assert len(rows)==6400 and len({r["sequence"] for r in rows})==1600
    expected=json.loads((ROOT/"results/stage6-recovery-full/aggregate.json").read_text())
    counts={k:[[0]*4 for _ in range(4)] for k in ("aic","bic")};models=[1,2,4,5]
    sequence_rows={r["sequence"]:r for r in rows}
    for r in sequence_rows.values():
        for criterion in counts:
            wins=json.loads(r[criterion+"_winners"])
            if wins is not None and len(wins)==1:
                counts[criterion][models.index(int(r["generator"]))][models.index(wins[0])]+=1
    for k in counts:assert counts[k]==expected["model_recovery"][k]["counts"]
    for g in expected["parameter_recovery"]:
        data=[r for r in rows if int(r["generator"])==int(r["fitted_model"])==g["model"]
              and r["task"]==("REW" if g["context"]==1 else "PUN") and r["quality"]=="finite_diagnostics_passed"]
        errors=np.array([np.array(json.loads(r["estimates"]))-json.loads(r["true_parameters"]) for r in data])
        np.testing.assert_allclose(np.sqrt((errors**2).mean(0)),g["quality_passed"]["rmse"],atol=1e-12)
    checks["table_6400_rows_reproduces_original_matrices_and_rmse"]=True
    args.report.parent.mkdir(parents=True,exist_ok=True)
    save(args.report,dict(status="passed",checks=checks,scope="Only small fixtures; no real fitting or EEG processing"))
    print(json.dumps(checks,indent=2))
if __name__=="__main__":main()

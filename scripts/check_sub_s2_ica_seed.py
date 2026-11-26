"""One second seed on the exact sub-s2 training matrix; compare both saved solutions."""
import argparse
import hashlib
import inspect
import json
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import mne
import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.signal import welch
from mne.preprocessing import ICA, infomax, read_ica
from fit_ica_trial import IterationTrace, rows, sources, write_json, write_rows
from fit_sub_s2_ica import FS, LENGTH, LOCAL, PUBLIC, ROOT, matrix, sha, signal_input

OUT=ROOT/"results/stage7c-sub-s2-removal-assessment"
ALT=LOCAL.parent/"stage7c_seed_check_v1"
IDS=[19,23,47,49]
SEED=20261111  # original + 1, fixed before inspection


def original():
    model=LOCAL/"trial-ica.fif"
    assert sha(model)==json.loads((PUBLIC/"fit_checks.json").read_text())["model_sha256"]
    return read_ica(model,verbose="ERROR")


def training():
    data=matrix(signal_input(),rows(PUBLIC/"training_windows.tsv"))[:64]
    settings=json.loads((PUBLIC/"settings.json").read_text())
    assert hashlib.sha256(data.tobytes()).hexdigest()==settings["training_sha256"]
    return data,settings


def fit():
    if ALT.exists() or OUT.exists():
        raise FileExistsError("An assessment already exists")
    data,s=training()
    old=original()
    assert s["rank"]==63 and s["seed"]+1==SEED
    ALT.mkdir()
    OUT.mkdir()
    raw=mne.io.RawArray(data,old.info.copy(),verbose="ERROR")
    params=s["params"].copy()
    new=ICA(n_components=s["rank"],method=s["method"],rng=np.random.default_rng(SEED),
            max_iter=s["max_iter"],fit_params=params)
    trace=IterationTrace()
    mne.utils.logger.addFilter(trace)
    mne.set_log_file(ALT/"fit.log",overwrite=False)
    start=time.perf_counter()
    try:
        new.fit(raw,picks="eeg",decim=None,reject=None,reject_by_annotation=False,verbose="INFO")
    finally:
        mne.utils.logger.removeFilter(trace)
        mne.set_log_file(None)
    elapsed=time.perf_counter()-start
    new.save(ALT/"comparison-ica.fif",overwrite=False,verbose="ERROR")
    write_json(ALT/"iteration_trace.json",dict(steps=trace.steps,restarts=trace.restarts))
    assert new.exclude==[] and np.isfinite(new.unmixing_matrix_).all()
    last=trace.steps[-1]
    write_json(OUT/"comparison_fit.json",dict(seed=SEED,training_sha256=s["training_sha256"],settings_sha256=sha(PUBLIC/"settings.json"),
               model_sha256=sha(ALT/"comparison-ica.fif"),seconds=elapsed,last=last,logged_steps=len(trace.steps),
               restarts=trace.restarts,n_iter=int(new.n_iter_),converged=last["step"]>2 and last["weight_change"]<params["w_change"],
               mne_version=mne.__version__,infomax_implementation=inspect.getsourcefile(inspect.unwrap(infomax)),
               training_check=hashlib.sha256(data.tobytes()).hexdigest()==s["training_sha256"]))
    print(last,flush=True)


def correlation(a,b):
    return np.corrcoef(a,b)[:len(a),len(a):]


def compare():
    old=original()
    new=read_ica(ALT/"comparison-ica.fif",verbose="ERROR")
    x,_=training()
    z,zz=sources(old,x),sources(new,x)
    m=correlation(old.get_components().T,new.get_components().T)
    t=correlation(z,zz)
    # Average PSD computed separately on each continuous training window.
    def log_psd(y):
        f,p=welch(y.reshape(63,-1,LENGTH),fs=FS,nperseg=1024,noverlap=512)
        return np.log(p.mean(axis=1)[:,(f>=1)&(f<=100)])
    freq=correlation(log_psd(z),log_psd(zz))
    probe=signal_input()[:64,25088:29184]
    hold=correlation(sources(old,probe),sources(new,probe))
    score=np.sqrt(np.abs(m*t))
    base,match=linear_sum_assignment(score,maximize=True)
    assert np.array_equal(base,np.arange(63))
    result=[]
    for i,j in enumerate(match):
        order=np.argsort(-score[i])
        # Variance of the original time series captured by three best single matches.
        subset=order[:3]
        c=np.corrcoef(zz[subset])
        r2=float(t[i,subset]@np.linalg.solve(c,t[i,subset]))
        result.append(dict(original=i,alternate=int(j),map_r=float(m[i,j]),time_r=float(t[i,j]),
                    held_time_r=float(hold[i,j]),log_psd_r=float(freq[i,j]),score=float(score[i,j]),
                    best=int(order[0]),runner_up=int(order[1]),runner_score=float(score[i,order[1]]),
                    top3="/".join(str(v) for v in subset),top3_source_R2=r2,
                    alternate_best_original=int(np.argmax(score[:,j]))))
    write_rows(OUT/"component_matches.tsv",result)
    np.savez_compressed(OUT/"pairwise_similarity.npz",map_r=m,time_r=t,held_time_r=hold,log_psd_r=freq)
    fig,axes=plt.subplots(2,4,figsize=(10,5),layout="constrained")
    for col,i in enumerate(IDS):
        j=match[i]
        for row,model,ic,sign in [(0,old,i,1),(1,new,j,np.sign(m[i,j]))]:
            mne.viz.plot_topomap(sign*model.get_components()[:,ic],model.info,axes=axes[row,col],show=False,contours=0,sensors=False)
            axes[row,col].set_title(f"{'Original' if row==0 else 'Alternate'} IC{ic:02d}")
    fig.suptitle("sub-s2 | Paired maps, alternate sign aligned for display")
    fig.savefig(OUT/"paired_maps.png",dpi=145)
    plt.close(fig)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase",choices=["fit","compare"])
    if parser.parse_args().phase=="fit":
        fit()
    else:
        compare()


"""Inspect one known sub-s1 transient; no exclusion, correction or pipeline adoption.

The only signal read is the previously diagnosed S4-50 96-s window. Baseline
subtractions and common-component summaries are descriptive displays/statistics,
not corrected EEG or an adopted reference. Optional outputs are new QC reports.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import mne
import numpy as np
from scipy.io import loadmat
from diagnose_eeg_candidates import BRANCHES, ROI, chain, downsample, spectrum, band

START, STOP, CENTER = 2862080, 2960384, 2925867


def morphology(x, fs, center):
    t=np.arange(x.shape[1])/fs-center
    baseline=(t>=-.2)&(t<-.05)
    # Per-channel constant removal is only for pulse magnitude/shape description.
    y=x-np.median(x[:,baseline],axis=1)[:,None]
    core=abs(t)<=.02;local=abs(t)<=.05
    scalp=y[:64,core];common=scalp.mean(axis=0)
    dc=x[:,(t>=.05)&(t<.2)].mean(axis=1)-x[:,baseline].mean(axis=1)
    wave=np.median(y[:64],axis=0);peak=float(np.max(abs(wave[local])))
    spans={}
    for fraction in [.01,.05,.1,.5]:
        indices=np.flatnonzero(local & (abs(wave)>=peak*fraction))
        spans[str(fraction)]=dict(first_s=float(t[indices[0]]),last_s=float(t[indices[-1]]),
                                span_including_samples_s=float((indices[-1]-indices[0]+1)/fs),count=int(len(indices)))
    corr=np.corrcoef(scalp);pairs=corr[np.triu_indices(64,1)]
    summary=dict(scalp_ptp_uveq=np.ptp(scalp,axis=1).tolist(),
                 scalp_peak_abs_uveq=np.max(abs(scalp),axis=1).tolist(),
                 eog_ptp_uveq=np.ptp(y[-2:,core],axis=1).tolist(),
                 pair_correlation_min_median=[float(pairs.min()),float(np.median(pairs))],
                 common_projection_energy_fraction=float(64*np.sum(common**2)/np.sum(scalp**2)),
                 eog_common_correlations=[float(np.corrcoef(common,v)[0,1]) for v in y[-2:,core]],
                 median_wave_threshold_spans=spans,
                 pre_post_mean_difference_uveq=dc.tolist(),
                 constant_removed_only_for_description=True)
    return summary,(t,y)


def run(project):
    root=Path(json.loads((project/'config.local.json').read_text(encoding='utf-8'))['data_root'])
    if not root.is_absolute():root=project/root
    eeg=root/'sub-s1/eeg/sub-s1_task-task_eeg.set';folder=project/'data/derivatives/sub-s1'
    protected=[eeg,eeg.with_suffix('.fdt'),*folder.iterdir()]
    before={str(f):(f.stat().st_size,f.stat().st_mtime_ns) for f in protected if f.is_file()}
    d=loadmat(eeg,variable_names=['urevent','BIDS','xmin','xmax','srate','pnts'],simplify_cells=True)
    raw=mne.io.read_raw_eeglab(eeg,preload=False,verbose='ERROR')
    try:
        x=raw.get_data(start=START,stop=STOP)*1e6
        assert np.isfinite(x).all() and x.shape==(66,STOP-START) and not raw.preload
        original=hashlib.sha256(x.tobytes()).hexdigest()
        # Independent direct FDT agreement for the entire 100-ms vicinity.
        left=CENTER-51;right=CENTER+52
        with eeg.with_suffix('.fdt').open('rb') as f:
            f.seek(left*66*4)
            direct=np.frombuffer(f.read((right-left)*66*4),dtype='<f4').astype(float).reshape(right-left,66).T
        np.testing.assert_allclose(direct,x[:,left-START:right-START],rtol=1e-14,atol=1e-10)
        center=(CENTER-START)/1024
        measured,plot=morphology(x,1024,center)
        result=dict(scope='single known transient within one 96-s window; QC only',
                    mne_version=mne.__version__,sample_interval=[START,STOP],native_peak_difference_sample=CENTER,
                    physical_units='microvolt-equivalent; export calibration unverified',channels=raw.ch_names,
                    raw=measured,candidates={},nearby_original_events=[])
        # Peak derivative synchrony in a 20-ms window; original sign is retained.
        delta=np.diff(x,axis=1);indices=np.arange(delta.shape[1])+START+1
        selected=abs(indices-CENTER)<=10
        positions=indices[selected][np.argmax(abs(delta[:,selected]),axis=1)]
        result['largest_local_difference_samples']=positions.tolist()
        result['difference_at_center_uveq']=delta[:,CENTER-START-1].tolist()
        result['core_equal_adjacent_counts']=np.sum(delta[:,abs(indices-CENTER)<=51]==0,axis=1).tolist()
        for i,e in enumerate(d['urevent'],1):
            native=float(e['latency'])-1
            if abs(native-CENTER)<=5*1024:
                result['nearby_original_events'].append(dict(urevent_1based=i,type=str(e['type']),code=str(e['code']),native_sample=native,relative_s=(native-CENTER)/1024))
        with (folder/'linked_trials.tsv').open(encoding='utf-8') as f:
            trial=next(r for r in csv.DictReader(f,delimiter='\t') if r['task']=='PUN' and r['trial_number']=='60')
        fb=int(trial['feedback_sample'])
        result['trial']=dict(task='PUN',trial=60,feedback_sample=fb,feedback_marker=trial['feedback_marker_raw'],
                            relative_feedback_s=(CENTER-fb)/1024,epoch_native_inclusive=[fb-1536,fb+3072],
                            nominal_reinforcer_interval_native=[fb+2048,fb+3072],
                            nominal_timing_is_not_measured_audio=True)
        # Common-mode energy is an algebraic projection, not re-referencing output.
        mid=x[:,24*1024:72*1024];f,psd=spectrum(mid[:64],1024);_,cm=spectrum(mid[:64].mean(axis=0),1024)
        result['common_spectral_fraction']={str(hz):float(band(f,cm,hz-.5,hz+.5)/np.mean(band(f,psd,hz-.5,hz+.5))) for hz in [50,100]}
        plots={'native':plot}
        for method in ['polyphase','polyphase161','fft']:
            y=downsample(x,method);key='resample/'+method
            result['candidates'][key],plots[key]=morphology(y,512,center)
        for branch in BRANCHES:
            y=chain(x,branch);key='polyphase161/'+branch
            result['candidates'][key],plots[key]=morphology(y,512,center)
        assert original==hashlib.sha256(x.tobytes()).hexdigest()
        assert before=={f:(Path(f).stat().st_size,Path(f).stat().st_mtime_ns) for f in before}
        result['checks']=dict(direct_fdt_103_samples_all66_match=True,input_array_unchanged=True,
                              source_existing_report_size_mtime_unchanged=True,no_reference_ica_or_exclusion=True)
        return result,plots
    finally:raw.close()


def draw(path,plots,names):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axs=plt.subplots(2,2,figsize=(13,8))
    t,y=plots['native'];ax=axs[0,0]
    for n in ['Fp1','Fz','C3','FCz','P5','Oz','EOG1','EOG2']:ax.plot(t,y[names.index(n)],label=n,lw=.8)
    ax.set(xlim=(-.025,.025),title='Native: per-channel pre-window median removed',ylabel='Microvolt-equivalent')
    ax=axs[0,1]
    for name in ['native','resample/polyphase','resample/polyphase161','resample/fft']:
        t,y=plots[name];ax.plot(t,np.median(y[:64],axis=0),label=name,lw=1)
    ax.set(xlim=(-.04,.04),title='Resampling changes brief pulse shape',ylabel='Scalp median (microvolt-equivalent)')
    for ax,limit in [(axs[1,0],.05),(axs[1,1],.5)]:
        for name in ['resample/polyphase161',*['polyphase161/'+b for b in BRANCHES]]:
            t,y=plots[name];mask=abs(t)<=limit
            ax.plot(t[mask],np.median(y[:64,mask],axis=0),label=name,lw=1)
        ax.set(xlim=(-limit,limit),title='Existing branches; not artifact correction',ylabel='Scalp median (microvolt-equivalent)')
        if limit==.5:ax.set_ylim(-300,300)
    for ax in axs.flat:ax.set_xlabel('Seconds from native sample 2925867');ax.grid(alpha=.2);ax.legend(fontsize=6)
    fig.suptitle('Focused transient inspection: no cause assigned, reference changed or trial rejected')
    fig.tight_layout();fig.savefig(path,dpi=140);plt.close(fig)


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--write',action='store_true');args=parser.parse_args()
    project=Path(__file__).resolve().parent.parent;folder=project/'data/derivatives/sub-s1'
    paths=[folder/'transient_2925867.json',folder/'transient_2925867.png']
    if args.write and any(f.exists() for f in paths):raise FileExistsError('Refusing to overwrite focused reports')
    result,plots=run(project);payload=json.dumps(result,indent=2,allow_nan=False)
    if args.write:
        with paths[0].open('x',encoding='utf-8') as f:f.write(payload)
        draw(paths[1],plots,result['channels'])
        assert json.loads(paths[0].read_text(encoding='utf-8'))==result
    else:print(payload)
    print('Completed focused inspection; no EEG export, reference change, ICA or exclusion.')


if __name__=='__main__':main()

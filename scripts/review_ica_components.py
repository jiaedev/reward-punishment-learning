"""Saved-ICA review and temporary single-component ablations; never save cleaned EEG."""
import csv
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import mne
import numpy as np
from scipy.signal import butter, hilbert, sosfiltfilt, welch

from fit_ica_trial import sources, rows, write_json, write_rows

FS = 512
CANDIDATES = [0, 1, 4, 5, 7, 15]
ROI = ['Fz', 'F1', 'F2', 'FCz', 'FC1', 'FC2']
FRONTAL = ['Fp1', 'Fpz', 'Fp2', 'AF7', 'AF3', 'AFz', 'AF4', 'AF8']


def stats(paths):
    return {str(p): [p.stat().st_size, p.stat().st_mtime_ns] for p in paths}


def theta(x):
    # Diagnostic proxy only: no Morlet transform, baseline normalization or hypothesis test.
    return hilbert(sosfiltfilt(butter(4, [4, 8], fs=FS, btype='bandpass', output='sos'),
                              x, axis=-1, padtype='odd'), axis=-1)


def main():
    root = Path(__file__).resolve().parent.parent
    base = root/'data/derivatives/sub-s1/preprocessing_trial_v1'
    fit = base.parent/'ica_trial_v1'
    out = base.parent/'ica_component_review_v1'
    if out.exists():
        raise FileExistsError('Refusing to overwrite ICA component review')
    manifest = json.loads((base/'manifest.json').read_text())
    settings = json.loads((fit/'settings.json').read_text())
    protected = stats([p for folder in [base, fit] for p in folder.iterdir() if p.is_file()])
    model_hash = hashlib.sha256((fit/'trial-ica.fif').read_bytes()).hexdigest()
    ica = mne.preprocessing.read_ica(fit/'trial-ica.fif', verbose='ERROR')
    assert ica.exclude == [] and ica.ch_names == manifest['channels'][:64]
    prep = np.load(base/'ica_input.npy', mmap_mode='r')
    analysis = np.load(base/'analysis_input.npy', mmap_mode='r')
    assert prep.shape == analysis.shape == (66, 2351104)
    train = [{k: (v if k=='task' else float(v) if k=='duration_s' else int(v))
              for k,v in r.items()} for r in rows(fit/'training_windows.tsv')]
    metrics = rows(fit/'components.tsv')
    data = np.concatenate([prep[:64,r['output_start']:r['output_stop']] for r in train], axis=1)
    ztrain = sources(ica, data)
    maps = ica.get_components()
    sensor_maps = maps * ica.pre_whitener_
    roi = [ica.ch_names.index(c) for c in ROI]
    front = [ica.ch_names.index(c) for c in FRONTAL]
    assert np.isfinite(data).all() and np.max(abs(data.mean(axis=0))) < 1e-12
    out.mkdir()

    # Normalize each map separately: morphology, not relative component amplitude.
    fig, axs = plt.subplots(7, 9, figsize=(18, 15))
    for c, ax in enumerate(axs.flat):
        mne.viz.plot_topomap(maps[:,c]/np.max(abs(maps[:,c])), ica.info, axes=ax,
                            show=False, contours=0, vlim=(-1,1), cmap='RdBu_r')
        ax.set_title(f'IC{c:02d}', fontsize=10)
    fig.suptitle('All 63 saved ICA components | individual peak-normalized maps\nTemplate-linked positions; arbitrary signs; not relative amplitudes', fontsize=15)
    fig.tight_layout(rect=(0,0,1,.96)); fig.savefig(out/'all_63_topomaps.png', dpi=180); plt.close(fig)

    fig, axs = plt.subplots(9, 1, figsize=(13, 11))
    holds = json.loads((fit/'training_holds.json').read_text())
    for block, ax in zip(manifest['blocks'], axs):
        a,b = block['output_start']/FS,block['output_stop']/FS
        ax.axvspan(a,b,color='lightgray')
        for h in holds:
            if h['block']==block['block']:ax.axvspan(max(a,h['start']/FS),min(b,h['stop']/FS),color='salmon',alpha=.6)
        for r in train:
            if r['block']==block['block']:ax.axvspan(r['output_start']/FS,r['output_stop']/FS,color='navy')
        ax.set(xlim=(a,b),yticks=[],ylabel=f'Block {block["block"]}')
    axs[-1].set_xlabel('Stored recording seconds; each row has its own time scale')
    fig.suptitle('32 training windows (navy), candidate holds + guards (salmon)\nFour windows in each block 1-8; none in block 9. No trial exclusions.')
    fig.tight_layout(rect=(0,0,1,.95));fig.savefig(out/'training_distribution.png',dpi=160);plt.close(fig)

    trials = [{k:(v if k in ['participant_id','task'] else float(v) if k=='residual_s' else int(v))
               for k,v in r.items()} for r in rows(base/'trial_coordinates.tsv')]
    selected=[]
    for task in ['REW','PUN']:
        eligible=[]
        for r in trials:
            b=manifest['blocks'][r['block']-1];f=r['output_feedback_sample']
            if r['task']==task and f-8*FS>=b['output_start']+6*FS and f+8*FS<=b['output_stop']-6*FS:
                eligible.append(r)
        for k in np.rint(np.linspace(0,len(eligible)-1,16)).astype(int):
            selected.append(dict(eligible[k],review_group='time_distributed'))
    special=next(r for r in trials if r['task']=='PUN' and r['trial_number']==60)
    if not any(r['task']=='PUN' and r['trial_number']==60 for r in selected):
        selected.append(dict(special,review_group='known_transient'))
    write_rows(out/'feedback_review_selection.tsv',selected)

    # Single-component back-projections, checked against public ICA.apply on copies.
    first=selected[0]['output_feedback_sample']
    probe=np.array(analysis[:64,first-8*FS:first+8*FS])
    assert np.max(abs(probe.mean(axis=0)))<1e-12
    assert np.linalg.matrix_rank(probe-probe.mean(axis=1)[:,None])==63
    raw=mne.io.RawArray(probe.copy(),ica.info.copy(),verbose='ERROR')
    noop=ica.apply(raw.copy(),exclude=[],n_pca_components=64,verbose='ERROR').get_data()
    errors={'no_removal_max_abs_v':float(np.max(abs(noop-probe)))}
    assert np.allclose(noop,probe,rtol=1e-9,atol=1e-12)
    for c in CANDIDATES:
        predicted=probe-sensor_maps[:,c,None]*sources(ica,probe)[c]
        actual=ica.apply(raw.copy(),exclude=[c],n_pca_components=64,verbose='ERROR').get_data()
        errors[f'IC{c:02d}_max_abs_v']=float(np.max(abs(actual-predicted)))
        assert np.allclose(actual,predicted,rtol=1e-9,atol=1e-12)
    effect_rows=[];curves={c:[] for c in CANDIDATES};before_curves=[];special_curves={}
    central=slice(8*FS+128,8*FS+256) # [250,500) ms at 512 Hz
    shown=slice(8*FS-256,8*FS+513)
    for r in selected:
        f=r['output_feedback_sample'];x=np.array(analysis[:64,f-8*FS:f+8*FS]);z=sources(ica,x)
        assert np.isfinite(x).all() and np.max(abs(x.mean(axis=0)))<1e-12
        before=theta(x[roi]);bp=np.mean(abs(before[:,central])**2)
        # Smaller context sensitivity check: retain +/- 6 s, compare the same central samples.
        short=theta(x[roi,2*FS:-2*FS]);sp=np.mean(abs(short[:,6*FS+128:6*FS+256])**2)
        if r['review_group']=='time_distributed':before_curves.append(np.mean(abs(before[:,shown])**2,axis=0)*1e12)
        for c in CANDIDATES:
            removed=sensor_maps[:,c,None]*z[c]
            after=x-removed
            ap_signal=theta(after[roi]);ap=np.mean(abs(ap_signal[:,central])**2)
            rp=np.mean(abs(theta(removed[roi])[:,central])**2)
            short_after=theta(after[roi,2*FS:-2*FS]);sap=np.mean(abs(short_after[:,6*FS+128:6*FS+256])**2)
            interval=slice(8*FS-768,8*FS+1536)
            fr_rms=np.sqrt(np.mean(removed[front,interval]**2))/np.sqrt(np.mean(x[front,interval]**2))
            theta_rms=np.sqrt(rp/bp)
            effect_rows.append(dict(task=r['task'],trial=r['trial_number'],block=r['block'],group=r['review_group'],component=c,
                before_theta_uveq2=float(bp*1e12),after_theta_uveq2=float(ap*1e12),theta_power_change_pct=float(100*(ap/bp-1)),
                removed_theta_rms_fraction=float(theta_rms),frontal_removed_rms_fraction=float(fr_rms),
                context_before_change_pct=float(100*(sp/bp-1)),context_after_change_pct=float(100*(sap/ap-1))))
            if r['review_group']=='time_distributed':curves[c].append(np.mean(abs(ap_signal[:,shown])**2,axis=0)*1e12)
            if r['task']=='PUN' and r['trial_number']==60:special_curves[c]=np.mean(abs(ap_signal[:,8*FS-256:8*FS+1537])**2,axis=0)*1e12
    write_rows(out/'removal_effects.tsv',effect_rows)
    effect_summary={}
    for c in CANDIDATES:
        rs=[r for r in effect_rows if r['component']==c and r['group']=='time_distributed']
        effect_summary[str(c)]={k:dict(median=float(np.median([r[k] for r in rs])),min=float(min(r[k] for r in rs)),max=float(max(r[k] for r in rs)))
            for k in ['theta_power_change_pct','removed_theta_rms_fraction','frontal_removed_rms_fraction']}

    # A per-component dossier uses the same strongest training window as prior review.
    tt=np.arange(-256,513)/FS
    fig,axs=plt.subplots(2,3,figsize=(13,7))
    for c,ax in zip(CANDIDATES,axs.flat):
        vals=[r['theta_power_change_pct'] for r in effect_rows if r['component']==c and r['group']=='time_distributed']
        ax.axhline(0,color='gray');ax.plot(np.arange(len(vals)),vals,'o',ms=3)
        ax.set(title=f'IC{c:02d} alone removed',xlabel='Diagnostic window (16 REW, 16 PUN)',ylabel='4-8 Hz power change (%)')
    fig.suptitle('Feedback +250 to +500 ms, six-channel ROI | per-window changes\nDiagnostic band/Hilbert power, no baseline correction; not final FMtheta')
    fig.tight_layout(rect=(0,0,1,.90));fig.savefig(out/'feedback_theta_changes.png',dpi=160);plt.close(fig)
    psds=[]
    for r in train:
        f,p=welch(ztrain[:,r['training_start']:r['training_stop']],fs=FS,nperseg=1024,noverlap=512)
        psds.append(p)
    psd=np.mean(psds,axis=0);representatives=[]
    for c in CANDIDATES:
        r=max(train,key=lambda r:np.ptp(ztrain[c,r['training_start']:r['training_stop']]))
        a,b=r['output_start'],r['output_stop'];ta,tb=r['training_start'],r['training_stop']
        original=np.array(analysis[:64,a:b]);contribution=sensor_maps[:,c,None]*sources(ica,original)[c]
        candidate=original-contribution
        fig,axs=plt.subplots(2,3,figsize=(15,8))
        mne.viz.plot_topomap(maps[:,c]/np.max(abs(maps[:,c])),ica.info,axes=axs[0,0],show=False,contours=0,vlim=(-1,1))
        axs[0,0].set_title(f'IC{c:02d}: normalized map')
        times=np.arange(b-a)/FS+a/FS
        axs[0,1].plot(times,ztrain[c,ta:tb],lw=.8);axs[0,1].set(title='Largest-PTP training window (selected)',xlabel='Stored seconds',ylabel='Arbitrary ICA units')
        visible=(f>=1)&(f<=125)
        axs[0,2].semilogy(f[visible],psd[c,visible]);axs[0,2].axvspan(4,8,color='orange',alpha=.25);axs[0,2].set(xlim=(1,125),title='Welch PSD: mean of 32 windows',xlabel='Hz',ylabel='ICA units squared/Hz')
        both=np.vstack([ztrain[c,ta:tb],prep[64:,a:b]])
        low=mne.filter.filter_data(both,FS,1.,10.,method='fir',l_trans_bandwidth=1.,h_trans_bandwidth=2.5,
              phase='zero',pad='reflect_limited',verbose='ERROR')[:,1024:-1024]
        for j,label in enumerate([f'IC{c:02d}','EOG1 unverified','EOG2 unverified']):
            axs[1,0].plot(times[1024:-1024],(low[j]-low[j].mean())/low[j].std(),label=label,lw=.8)
        met=metrics[c];axs[1,0].legend(fontsize=7)
        axs[1,0].set_xticks(np.linspace(times[1024],times[-1025],4))
        axs[1,0].ticklabel_format(axis='x',style='plain',useOffset=False)
        axs[1,0].set(title=f'1-10 Hz local traces; pooled r={float(met["eog1_r"]):.3f}/{float(met["eog2_r"]):.3f}',xlabel='Stored seconds',ylabel='Local z units')
        for y,label in [(original,'Before'),(candidate,f'Without IC{c:02d}')]:
            axs[1,1].plot(times,y[front].mean(axis=0)*1e6,label=label,lw=.8)
        axs[1,1].legend(fontsize=8);axs[1,1].set(title='Anterior 8-channel mean: analysis-copy ablation',xlabel='Stored seconds',ylabel='Microvolt-equivalent')
        axs[1,2].plot(tt,np.median(before_curves,axis=0),label='Before')
        axs[1,2].plot(tt,np.median(curves[c],axis=0),label=f'Without IC{c:02d}')
        axs[1,2].axvspan(.25,.5,color='orange',alpha=.2);axs[1,2].legend(fontsize=8)
        axs[1,2].set(title='Median across 32 diagnostic feedback windows',xlabel='Seconds from digital feedback',ylabel='4-8 Hz power (microvolt-eq squared)')
        fig.suptitle(f'IC{c:02d} review | temporary, separate removal only | no final cleaning',fontsize=15)
        fig.tight_layout(rect=(0,0,1,.94));fig.savefig(out/f'IC{c:02d}_review.png',dpi=170);plt.close(fig)
        representatives.append(dict(component=c,output_start=a,output_stop=b,block=r['block'],selection='largest source peak-to-peak among 32 training windows'))
    write_rows(out/'representative_windows.tsv',representatives)

    # Known transient: show broad projection and residual under each authorized candidate.
    a,b=2850*FS,2864*FS;x=np.array(analysis[:64,a:b]);zz=sources(ica,np.array(prep[:64,a:b]))
    standardized=(zz-ztrain.mean(axis=1)[:,None])/ztrain.std(axis=1)[:,None]
    peak=np.max(abs(standardized),axis=1);z=sources(ica,x)
    focus=slice(1462934-a-10,1462934-a+11)
    original_peak=float(np.max(abs(x[:,focus])));transient=[]
    fig,axs=plt.subplots(2,2,figsize=(13,8));t=np.arange(b-a)/FS+a/FS
    axs[0,0].bar(np.arange(63),peak);axs[0,0].set(title='ICA branch: projection in 2850-2864 s',xlabel='Component ID',ylabel='Peak / training SD')
    for c in np.argsort(peak)[-6:]:axs[0,1].plot(t,standardized[c],label=f'IC{c:02d}',lw=.8)
    axs[0,1].set(xlim=(2857.15,2857.45),title='Six largest projections');axs[0,1].legend(fontsize=7)
    axs[1,0].plot(t,np.max(abs(x),axis=0)*1e6,label='Before',color='black',lw=1.5)
    for c in CANDIDATES:
        y=x-sensor_maps[:,c,None]*z[c]
        ratio=float(np.max(abs(y[:,focus]))/original_peak)
        transient.append(dict(component=c,peak_abs_ratio=ratio))
        axs[1,0].plot(t,np.max(abs(y),axis=0)*1e6,label=f'Without IC{c:02d}',lw=.8)
    axs[1,0].set(xlim=(2857.15,2857.45),title='Analysis copy: max |scalp signal|',ylabel='Microvolt-equivalent');axs[1,0].legend(fontsize=7)
    pfb=special['output_feedback_sample'];xp=np.array(analysis[:64,pfb-8*FS:pfb+8*FS])
    before_special=np.mean(abs(theta(xp[roi])[:,8*FS-256:8*FS+1537])**2,axis=0)*1e12
    special_time=np.arange(-256,1537)/FS
    axs[1,1].semilogy(special_time,before_special,color='black',label='Before')
    for c in CANDIDATES:axs[1,1].semilogy(special_time,special_curves[c],label=f'Without IC{c:02d}')
    axs[1,1].axvline((1462934-pfb)/FS,color='gray',ls='--',label='Known transient')
    axs[1,1].axvspan(.25,.5,color='orange',alpha=.2)
    axs[1,1].set(title='PUN trial 60: diagnostic theta',xlabel='Seconds from feedback',ylabel='Microvolt-equivalent squared');axs[1,1].legend(fontsize=7)
    fig.tight_layout();fig.savefig(out/'transient_projection_and_residual.png',dpi=170);plt.close(fig)
    assert ica.exclude==[] and hashlib.sha256((fit/'trial-ica.fif').read_bytes()).hexdigest()==model_hash
    assert protected==stats([Path(p) for p in protected])
    assert all([Path(p).stat().st_size,Path(p).stat().st_mtime_ns]==v for p,v in manifest['protected_input_stats'].items())
    result=dict(status='diagnostic_ablation_only_no_saved_cleaned_EEG',candidates=CANDIDATES,
        feedback_windows=len(selected),time_distributed_windows=len(before_curves),sampling='16 evenly spaced eligible trial rows per task, +/-8s within block with 6s guard; add PUN60 separately',
        theta_proxy='order-4 Butterworth 4-8Hz SOS forward/back, odd default padding, Hilbert squared magnitude; mean six channels and [250,500)ms; no baseline',
        roi=ROI,frontal=FRONTAL,effects=effect_summary,transient_residual=transient,
        context_before_max_abs_pct=max(abs(r['context_before_change_pct']) for r in effect_rows),
        context_after_max_abs_pct=max(abs(r['context_after_change_pct']) for r in effect_rows),
        reconstruction_check=errors,model_exclude=[],model_hash=model_hash,previous_files_unchanged=True,
        saved_cleaned_signal=False,trial_rejections=[],script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    write_json(out/'review_metrics.json',result)
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    main()

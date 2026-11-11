"""Bounded sub-s1 signal diagnostics, not an adopted EEG preprocessing pipeline.

All candidate waveforms remain in memory. Optional exclusive outputs contain
metrics and a diagnostic figure only. No reference, ICA, rejection or epochs
are applied/saved. Physical units, channel roles and boundaries remain qualified.
"""
import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

import mne
import numpy as np
import scipy
from mne.filter import filter_data, resample
from scipy.signal import firwin, spectrogram, welch

from validate_preprocessing_candidates import CANDIDATES, metadata_checks

BRANCHES = ['fir_ica', 'iir4_analysis', 'iir2_analysis']
METHODS = ['polyphase', 'polyphase161', 'fft']
ROI = ['Fz', 'F1', 'F2', 'FCz', 'FC1', 'FC2']


def rms(x, axis=-1):
    return np.sqrt(np.mean(np.square(x), axis=axis))


def downsample(x, method):
    if method == 'fft':
        kwargs = dict(method='fft', window='boxcar', npad='auto', pad='reflect_limited')
    else:
        window = (('kaiser', 5.) if method == 'polyphase' else
                  firwin(161, 230, fs=1024, window=('kaiser', 8.6)).tolist())
        kwargs = dict(method='polyphase', window=window, pad='reflect')
    y = resample(x, up=1, down=2, verbose='ERROR', **kwargs)
    assert y.shape == (x.shape[0], x.shape[1]//2) and np.isfinite(y).all()
    return y


def filtering(x, fs, branch):
    # The notch on both branches is a diagnostic assumption, not source recovery.
    y = filter_data(x, fs, phase='zero', pad='reflect_limited', copy=True,
                    verbose='ERROR', **CANDIDATES[branch])
    y = filter_data(y, fs, phase='zero', pad='reflect_limited', copy=True,
                    verbose='ERROR', **CANDIDATES['fir_notch50'])
    assert y.shape == x.shape and np.isfinite(y).all()
    return y


def chain(x, branch):
    return filtering(downsample(x, 'polyphase161'), 512, branch)


def spectrum(x, fs):
    f, psd = welch(x, fs=fs, window='hann', nperseg=4*fs, noverlap=2*fs,
                   detrend='constant', scaling='density', axis=-1)
    return f, psd


def band(f, psd, lo, hi):
    ix = (f >= lo) & (f <= hi)
    return np.trapezoid(psd[..., ix], f[ix], axis=-1)


def theta_time(x, fs, roi):
    # Two-second PSD windows diagnose temporal changes; this is not paper Morlet FMtheta.
    f, t, psd = spectrogram(x[roi], fs=fs, window='hann', nperseg=2*fs,
                           noverlap=2*fs-fs//8, detrend='constant', scaling='density', mode='psd')
    ix = (f >= 4) & (f <= 8)
    power = np.trapezoid(psd[:, ix, :], f[ix], axis=1).mean(axis=0)
    return t, power


def distribution(x):
    uv = x*1e6  # Reader-scaled microvolt-equivalent, not established physical calibration.
    q = np.quantile(uv, [.001, .01, .5, .99, .999], axis=1)
    return dict(quantile_levels=[.001,.01,.5,.99,.999],quantiles_uveq=q.T.tolist(),
                min_uveq=uv.min(axis=1).tolist(),max_uveq=uv.max(axis=1).tolist(),
                std_uveq=uv.std(axis=1).tolist(),
                mad_uveq=np.median(abs(uv-q[2,:,None]),axis=1).tolist(),
                equal_adjacent_fraction=np.mean(np.diff(x,axis=1)==0,axis=1).tolist(),
                endpoint_value_fraction=np.mean((x==x.min(axis=1)[:,None]) | (x==x.max(axis=1)[:,None]),axis=1).tolist(),
                finite=bool(np.isfinite(x).all()),flat_channels=np.flatnonzero(np.ptp(x,axis=1)==0).tolist())


def metrics(x, fs, roi):
    # Use central half for comparable spectral summaries, not an accepted safe margin.
    core = x[:, x.shape[1]//4:3*x.shape[1]//4]
    f, psd = spectrum(core, fs)
    theta = band(f,psd,4,8)
    line = band(f,psd,49.5,50.5)
    flank = (band(f,psd,47,49)+band(f,psd,51,53))/4
    return dict(theta_uveq2=(theta*1e12).tolist(),line50_uveq2=(line*1e12).tolist(),
                line50_vs_flanks_db=(10*np.log10(line/flank)).tolist(),
                harmonic100_uveq2=(band(f,psd,99.5,100.5)*1e12).tolist(),
                high200_250_uveq2=(band(f,psd,200,250)*1e12).tolist()), (f,psd[roi].mean(axis=0))


def compare(a, b, roi):
    # Differences between candidates, not errors against a physiological ground truth.
    n=a.shape[1];delta=a-b
    ix=slice(n//4,3*n//4)
    return dict(roi_center_rms_uveq=float(np.mean(rms(delta[roi,ix]))*1e6),
                scalp_center_median_rms_uveq=float(np.median(rms(delta[:64,ix]))*1e6),
                scalp_edge1s_median_rms_uveq=float(np.median(rms(np.concatenate([delta[:64,:512],delta[:64,-512:]],axis=1)))*1e6),
                max_difference_uveq=float(np.max(abs(delta))*1e6))


def temporal_comparison(t, a, b):
    keep=(t>=t[-1]/4)&(t<=3*t[-1]/4)
    aa=a[keep];bb=b[keep]
    corr=float(np.corrcoef(aa,bb)[0,1])
    lags=range(-4,5); scores=[]
    for lag in lags:
        av=aa[max(0,lag):min(len(aa),len(aa)+lag)]
        bv=bb[max(0,-lag):min(len(bb),len(bb)-lag)]
        scores.append(float(np.corrcoef(av,bv)[0,1]))
    return dict(center_theta_power_ratio=float(np.mean(bb)/np.mean(aa)),
                center_envelope_correlation=corr,best_grid_lag_s=list(lags)[int(np.argmax(scores))]*.125)


def snapshot(paths):
    return {str(p):(p.stat().st_size,p.stat().st_mtime_ns) for p in paths}


def run(project):
    metadata,root=metadata_checks(project)
    eeg=root/'sub-s1/eeg/sub-s1_task-task_eeg.set'
    folder=project/'data/derivatives/sub-s1'
    protected=[eeg,eeg.with_suffix('.fdt'),eeg.with_name('sub-s1_task-task_events.tsv'),*folder.iterdir()]
    initial=snapshot([p for p in protected if p.is_file()])
    with (folder/'raw_quality_windows.tsv').open(encoding='utf-8') as f:
        old_windows={r['window_id']:r for r in csv.DictReader(f,delimiter='\t')}
    with (folder/'linked_trials.tsv').open(encoding='utf-8') as f:
        trials=list(csv.DictReader(f,delimiter='\t'))
    with eeg.with_name('sub-s1_task-task_events.tsv').open(encoding='utf-8') as f:
        events=np.array([int(r['sample']) for r in csv.DictReader(f,delimiter='\t')])
    starts=np.array(metadata['block_starts']);ends=np.array(metadata['block_ends'])
    windows=[]
    for label in ['S1-50','S4-50','S8-50']:
        row=old_windows[label];center=round((int(row['start_sample'])+5120)/1024)*1024
        windows.append((label,center-48*1024,center+48*1024))
    windows.append(('last24',int(starts[-1]),int(ends[-1])))
    raw=mne.io.read_raw_eeglab(eeg,preload=False,verbose='ERROR')
    assert not raw.preload and raw.info['sfreq']==1024 and len(raw.ch_names)==66
    assert np.array_equal(np.rint(raw.annotations.onset*1024).astype(int),events)
    roi=[raw.ch_names.index(n) for n in ROI]
    result=dict(scope='bounded real EEG diagnostics; no settings adopted; no waveform export',
                versions=dict(python=sys.version.split()[0],mne=mne.__version__,numpy=np.__version__,scipy=scipy.__version__),
                channel_names=raw.ch_names,roi_names=ROI,metadata=metadata,windows={},boundaries=[])
    plot_data={};reads=[]
    def read(a,b):
        assert 0<=a<b<=raw.n_times and b-a<=96*1024 and a%1024==0 and b%1024==0
        x=raw.get_data(start=a,stop=b)
        assert x.shape==(66,b-a) and np.isfinite(x).all()
        reads.append([int(a),int(b)])
        return x
    try:
        for label,a,b in windows:
            print('Diagnosing '+label,flush=True)
            assert np.searchsorted(starts,a,side='right')==np.searchsorted(starts,b-1,side='right')
            x=read(a,b);fingerprint=hashlib.sha256(x.tobytes()).hexdigest()
            # Independent stored-value check does not establish physical volts.
            with eeg.with_suffix('.fdt').open('rb') as f:
                f.seek(a*66*4)
                direct=np.frombuffer(f.read(16*66*4),dtype='<f4').astype(float).reshape(16,66).T*1e-6
            assert np.array_equal(direct,x[:,:16])
            info=dict(native_start=a,native_stop_exclusive=b,duration_s=(b-a)/1024,
                      raw_distribution=distribution(x),candidates={},order_differences={},resampler_differences={})
            raw_metrics,raw_psd=metrics(x,1024,roi);info['raw_metrics']=raw_metrics
            fwide,pwide=spectrum(x[:,x.shape[1]//4:3*x.shape[1]//4],1024)
            info['native_504_508_uveq2']=(band(fwide,pwide,504,508)*1e12).tolist()
            t,power=theta_time(x,1024,roi)
            plot=dict(raw_psd=raw_psd,psd={},theta=(t,power),theta_candidates={})
            sampled={method:downsample(x,method) for method in METHODS}
            for method,y in sampled.items():
                info['resampler_differences'][method]=compare(y,sampled['polyphase161'],roi)
                sm,_=metrics(y,512,roi);info['candidates']['resample_only/'+method]=sm
            for branch in BRANCHES:
                native_filtered=filtering(x,1024,branch)
                for method in METHODS:
                    after=filtering(sampled[method],512,branch)
                    before=downsample(native_filtered,method)
                    key=branch+'/'+method
                    for order,y in [('resample_first',after),('filter_first',before)]:
                        met,psd=metrics(y,512,roi);ty,py=theta_time(y,512,roi)
                        assert np.array_equal(ty,t)
                        met['temporal']=temporal_comparison(t,power,py)
                        info['candidates'][key+'/'+order]=met
                        if method=='polyphase161' and order=='resample_first':
                            plot['psd'][branch]=psd;plot['theta_candidates'][branch]=py
                    info['order_differences'][key]=compare(after,before,roi)
            # Central 24-s crop vs 96-s context quantifies crop-edge sensitivity.
            info['crop24_vs_context']={}
            if label!='last24':
                crop=x[:,36*1024:60*1024]
                for branch in BRANCHES:
                    info['crop24_vs_context'][branch]=compare(chain(crop,branch),chain(x,branch)[:,36*512:60*512],roi)
            selected=events[(events>=a)&(events<b)]
            mapped=np.rint((selected-a)/2).astype(int)
            assert np.all(mapped>=0) and np.all(mapped<(b-a)//2) and np.all(np.diff(mapped)>0)
            assert np.array_equal(mapped+a//2,np.rint(selected/2).astype(int))
            info['event_check']=dict(count=len(selected),max_abs_residual_s=float(np.max(abs((mapped/512+a/1024)-selected/1024))),
                                     output_samples=(b-a)//2,output_spacing_s=1/512,
                                     duration_preserved_s=(b-a)/1024,last_sample_precedes_stop_s=1/512)
            assert fingerprint==hashlib.sha256(x.tobytes()).hexdigest()
            result['windows'][label]=info;plot_data[label]=plot
        for boundary in starts[1:]:
            boundary=int(boundary);a=boundary-24*1024;b=boundary+24*1024
            print('Diagnosing boundary '+str(boundary),flush=True)
            x=read(a,b);parts=np.split(x,2,axis=1)
            record=dict(sample=boundary,native_start=a,native_stop_exclusive=b,branches={},resampling={})
            for method in METHODS:
                joined=downsample(x,method);split=np.concatenate([downsample(q,method) for q in parts],axis=1)
                record['resampling'][method]=compare(joined,split,roi)
            for branch in BRANCHES:
                joined=chain(x,branch);split=np.concatenate([chain(q,branch) for q in parts],axis=1)
                diff=joined-split;bins=[]
                distance=abs(np.arange(diff.shape[1])/512-24)
                for lo,hi in [(0,.25),(.25,1),(1,3),(3,6),(6,12),(12,20)]:
                    mask=(distance>=lo)&(distance<hi)
                    bins.append(dict(distance_s=[lo,hi],roi_mean_rms_uveq=float(np.mean(rms(diff[roi][:,mask]))*1e6),
                                     scalp_median_rms_uveq=float(np.median(rms(diff[:64,mask]))*1e6)))
                previous=max((r for r in trials if int(r['feedback_sample'])<boundary),key=lambda r:int(r['feedback_sample']))
                fb=int(previous['feedback_sample']);lo=int(np.rint((fb-a)/2))-768;hi=lo+2304+1
                assert 0<=lo<hi<=24*512
                jt,jp=theta_time(joined,512,roi);st,sp=theta_time(split,512,roi)
                nearby=abs(jt-24)<=12
                record['branches'][branch]=dict(distance_bins=bins,
                    previous_feedback=dict(task=previous['task'],trial=int(previous['trial_number']),native_sample=fb,
                        epoch_end_clearance_s=(boundary-(fb+3072))/1024,
                        roi_window_difference_rms_uveq=float(np.mean(rms(diff[roi,lo:hi]))*1e6)),
                    theta_envelope_relative_rms=float(rms(jp[nearby]-sp[nearby])/rms(sp[nearby])))
                if boundary==starts[-1]:
                    plot_data['last_boundary_'+branch]=(np.arange(diff.shape[1])/512-24,np.mean(abs(diff[roi]),axis=0)*1e6)
            result['boundaries'].append(record)
        assert initial==snapshot([Path(f) for f in initial]),'Source or pre-existing artifact size/mtime changed'
        assert not raw.preload and raw.info['sfreq']==1024
    finally:
        raw.close()
    merged=[]
    for a,b in sorted(reads):
        if merged and a<=merged[-1][1]:merged[-1][1]=max(b,merged[-1][1])
        else:merged.append([a,b])
    count=sum(b-a for a,b in merged)
    result['read_scope']=dict(intervals=reads,unique_intervals=merged,unique_seconds=count/1024,
                              recording_fraction=count/metadata['block_ends'][-1],
                              source_and_previous_artifact_size_mtime_unchanged=True,
                              independent_fdt_scaling_check='16 samples x 66 channels in each of four windows matched',
                              all_in_memory_input_fingerprints_unchanged=True)
    return result,plot_data


def figure(path,plots):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(2,3,figsize=(16,9))
    for ax,label in zip(axes[0],['S1-50','S4-50','last24']):
        plot=plots[label];f,p=plot['raw_psd'];ax.semilogy(f,p*1e12,label='raw')
        for name,(f,p) in plot['psd'].items():ax.semilogy(f,p*1e12,label=name)
        ax.set(xlim=(.25,110),xlabel='Hz',ylabel='ROI mean PSD (uV-equivalent squared/Hz)',title=label+'; central half')
    ax=axes[1,0];p=plots['last24'];t,y=p['theta'];ax.plot(t,y*1e12,label='raw')
    for name,y in p['theta_candidates'].items():ax.plot(t,y*1e12,label=name)
    ax.set(xlabel='Seconds in last block',ylabel='Diagnostic 4-8 Hz power (uV-equivalent squared)',title='2-s Hann windows; not paper FMtheta')
    ax=axes[1,1]
    for branch in BRANCHES:
        t,y=plots['last_boundary_'+branch];ax.plot(t,y,label=branch)
    ax.set(xlim=(-20,20),xlabel='Seconds from final internal boundary',ylabel='Mean ROI absolute difference (uV-equivalent)',title='Joined vs separate processing; neither is truth')
    ax=axes[1,2]
    for label in ['S1-50','S4-50','S8-50','last24']:
        f,p=plots[label]['raw_psd'];ax.semilogy(f,p*1e12,label=label)
    ax.set(xlim=(180,512),xlabel='Native frequency (Hz)',ylabel='ROI mean PSD (uV-equivalent squared/Hz)',title='Native high-frequency content')
    for ax in axes.flat:ax.grid(alpha=.2);ax.legend(fontsize=7)
    fig.suptitle('Bounded real-signal diagnostics: no adopted pipeline, reference change, ICA or rejection')
    fig.tight_layout();fig.savefig(path,dpi=130);plt.close(fig)


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--write',action='store_true')
    args=parser.parse_args();project=Path(__file__).resolve().parent.parent
    out=project/'data/derivatives/sub-s1'
    paths=[out/'real_signal_candidates.json',out/'real_signal_candidates.png']
    if args.write and any(p.exists() for p in paths):raise FileExistsError('Refusing to overwrite diagnostic outputs')
    result,plots=run(project)
    payload=json.dumps(result,indent=2,allow_nan=False)
    if args.write:
        with paths[0].open('x',encoding='utf-8') as f:f.write(payload)
        figure(paths[1],plots)
        assert json.loads(paths[0].read_text(encoding='utf-8'))==result
    else:print(payload)
    print('Completed bounded diagnostics. No EEG arrays saved; no reference, ICA or exclusions applied.')


if __name__=='__main__':
    main()

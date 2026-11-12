"""Create provisionally approved sub-s1 trial branches, with no ICA or exclusions.

--run creates a new ignored directory exclusively. --verify reads its outputs.
The arrays use assumed reader-scaled volts; calibration and original reference
remain unverified. A success record does not authorize ICA training or epochs.
"""
import argparse
from backup_project import check_historical
import csv
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

import mne
import numpy as np
import scipy
from mne.filter import create_filter, filter_data, resample
from scipy.io import loadmat
from scipy.signal import firwin, welch

FS=512
SPECS={
    'ica':dict(l_freq=1.,h_freq=None,method='fir',l_trans_bandwidth=1.),
    'analysis':dict(l_freq=.1,h_freq=100.,method='iir',iir_params=dict(order=4,ftype='butter',output='sos')),
    'notch':dict(l_freq=[51.],h_freq=[49.],method='fir',l_trans_bandwidth=.5,h_trans_bandwidth=.5),
}
RESAMPLER=firwin(161,230,fs=1024,window=('kaiser',8.6))


def read_rows(path):
    with path.open(encoding='utf-8',newline='') as f:return list(csv.DictReader(f,delimiter='\t'))


def write_rows(path,rows):
    with path.open('x',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter='\t');writer.writeheader();writer.writerows(rows)


def write_json(path,value):
    with path.open('x',encoding='utf-8') as f:json.dump(value,f,indent=2,allow_nan=False)


def file_stat(path):
    st=path.stat();return [st.st_size,st.st_mtime_ns]


def filtered(x,branch):
    y=filter_data(x,FS,phase='zero',pad='reflect_limited',copy=True,verbose='ERROR',**SPECS[branch])
    return filter_data(y,FS,phase='zero',pad='reflect_limited',copy=True,verbose='ERROR',**SPECS['notch'])


def reference(x):
    # Provisional scalp membership only; auxiliaries retain their temporal processing.
    y=x.copy();y[:64]-=x[:64].mean(axis=0);return y


def coordinate(native,blocks):
    for b in blocks:
        if b['native_start']<=native<b['native_stop']:
            out=b['output_start']+int(np.rint((native-b['native_start'])/2))
            if not b['output_start']<=out<b['output_stop']:raise ValueError('Rounded event leaves its block')
            return out,b['block'],out/FS-native/1024
    raise ValueError('Native sample outside recording')


def inputs(project):
    config=json.loads((project/'config.local.json').read_text(encoding='utf-8'))
    root=Path(config['data_root']);root=(root if root.is_absolute() else project/root).resolve()
    eeg=root/'sub-s1/eeg/sub-s1_task-task_eeg.set'
    d=loadmat(eeg,variable_names=['urevent','event','pnts','srate','chanlocs','ref'],simplify_cells=True)
    starts=[int(e['latency'])-1 for e in d['urevent'] if e['type']=='Start Epoch']
    ends=starts[1:]+[int(d['pnts'])]
    assert d['srate']==1024 and starts[0]==0 and len(starts)==9 and ends[-1]==4702208
    blocks=[];offset=0
    for i,(a,b) in enumerate(zip(starts,ends),1):
        assert a%2==0 and b>a and (b-a)%2==0
        length=(b-a)//2
        blocks.append(dict(block=i,native_start=a,native_stop=b,output_start=offset,output_stop=offset+length,duration_s=(b-a)/1024))
        offset+=length
    names=[c['labels'] for c in d['chanlocs']]
    assert len(names)==66 and names[-2:]==['EOG1','EOG2']
    assert set(names[:64])==set(mne.channels.make_standard_montage('biosemi64').ch_names)
    events=read_rows(eeg.with_name('sub-s1_task-task_events.tsv'));mapped=[]
    assert len(events)==1704
    assert [int(e['sample']) for e in events]==[int(e['latency'])-1 for e in d['event']]
    for rownum,e in enumerate(events,2):
        native=int(e['sample']);out,block,residual=coordinate(native,blocks)
        mapped.append(dict(e,source_tsv_line=rownum,native_sample=native,output_sample=out,block=block,residual_s=residual))
    coords=[e['output_sample'] for e in mapped];assert np.all(np.diff(coords)>0)
    assert max(abs(e['residual_s']) for e in mapped)<=1/1024
    trials=[]
    for row in read_rows(project/'data/derivatives/sub-s1/linked_trials.tsv'):
        native=int(row['feedback_sample']);out,block,residual=coordinate(native,blocks)
        assert any(e['native_sample']==native and e['output_sample']==out for e in mapped)
        trials.append(dict(participant_id='sub-s1',task=row['task'],trial_number=int(row['trial_number']),
                           native_feedback_sample=native,output_feedback_sample=out,block=block,residual_s=residual))
    assert len(trials)==560
    for task in ['REW','PUN']:assert [r['trial_number'] for r in trials if r['task']==task]==list(range(1,281))
    return root,eeg,blocks,names,mapped,trials


def preflight():
    for name,length in [('ica',1691),('notch',3381)]:
        c=create_filter(None,FS,phase='zero',verbose='ERROR',**SPECS[name]);assert len(c)==length and np.allclose(c,c[::-1],rtol=0,atol=1e-15)
    c=create_filter(None,FS,phase='zero',verbose='ERROR',**SPECS['analysis']);assert c['padlen']==821
    x=np.arange(66*16,dtype=float).reshape(66,16);y=reference(x)
    assert np.allclose(y[:64].mean(axis=0),0) and np.array_equal(x[64:],y[64:])
    toy=[dict(block=1,native_start=0,native_stop=8,output_start=0,output_stop=4),dict(block=2,native_start=8,native_stop=16,output_start=4,output_stop=8)]
    assert coordinate(8,toy)==(4,2,0.)
    assert coordinate(1,toy)[0]==0 and coordinate(3,toy)[0]==2
    try:coordinate(7,toy)
    except ValueError:pass
    else:raise AssertionError('Invalid last-sample rounding accepted')


def verify(project,out,restore_manifest=None):
    _,eeg,blocks,names,events,trials=inputs(project)
    manifest=json.loads((out/'manifest.json').read_text(encoding='utf-8'))
    assert manifest['channels']==names and manifest['blocks']==blocks
    check_historical(manifest['protected_input_stats'],project,restore_manifest)
    stored=read_rows(out/'events.tsv');assert len(stored)==len(events)
    for a,b in zip(stored,events):
        for key,value in b.items():assert a[key]==str(value),(key,a[key],value)
    for filename,expected in [('blocks.tsv',blocks),('trial_coordinates.tsv',trials)]:
        stored=read_rows(out/filename);assert len(stored)==len(expected)
        for a,b in zip(stored,expected):
            assert all(a[k]==str(v) for k,v in b.items())
    summary={}
    for branch in ['ica','analysis']:
        x=np.load(out/(branch+'_input.npy'),mmap_mode='r',allow_pickle=False)
        assert x.shape==(66,2351104) and x.dtype==np.float64
        max_mean=0.;max_abs=0.
        for start in range(0,x.shape[1],10*FS):
            chunk=x[:,start:start+10*FS];assert np.isfinite(chunk).all()
            max_mean=max(max_mean,float(np.max(abs(chunk[:64].mean(axis=0)))))
            max_abs=max(max_abs,float(np.max(abs(chunk))))
        assert max_mean<1e-12 # Floating-point zero-sum check, never a physical rejection rule.
        summary[branch]=dict(shape=list(x.shape),dtype=str(x.dtype),all_finite=True,
                              max_scalp_mean_abs_v=max_mean,max_abs_v=max_abs)
    assert not np.array_equal(np.load(out/'ica_input.npy',mmap_mode='r')[:,:4096],np.load(out/'analysis_input.npy',mmap_mode='r')[:,:4096])
    return dict(status='technical_checks_passed_only',branches=summary,events=1704,feedback_trials=560,blocks=9,
                duration_s=4592,output_spacing_s=1/512,max_event_residual_s=1/1024,
                native_inputs_unchanged_by_size_mtime=True,ica_fitted=False,exclusions_applied=False,
                final_analysis_ready=False)


def psd(x,fs):
    n=min(2*fs,x.shape[1]);return welch(x,fs=fs,window='hann',nperseg=n,noverlap=n//2,detrend='constant',scaling='density')


def power(f,p,lo,hi):
    keep=(f>=lo)&(f<=hi);return np.trapezoid(p[:,keep],f[keep],axis=1)


def qc(project,out,eeg,blocks,names):
    arrays={b:np.load(out/(b+'_input.npy'),mmap_mode='r') for b in ['ica','analysis']}
    screens=[];top=[]
    for block in blocks:
        edges=list(range(block['output_start'],block['output_stop'],8*FS))+[block['output_stop']]
        if edges[-1]-edges[-2]<4*FS:edges.pop(-2)
        rows=[]
        for a,b in zip(edges,edges[1:]):
            f,p=psd(arrays['ica'][:64,a:b],FS)
            hf=power(f,p,30,45)+power(f,p,55,90);low=power(f,p,4,20);ch=int(np.argmax(hf))
            rows.append(dict(block=block['block'],output_start=a,output_stop=b,start_s=a/FS,
                max_hf_channel=names[ch],max_hf_uveq2=float(hf[ch]*1e12),median_hf_uveq2=float(np.median(hf)*1e12),
                median_hf_to_4_20=float(np.median(hf/low)),classification='review_only_not_muscle_diagnosis'))
        screens.extend(rows);top.append(max(rows,key=lambda r:r['max_hf_uveq2']))
    write_rows(out/'artifact_screen.tsv',screens)
    raw=mne.io.read_raw_eeglab(eeg,preload=False,verbose='ERROR');stats=[];plot_psd={};rank=[]
    try:
        for row in read_rows(project/'data/derivatives/sub-s1/raw_quality_windows.tsv'):
            native=int(row['start_sample']);a,block,residual=coordinate(native,blocks);b=a+10*FS
            assert b<=blocks[block-1]['output_stop']
            x=raw.get_data(start=native,stop=native+10240)
            variants={'raw_original':(x,1024),'raw_scalp_reference_only':(reference(x),1024),
                      'ica':(arrays['ica'][:,a:b],FS),'analysis':(arrays['analysis'][:,a:b],FS)}
            for name,(y,fs) in variants.items():
                f,p=psd(y,fs)
                for i,ch in enumerate(names):
                    stats.append(dict(window=row['window_id'],branch=name,channel=ch,
                        std_uveq=float(np.std(y[i])*1e6),ptp_uveq=float(np.ptp(y[i])*1e6),
                        power_4_8_uveq2=float(power(f,p,4,8)[i]*1e12),
                        power_50_uveq2=float(power(f,p,49.5,50.5)[i]*1e12),
                        power_100_uveq2=float(power(f,p,99.5,100.5)[i]*1e12)))
                if row['window_id'] in ['S1-50','S4-50','S9-50']:plot_psd.setdefault(row['window_id'],{})[name]=(f,p[:64].mean(axis=0)*1e12)
            if row['window_id'] in ['S1-50','S4-50','S9-50']:
                for branch in arrays:
                    v=np.linalg.svd(np.array(arrays[branch][:64,a:b]),compute_uv=False)
                    tol=v[0]*max(64,b-a)*np.finfo(float).eps
                    rank.append(dict(window=row['window_id'],branch=branch,numerical_rank=int(np.sum(v>tol)),tolerance_v=float(tol)))
        # Compare whole-block processing to the prior bounded 24-s padding policy
        # for the final block only. The other side of its boundary is never used.
        last=blocks[-1];x=raw.get_data(start=last['native_start'],stop=last['native_stop'])
        shared=resample(x,up=1,down=2,method='polyphase',window=RESAMPLER,pad='reflect',verbose='ERROR')
        residuals={}
        for branch in arrays:
            expected=reference(filtered(shared,branch));observed=arrays[branch][:,last['output_start']:last['output_stop']]
            residuals[branch]=float(np.max(abs(observed-expected)));assert residuals[branch]<1e-12
        transient_native=2925867;event,block,residual=coordinate(transient_native,blocks)
        artifact=dict(native_sample=transient_native,output_sample=event,residual_s=residual,block=block,
                      task='PUN',trial=60,role='unresolved_artifact_candidate',new_boundary=False,
                      ica_training_eligibility='undecided',final_epoch_eligibility='undecided')
        for branch,x in arrays.items():artifact[branch+'_scalp_ptp_uveq']=(np.ptp(x[:64,event-10:event+11],axis=1)*1e6).tolist()
        write_json(out/'artifact_candidates.json',[artifact])
        write_rows(out/'window_qc.tsv',stats)
        result=dict(screen_windows=len(screens),top_by_block=top,bounded_rank_checks=rank,
                    final_block_full_recompute_max_error_v=residuals,
                    transient=artifact,screening_limit='Numerical scan and selected visual review; no trained-rater muscle clearance or training mask.')
        write_json(out/'qc_summary.json',result)
        draw(out,arrays,top,plot_psd,names,event)
        return result
    finally:raw.close()


def draw(out,arrays,top,plot_psd,names,transient):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axs=plt.subplots(4,3,figsize=(16,13))
    for ax,row in zip(axs.flat,top):
        a,b=row['output_start'],row['output_stop'];ch=names.index(row['max_hf_channel'])
        for branch,x in arrays.items():
            v=np.array(x[ch,a:b])*1e6;ax.plot(np.arange(len(v))/FS+a/FS,v-np.median(v),label=branch,lw=.7)
        ax.set(title=f"Block {row['block']}: {names[ch]} (HF-ranked, unclassified)",xlabel='Recording seconds',ylabel='Median-centered uV-equivalent')
    for ax,label in zip(axs.flat[9:11],['S1-50','S4-50']):
        for branch,(f,p) in plot_psd[label].items():
            keep=(f>=.5)&(f<=125);ax.semilogy(f[keep],p[keep],label=branch,lw=.8)
        ax.set(title=label+' pre/post scalp spectrum',xlabel='Hz',ylabel='uV-equivalent squared/Hz')
    ax=axs.flat[11]
    for branch,x in arrays.items():
        a,b=transient-128,transient+128
        ax.plot((np.arange(a,b)-transient)/FS,np.max(abs(x[:64,a:b]),axis=0)*1e6,label=branch)
    ax.set(title='Known transient retained after scalp reference',xlabel='Seconds from rounded transient coordinate',ylabel='Maximum absolute scalp uV-equivalent')
    for ax in axs.flat:ax.grid(alpha=.2);ax.legend(fontsize=6)
    fig.suptitle('Provisional two branches: QC candidates only; no ICA or channel/trial rejection')
    fig.tight_layout();fig.savefig(out/'qc.png',dpi=130);plt.close(fig)


def run(project,out):
    if out.exists():raise FileExistsError('Refusing to overwrite existing trial directory; use --verify')
    preflight();root,eeg,blocks,names,events,trials=inputs(project)
    assert out.resolve().is_relative_to(project.resolve()) and not out.resolve().is_relative_to(root)
    if shutil.disk_usage(project).free<4*2**30:raise OSError('At least 4 GiB free required for trial outputs')
    base=project/'data/derivatives/sub-s1'
    protected=[eeg,eeg.with_suffix('.fdt'),eeg.with_name('sub-s1_task-task_events.tsv'),*base.iterdir()]
    protected={str(f.resolve()):file_stat(f) for f in protected if f.is_file()}
    out.mkdir() # Exclusive directory creation; partial outputs never count as validated.
    manifest=dict(status='PROVISIONAL_TRIAL_NOT_FINAL_ANALYSIS',completion_requires='validation.json with technical_checks_passed_only',
        participant='sub-s1',source_eeg='sub-s1/eeg/sub-s1_task-task_eeg.set',protected_input_stats=protected,
        python=sys.version.split()[0],versions=dict(mne=mne.__version__,numpy=np.__version__,scipy=scipy.__version__),
        git_head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=project,text=True).strip(),
        script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        uv_lock_sha256=hashlib.sha256((project/'uv.lock').read_bytes()).hexdigest(),
        channels=names,scalp_reference_indices=list(range(64)),auxiliary_indices=[64,65],
        channel_roles='64 scalp-style and two unverified auxiliaries are trial assumptions',
        units='reader-scaled volts: stored values * 1e-6; physical calibration and original reference unverified',
        reference='instantaneous mean of first64 subtracted only from first64 after branch filters/notch',
        processing_order=['independent native block','polyphase resample','fork','branch filter','FIR50 notch','scalp64 average reference'],
        resample=dict(up=1,down=2,method='polyphase',pad='reflect',fir_taps=RESAMPLER.tolist(),cutoff_hz=230,kaiser_beta=8.6),
        filters=SPECS,filter_phase='zero',filter_pad='reflect_limited',blocks=blocks,output_shape=[66,2351104],
        dtype='float64',output_sfreq=512,event_rounding='block-local numpy.rint ties to even; native coordinates retained',
        boundary_policy='nine provisional half-open blocks; no data from adjacent blocks used in temporal processing',
        exclusions=[],ica_fitted=False,transient_training_and_epoch_use='undecided')
    write_json(out/'manifest.json',manifest);write_rows(out/'blocks.tsv',blocks);write_rows(out/'events.tsv',events);write_rows(out/'trial_coordinates.tsv',trials)
    arrays={b:np.lib.format.open_memmap(out/(b+'_input.npy'),mode='w+',dtype=np.float64,shape=(66,2351104)) for b in ['ica','analysis']}
    raw=mne.io.read_raw_eeglab(eeg,preload=False,verbose='ERROR');eog_checks=[]
    try:
        assert raw.ch_names==names and raw.info['sfreq']==1024 and not raw.preload
        assert np.array_equal(np.rint(raw.annotations.onset*1024).astype(int),[r['native_sample'] for r in events])
        for block in blocks:
            a,b=block['native_start'],block['native_stop'];c,d=block['output_start'],block['output_stop']
            print(f"Processing block {block['block']}/9 ({block['duration_s']:g} s)",flush=True)
            # Channel batches retain the entire block's temporal context.
            for ch in range(0,66,8):
                picks=list(range(ch,min(ch+8,66)));x=raw.get_data(picks=picks,start=a,stop=b)
                assert np.isfinite(x).all()
                shared=resample(x,up=1,down=2,method='polyphase',window=RESAMPLER,pad='reflect',verbose='ERROR')
                assert shared.shape==(len(picks),d-c)
                for branch,mapped in arrays.items():
                    y=filtered(shared,branch);assert np.isfinite(y).all();mapped[ch:ch+len(picks),c:d]=y
                del x,shared,y
            for branch,mapped in arrays.items():
                before=hashlib.sha256(mapped[64:,c:d].tobytes()).hexdigest()
                for j in range(c,d,10*FS):mapped[:,j:min(j+10*FS,d)]=reference(mapped[:,j:min(j+10*FS,d)])
                after=hashlib.sha256(mapped[64:,c:d].tobytes()).hexdigest();assert before==after
                eog_checks.append(dict(block=block['block'],branch=branch,eog_unchanged_by_reference=True))
                mapped.flush()
        assert all(file_stat(Path(f))==v for f,v in protected.items())
    finally:raw.close()
    arrays.clear()
    print('Processing complete; validating full arrays and reviewing QC candidates.',flush=True)
    summary=verify(project,out);summary['eog_reference_checks']=eog_checks
    qc(project,out,eeg,blocks,names)
    assert all(file_stat(Path(f))==v for f,v in protected.items())
    write_json(out/'validation.json',summary)
    print(json.dumps(summary,indent=2));print('Trial branches verified. ICA, rejection, epochs and TFR remain unexecuted.')


def main():
    parser=argparse.ArgumentParser(description=__doc__);g=parser.add_mutually_exclusive_group(required=True)
    g.add_argument('--run',action='store_true');g.add_argument('--verify',action='store_true');parser.add_argument("--restore-manifest",type=Path);args=parser.parse_args()
    project=Path(__file__).resolve().parent.parent;out=project/'data/derivatives/sub-s1/preprocessing_trial_v1'
    if args.run:run(project,out)
    else:preflight();print(json.dumps(verify(project,out,args.restore_manifest),indent=2))


if __name__=='__main__':main()

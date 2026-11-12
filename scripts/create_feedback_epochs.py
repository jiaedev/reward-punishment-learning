"""Feedback epochs and descriptive QC only: retain every trial, no TFR or rejection."""
import argparse
from backup_project import check_historical
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import sys
import textwrap

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import mne
import numpy as np
from scipy.signal import welch

from fit_ica_trial import rows, write_json, write_rows
from review_ica_components import stats, FRONTAL, ROI

FS = 512
OFFSETS = np.arange(-768, 1537)
SCREEN_Z = 5.0
FLAG_NAMES = ['amplitude_candidate','abrupt_change_candidate','high_frequency_candidate',
              'anterior_excursion_candidate','block_edge_review_6s','crosses_processing_boundary','known_transient']


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def epoch_psd(x):
    """Mean Hann-window PSD including a final end-anchored window; no TFR."""
    starts=list(range(0,x.shape[-1]-1024+1,512))
    if starts[-1]!=x.shape[-1]-1024:starts.append(x.shape[-1]-1024)
    psds=[]
    for start in starts:
        hz,p=welch(x[...,start:start+1024],fs=FS,window='hann',nperseg=1024,noverlap=0,
                   detrend='constant',scaling='density',axis=-1)
        psds.append(p)
    return hz,np.mean(psds,axis=0)


def measure(x, front):
    """Stationary Welch QC is not a time-frequency or FMtheta analysis."""
    hz,p=epoch_psd(x)
    def power(lo,hi):
        use=(hz>=lo)&(hz<=hi)
        return np.trapezoid(p[:,use],hz[use],axis=1)
    hf=power(30,45)+power(55,90)
    ant=x[front].mean(axis=0)
    eog=np.corrcoef(np.vstack([ant,x[64:]]))[0,1:]
    return dict(ptp=np.ptp(x,axis=1),step=np.max(abs(np.diff(x,axis=1)),axis=1),
        sd=np.std(x,axis=1),rms=np.sqrt(np.mean(x*x,axis=1)),hf=hf,hf_fraction=hf/power(1,100),
        anterior_ptp=float(np.ptp(ant)),anterior_eog_r=eog)


def standardize(values, tasks, alternative):
    # Review prioritization only; no absolute units, condition contrast or trial rejection.
    result=np.zeros_like(values);other=np.zeros_like(values);refs={}
    for task in ['REW','PUN']:
        ids=np.array([t==task for t in tasks]);v=np.log10(np.maximum(values[ids],np.finfo(float).tiny))
        center=np.median(v,axis=0);scale=1.4826*np.median(abs(v-center),axis=0)
        if np.any(scale==0):raise ValueError('Zero robust scale: inspect before choosing another screening rule')
        result[ids]=(v-center)/scale
        other[ids]=(np.log10(np.maximum(alternative[ids],np.finfo(float).tiny))-center)/scale
        refs[task]=dict(log10_median=np.asarray(center).tolist(),log10_scaled_MAD=np.asarray(scale).tolist())
    return result,other,refs


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--run',action='store_true',required=True);parser.add_argument("--restore-manifest",type=Path);args=parser.parse_args()
    root=Path(__file__).resolve().parent.parent;base=root/'data/derivatives/sub-s1/analysis_ica_cleaned_v1'
    out=base.parent/'feedback_epochs_v1';fit=base.parent/'ica_trial_v1'
    if out.exists():raise FileExistsError('Refusing to overwrite existing feedback epochs')
    manifest=json.loads((base/'manifest.json').read_text());valid=json.loads((base/'validation.json').read_text())
    assert valid['status']=='technical_checks_passed' and valid['removed_components']==[4,5,7,15] and valid['retained_00_01']
    linked_path=base.parent/'linked_trials.tsv'
    paths=[p for folder in [base,fit] for p in folder.iterdir() if p.is_file()]+[linked_path]
    protected=stats(paths)
    native=json.loads((base.parent/'preprocessing_trial_v1/manifest.json').read_text())['protected_input_stats']
    check_historical(native,root,args.restore_manifest)
    x=np.load(base/'analysis_cleaned.npy',mmap_mode='r');assert x.shape==(66,2351104) and x.dtype==np.float64
    channels=manifest['channels'];front=[channels.index(c) for c in FRONTAL];roi=[channels.index(c) for c in ROI]
    coord=rows(base/'trial_coordinates.tsv');linked=rows(linked_path);events=rows(base/'events.tsv')
    key=lambda r:(r['participant_id'],r['task'],int(r['trial_number']))
    lookup={key(r):r for r in linked};assert len(lookup)==len(linked)==len(coord)==560
    assert len({key(r) for r in coord})==560
    assert all(sorted(int(r['trial_number']) for r in coord if r['task']==task)==list(range(1,281)) for task in ['REW','PUN'])
    event_lookup={int(r['source_tsv_line']):r for r in events};assert len(event_lookup)==len(events)==1704
    boundaries=[b['output_start'] for b in manifest['blocks'][1:]]
    training=rows(fit/'training_windows.tsv');holds=json.loads((fit/'training_holds.json').read_text())
    out.mkdir()
    np.save(out/'times.npy',OFFSETS/FS,allow_pickle=False)
    epochs=np.lib.format.open_memmap(out/'epochs.npy',mode='w+',dtype=np.float64,shape=(560,66,len(OFFSETS)))
    metadata=[];measures=[];halves=[];byte_hash=hashlib.sha256()
    settings=dict(status='ALL_TRIALS_ARCHIVED_FINAL_RETENTION_UNDECIDED',input='../analysis_ica_cleaned_v1/analysis_cleaned.npy',
        participant='sub-s1',shape=[560,66,2305],dtype='float64',sfreq=FS,channels=channels,
        tmin=-1.5,tmax=3.,endpoints='both included',relative_start_sample=-768,relative_last_sample=1536,
        feedback_index=768,python_slice='source[feedback-768:feedback+1537]',
        physical_units='unverified reader-scaled volts; diagnostics in microvolt-equivalent',
        baseline=None,additional_filtering=False,detrending='Welch QC only; stored epochs unchanged',
        removed_ICA_components=[4,5,7,15],retained_IC00_IC01=True,trial_exclusions=[],
        original_bad_trial_file_applied=False,blocks=manifest['blocks'],boundary_meaning='inherited processing blocks; physical discontinuities unconfirmed',
        screening=dict(rule='within-task, within-channel log10 metric robust z=(x-median)/(1.4826*MAD); any scalp channel >5; anterior mean PTP separately',
            spectral_QC='mean of Hann-window PSDs at sample starts 0,512,1024,1281 for 2305 samples; end-anchored final window',
            z_threshold=SCREEN_Z,purpose='review flags only; not false-positive controlled and not rejection',
            boundary_guard_s=6,boundary_guard_meaning='inspection prioritization only, not validated safe support'),
        protected_prior_file_stats=protected,script_sha256=sha(Path(__file__)),versions=dict(python=sys.version.split()[0],numpy=np.__version__,mne=mne.__version__))
    write_json(out/'manifest.json',settings)
    for i,r in enumerate(coord):
        link=lookup[key(r)];event=event_lookup[int(link['feedback_tsv_line'])]
        f=int(r['output_feedback_sample']);a=f-768;b=f+1537;block=manifest['blocks'][int(r['block'])-1]
        assert int(r['native_feedback_sample'])==int(link['feedback_sample'])==int(event['native_sample'])
        assert f==int(event['output_sample']) and r['block']==event['block']
        assert event['value']==link['feedback_marker_raw'] and abs(float(r['residual_s'])-float(event['residual_s']))<1e-12
        assert 0<=a<b<=x.shape[1]
        e=np.array(x[:,a:b]);assert e.shape==(66,2305) and np.isfinite(e).all()
        epochs[i]=e;byte_hash.update(e.tobytes(order='C'))
        m=measure(e,front);h=measure(e[:,:-1],front);measures.append(m);halves.append(h)
        cross=[v for v in boundaries if a<v<b]
        clearance=min(a-block['output_start'],block['output_stop']-1-(b-1))
        metadata.append(dict(epoch_index=i,participant_id=r['participant_id'],task=r['task'],trial_number=int(r['trial_number']),
            feedback_valence=link['feedback_valence'],feedback_consequence=link['feedback_consequence'],feedback_event_binary=int(link['feedback_event_binary']),
            feedback_marker_raw=link['feedback_marker_raw'],feedback_tsv_line=int(link['feedback_tsv_line']),
            feedback_set_event_index_0based=int(link['feedback_set_event_index_0based']),feedback_mne_annotation_index_0based=int(link['feedback_mne_annotation_index_0based']),
            native_feedback_sample=int(r['native_feedback_sample']),output_feedback_sample=f,resampling_residual_s=float(r['residual_s']),
            output_start=a,output_last=b-1,output_stop_exclusive=b,block=int(r['block']),
            left_clearance_samples=a-block['output_start'],right_clearance_samples=block['output_stop']-b,
            crosses_processing_boundary=bool(cross),crossed_boundaries=';'.join(map(str,cross)),
            block_edge_review_6s=clearance<6*FS,known_transient=a<=1462934<b,
            transient_relative_s=(1462934-f)/FS if a<=1462934<b else '',
            overlaps_ica_training_sample=any(a<int(v['output_stop']) and b>int(v['output_start']) for v in training),
            overlaps_ica_training_candidate_hold=any(a<v['stop'] and b>v['start'] for v in holds),
            final_analysis_status='undecided',trial_excluded=False))
    epochs.flush();del epochs
    epochs=np.load(out/'epochs.npy',mmap_mode='r');times=np.load(out/'times.npy')
    assert times[0]==-1.5 and times[-1]==3. and times[768]==0 and np.all(np.diff(times)==1/FS)
    # Independent public-API check of sample-inclusive limits, without defaults that alter data.
    r=metadata[0];a=r['output_start'];b=r['output_stop_exclusive']
    raw=mne.io.RawArray(np.array(x[:,a-1:b+1]),mne.create_info(channels,FS,'eeg'),verbose='ERROR')
    check=mne.Epochs(raw,np.array([[769,0,1]]),event_id=1,tmin=-1.5,tmax=3.,baseline=None,proj=False,
        detrend=None,reject=None,flat=None,reject_by_annotation=False,preload=True,verbose='ERROR')
    assert np.array_equal(check.times,times) and np.array_equal(check.get_data()[0],epochs[0])
    metrics={k:np.stack([m[k] for m in measures]) for k in ['ptp','step','sd','rms','hf','hf_fraction']}
    alternatives={k:np.stack([m[k] for m in halves]) for k in ['ptp','step','rms','hf']}
    tasks=[r['task'] for r in metadata];zs={};zhalf={};references={}
    for k in ['ptp','step','hf']:
        zs[k],zhalf[k],references[k]=standardize(metrics[k][:,:64],tasks,alternatives[k][:,:64])
    anterior=np.array([m['anterior_ptp'] for m in measures]);ant_half=np.array([m['anterior_ptp'] for m in halves])
    az,azh,references['anterior_ptp']=standardize(anterior,tasks,ant_half)
    write_json(out/'screening_reference.json',references)
    channel_rows=[];qc=[];endpoint_flag_changes=[]
    metric_flags={'ptp':'amplitude_candidate','step':'abrupt_change_candidate','hf':'high_frequency_candidate'}
    for i,r in enumerate(metadata):
        rec=dict(r)
        for k,name in metric_flags.items():
            rec[name]=bool(np.any(zs[k][i]>SCREEN_Z));rec[k+'_max_robust_z']=float(zs[k][i].max())
            rec[k+'_flag_channels']=';'.join(channels[c] for c in np.flatnonzero(zs[k][i]>SCREEN_Z))
        rec['anterior_excursion_candidate']=bool(az[i]>SCREEN_Z);rec['anterior_ptp_robust_z']=float(az[i])
        rec['anterior_eog1_r']=float(measures[i]['anterior_eog_r'][0]);rec['anterior_eog2_r']=float(measures[i]['anterior_eog_r'][1])
        rec['max_scalp_ptp_uveq']=float(metrics['ptp'][i,:64].max()*1e6)
        rec['max_scalp_step_uveq']=float(metrics['step'][i,:64].max()*1e6)
        rec['max_scalp_hf_uveq2']=float(metrics['hf'][i,:64].max()*1e12)
        rec['anterior_mean_ptp_uveq']=float(anterior[i]*1e6)
        rec['any_signal_candidate']=any(rec[k] for k in FLAG_NAMES[:4]) or rec['known_transient']
        rec['any_review_flag']=any(rec[k] for k in FLAG_NAMES)
        rec['review_reasons']=';'.join(k for k in FLAG_NAMES if rec[k])
        qc.append(rec)
        changed=[name for k,name in metric_flags.items() if rec[name]!=bool(np.any(zhalf[k][i]>SCREEN_Z))]
        if rec['anterior_excursion_candidate']!=bool(azh[i]>SCREEN_Z):changed.append('anterior_excursion_candidate')
        if changed:endpoint_flag_changes.append(dict(task=r['task'],trial=r['trial_number'],flags=changed))
        for c,ch in enumerate(channels):
            channel_rows.append(dict(epoch_index=i,task=r['task'],trial=r['trial_number'],channel=ch,role='scalp_style_assumption' if c<64 else 'unverified_auxiliary',
                ptp_uveq=float(metrics['ptp'][i,c]*1e6),sd_uveq=float(metrics['sd'][i,c]*1e6),rms_uveq=float(metrics['rms'][i,c]*1e6),
                max_step_uveq=float(metrics['step'][i,c]*1e6),hf_power_uveq2=float(metrics['hf'][i,c]*1e12),hf_fraction=float(metrics['hf_fraction'][i,c]),
                ptp_robust_z=float(zs['ptp'][i,c]) if c<64 else '',step_robust_z=float(zs['step'][i,c]) if c<64 else '',hf_robust_z=float(zs['hf'][i,c]) if c<64 else ''))
    write_rows(out/'epoch_metadata.tsv',metadata);write_rows(out/'epoch_qc.tsv',qc);write_rows(out/'channel_epoch_qc.tsv',channel_rows)
    channel_summary=[dict(channel=ch,role='scalp_style_assumption' if c<64 else 'unverified_auxiliary',
        median_ptp_uveq=float(np.median(metrics['ptp'][:,c])*1e6),max_ptp_uveq=float(metrics['ptp'][:,c].max()*1e6),
        amplitude_flag_count=int(np.sum(zs['ptp'][:,c]>5)) if c<64 else '',step_flag_count=int(np.sum(zs['step'][:,c]>5)) if c<64 else '',
        hf_flag_count=int(np.sum(zs['hf'][:,c]>5)) if c<64 else '') for c,ch in enumerate(channels)]
    write_rows(out/'channel_summary.tsv',channel_summary)
    flags={name:sum(bool(r[name]) for r in qc) for name in FLAG_NAMES}
    counts=Counter((r['task'],r['feedback_valence'],r['feedback_consequence']) for r in qc)
    count_rows=[dict(task=k[0],feedback_valence=k[1],feedback_consequence=k[2],archived_epochs=v,
        signal_candidates=sum(r['any_signal_candidate'] for r in qc if (r['task'],r['feedback_valence'],r['feedback_consequence'])==k),
        final_excluded=0,final_analysis_retention='undecided') for k,v in sorted(counts.items())]
    write_rows(out/'condition_counts.tsv',count_rows)
    # Independent disk readback of every epoch and every channel, not a source-dataset hash.
    read_hash=hashlib.sha256()
    for i,r in enumerate(metadata):
        assert np.array_equal(epochs[i],x[:,r['output_start']:r['output_stop_exclusive']])
        assert np.array_equal(epochs[i,:,768],x[:,r['output_feedback_sample']])
        assert np.array_equal(epochs[i,:,:-1],x[:,r['output_start']:r['output_last']])
        read_hash.update(np.asarray(epochs[i]).tobytes(order='C'))
    assert read_hash.hexdigest()==byte_hash.hexdigest()
    selected=plots(out,epochs,times,metadata,qc,metrics,zs,az,channels,front,roi)
    additional_review(out,epochs,times,metadata,qc,channels,x)
    endpoint=dict(inclusive_samples=2305,exclusive_samples=2304,last_inclusive_s=3.,last_exclusive_s=1535/FS,
        shared_samples_exact=True,changes_in_review_flags_using_fixed_inclusive_reference=endpoint_flag_changes,
        max_relative_ptp_change_pct=float(np.max(abs(metrics['ptp']-alternatives['ptp'])/metrics['ptp'])*100),
        max_relative_rms_change_pct=float(np.max(abs(metrics['rms']-alternatives['rms'])/metrics['rms'])*100))
    write_json(out/'endpoint_comparison.json',endpoint)
    assert protected==stats([Path(p) for p in protected])
    check_historical(native,root,args.restore_manifest)
    summary=dict(epoch_count=560,task_counts=dict(Counter(tasks)),condition_counts=count_rows,flag_counts=flags,
        signal_candidate_union=sum(r['any_signal_candidate'] for r in qc),any_review_flag_union=sum(r['any_review_flag'] for r in qc),
        min_block_clearance_samples=min(min(r['left_clearance_samples'],r['right_clearance_samples']) for r in metadata),
        known_transient_trials=[dict(task=r['task'],trial=r['trial_number'],relative_s=r['transient_relative_s']) for r in qc if r['known_transient']],
        selected_visual_reviews=selected,endpoint_comparison=endpoint,final_excluded_trials=[],final_analysis_retention='undecided')
    write_json(out/'qc_summary.json',summary)
    write_json(out/'validation.json',dict(status='epochs_and_technical_qc_passed_not_final_trial_acceptance',all_samples_finite=True,
        full_readback_source_equality=True,epoch_payload_sha256=read_hash.hexdigest(),mne_endpoint_check=True,feedback_zero_alignment=True,
        one_to_one_trial_event_match=True,channels=channels,shape=list(epochs.shape),previous_files_unchanged=True,
        no_new_ICA=True,no_trial_rejection=True,no_TFR_or_FMtheta=True))
    print(json.dumps(summary,indent=2))


def additional_review(out, epochs, times, metadata, qc, channels, source):
    """Bounded endpoint and non-transient HF review; no exclusion decision."""
    endpoint=[]
    for i,e in enumerate(epochs):
        full=np.ptp(e,axis=1);half=np.ptp(e[:,:-1],axis=1)
        change=100*abs(full-half)/full;c=int(np.argmax(change))
        endpoint.append((float(change[c]),i,c))
    change,i,c=max(endpoint)
    h=max((j for j,r in enumerate(qc) if not r['known_transient']),key=lambda j:qc[j]['hf_max_robust_z'])
    e=epochs[h];hz,psd=epoch_psd(e[:64]);band=(hz>=30)&(hz<=90);hc=int(np.argmax(psd[:,band].sum(axis=1)))
    fig,axs=plt.subplots(2,2,figsize=(14,8))
    axs[0,0].plot(times,e[:64].T*1e6,color='gray',alpha=.2,lw=.5)
    biggest=int(np.argmax(np.ptp(e[:64],axis=1)));axs[0,0].plot(times,e[biggest]*1e6,label=channels[biggest],lw=.8)
    axs[0,0].legend();axs[0,0].set(title=f'{qc[h]["task"]} {qc[h]["trial_number"]}: HF lead other than known transient',ylabel='Microvolt-equivalent',xlabel='Seconds from feedback')
    use=(hz>=1)&(hz<=100);axs[0,1].semilogy(hz[use],np.median(psd[:,use],axis=0)*1e12,label='Scalp median')
    axs[0,1].semilogy(hz[use],psd[hc,use]*1e12,label=channels[hc]);axs[0,1].legend();axs[0,1].set(title='Full-coverage stationary PSD; not proof of muscle',xlabel='Hz',ylabel='Microvolt-eq squared/Hz')
    axs[1,0].plot(times,epochs[i,c]*1e6);axs[1,0].set(title=f'{metadata[i]["task"]} {metadata[i]["trial_number"]} {channels[c]}: endpoint-sensitive PTP',xlabel='Seconds from feedback',ylabel='Microvolt-equivalent')
    f=metadata[i]['output_feedback_sample'];offsets=np.arange(1510,1553)
    axs[1,1].plot(offsets/FS,source[c,f+offsets]*1e6,'o-',ms=3)
    axs[1,1].axvline(1535/FS,color='orange',ls='--',label='Last sample if +3 s excluded');axs[1,1].axvline(3.,color='red',ls=':',label='Included +3 s sample')
    axs[1,1].legend(fontsize=8);axs[1,1].set(title='Read-only context at the right endpoint',xlabel='Seconds from feedback',ylabel='Microvolt-equivalent')
    fig.tight_layout();fig.savefig(out/'additional_qc_cases.png',dpi=170);plt.close(fig)
    write_json(out/'additional_qc_cases.json',dict(nontransient_hf_review=dict(task=qc[h]['task'],trial=qc[h]['trial_number']),
        endpoint_case=dict(task=metadata[i]['task'],trial=metadata[i]['trial_number'],channel=channels[c],relative_ptp_change_pct=change,
            last_eight_samples_uveq=(epochs[i,c,-8:]*1e6).tolist()),exclusion_decision='none; endpoint choice not tuned to remove artifact'))


def plots(out,epochs,times,metadata,qc,metrics,zs,az,channels,front,roi):
    fig,axs=plt.subplots(2,3,figsize=(16,8))
    for ax,k,title in zip(axs.flat[:3],['ptp','step','hf'],['Max scalp peak-to-peak','Max scalp adjacent step','Max scalp HF power']):
        ax.hist(np.log10(metrics[k][:,:64].max(axis=1)),bins=40)
        ax.set(title=title,xlabel='log10 reader-scaled units (V or V squared)',ylabel='Epochs')
    for k,ax in zip(['ptp','step','hf'],axs.flat[3:]):
        ax.plot(np.max(zs[k],axis=1),'.',ms=3);ax.axhline(5,color='red',ls='--');ax.axvline(279.5,color='gray')
        ax.set(title=f'{k}: maximum within-task/channel robust z',xlabel='Epoch index (REW 0-279, PUN 280-559)',ylabel='Review score, not rejection')
    fig.suptitle('All 560 feedback epochs retained | relative screening only, not physiological validation')
    fig.tight_layout(rect=(0,0,1,.94));fig.savefig(out/'epoch_quality_distribution.png',dpi=160);plt.close(fig)
    fig,axs=plt.subplots(3,1,figsize=(15,10))
    for ax,k in zip(axs,['ptp','step','hf']):
        img=ax.imshow(zs[k].T,aspect='auto',origin='lower',vmin=-3,vmax=8,cmap='magma')
        ax.axvline(279.5,color='cyan',lw=1);ax.set(title=f'{k}: task/channel relative scores (display clipped only)',ylabel='Scalp channel index',xlabel='Epoch index')
        fig.colorbar(img,ax=ax,label='Robust z')
    fig.tight_layout();fig.savefig(out/'channel_trial_qc.png',dpi=160);plt.close(fig)
    fig,ax=plt.subplots(figsize=(15,4.5));arr=np.array([[r[k] for r in qc] for k in FLAG_NAMES],dtype=int)
    ax.imshow(arr,aspect='auto',interpolation='nearest',cmap='Greys',vmin=0,vmax=1);ax.axvline(279.5,color='red')
    ax.set(yticks=np.arange(len(FLAG_NAMES)),yticklabels=FLAG_NAMES,xlabel='Epoch index',title='Review flags only; overlap allowed; final exclusions = 0')
    fig.tight_layout();fig.savefig(out/'epoch_flag_overview.png',dpi=160);plt.close(fig)
    selected=[]
    for task in ['REW','PUN']:
        ids=[i for i,r in enumerate(qc) if r['task']==task and not r['any_review_flag']]
        if ids:
            values=np.array([qc[i]['max_scalp_ptp_uveq'] for i in ids]);idx=ids[int(np.argmin(abs(values-np.median(values))))]
            selected.append((idx,f'{task}: unflagged, near median PTP; not certified clean'))
    for k in ['ptp','step','hf']:
        idx=int(np.argmax(zs[k].max(axis=1)))
        selected.append((idx,f'maximum {k} review score'))
    selected.append((int(np.argmax(az)),'maximum anterior excursion score'))
    selected.append((min(range(560),key=lambda i:min(metadata[i]['left_clearance_samples'],metadata[i]['right_clearance_samples'])),'closest processing-block edge'))
    selected.extend((i,'known transient') for i,r in enumerate(qc) if r['known_transient'])
    merged={}
    for i,why in selected:merged[i]=merged.get(i,[])+[why]
    records=[dict(epoch_index=i,task=qc[i]['task'],trial=qc[i]['trial_number'],reason='; '.join(why)) for i,why in merged.items()]
    write_rows(out/'visual_review_selection.tsv',records)
    fig,axs=plt.subplots(len(records),3,figsize=(18,2.7*len(records)),squeeze=False)
    for j,r in enumerate(records):
        i=r['epoch_index'];e=epochs[i];largest=int(np.argmax(metrics['ptp'][i,:64]));hfch=int(np.argmax(metrics['hf'][i,:64]))
        axs[j,0].plot(times,e[:64].T*1e6,color='gray',alpha=.15,lw=.4)
        axs[j,0].plot(times,e[largest]*1e6,label=channels[largest],color='red',lw=.8)
        axs[j,0].plot(times,e[roi].mean(axis=0)*1e6,label='ROI mean',color='blue',lw=.8)
        axs[j,0].set(title=f'{r["task"]} {r["trial"]}: scalp traces',ylabel='Microvolt-equivalent');axs[j,0].legend(fontsize=7)
        v=np.vstack([e[front].mean(axis=0),e[64:]])
        for k,label in enumerate(['Anterior mean','EOG1 unverified','EOG2 unverified']):axs[j,1].plot(times,(v[k]-v[k].mean())/v[k].std(),label=label,lw=.7)
        axs[j,1].set(title='Normalized waveforms; EOG origin unknown',ylabel='Within-epoch z');axs[j,1].legend(fontsize=6)
        hz,p=epoch_psd(e[:64])
        use=(hz>=1)&(hz<=100)
        axs[j,2].semilogy(hz[use],np.median(p[:,use],axis=0)*1e12,label='Scalp median')
        axs[j,2].semilogy(hz[use],p[hfch,use]*1e12,label=channels[hfch]);axs[j,2].legend(fontsize=7)
        axs[j,2].set_title(textwrap.fill(r['reason'],width=48),fontsize=9)
        axs[j,2].set(xlabel='Hz',ylabel='Microvolt-eq squared/Hz')
        for ax in axs[j,:2]:ax.axvline(0,color='black',ls='--');ax.set_xlabel('Seconds from digital feedback')
        if qc[i]['known_transient']:
            for ax in axs[j,:2]:ax.axvline(qc[i]['transient_relative_s'],color='purple',ls=':')
    fig.suptitle('Representative ordinary and flagged epochs | no baseline correction or trial rejection',fontsize=15)
    fig.tight_layout(rect=(0,0,1,.97));fig.savefig(out/'representative_epoch_qc.png',dpi=160);plt.close(fig)
    i=next(i for i,r in enumerate(qc) if r['known_transient']);e=epochs[i];rel=qc[i]['transient_relative_s']
    fig,axs=plt.subplots(1,3,figsize=(16,4.5))
    axs[0].plot(times,e[:64].T*1e6,alpha=.25,lw=.6);axs[0].axvline(rel,color='red',ls='--');axs[0].axvspan(.25,.5,color='orange',alpha=.2)
    axs[0].set(title='PUN 60: all scalp traces',xlabel='Seconds from feedback',ylabel='Microvolt-equivalent')
    axs[1].plot(times,e[:64].T*1e6,alpha=.3,lw=.7);axs[1].set(xlim=(rel-.12,rel+.12),title='Transient close-up',xlabel='Seconds from feedback')
    axs[2].plot(times,e[roi].mean(axis=0)*1e6,label='Frontal-midline mean');axs[2].plot(times,e[front].mean(axis=0)*1e6,label='Anterior mean');axs[2].legend(fontsize=8)
    axs[2].set(title='Untransformed signals; no TFR/FMtheta',xlabel='Seconds from feedback',ylabel='Microvolt-equivalent')
    fig.tight_layout();fig.savefig(out/'pun60_transient_epoch.png',dpi=170);plt.close(fig)
    return records


if __name__=='__main__':main()

"""Apply the four authorized ICA exclusions to a new analysis copy; retain every trial."""
import argparse
from backup_project import check_historical
import hashlib
import json
from pathlib import Path
import shutil
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import mne
import numpy as np
from scipy.signal import welch

from fit_ica_trial import sources, rows, write_json, write_rows
from review_ica_components import theta, stats, ROI, FRONTAL, FS

EXCLUDE = [4, 5, 7, 15]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',action='store_true',required=True)
    parser.add_argument("--restore-manifest",type=Path)
    args=parser.parse_args()
    root=Path(__file__).resolve().parent.parent
    base=root/'data/derivatives/sub-s1/preprocessing_trial_v1'
    fit=base.parent/'ica_trial_v1'
    review=base.parent/'ica_component_review_v1'
    out=base.parent/'analysis_ica_cleaned_v1'
    if out.exists():raise FileExistsError('Refusing to overwrite existing cleaned analysis directory')
    old=json.loads((base/'manifest.json').read_text())
    assert json.loads((base/'validation.json').read_text())['status']=='technical_checks_passed_only'
    protected=stats([p for folder in [base,fit,review] for p in folder.iterdir() if p.is_file()])
    check_historical(old['protected_input_stats'],root,args.restore_manifest)
    model_hash=digest(fit/'trial-ica.fif')
    ica=mne.preprocessing.read_ica(fit/'trial-ica.fif',verbose='ERROR')
    assert ica.exclude==[] and ica.n_components_==63 and ica.ch_names==old['channels'][:64]
    x=np.load(base/'analysis_input.npy',mmap_mode='r')
    assert x.shape==(66,2351104) and x.dtype==np.float64
    maps=ica.get_components()*ica.pre_whitener_
    keep=[i for i in range(63) if i not in EXCLUDE]
    roi=[ica.ch_names.index(c) for c in ROI]
    front=[ica.ch_names.index(c) for c in FRONTAL]
    # Spatial operation only: each chunk retains its exact original time coordinates.
    probe=np.array(x[:64,:4096]);raw=mne.io.RawArray(probe.copy(),ica.info.copy(),verbose='ERROR')
    expected=ica.apply(raw.copy(),exclude=EXCLUDE,n_pca_components=64,verbose='ERROR').get_data()
    predicted=probe-maps[:,EXCLUDE]@sources(ica,probe)[EXCLUDE]
    api_error=float(np.max(abs(expected-predicted)))
    assert np.allclose(expected,predicted,rtol=1e-9,atol=1e-12)
    out.mkdir()
    manifest=dict(status='AUTHORIZED_FOUR_COMPONENT_REMOVAL_PENDING_EPOCH_QC',participant='sub-s1',
        completion_requires='validation.json with status technical_checks_passed',source_preparation='../preprocessing_trial_v1/manifest.json',
        source_analysis='../preprocessing_trial_v1/analysis_input.npy',source_ica='../ica_trial_v1/trial-ica.fif',
        model_sha256=model_hash,removed_components_zero_based=EXCLUDE,explicitly_retained_components=[0,1],
        retained_components_zero_based=keep,operation='simultaneous subtraction of four sensor-space source back-projections; PCA mean/residual preserved',
        additional_temporal_processing=False,channels=old['channels'],shape=list(x.shape),dtype='float64',sfreq=FS,
        channel_policy='first 64 scalp-style channels; final EOG1/EOG2 copied unchanged',
        reference='inherited scalp64 average reference; provisional assumption',units='inherited reader-scaled volts; physical calibration unverified',
        blocks=old['blocks'],boundary_policy='inherited nine-block metadata only; no new boundary',
        trial_exclusions=[],bad_channel_exclusions=[],original_ica_exclude=[],
        protected_prior_file_stats=protected,script_sha256=digest(Path(__file__)),
        versions=dict(python=sys.version.split()[0],mne=mne.__version__,numpy=np.__version__))
    write_json(out/'manifest.json',manifest)
    for name in ['blocks.tsv','events.tsv','trial_coordinates.tsv']:
        shutil.copy2(base/name,out/name)
        assert digest(base/name)==digest(out/name)
    flag=dict(native_sample=2925867,output_sample=1462934,stored_time_s=1462934/FS,task='PUN',trial=60,block=4,
        reason='known unresolved transient; not corrected by candidate ICA removals',new_boundary=False,trial_excluded=False,
        final_epoch_eligibility='undecided',ica_training='not selected in saved trial fit',
        source_flag='../preprocessing_trial_v1/artifact_candidates.json')
    write_json(out/'artifact_flags.json',[flag])
    y=np.lib.format.open_memmap(out/'analysis_cleaned.npy',mode='w+',dtype=np.float64,shape=x.shape)
    errors=dict(mne_joint_apply_max_abs_v=api_error,retained_source_max_abs_error=0.,removed_source_max_abs=0.,
                scalp_mean_max_abs_v=0.,auxiliary_exact=True,all_finite=True)
    for a in range(0,x.shape[1],16384):
        b=min(a+16384,x.shape[1]);xx=np.array(x[:64,a:b]);zz=sources(ica,xx)
        assert np.isfinite(xx).all() and np.max(abs(xx.mean(axis=0)))<1e-12
        yy=xx-maps[:,EXCLUDE]@zz[EXCLUDE]
        check=sources(ica,yy)
        retained=float(np.max(abs(check[keep]-zz[keep])));removed=float(np.max(abs(check[EXCLUDE])))
        errors['retained_source_max_abs_error']=max(errors['retained_source_max_abs_error'],retained)
        errors['removed_source_max_abs']=max(errors['removed_source_max_abs'],removed)
        errors['scalp_mean_max_abs_v']=max(errors['scalp_mean_max_abs_v'],float(np.max(abs(yy.mean(axis=0)))))
        assert np.allclose(check[keep],zz[keep],rtol=1e-8,atol=1e-8)
        assert np.max(abs(check[EXCLUDE]))<1e-8 and np.isfinite(yy).all()
        y[:64,a:b]=yy;y[64:,a:b]=x[64:,a:b]
        assert np.array_equal(y[64:,a:b],x[64:,a:b]) and np.isfinite(y[:,a:b]).all()
    y.flush();del y
    y=np.load(out/'analysis_cleaned.npy',mmap_mode='r')
    ranks=[]
    for blockno in [1,4,9]:
        block=old['blocks'][blockno-1];a=block['output_start']+8*FS;b=a+8*FS
        vals=[]
        for array in [x,y]:
            v=np.array(array[:64,a:b]);vals.append(int(np.linalg.matrix_rank(v-v.mean(axis=1)[:,None])))
        assert vals==[63,59],vals
        ranks.append(dict(block=blockno,before=vals[0],after=vals[1]))
    print('Saved simultaneous-removal copy; full-record component and auxiliary checks passed.',flush=True)

    selected=rows(review/'feedback_review_selection.tsv');effect=[];before_curves=[];after_curves=[]
    central=slice(8*FS+128,8*FS+256);epoch=slice(8*FS-768,8*FS+1536);shown=slice(8*FS-256,8*FS+513)
    for r in selected:
        f=int(r['output_feedback_sample']);before=np.array(x[:64,f-8*FS:f+8*FS]);after=np.array(y[:64,f-8*FS:f+8*FS])
        tb=theta(before[roi]);ta=theta(after[roi]);bp=float(np.mean(abs(tb[:,central])**2));ap=float(np.mean(abs(ta[:,central])**2))
        removed=before-after
        fr=float(np.sqrt(np.mean(removed[front,epoch]**2)/np.mean(before[front,epoch]**2)))
        roi_rms=float(np.sqrt(np.mean(abs((tb-ta)[:,central])**2)/bp))
        before_mean=before[front,epoch].mean(axis=0);after_mean=after[front,epoch].mean(axis=0)
        sp=float(np.mean(abs(theta(before[roi,2*FS:-2*FS])[:,6*FS+128:6*FS+256])**2))
        sa=float(np.mean(abs(theta(after[roi,2*FS:-2*FS])[:,6*FS+128:6*FS+256])**2))
        effect.append(dict(task=r['task'],trial=int(r['trial_number']),block=int(r['block']),group=r['review_group'],
            output_feedback_sample=f,before_theta_uveq2=bp*1e12,after_theta_uveq2=ap*1e12,
            theta_power_change_pct=100*(ap/bp-1),removed_theta_rms_fraction=roi_rms,
            anterior_removed_rms_fraction=fr,anterior_mean_waveform_r=float(np.corrcoef(before_mean,after_mean)[0,1]),
            context_before_change_pct=100*(sp/bp-1),context_after_change_pct=100*(sa/ap-1)))
        if r['review_group']=='time_distributed':
            before_curves.append(np.mean(abs(tb[:,shown])**2,axis=0)*1e12)
            after_curves.append(np.mean(abs(ta[:,shown])**2,axis=0)*1e12)
    write_rows(out/'feedback_comparison.tsv',effect)
    regular=[r for r in effect if r['group']=='time_distributed']
    summary={k:dict(median=float(np.median([r[k] for r in regular])),min=float(min(r[k] for r in regular)),max=float(max(r[k] for r in regular)))
        for k in ['theta_power_change_pct','removed_theta_rms_fraction','anterior_removed_rms_fraction','anterior_mean_waveform_r']}
    fig,axs=plt.subplots(1,3,figsize=(16,4.8));t=np.arange(-256,513)/FS
    axs[0].plot(t,np.median(before_curves,axis=0),label='Before');axs[0].plot(t,np.median(after_curves,axis=0),label='Joint removal')
    axs[0].axvspan(.25,.5,color='orange',alpha=.2);axs[0].legend();axs[0].set(title='Median over 32 inspection windows',xlabel='Seconds from feedback',ylabel='4-8 Hz power (microvolt-eq squared)')
    axs[1].plot([r['theta_power_change_pct'] for r in regular],'o');axs[1].axhline(0,color='gray');axs[1].set(title='Each window: +250 to +500 ms',xlabel='16 REW, then 16 PUN',ylabel='Power change (%)')
    axs[2].plot([r['anterior_removed_rms_fraction']*100 for r in regular],'o');axs[2].set(title='Anterior 8 channels: [-1.5,+3) s',xlabel='Diagnostic window',ylabel='Removed contribution / original RMS (%)')
    fig.suptitle('IC04 + IC05 + IC07 + IC15 | diagnostic power, no baseline correction or final FMtheta')
    fig.tight_layout(rect=(0,0,1,.92));fig.savefig(out/'joint_feedback_comparison.png',dpi=170);plt.close(fig)

    # Representative stored-sample epoch previews, not a saved Epochs dataset.
    chosen=[regular[i] for i in [0,8,16,24]]
    worst=max(regular,key=lambda r:abs(r['theta_power_change_pct']))
    if worst not in chosen:chosen.append(worst)
    chosen.append(next(r for r in effect if r['group']=='known_transient'))
    write_rows(out/'epoch_preview_selection.tsv',[dict(task=r['task'],trial=r['trial'],output_feedback_sample=r['output_feedback_sample'],
        group=r['group'],role='largest_abs_theta_change' if r is worst else 'time_distributed_or_known_transient') for r in chosen])
    fig,axs=plt.subplots(len(chosen),2,figsize=(14,2.8*len(chosen)),squeeze=False)
    tt=np.arange(-768,1536)/FS
    for j,r in enumerate(chosen):
        f=r['output_feedback_sample'];before=np.array(x[:64,f-8*FS:f+8*FS]);after=np.array(y[:64,f-8*FS:f+8*FS])
        for data,label in [(before,'Before'),(after,'Joint removal')]:
            axs[j,0].plot(tt,data[front,epoch].mean(axis=0)*1e6,label=label,lw=.9)
            axs[j,1].plot(tt,np.mean(abs(theta(data[roi])[:,epoch])**2,axis=0)*1e12,label=label,lw=.9)
        for ax in axs[j]:ax.axvline(0,color='gray',ls='--');ax.set_xlabel('Seconds from digital feedback');ax.legend(fontsize=7)
        axs[j,0].set(title=f'{r["task"]} trial {r["trial"]}: anterior mean',ylabel='Microvolt-equivalent')
        axs[j,1].axvspan(.25,.5,color='orange',alpha=.2);axs[j,1].set(title='Six-channel ROI: diagnostic theta',ylabel='Microvolt-eq squared')
        if r['task']=='PUN' and r['trial']==60:
            for ax in axs[j]:ax.axvline((1462934-f)/FS,color='red',ls=':')
    fig.suptitle('Diagnostic epoch previews | no baseline subtraction, trial rejection or final epoch export')
    fig.tight_layout(rect=(0,0,1,.96));fig.savefig(out/'representative_epoch_comparison.png',dpi=150);plt.close(fig)

    # Post-removal temporal high-frequency diagnostic on the existing 32 training windows.
    hf=[]
    for r in rows(fit/'training_windows.tsv'):
        a,b=int(r['output_start']),int(r['output_stop'])
        for channel in ['T8','T7','FT7','FT8']:
            i=ica.ch_names.index(channel);values=[]
            for array in [x,y]:
                hz,power=welch(array[i,a:b],fs=FS,nperseg=1024,noverlap=512)
                values.append(sum(float(np.trapezoid(power[(hz>=lo)&(hz<=hi)],hz[(hz>=lo)&(hz<=hi)])) for lo,hi in [(30,45),(55,90)]))
            hf.append(dict(channel=channel,output_start=a,output_stop=b,before_uveq2=values[0]*1e12,
                           after_uveq2=values[1]*1e12,change_pct=100*(values[1]/values[0]-1)))
    write_rows(out/'temporal_hf_comparison.tsv',hf)
    hf_summary={ch:float(np.median([r['change_pct'] for r in hf if r['channel']==ch])) for ch in ['T8','T7','FT7','FT8']}

    a,b=2850*FS,2864*FS;xx=np.array(x[:64,a:b]);yy=np.array(y[:64,a:b]);t=np.arange(b-a)/FS+a/FS
    focus=slice(1462934-a-10,1462934-a+11)
    transient=dict(output_sample=1462934,max_abs_before_uveq=float(np.max(abs(xx[:,focus]))*1e6),
        max_abs_after_uveq=float(np.max(abs(yy[:,focus]))*1e6),peak_abs_ratio=float(np.max(abs(yy[:,focus]))/np.max(abs(xx[:,focus]))),
        new_boundary=False,trial_excluded=False)
    fig,axs=plt.subplots(1,2,figsize=(13,4.6))
    for arr,label in [(xx,'Before'),(yy,'Joint removal')]:
        axs[0].plot(t,arr[front].mean(axis=0)*1e6,label=label)
        axs[1].plot(t,np.max(abs(arr),axis=0)*1e6,label=label)
    for ax in axs:ax.set_xlim(2857.15,2857.45);ax.legend();ax.set_xlabel('Stored seconds');ax.ticklabel_format(axis='x',style='plain',useOffset=False)
    axs[0].set(title='Anterior 8-channel mean',ylabel='Microvolt-equivalent');axs[1].set(title='Maximum absolute scalp signal',ylabel='Microvolt-equivalent')
    fig.suptitle('Known transient remains flagged | no new boundary or trial exclusion')
    fig.tight_layout(rect=(0,0,1,.91));fig.savefig(out/'transient_comparison.png',dpi=170);plt.close(fig)
    # Reopen and check serialized output at every block's first/last 16 samples.
    for block in old['blocks']:
        for a in [block['output_start'],block['output_stop']-16]:
            xx=np.array(x[:64,a:a+16]);wanted=xx-maps[:,EXCLUDE]@sources(ica,xx)[EXCLUDE]
            assert np.allclose(y[:64,a:a+16],wanted,rtol=1e-9,atol=1e-12)
            assert np.array_equal(y[64:,a:a+16],x[64:,a:a+16])
    assert ica.exclude==[] and digest(fit/'trial-ica.fif')==model_hash
    assert protected==stats([Path(p) for p in protected])
    check_historical(old['protected_input_stats'],root,args.restore_manifest)
    write_json(out/'comparison_summary.json',dict(regular_feedback=summary,transient=transient,temporal_hf_median_change_pct=hf_summary,
        known_transient_feedback=next(r for r in effect if r['group']=='known_transient'),
        context_max_abs_power_change_pct=max(abs(r[k]) for r in effect for k in ['context_before_change_pct','context_after_change_pct']),
        diagnostic_definition='inherited +/-8s crops; order4 Butterworth 4-8Hz forward/back SOS, Hilbert squared magnitude; ROI mean [250,500)ms; no baseline'))
    result=dict(status='technical_checks_passed',removed_components=EXCLUDE,retained_00_01=True,source_projection_checks=errors,
        input_output_ranks=ranks,shape=list(y.shape),sfreq=FS,all_samples_finite=True,EOG_exact=True,
        event_count=len(rows(out/'events.tsv')),trial_count=len(rows(out/'trial_coordinates.tsv')),coordinate_tables_byte_identical=True,
        readback_block_edges_pass=True,old_files_unchanged=True,model_unchanged=True,trial_exclusions=[],new_boundaries=[],
        scientific_signal_preservation='bounded diagnostic evidence only; no universal threshold or final FMtheta validation',
        next_step='feedback epoch design and QC; final retention decisions pending')
    write_json(out/'validation.json',result)
    print(json.dumps(dict(validation=result,regular_feedback=summary,transient=transient,hf=hf_summary),indent=2))


if __name__=='__main__':main()

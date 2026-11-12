"""Approved sub-s1 trial FMtheta: pilot first, then all flagged/unflagged epochs.

Only the six-channel, eighteen-frequency core ROI is saved. No trial exclusion,
ICA/filter change, broadband TFR, or cohort-level inference is implemented.
"""
import argparse
from backup_project import check_historical
import hashlib
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import mne
import numpy as np
from mne.time_frequency import morlet, tfr_array_morlet
from validate_tfr_settings import FREQS, ROI, FS, rows, table, dump

PILOT = [("REW",3),("PUN",42),("REW",97),("PUN",34),("PUN",60),("PUN",162),("PUN",277)]


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def stat_files(paths):
    return {str(p.resolve()):[p.stat().st_size,p.stat().st_mtime_ns] for p in paths}


def complex_tfr(x, fft=True):
    return tfr_array_morlet(x[None], FS, FREQS, n_cycles=7, zero_mean=True,
        use_fft=fft, decim=1, output="complex", n_jobs=1, verbose="ERROR")[0]


def calculate(x, taper, baseline, roi, fft=True):
    centered=x-x[:,:52].mean(axis=-1,keepdims=True)
    z=complex_tfr(centered*taper,fft)
    return z, reduce_power(abs(z)**2, baseline, roi)


def reduce_power(power, baseline, roi):
    b=power[...,baseline].mean(axis=-1)
    r=power[...,roi]
    assert np.isfinite(power).all() and np.all(b>0) and np.all(r>0)
    d=10*np.log10(r/b[...,None])
    assert np.isfinite(d).all()
    ratio=power[...,baseline]/b[...,None]
    assert np.allclose(ratio.mean(axis=-1),1,rtol=1e-12,atol=1e-12)
    return dict(baseline=b,power_roi=r,db_roi=d,value=float(d.mean()))


def assess_difference(name, primary, variant):
    return dict(variant=name,primary_db=primary["value"],variant_db=variant["value"],
        delta_db=variant["value"]-primary["value"],
        max_pointwise_roi_db_difference=float(np.max(abs(variant["db_roi"]-primary["db_roi"]))),
        max_relative_baseline_change=float(np.max(abs(variant["baseline"]-primary["baseline"])/primary["baseline"])))


def make_settings(root, channels, protected, native):
    return dict(status="researcher_authorized_trial_configuration_not_final_scientific_adoption",date="2026-11-10",
        input="../../feedback_epochs_v1/epochs.npy",channels=ROI,source_channel_indices=channels,
        sfreq=FS,frequency_hz=FREQS.tolist(),n_cycles=7,zero_mean=True,decim=1,
        time_domain_baseline=dict(indices_inclusive=[0,51],seconds=[-1.5,-1.400390625]),
        power_baseline=dict(indices_inclusive=[615,665],seconds=[-.298828125,-.201171875],count=51),
        roi_time=dict(indices_inclusive=[896,1024],seconds=[.25,.5],count=129),
        taper="20 samples at each edge; sin(linspace(0,pi/2,20))**2 and reversed; interior one",
        convolution="MNE +/-5 sigma, linear same-length convolution, implicit zero extension; no circular wrap or output decimation",
        order="per-channel time-domain mean subtraction; edge taper; complex Morlet; abs squared; per-trial/channel/frequency arithmetic baseline division; 10 log10; mean of dB over channel/frequency/time",
        missing_original_baseline_helper=True,O7_original_six_bin_axis_unavailable=True,
        six_bin_sensitivity=dict(rule="three interleaved subsets of approved eighteen bins; illustrative quadrature sensitivity, NOT original MATLAB frequencies",grids=[FREQS[k::3].tolist() for k in range(3)]),
        trial_exclusions=[],physical_voltage_calibration="unverified; within-trial dB cancels constant positive channel scaling",
        numeric_candidate_rule="within-task scalar FMtheta absolute robust z >5; review only; no exclusion",
        baseline_candidate_rule="any channel/frequency within-task log10 baseline power robust z < -5; review only",
        source_file_stats=protected,original_file_stats=native,script_sha256=digest(Path(__file__)),
        versions=dict(python=sys.version.split()[0],numpy=np.__version__,mne=mne.__version__))


def pilot(out, epochs, continuous, metadata, qc, channels, manifest, taper, baseline, roi):
    reports=[];traces=[];checks=[]
    half=max((len(w)-1)//2 for w in morlet(FS,FREQS,n_cycles=7,zero_mean=True))
    for task,trial in PILOT:
        i=next(i for i,r in enumerate(metadata) if r['task']==task and int(r['trial_number'])==trial)
        r=metadata[i];x=np.array(epochs[i,channels]);f=int(r['output_feedback_sample']);a=int(r['output_start']);b=int(r['output_stop_exclusive'])
        assert np.array_equal(x,continuous[channels,a:b])
        z,primary=calculate(x,taper,baseline,roi);zd,direct=calculate(x,taper,baseline,roi,fft=False)
        assert np.allclose(z,zd,rtol=1e-9,atol=1e-15)
        block=manifest['blocks'][int(r['block'])-1]
        lo=max(a-half,block['output_start']);hi=min(b+half,block['output_stop']);left=a-lo
        assert lo<=f-835 and hi>f+938
        ext=np.array(continuous[channels,lo:hi]);ext-=x[:,:52].mean(axis=-1,keepdims=True)
        # Available same-block context, not recovered pre-split signal.
        context=complex_tfr(ext)[...,left:left+2305]
        variants=[('baseline_53_nearest_endpoints',reduce_power(abs(z)**2,slice(614,667),roi)),
                  ('same_block_context_no_epoch_taper',reduce_power(abs(context)**2,baseline,roi))]
        ext_tapered=ext.copy();ext_tapered[:,left:left+2305]*=taper
        padding_only=complex_tfr(ext_tapered)[...,left:left+2305]
        variants.append(('same_block_extension_preserve_epoch_taper',reduce_power(abs(padding_only)**2,baseline,roi)))
        centered=(x-x[:,:52].mean(axis=-1,keepdims=True))*taper
        reflect=complex_tfr(np.pad(centered,((0,0),(half,half)),mode='reflect'))[...,half:-half]
        variants.append(('reflect_tapered_epoch',reduce_power(abs(reflect)**2,baseline,roi)))
        for phase in range(3):
            d=primary['db_roi'][:,phase::3]
            reports.append(dict(task=task,trial=trial,variant=f'illustrative_six_bin_phase_{phase}',primary_db=primary['value'],variant_db=float(d.mean()),delta_db=float(d.mean()-primary['value']),max_pointwise_roi_db_difference='',max_relative_baseline_change=''))
        if task=='PUN' and trial==60:
            # Temporary sensitivity copies; never repaired data or a trial mask.
            for name,start,end in [('pulse_core_50ms_each_side',1353-26,1353+26),('late_2_to_3s',1024,1536),('broad_stress_1_5_to_3s',768,1536)]:
                xx=x.copy();first=768+start;last=768+end
                lhs=continuous[channels,f+start-1];rhs=continuous[channels,f+end+1]
                xx[:,first:last+1]=np.linspace(lhs,rhs,last-first+3).T[:,1:-1]
                _,v=calculate(xx,taper,baseline,roi)
                variants.append(('temporary_interpolation_'+name,v))
        for name,v in variants:reports.append(dict(task=task,trial=trial,**assess_difference(name,primary,v)))
        checks.append(dict(task=task,trial=trial,epoch_index=i,fmtheta_db=primary['value'],
            fft_direct_max_complex=float(np.max(abs(z-zd))),fft_direct_roi_mean_db_difference=direct['value']-primary['value'],
            context_start_relative_s=(lo-f)/FS,context_last_relative_s=(hi-1-f)/FS,
            roi_kernel_first_relative_s=-554/FS,roi_kernel_last_relative_s=938/FS,
            baseline_kernel_first_relative_s=-835/FS,baseline_kernel_last_relative_s=579/FS,
            existing_flags=qc[i]['review_reasons'],technical_checks=True))
        traces.append(primary['db_roi'].mean(axis=(0,1)))
    table(out/'pilot_sensitivity.tsv',reports);table(out/'pilot_checks.tsv',checks)
    dump(out/'pilot_gate.json',dict(status='technical_checks_passed_risk_review_required_before_full',selected_trials=PILOT,
        all_finite=True,source_coordinates_match=True,fft_direct_agree=True,
        no_acceptance_threshold_for_scientific_validity=True,
        max_abs_context_delta_db=max(abs(r['delta_db']) for r in reports if 'context' in r['variant'] or 'extension' in r['variant']),
        max_abs_baseline53_delta_db=max(abs(r['delta_db']) for r in reports if r['variant']=='baseline_53_nearest_endpoints')))
    fig,axs=plt.subplots(1,2,figsize=(14,5))
    for (task,trial),trace in zip(PILOT,traces):axs[0].plot(np.arange(128,257)/FS,trace,label=f'{task} {trial}')
    axs[0].legend(fontsize=8);axs[0].set(title='Pilot ROI-channel/frequency mean dB',xlabel='Seconds from feedback',ylabel='dB (trial estimates, no exclusions)')
    for j,name in enumerate(['baseline_53_nearest_endpoints','same_block_context_no_epoch_taper','reflect_tapered_epoch']):
        rr=[r for r in reports if r['variant']==name];axs[1].plot(np.arange(7),[r['delta_db'] for r in rr],'o-',label=name)
    axs[1].set(xticks=np.arange(7),xticklabels=[f'{a} {b}' for a,b in PILOT],ylabel='Alternative minus primary (dB)',title='Bounded sensitivity; not corrected estimates')
    axs[1].tick_params(axis='x',rotation=35);axs[1].legend(fontsize=7);fig.tight_layout();fig.savefig(out/'pilot_diagnostics.png',dpi=170);plt.close(fig)


def robust(v):
    center=np.median(v,axis=0);scale=1.4826*np.median(abs(v-center),axis=0)
    assert np.all(scale>0)
    return (v-center)/scale


def full(out, epochs, metadata, qc, channels, taper, baseline, roi):
    shape=(560,6,18,129)
    d=np.lib.format.open_memmap(out/'roi_db.npy',mode='w+',dtype=np.float64,shape=shape)
    p=np.lib.format.open_memmap(out/'roi_power.npy',mode='w+',dtype=np.float64,shape=shape)
    b=np.lib.format.open_memmap(out/'baseline_power.npy',mode='w+',dtype=np.float64,shape=(560,6,18))
    values=[];sensitivity=[];digest_d=hashlib.sha256()
    for i,r in enumerate(metadata):
        z,v=calculate(np.array(epochs[i,channels]),taper,baseline,roi)
        alt=reduce_power(abs(z)**2,slice(614,667),roi)
        sensitivity.append(dict(task=r['task'],trial=int(r['trial_number']),primary_db=v['value'],baseline53_db=alt['value'],baseline53_delta_db=alt['value']-v['value'],**{f'six_bin_phase_{k}_db':float(v['db_roi'][:,k::3].mean()) for k in range(3)}))
        d[i]=v['db_roi'];p[i]=v['power_roi'];b[i]=v['baseline'];values.append(v['value']);digest_d.update(v['db_roi'].tobytes())
        if (i+1)%80==0:print(f'Computed {i+1}/560 core ROIs',flush=True)
    d.flush();p.flush();b.flush()
    table(out/'method_sensitivity.tsv',sensitivity)
    values=np.array(values);tasks=np.array([r['task'] for r in metadata]);zscore=np.zeros(560);bz=np.zeros((560,6,18))
    for task in ['REW','PUN']:
        ids=tasks==task;zscore[ids]=robust(values[ids]);bz[ids]=robust(np.log10(np.asarray(b[ids])))
    result=[]
    for i,r in enumerate(qc):
        result.append(dict(r,fmtheta_db=float(values[i]),technical_valid=True,scientific_adoption='undecided',
            fmtheta_robust_z=float(zscore[i]),fmtheta_outlier_candidate=bool(abs(zscore[i])>5),
            low_baseline_candidate=bool(np.any(bz[i]<-5)),min_log_baseline_robust_z=float(bz[i].min())))
    table(out/'trial_fmtheta.tsv',result)
    summary=[]
    for task in ['REW','PUN']:
        for valence in ['positive','negative']:
            ids=np.array([r['task']==task and r['feedback_valence']==valence for r in result]);v=values[ids]
            summary.append(dict(task=task,feedback_valence=valence,feedback_consequence=next(r['feedback_consequence'] for r in result if r['task']==task and r['feedback_valence']==valence),n=int(ids.sum()),mean_db=float(v.mean()),median_db=float(np.median(v)),sd_db=float(v.std(ddof=1)),min_db=float(v.min()),max_db=float(v.max()),signal_flags=sum(result[i]['any_signal_candidate']=='True' for i in np.flatnonzero(ids)),fmtheta_outlier_candidates=int((abs(zscore[ids])>5).sum()),low_baseline_candidates=int(np.any(bz[ids]<-5,axis=(1,2)).sum())))
    table(out/'condition_summary.tsv',summary)
    assert np.isfinite(d).all() and np.isfinite(p).all() and np.isfinite(b).all()
    del d,p,b
    d=np.load(out/'roi_db.npy',mmap_mode='r');p=np.load(out/'roi_power.npy',mmap_mode='r');b=np.load(out/'baseline_power.npy',mmap_mode='r')
    checkhash=hashlib.sha256()
    for i in range(560):
        assert np.allclose(d[i],10*np.log10(p[i]/b[i,...,None]),rtol=1e-12,atol=1e-12)
        assert np.isclose(d[i].mean(),values[i],rtol=1e-12,atol=1e-12)
        checkhash.update(d[i].tobytes())
    assert checkhash.hexdigest()==digest_d.hexdigest()
    dump(out/'validation.json',dict(status='all_560_core_ROIs_technically_valid_final_acceptance_undecided',shape=list(d.shape),
        all_finite=True,all_baselines_positive=True,normalization_and_roi_readback=True,roi_db_payload_sha256=checkhash.hexdigest(),
        original_trial_ids_preserved=True,signal_flags=104,edge_flags=16,exclusions=0,
        fmtheta_outlier_candidates=int((abs(zscore)>5).sum()),low_baseline_candidates=int(np.any(bz<-5,axis=(1,2)).sum()),condition_summary=summary))
    fig,axs=plt.subplots(1,2,figsize=(14,5))
    for task,offset in [('REW',0),('PUN',280)]:
        ids=np.arange(offset,offset+280);flag=np.array([result[i]['any_review_flag']=='True' for i in ids])
        axs[0].scatter(ids[~flag],values[ids[~flag]],s=12,alpha=.65,label=f'{task}: no prior review flag')
        axs[0].scatter(ids[flag],values[ids[flag]],s=20,marker='x',label=f'{task}: prior review flag')
    axs[0].set(title='Every trial retained; unflagged is not certified clean',xlabel='Epoch index (REW then PUN)',ylabel='FMtheta trial estimate (dB)');axs[0].legend(fontsize=7)
    for j,r in enumerate(summary):
        ids=np.array([a['task']==r['task'] and a['feedback_valence']==r['feedback_valence'] for a in result])
        v=values[ids];axs[1].scatter(j+np.linspace(-.18,.18,len(v)),v,s=8,alpha=.3);axs[1].plot([j-.2,j+.2],[v.mean()]*2,color='black',lw=2)
    axs[1].set(xticks=range(4),xticklabels=['REW +','REW -','PUN +','PUN -'],ylabel='dB',title='Descriptive distributions; no final trial acceptance')
    fig.tight_layout();fig.savefig(out/'fmtheta_trial_distributions.png',dpi=170);plt.close(fig)
    print(json.dumps(summary,indent=2))


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--phase',choices=['pilot','full'],required=True);parser.add_argument("--restore-manifest",type=Path);args=parser.parse_args()
    root=Path(__file__).resolve().parent.parent;base=root/'data/derivatives/sub-s1';ep=base/'feedback_epochs_v1';clean=base/'analysis_ica_cleaned_v1'
    target=base/'fmtheta_trial_v1';out=target/args.phase
    if out.exists():raise FileExistsError('Refusing to overwrite existing FMtheta phase')
    if args.phase=='full':
        gate=json.loads((target/'pilot/pilot_gate.json').read_text());review=json.loads((target/'pilot/pilot_review.json').read_text())
        assert gate['status']=='technical_checks_passed_risk_review_required_before_full' and review['proceed_under_user_conditional_authorization']
        assert json.loads((target/'pilot/settings.json').read_text())['script_sha256']==digest(Path(__file__))
    manifest=json.loads((ep/'manifest.json').read_text());metadata=rows(ep/'epoch_metadata.tsv');qc=rows(ep/'epoch_qc.tsv')
    assert [(r['participant_id'],r['task'],r['trial_number']) for r in metadata]==[(r['participant_id'],r['task'],r['trial_number']) for r in qc]
    assert len(metadata)==560 and len({(r['task'],r['trial_number']) for r in metadata})==560
    assert sum(r['any_signal_candidate']=='True' for r in qc)==104 and sum(r['block_edge_review_6s']=='True' for r in qc)==16
    assert all(r['trial_excluded']=='False' for r in qc)
    protected=stat_files([p for folder in [ep,clean,base/'tfr_settings_validation_v1'] for p in folder.iterdir() if p.is_file()])
    native=json.loads((base/'preprocessing_trial_v1/manifest.json').read_text())['protected_input_stats']
    epochs=np.load(ep/'epochs.npy',mmap_mode='r');assert epochs.shape==(560,66,2305)
    times=np.load(ep/'times.npy');assert np.array_equal(times,np.arange(-768,1537)/FS)
    channels=[manifest['channels'].index(c) for c in ROI];taper=np.ones(2305);ramp=np.sin(np.linspace(0,np.pi/2,20))**2;taper[:20]=ramp;taper[-20:]=ramp[::-1]
    baseline=slice(615,666);roi=slice(896,1025)
    out.mkdir(parents=True);dump(out/'settings.json',make_settings(root,channels,protected,native))
    np.save(out/'frequencies_hz.npy',FREQS);np.save(out/'roi_times_s.npy',times[roi])
    if args.phase=='pilot':
        continuous=np.load(clean/'analysis_cleaned.npy',mmap_mode='r')
        pilot(out,epochs,continuous,metadata,qc,channels,manifest,taper,baseline,roi)
    else:full(out,epochs,metadata,qc,channels,taper,baseline,roi)
    assert all([Path(p).stat().st_size,Path(p).stat().st_mtime_ns]==v for p,v in protected.items())
    check_historical(native,root,args.restore_manifest)
    dump(out/'input_preservation.json',dict(prior_inputs_unchanged_by_size_mtime=True,originals_unchanged_by_size_mtime=True))


if __name__=='__main__':main()

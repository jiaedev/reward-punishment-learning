"""One limited technical Infomax trial; no component removal or analysis transfer.

Uses only the existing ICA preparation. Training holds are not trial exclusions.
The one selected mask/seed/variant is not a final scientific ICA specification.
"""
import argparse
from backup_project import check_historical
import csv
import hashlib
import json
import logging
import math
import sys
from pathlib import Path

import mne
import numpy as np
import scipy
from mne._fiff.constants import FIFF
from mne.filter import filter_data
from mne.preprocessing import ICA
from scipy.signal import welch
from scipy.stats import kurtosis

SEED=20261110
FS=512


def rows(path):
    with path.open(encoding='utf-8',newline='') as f:return list(csv.DictReader(f,delimiter='\t'))


def write_json(path,value):
    with path.open('x',encoding='utf-8') as f:json.dump(value,f,indent=2,allow_nan=False)


def write_rows(path,value):
    with path.open('x',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(value[0]),delimiter='\t');w.writeheader();w.writerows(value)


def choose_training(base,manifest,qc):
    screens=rows(base/'artifact_screen.tsv');holds=[];selected=[]
    for row in qc['top_by_block']:
        holds.append(dict(start=int(row['output_start'])-6*FS,stop=int(row['output_stop'])+6*FS,
                          reason='previous_high_frequency_review_candidate_plus_trial_guard',block=row['block']))
    transient=1462934
    holds.append(dict(start=transient-6*FS,stop=transient+6*FS,reason='known_transient_plus_trial_guard',block=4))
    counts=[];offset=0
    for block in manifest['blocks']:
        eligible=[]
        for row in screens:
            a,b=int(row['output_start']),int(row['output_stop'])
            if int(row['block'])!=block['block']:continue
            if a<block['output_start']+6*FS or b>block['output_stop']-6*FS:continue
            if any(a<h['stop'] and b>h['start'] for h in holds):continue
            eligible.append((a,b))
        if not eligible:
            counts.append(dict(block=block['block'],eligible=0,selected=0))
            continue  # Preserve the guard; this is training non-selection, not trial rejection.
        indices=np.unique(np.rint(np.linspace(0,len(eligible)-1,min(4,len(eligible)))).astype(int))
        counts.append(dict(block=block['block'],eligible=len(eligible),selected=len(indices)))
        for i in indices:
            a,b=eligible[i]
            selected.append(dict(block=block['block'],task='REW' if block['block']<=3 else 'PUN',
                output_start=a,output_stop=b,native_start=2*a,native_stop=2*b,training_start=offset,
                training_stop=offset+b-a,duration_s=(b-a)/FS))
            offset+=b-a
    return selected,holds,counts


class IterationTrace(logging.Filter):
    def __init__(self):super().__init__();self.steps=[];self.restarts=[]
    def filter(self,record):
        if str(record.msg).startswith('step %d - lrate'):
            step,rate,change,angle=record.args
            self.steps.append(dict(step=int(step),learning_rate=float(rate),weight_change=float(change),angle_deg=float(angle)))
        if 're-starting' in record.getMessage():self.restarts.append(record.getMessage())
        return True


def sources(ica,x):
    # Match MNE's whiten/PCA-centering transform without altering input data.
    scaled=x/ica.pre_whitener_-ica.pca_mean_[:,None]
    return ica.unmixing_matrix_ @ (ica.pca_components_[:ica.n_components_] @ scaled)


def band(f,p,lo,hi):
    k=(f>=lo)&(f<=hi);return np.trapezoid(p[:,k],f[k],axis=1)


def component_diagnostics(ica,data,aux,selection,held,info,out):
    z=sources(ica,data);assert np.isfinite(z).all()
    check=ica.get_sources(mne.io.RawArray(data[:,:4096],info.copy(),verbose='ERROR')).get_data()
    assert np.allclose(z[:,:4096],check,rtol=1e-12,atol=1e-12)
    score_parts=[];psds=[];raw_eog_parts=[]
    for row in selection:
        a,b=row['training_start'],row['training_stop']
        both=np.concatenate([z[:,a:b],aux[:,a:b]])
        low=filter_data(both,FS,1.,10.,method='fir',l_trans_bandwidth=1.,h_trans_bandwidth=2.5,
                        phase='zero',pad='reflect_limited',copy=True,verbose='ERROR')
        score_parts.append(low[:,2*FS:-2*FS])
        f,p=welch(z[:,a:b],fs=FS,window='hann',nperseg=2*FS,noverlap=FS,detrend='constant',scaling='density')
        psds.append(p)
    scored=np.concatenate(score_parts,axis=1);corr=np.corrcoef(scored)[:63,63:]
    psd=np.mean(psds,axis=0);hf=(band(f,psd,30,45)+band(f,psd,55,90))/band(f,psd,1,100)
    maps=ica.get_components();temporal=[i for i,n in enumerate(info.ch_names) if n in ['FT7','FT8','T7','T8','TP7','TP8']]
    frontal=[i for i,n in enumerate(info.ch_names) if n in ['Fp1','Fpz','Fp2','AF7','AF3','AFz','AF4','AF8']]
    spatial_energy=maps**2
    front_share=spatial_energy[frontal].sum(axis=0)/spatial_energy.sum(axis=0)
    temp_share=spatial_energy[temporal].sum(axis=0)/spatial_energy.sum(axis=0)
    sd=z.std(axis=1);kurt=kurtosis(z,axis=1,fisher=True,bias=False)
    holds=[];peak_vectors=[]
    for meta,x in held:
        zz=sources(ica,x);peak=np.max(abs(zz-z.mean(axis=1)[:,None]),axis=1)/sd;peak_vectors.append(peak)
        holds.append(dict(block=meta['block'],output_start=meta['output_start'],output_stop=meta['output_stop'],
                          max_component=int(np.argmax(peak)),max_training_sd_multiple=float(peak.max()),
                          component_peak_training_sd=peak.tolist()))
    stats=[]
    for c in range(63):
        stats.append(dict(component=c,eog1_r=float(corr[c,0]),eog2_r=float(corr[c,1]),
            max_abs_eog_r=float(np.max(abs(corr[c]))),high_frequency_fraction=float(hf[c]),
            frontal_map_energy_fraction=float(front_share[c]),temporal_map_energy_fraction=float(temp_share[c]),
            training_kurtosis=float(kurt[c]),max_loading_channel=info.ch_names[int(np.argmax(abs(maps[:,c])))],
            heldout_peak_training_sd=float(np.max(np.array(peak_vectors)[:,c]))))
    write_rows(out/'components.tsv',stats);write_json(out/'heldout_component_diagnostics.json',holds)
    eeg_ids=np.argsort(np.max(abs(corr),axis=1))[-3:][::-1].tolist()
    muscle_ids=np.argsort(hf*temp_share)[-3:][::-1].tolist()
    transient_ids=np.argsort(peak_vectors[3])[-2:][::-1].tolist()
    candidates=list(dict.fromkeys(eeg_ids+muscle_ids+transient_ids))
    write_json(out/'review_shortlist.json',dict(eog_ranked=eeg_ids,temporal_high_frequency_ranked=muscle_ids,
                transient_ranked=transient_ids,component_ids_zero_based=True,ica_exclude=[],
                meaning='Review leads only. EOG roles/polarity, physiology and removal remain undecided.'))
    plots(ica,z,aux,selection,psd,f,stats,candidates,info,out,scored)
    return stats,candidates


def plots(ica,z,aux,selection,psd,f,stats,candidates,info,out,scored):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    for start in range(0,63,21):
        fig=ica.plot_components(picks=list(range(start,min(start+21,63))),show=False,
             title=f'Trial ICA components {start}-{min(start+20,62)}; template-linked positions')
        fig.savefig(out/f'components_{start:02d}_{min(start+20,62):02d}.png',dpi=150);plt.close(fig)
    fig,axs=plt.subplots(len(candidates),3,figsize=(13,2.1*len(candidates)),squeeze=False)
    for row,c in enumerate(candidates):
        # Show the selected training window with this component's largest amplitude.
        chosen=max(selection,key=lambda v:np.ptp(z[c,v['training_start']:v['training_stop']]))
        a,b=chosen['training_start'],chosen['training_stop'];t=np.arange(b-a)/FS+chosen['output_start']/FS
        norm=(z[c,a:b]-np.mean(z[c,a:b]))/np.std(z[c,a:b]);axs[row,0].plot(t,norm,label=f'IC{c:02d}')
        for k in range(2):
            e=aux[k,a:b];axs[row,0].plot(t,(e-e.mean())/e.std(),alpha=.6,lw=.7,label=f'EOG{k+1} unverified')
        axs[row,0].set(title=f'IC{c:02d}, block {chosen["block"]}; local z units',xlabel='Original stored seconds')
        axs[row,1].semilogy(f,psd[c]);axs[row,1].set(xlim=(1,125),title='Mean within-window source PSD',xlabel='Hz')
        m=ica.get_components()[:,c]
        mne.viz.plot_topomap(m,info,axes=axs[row,2],show=False,contours=0)
        r=stats[c];axs[row,2].set_title(f'IC{c:02d}; EOG r={r["eog1_r"]:.2f}/{r["eog2_r"]:.2f}\nHF={r["high_frequency_fraction"]:.2f}; no removal')
        axs[row,0].legend(fontsize=6);axs[row,1].grid(alpha=.2)
    fig.suptitle('Trial ICA review leads: signs/scales arbitrary; no cleaning or transfer',fontsize=12)
    fig.tight_layout();fig.savefig(out/'candidate_review.png',dpi=140);plt.close(fig)


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--run',action='store_true',required=True);parser.add_argument("--restore-manifest",type=Path);args=parser.parse_args()
    project=Path(__file__).resolve().parent.parent;base=project/'data/derivatives/sub-s1/preprocessing_trial_v1';out=base.parent/'ica_trial_v1'
    if out.exists():raise FileExistsError('Refusing to overwrite existing ICA trial directory')
    manifest=json.loads((base/'manifest.json').read_text(encoding='utf-8'));validation=json.loads((base/'validation.json').read_text(encoding='utf-8'));qc=json.loads((base/'qc_summary.json').read_text(encoding='utf-8'))
    assert validation['status']=='technical_checks_passed_only' and manifest['channels'][-2:]==['EOG1','EOG2']
    protected={str(p):[p.stat().st_size,p.stat().st_mtime_ns] for p in base.iterdir() if p.is_file()}
    original_stats=manifest['protected_input_stats']
    check_historical(original_stats,project,args.restore_manifest)
    x=np.load(base/'ica_input.npy',mmap_mode='r');assert x.shape==(66,2351104) and x.dtype==np.float64
    selection,holds,counts=choose_training(base,manifest,qc)
    data=np.concatenate([x[:64,r['output_start']:r['output_stop']] for r in selection],axis=1)
    aux=np.concatenate([x[64:,r['output_start']:r['output_stop']] for r in selection],axis=1)
    assert np.isfinite(data).all() and np.isfinite(aux).all()
    mean_error=float(np.max(abs(data.mean(axis=0))));assert mean_error<1e-12
    singular=np.linalg.svd(data-data.mean(axis=1)[:,None],compute_uv=False)
    tol=singular[0]*max(data.shape)*np.finfo(float).eps;rank=int(np.sum(singular>tol));assert rank==63
    held=[(r,np.array(x[:64,r['output_start']:r['output_stop']])) for r in qc['top_by_block']]
    center=data.mean(axis=1)[:,None];energy=float(np.sum((data-center)**2));leverage=[]
    for r,h in held:
        e=float(np.sum((h-center)**2))
        leverage.append(dict(block=r['block'],duration_s=h.shape[1]/FS,added_squared_amplitude_fraction=e/(energy+e),
                             relative_per_sample_energy=(e/h.shape[1])/(energy/data.shape[1])))
    root=Path(json.loads((project/'config.local.json').read_text(encoding='utf-8'))['data_root']);root=root if root.is_absolute() else project/root
    raw=mne.io.read_raw_eeglab(root/manifest['source_eeg'],preload=False,verbose='ERROR')
    montage=raw.pick(manifest['channels'][:64]).get_montage();raw.close()
    info=mne.create_info(manifest['channels'][:64],FS,ch_types='eeg');info.set_montage(montage)
    with info._unlock():
        info['highpass']=1.;info['lowpass']=230.;info['custom_ref_applied']=FIFF.FIFFV_MNE_CUSTOM_REF_ON
    training=mne.io.RawArray(data,info,copy='auto',verbose='ERROR')
    params=dict(extended=False,w_change=1e-12,n_small_angle=None,anneal_deg=60.,anneal_step=.9,
                l_rate=.01/math.log(63**2),block=int(math.floor(math.sqrt(data.shape[1]/3))),
                blowup=1e4,blowup_fac=.5,use_bias=True,verbose=True)
    out.mkdir();write_rows(out/'training_windows.tsv',selection);write_json(out/'training_holds.json',holds)
    settings=dict(status='LIMITED_TECHNICAL_ICA_TRIAL_NOT_APPROVED_FOR_CLEANING',seed=SEED,rng='numpy.default_rng PCG64',
        method='infomax',n_components=rank,max_iter=500,fit_params=params,native_source_branch=str(base/'ica_input.npy'),
        sample_count=data.shape[1],duration_s=data.shape[1]/FS,training_window_count=len(selection),per_block=counts,
        task_seconds={t:sum(r['duration_s'] for r in selection if r['task']==t) for t in ['REW','PUN']},
        rank=rank,rank_tolerance_v=float(tol),max_scalp_mean_abs_v=mean_error,
        largest_to_smallest_retained_variance=float((singular[0]/singular[62])**2),
        guard_seconds=6,guard_reason='conservative trial sampling beyond approximately 5.03-s finite preparation support; not a final rejection margin',
        sample_strategy='up to four uniformly spaced eligible pre-existing QC windows per block; no task/feedback outcome selection',
        exclusions_are_training_only=True,trial_exclusions=[],component_exclusions=[],analysis_transfer=False,
        leverage_diagnostics=leverage,script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        versions=dict(python=sys.version.split()[0],mne=mne.__version__,numpy=np.__version__,scipy=scipy.__version__),
        blas_environment_threads=1,protected_preparation_stats=protected)
    write_json(out/'settings.json',settings)
    print(f'Trial fit: rank {rank}, {len(selection)} windows, {data.shape[1]/FS:g} seconds, {data.shape[1]} samples.',flush=True)
    digest=hashlib.sha256(data.tobytes()).hexdigest();trace=IterationTrace();mne.utils.logger.addFilter(trace)
    mne.set_log_file(out/'fit.log',overwrite=False)
    ica=ICA(n_components=rank,method='infomax',rng=np.random.default_rng(SEED),max_iter=500,fit_params=params)
    try:ica.fit(training,picks='eeg',decim=None,reject=None,reject_by_annotation=False,verbose='INFO')
    finally:mne.utils.logger.removeFilter(trace);mne.set_log_file(None)
    assert digest==hashlib.sha256(data.tobytes()).hexdigest() and ica.exclude==[]
    assert np.isfinite(ica.unmixing_matrix_).all() and np.isfinite(ica.mixing_matrix_).all()
    last=trace.steps[-1];converged=last['step']>2 and last['weight_change']<params['w_change']
    write_json(out/'iteration_trace.json',dict(steps=trace.steps,restarts=trace.restarts))
    ica.save(out/'trial-ica.fif',overwrite=False,verbose='ERROR')
    print('Fit finished; actual logged iteration',last['step'],'weight change',last['weight_change'],'converged',converged,flush=True)
    stats,candidates=component_diagnostics(ica,data,aux,selection,held,info,out)
    loaded=mne.preprocessing.read_ica(out/'trial-ica.fif',verbose='ERROR')
    probe=np.array(data[:,:4096]);assert np.allclose(sources(loaded,probe),sources(ica,probe),rtol=1e-5,atol=1e-7)
    assert loaded.exclude==[] and ica.exclude==[]
    assert protected=={p:[Path(p).stat().st_size,Path(p).stat().st_mtime_ns] for p in protected}
    check_historical(original_stats,project,args.restore_manifest)
    result=dict(rank=rank,n_components=ica.n_components_,mne_reported_n_iter=int(ica.n_iter_),
         actual_last_logged_step=last['step'],last_weight_change=last['weight_change'],weight_change_converged=converged,
         restarts=len(trace.restarts),finite_matrices=True,pca_variance_ratio=float(ica.pca_explained_variance_[0]/ica.pca_explained_variance_[62]),
         model_reload_projection_matches=True,training_input_unchanged=True,previous_files_unchanged=True,
         review_shortlist=candidates,ica_exclude=[],analysis_applied=False,
         status='trial_review_only_even_if_numerically_converged')
    write_json(out/'validation.json',result);print(json.dumps(result,indent=2))


def review_saved():
    """Bounded visual follow-up of frontal leads and the known held-out transient."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    project=Path(__file__).resolve().parent.parent
    base=project/'data/derivatives/sub-s1/preprocessing_trial_v1'
    out=base.parent/'ica_trial_v1'
    image_path=out/'focused_component_review.png';record_path=out/'focused_component_review.json'
    if image_path.exists() or record_path.exists():
        raise FileExistsError('Refusing to overwrite saved component follow-up')
    settings=json.loads((out/'settings.json').read_text(encoding='utf-8'))
    selection=rows(out/'training_windows.tsv')
    x=np.load(base/'ica_input.npy',mmap_mode='r')
    ica=mne.preprocessing.read_ica(out/'trial-ica.fif',verbose='ERROR')
    assert ica.exclude==[]
    data=np.concatenate([x[:64,int(r['output_start']):int(r['output_stop'])] for r in selection],axis=1)
    z=sources(ica,data);details=[]
    ids=[0,1,3,11,15,41]
    fig,axs=plt.subplots(len(ids)+1,2,figsize=(13,17))
    for k,c in enumerate(ids):
        r=max(selection,key=lambda r:np.ptp(z[c,int(r['training_start']):int(r['training_stop'])]))
        a,b=int(r['output_start']),int(r['output_stop']);ta,tb=int(r['training_start']),int(r['training_stop'])
        both=np.vstack([z[c,ta:tb],x[64:,a:b]])
        low=filter_data(both,FS,1.,10.,method='fir',l_trans_bandwidth=1.,h_trans_bandwidth=2.5,
                        phase='zero',pad='reflect_limited',copy=True,verbose='ERROR')[:,2*FS:-2*FS]
        t=(np.arange(low.shape[1])+a+2*FS)/FS
        corr=np.corrcoef(low)[0,1:]
        for j,label in enumerate([f'IC{c:02d}','EOG1 unverified','EOG2 unverified']):
            axs[k,0].plot(t,(low[j]-low[j].mean())/low[j].std(),label=label,alpha=.8,lw=.8)
        axs[k,0].set(title=f'IC{c:02d}; 1-10 Hz, cropped 2 s per edge; local z units',xlabel='Stored seconds')
        axs[k,0].legend(fontsize=7)
        f,psd=welch(z[c,ta:tb],fs=FS,nperseg=2*FS,noverlap=FS)
        axs[k,1].semilogy(f,psd);axs[k,1].set(xlim=(1,125),title='Selected-window PSD (not pooled)',xlabel='Hz')
        details.append(dict(component=c,output_start=a,output_stop=b,local_eog_r=corr.tolist()))
    a,b=2850*FS,2864*FS
    held=sources(ica,np.array(x[:64,a:b]))
    standardized=(held-z.mean(axis=1)[:,None])/z.std(axis=1)[:,None]
    t=np.arange(b-a)/FS+a/FS
    for c in [33,46]:axs[-1,0].plot(t,standardized[c],label=f'IC{c:02d}')
    axs[-1,0].axvline(1462934/FS,color='k',ls='--');axs[-1,0].legend()
    axs[-1,0].set(title='Held-out transient: source units / training SD',xlabel='Stored seconds')
    peak=np.max(abs(standardized),axis=1)
    axs[-1,1].plot(np.arange(63),peak,'o');axs[-1,1].set(title='Held-out 14 s peak, all components',xlabel='Zero-based component',ylabel='Training SD multiple')
    fig.tight_layout();fig.savefig(image_path,dpi=140);plt.close(fig)
    assert settings['protected_preparation_stats']=={p:[Path(p).stat().st_size,Path(p).stat().st_mtime_ns] for p in settings['protected_preparation_stats']}
    assert ica.exclude==[]
    write_json(record_path,dict(status='saved_model_projection_only_no_refit_or_removal',frontal_and_temporal_review=details,
        transient_output_start=a,transient_output_stop=b,transient_component_peak_training_sd=peak.tolist(),
        components_above_20_training_sd=int(np.sum(peak>20)),threshold_use='descriptive only, not a rejection rule',
        script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),previous_preparation_unchanged=True))
    print('Saved bounded follow-up; no refit, removal or analysis transfer.')


if __name__=='__main__':
    if sys.argv[1:]==['--review-saved']:review_saved()
    else:main()

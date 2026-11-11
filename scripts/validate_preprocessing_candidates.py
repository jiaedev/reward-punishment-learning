"""Validate proposed preprocessing on synthetic signals and sub-s1 metadata only.

Never reads FDT samples or modifies source/previous derivatives. All numeric
thresholds here are diagnostic comparison tolerances, not EEG rejection rules.
Default prints results; --write exclusively creates a local JSON and figure.
"""
import argparse
import csv
import json
from pathlib import Path
import warnings

import mne
import numpy as np
import scipy
from scipy.io import loadmat
from scipy.signal import freqz, sosfreqz, firwin
from mne.filter import create_filter, filter_data, resample

FS = 512
FREQUENCIES = np.array([.05, .1, .2, .5, 1, 4, 6, 8, 49, 50, 51, 100, 112.5, 125, 200])
CANDIDATES = {
    'fir_ica': dict(l_freq=1., h_freq=None, method='fir', l_trans_bandwidth=1., h_trans_bandwidth='auto'),
    'fir_analysis': dict(l_freq=.1, h_freq=100., method='fir', l_trans_bandwidth=.1, h_trans_bandwidth=25.),
    'iir4_ica': dict(l_freq=1., h_freq=None, method='iir', iir_params=dict(order=4, ftype='butter', output='sos')),
    'iir4_analysis': dict(l_freq=.1, h_freq=100., method='iir', iir_params=dict(order=4, ftype='butter', output='sos')),
    'iir2_analysis': dict(l_freq=.1, h_freq=100., method='iir', iir_params=dict(order=2, ftype='butter', output='sos')),
    'fir_notch50': dict(l_freq=[51.], h_freq=[49.], method='fir', l_trans_bandwidth=.5, h_trans_bandwidth=.5),
    'iir2_notch50': dict(l_freq=[51.], h_freq=[49.], method='iir', iir_params=dict(order=2, ftype='butter', output='sos')),
}


def apply(x, spec):
    return filter_data(x, FS, phase='zero', pad='reflect_limited', copy=True,
                       verbose='ERROR', **spec)


def response(coeff, frequencies):
    if isinstance(coeff, dict):
        _, h = sosfreqz(coeff['sos'], worN=frequencies, fs=FS)
        return h * h.conj()
    _, h = freqz(coeff, worN=frequencies, fs=FS)
    return h * np.exp(2j * np.pi * frequencies / FS * ((len(coeff) - 1) / 2))


def rms(x):
    return float(np.sqrt(np.mean(np.square(x))))


def synthetic_filters():
    result, plots = {}, {}
    t = np.arange(240 * FS) / FS - 120
    x = (.7 * np.sin(2*np.pi*.05*t+.4) + .4*np.cos(2*np.pi*.2*t)
         + np.sin(2*np.pi*6*t) + .5*np.sin(2*np.pi*50*t+.2) + .002*t)
    cut = slice(108*FS, 132*FS)
    short = x[cut].copy()
    edge_distance = np.minimum(np.arange(24*FS), np.arange(24*FS)[::-1])/FS
    impulse = np.zeros_like(t); impulse[120*FS] = 1
    step_time = np.arange(48*FS)/FS
    jump = np.sin(2*np.pi*6*step_time) + (step_time >= 24)*100.
    for name, spec in CANDIDATES.items():
        coeff = create_filter(None, FS, phase='zero', verbose='ERROR', **spec)
        h = response(coeff, FREQUENCIES)
        full = apply(x, spec)[cut]
        local = apply(short, spec)
        err = local-full
        assert np.array_equal(short, x[cut]), 'Filter mutated input'
        assert np.isfinite(local).all() and local.shape == short.shape
        constant_max = float(np.max(np.abs(apply(np.ones(24*FS), spec))))
        ir = apply(impulse, spec)
        ir_dist = np.abs(np.arange(len(ir))-120*FS)/FS
        tail = float(ir_dist[np.abs(ir) > np.abs(ir).max()*1e-3].max())
        # Confirm the 240-s reference is stable against doubled context.
        t2 = np.arange(480*FS)/FS-240
        x2 = (.7*np.sin(2*np.pi*.05*t2+.4)+.4*np.cos(2*np.pi*.2*t2)
              +np.sin(2*np.pi*6*t2)+.5*np.sin(2*np.pi*50*t2+.2)+.002*t2)
        ref_change = rms(apply(x2, spec)[228*FS:252*FS]-full)
        assert ref_change < 1e-5, (name, ref_change)
        joined = apply(jump, spec)
        separated = np.concatenate([apply(jump[:24*FS], spec), apply(jump[24*FS:], spec)])
        max_phase = float(np.max(np.abs(np.angle(response(coeff, np.linspace(4,8,81))))))
        assert max_phase < 1e-8
        step_input = (t >= 0).astype(float)
        step_response = apply(step_input, spec) - float(response(coeff, np.array([0.]))[0].real) * step_input
        step_tail = float(ir_dist[np.abs(step_response) > .01].max(initial=0))
        info = dict(step_exceeds_0p01=bool(np.any(np.abs(step_response) > .01)), unit_step_tail_above_0p01_s=step_tail, spec=spec, gain_db=(20*np.log10(np.maximum(abs(h),1e-15))).tolist(),
                    phase_error_4_8_rad=max_phase, constant_output_max=constant_max,
                    impulse_peak_offset_samples=int(np.argmax(np.abs(ir))-120*FS),
                    impulse_tail_0p001_relative_peak_s=tail,
                    negative_time_impulse_energy_fraction=float(np.sum(ir[:120*FS]**2)/np.sum(ir**2)),
                    reference_240_vs_480_rms=ref_change, short_vs_context_rms=rms(err),
                    short_vs_context_max=float(np.max(np.abs(err))),
                    short_vs_context_center12_rms=rms(err[edge_distance>=6]),
                    join_vs_split_within1s_max=float(np.max(np.abs(joined[23*FS:25*FS]-separated[23*FS:25*FS]))))
        if isinstance(coeff, dict):
            info.update(designed_padlen_samples=int(coeff['padlen']),
                        effective_short_padlen_samples=min(int(coeff['padlen']),24*FS-1))
        else:
            info.update(taps=len(coeff), half_support_s=(len(coeff)-1)/FS/2)
        # Empirical long-context theta tone check independent of coefficient response.
        tone = np.sin(2*np.pi*6*t)
        tone_out = apply(tone, spec)[cut]
        basis = np.column_stack([np.sin(2*np.pi*6*t[cut]), np.cos(2*np.pi*6*t[cut]), np.ones(24*FS)])
        fit = np.linalg.lstsq(basis, tone_out, rcond=None)[0]
        info['measured_6hz_gain'] = float(np.hypot(*fit[:2]))
        info['measured_6hz_phase_rad'] = float(np.arctan2(fit[1], fit[0]))
        assert abs(info['measured_6hz_gain']-abs(response(coeff,np.array([6]))[0])) < 1e-5
        result[name] = info
        plots[name] = (err, ir[110*FS:130*FS])
    return result, plots


def synthetic_resampling():
    results = {}
    t = np.arange(32*1024)/1024
    for method in ['polyphase','polyphase161','fft']:
        kwargs = (dict(method='polyphase',window=('kaiser',5.),pad='reflect') if method=='polyphase'
                  else dict(method='fft',window='boxcar',pad='reflect_limited',npad='auto'))
        if method == 'polyphase161':
            kwargs = dict(method='polyphase', window=firwin(161,230,fs=1024,window=('kaiser',8.6)).tolist(),pad='reflect')
        tones=[]
        for f in [4,6,8,50,100,200,230,250,260,300,400,450,506]:
            x=np.sin(2*np.pi*f*t+.3)
            y=resample(x,up=1,down=2,verbose='ERROR',**kwargs)
            assert len(y)==16_384 and np.isfinite(y).all()
            alias=f if f<256 else 512-f
            tout=np.arange(len(y))/512
            sl=slice(4*512,28*512)
            basis=np.column_stack([np.sin(2*np.pi*alias*tout[sl]),np.cos(2*np.pi*alias*tout[sl]),np.ones(24*512)])
            fit=np.linalg.lstsq(basis,y[sl],rcond=None)[0]
            amp=float(np.hypot(*fit[:2])); phase=float(np.arctan2(fit[1],fit[0]))
            tones.append(dict(input_hz=f,output_or_alias_hz=alias,amplitude=amp,
                              gain_db=float(20*np.log10(max(amp,1e-15))),phase_rad=phase))
        # Endpoint behavior versus known samples of a nonperiodic analytic signal.
        x=np.sin(2*np.pi*6.13*t+.2)+.01*t
        y=resample(x,up=1,down=2,verbose='ERROR',**kwargs)
        err=y-x[::2]
        step=np.r_[np.zeros(24*1024),np.ones(24*1024)]
        full=resample(step,up=1,down=2,verbose='ERROR',**kwargs)
        split=np.concatenate([resample(v,up=1,down=2,verbose='ERROR',**kwargs) for v in np.split(step,2)])
        distance=np.abs(np.arange(len(full))-24*512)/512
        spread=float(distance[np.abs(full-split)>1e-6].max())
        result=dict(join_difference_above_1e_minus6_s=spread,settings=kwargs,tones=tones,analytic_center_rms=rms(err[512:-512]),
                    analytic_first_last_0p1s_max=float(np.max(np.abs(np.r_[err[:52],err[-52:]]))),
                    join_vs_split_max=float(np.max(abs(full-split))),
                    split_constant_error_max=float(np.max(abs(split-step[::2]))))
        probes=[]
        for native in [16384,16385]:
            imp=np.zeros(32768);imp[native]=1
            out=resample(imp,up=1,down=2,verbose='ERROR',**kwargs)
            peak=int(np.argmax(abs(out)));assert abs(peak-native/2)<=.5
            probes.append(dict(native_sample=native,output_peak=peak))
        result['impulse_probes']=probes
        results[method]=result
    return results


def metadata_checks(project):
    config=json.loads((project/'config.local.json').read_text(encoding='utf-8'))
    root=Path(config['data_root']); root=root if root.is_absolute() else project/root
    path=root/'sub-s1/eeg/sub-s1_task-task_eeg.set'
    # Explicit metadata selection: never load data, times or the FDT signal.
    d=loadmat(path,variable_names=['urevent','event','pnts','srate','chanlocs','ref'],simplify_cells=True)
    assert d['srate']==1024
    markers=[(i+1,e) for i,e in enumerate(d['urevent']) if e['type']=='Start Epoch']
    starts=np.array([int(e['latency'])-1 for _,e in markers]);ends=np.r_[starts[1:],int(d['pnts'])]
    assert len(starts)==9 and np.all(starts%2==0) and np.all((ends-starts)%2==0)
    with path.with_name('sub-s1_task-task_events.tsv').open(encoding='utf-8') as f:
        events=list(csv.DictReader(f,delimiter='\t'))
    samples=np.array([int(e['sample']) for e in events]); assert len(samples)==1704
    assert np.array_equal(samples,np.array([e['latency']-1 for e in d['event']]))
    blocks=np.searchsorted(starts,samples,side='right')-1
    mapped=np.rint((samples-starts[blocks])/2).astype(int)+starts[blocks]//2
    residual=mapped/512-samples/1024
    assert np.max(abs(residual))<=1/1024
    assert np.all(np.diff(mapped)>0) and np.all(mapped>=starts[blocks]//2) and np.all(mapped<ends[blocks]//2)
    boundary=[]
    for number,e in markers[1:]:
        b=int(e['latency'])-1
        pre=[(i+2,x) for i,x in enumerate(events) if int(x['sample'])<b and x['value'].replace(' ','') in ['S150','S101']][-1]
        post=[(i+2,x) for i,x in enumerate(events) if int(x['sample'])>b and x['value'].replace(' ','') in ['S151','S200']][0]
        boundary.append(dict(urevent=number,sample=b,code=e['code'],bvtime_empty=np.size(e['bvtime'])==0,
                             before_line=pre[0],after_line=post[0]))
    # Negative control: arbitrary events can collide; real-data success is bounded.
    assert np.rint(np.array([0,1])/2).tolist()==[0.,0.]
    # A later block's final native odd sample can round outside the block.
    assert int(np.rint((ends[0]-starts[0]-1)/2)) >= (ends[0]-starts[0])//2
    loc=d['chanlocs'];names=[v['labels'] for v in loc]
    result=dict(block_starts=starts.tolist(),block_ends=ends.tolist(),block_durations_s=((ends-starts)/1024).tolist(),
                boundaries=boundary,event_count=len(samples),rounding='numpy.rint ties-to-even, block-local',
                residual_seconds_counts={str(v):int(np.sum(residual==v)) for v in np.unique(residual)},
                output_event_collisions=0,output_samples=int(np.sum((ends-starts)//2)),
                names=names,biosemi64_name_set_match=set(names[:64]) == set(mne.channels.make_standard_montage('biosemi64').ch_names),empty_channel_types=all(np.size(v['type'])==0 for v in loc),ref=str(d['ref']),
                restrictions='No physical boundary, role or calibration approval; no event file rewritten.')
    return result,root


def save_figure(path,filters,plots,resampling):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(2,2,figsize=(14,9))
    for name,spec in CANDIDATES.items():
        coeff=create_filter(None,FS,phase='zero',verbose='ERROR',**spec)
        f=np.geomspace(.01,200,1500)
        axes[0,0].semilogx(f,20*np.log10(np.maximum(abs(response(coeff,f)),1e-10)),label=name)
        axes[0,1].plot(np.arange(24*FS)/FS,plots[name][0],label=name,lw=.8)
        axes[1,0].plot(np.arange(-10*FS,10*FS)/FS,plots[name][1],label=name,lw=.8)
    axes[0,0].set(xlabel='Hz',ylabel='Centered / two-pass gain (dB)',ylim=(-65,3),title='Candidate responses; cutoff meanings differ')
    axes[0,1].set(xlabel='Seconds in 24-s crop',ylabel='Short-filtered minus context-filtered (a.u.)',title='Known mixed signal; 6 Hz input amplitude = 1')
    axes[1,0].set(xlabel='Seconds from impulse',ylabel='Impulse response',xlim=(-2,2),ylim=(-.1,.5),title='Zero-phase response includes pre-event influence')
    for name,result in resampling.items():
        axes[1,1].plot([r['input_hz'] for r in result['tones']],[r['gain_db'] for r in result['tones']],'.-',label=name)
    axes[1,1].axvline(256,color='gray',ls='--');axes[1,1].set(xlabel='Input tone Hz',ylabel='Output / aliased amplitude (dB)',title='1024 -> 512 Hz; interior tone measurements')
    for ax in axes.flat:ax.grid(alpha=.2);ax.legend(fontsize=7)
    fig.suptitle('Synthetic candidate diagnostics only — no EEG preprocessing',fontsize=14)
    fig.tight_layout();fig.savefig(path,dpi=140);plt.close(fig)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true',help='Exclusively create local diagnostics; refuse overwrite.')
    args=parser.parse_args();project=Path(__file__).resolve().parent.parent
    metadata,root=metadata_checks(project)
    out=(project/'data/derivatives/sub-s1').resolve()
    assert out.is_relative_to(project) and not out.is_relative_to(root.resolve())
    paths=[out/'preprocessing_candidates.json',out/'preprocessing_candidates.png']
    if args.write and any(p.exists() for p in paths):raise FileExistsError('Refusing to overwrite candidate diagnostics.')
    filters,plots=synthetic_filters();sampling=synthetic_resampling()
    result=dict(scope='synthetic candidates + sub-s1 metadata; no adopted settings',
                versions=dict(mne=mne.__version__,numpy=np.__version__,scipy=scipy.__version__),
                frequencies_hz=FREQUENCIES.tolist(),filters=filters,resampling=sampling,metadata=metadata)
    if args.write:
        with paths[0].open('x',encoding='utf-8') as f:json.dump(result,f,indent=2,allow_nan=False)
        save_figure(paths[1],filters,plots,sampling)
        assert json.loads(paths[0].read_text(encoding='utf-8')) == json.loads(json.dumps(result, allow_nan=False))
    print(json.dumps(result,indent=2,allow_nan=False))
    print('Completed diagnostics; no candidate adopted, no EEG processed, no trials excluded.')


if __name__=='__main__':
    main()
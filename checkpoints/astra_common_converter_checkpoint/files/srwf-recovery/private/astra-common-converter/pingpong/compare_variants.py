"""Quantify storage/phase/codec differences, without choosing a quality default."""
from pingpong_candidate import *
from fractions import Fraction

def values(pcm,numerators,denominator):
    a,rem=np.divmod(np.asarray(numerators,dtype=np.int64),denominator)
    fraction=(rem*64)//denominator;end=len(pcm)-1;a%=2*end;rev=a>=end
    a=np.where(rev,2*end-1-a,a);fraction=np.where(rev,63-fraction,fraction)
    pp=np.asarray(pcm,dtype=np.int64)
    return ((pp[a]*(64-fraction)+pp[a+1]*fraction)>>6).astype(float)
raw=(ROOT/'srwf-recovery/private/ss-recovered/inputs/ss-f/files/BGM.BIN').read_bytes();driver=(ROOT/'srwf-recovery/private/ss-recovered/inputs/ss-f/files/SDDRVS.TSK').read_bytes();src=parse_record(raw,driver,61);regs=src['plans']['first']['regions'];r=regs[1];pcm=[v[0]*256 for v in struct.iter_unpack('b',src['tone'][r['sample_relative_offset']:r['sample_relative_offset']+r['pcm_frames']+1])]
rng=np.random.default_rng(610);numerators=rng.integers(0,1<<28,size=10000);vv=values(pcm,numerators,16384)
assert all(vv[i]==source_value(pcm,Fraction(int(n),16384))for i,n in enumerate(numerators))
pairs=sorted({(n['region_id'],n['key'])for p in phases(src['plans'])for n in p['notes']if regs[n['region_id']]['loop_mode']=='pingpong'})
rows=[]
for scale in (1,2,4,8):
 adpcm,info,target,decoded=expand(pcm,scale=scale);plan=info['resample_plan'];metrics=[]
 for rid,key in pairs:
  region=regs[rid];pitch=source_pitch_register(driver,key,region['unity_key'],0,0);increment=((0x400^(pitch&1023))<<(((pitch>>11)&15)^8))>>4
  frames=math.ceil(2*(len(pcm)-1)*16384/increment)+20;indices=np.arange(frames,dtype=np.int64)
  reference=values(pcm,indices*increment,16384)
  ideal=increment/4*plan['ratio_numerator']/plan['ratio_denominator'];spu=round(ideal)
  assert 1<=spu<=16383
  positions=indices*spu/4096;coords=np.arange(len(target)+1)
  out=np.interp(positions%len(target),coords,np.asarray(decoded+[decoded[0]],dtype=float))
  uncompressed=np.interp(positions%len(target),coords,np.asarray(target+[target[0]],dtype=float))
  matched=values(pcm,indices*spu*plan['ratio_denominator'],4096*plan['ratio_numerator'])
  metrics.append(dict(region=rid,key=key,source_pitch=pitch,source_step_q14=increment,spu_pitch=spu,pitch_error_cents=1200*math.log2(spu/ideal)),
                 )
  metrics[-1].update(actual_pitch_full_period=metric(reference,out),actual_pitch_first_second=metric(reference[:44100],out[:44100]),
                     matched_phase_before_adpcm=metric(matched,uncompressed),matched_phase_after_adpcm=metric(matched,out))
 (P/f'candidate-{scale}x.adpcm').write_bytes(adpcm)
 row=dict(scale=scale,**info,adpcm_sha256=sha(adpcm),metrics=metrics)
 rows.append(row)
 print(json.dumps(dict(scale=scale,adpcm_size=len(adpcm),pitch_abs_cents=max(abs(x['pitch_error_cents'])for x in metrics),matched_snr_min=min(x['matched_phase_after_adpcm']['snr_db']for x in metrics),actual_1sec_snr_min=min(x['actual_pitch_first_second']['snr_db']for x in metrics))),flush=True)
report=dict(record=61,status='UNSELECTED_CANDIDATES',source_interpolation_formula_checked=3091173,vectorization_exact_checks=10000,candidates=rows,
 limits=['Matched-phase metric removes quantified target pitch drift only for diagnosis; actual-pitch metrics retained separately.','All target renders use linear interpolation, not PS Gaussian; no listening acceptance.','Memory totals exclude the other samples, VAB and SE/reverb reservation.','No conversion default is selected by an invented SNR threshold.'])
(P/'variants.json').write_text(json.dumps(report,indent=2)+'\n')

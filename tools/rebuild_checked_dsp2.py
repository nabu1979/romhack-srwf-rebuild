"""Bind the recovered fixed-source DSP2 matrix without changing player ABI.

This is a conditional, opt-in diagnostic. It does not establish the source
physical-clock/external-input assumptions of the recovered certificate.
"""
import hashlib
import json
import re
from pathlib import Path

HASHES = {
    'certificate.json': '796d04407dbe4788e6aa87dc97940c4260cf3647d13bf176b732c83cb8bf8b30',
    'stage-report.json': 'fe4fdffd85115049fafe7855cade650ca3187015aa8a654018bd154808fe30e9',
    'staged.vh': '1e08b546ac4c2432bcc2c3e539e2a72b1a1ba403529ac75ae76e0fe6a2f0817f',
    'effect-sidecar.c': '3e50a54762da410bd65999c13307f7cce96b06450e98693b08a79dbf93a8a8e4',
}
LEGACY = '2a5fd99eba1f5dd7e4565433c300a8557d23908103272bcc005797cf1381b11d'
RECOVERED = '02a4f376582fb29c9fdcbf8cd18e5960e594a65c02d06fc89ed42b3fc4981275'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def load(stage, root):
    stage = stage.resolve(strict=True)
    if not stage.is_relative_to(root.resolve()) or 'private' not in stage.parts:
        raise ValueError('private checked stage required')
    blobs = {name: (stage/name).read_bytes() for name in HASHES}
    if any(sha(blobs[name]) != value for name, value in HASHES.items()):
        raise ValueError('recovered DSP2 stage identity mismatch')
    cert = json.loads(blobs['certificate.json'])
    report = json.loads(blobs['stage-report.json'])
    sample = root/'srwf-recovery/private/reconstruction-v5/canonical-candidate-v3/cache/record-10/samples.adpcm'
    if sha(sample.read_bytes()) != report['sample_sha256']:
        raise ValueError('checked DSP2 sample mismatch')
    return cert, blobs, sample


def generate(legacy, root, base, stage):
    cert, blobs, _ = load(stage, root)
    recovered = root/'srwf-recovery/private/family-pack-work/dsp2-solution/isolated-runtime-probe/layer_profile_v2.c'
    source = recovered.read_bytes()
    if sha(legacy.encode()) != LEGACY or sha(source) != RECOVERED or not source.decode().startswith(legacy):
        raise ValueError('recovered calculator is not an exact extension of this legacy source')
    profile = (base/'profile-10.c').read_text().replace('__attribute__((section("srconst"))) ', '')
    if sha(profile.encode()) != cert['runtime_artifacts']['profile.c']['sha256']:
        raise ValueError('actual linked record10 profile differs from certificate')
    streams = (base/'streams.S').read_text()
    for label, name in [('r10_first','first.sfsc'), ('r10_steady','steady.sfsc'),
                        ('r10_first_groups','first.groups'), ('r10_steady_groups','steady.groups')]:
        paths = re.findall(r'(?m)^'+label+r':\n\.incbin "([^"\n]+)"$', streams)
        if len(paths) != 1 or sha(Path(paths[0]).read_bytes()) != cert['runtime_artifacts'][name]['sha256']:
            raise ValueError('actual linked record10 stream differs: '+name)
    # The profile symbol and sidecar are immutable, linked into the same core.
    # All other profiles call the byte-identical legacy implementation.
    source = source.decode().replace('slp2_values(', 'srwf_legacy_values(')
    boundary = source.index('/* Isolated experiment only;')
    types = '''
#define SLP2_EFFECT_LINEAR_MATRIX_V1 1u
struct slp2_effect_entry { uint32_t left_q16,right_q16; uint8_t active,expected_pan,minimum_tl; };
struct slp2_effect { const struct slp2_effect_entry *entries; uint32_t count,policy; };
'''
    source = source[:boundary] + types + source[boundary:]
    sidecar = blobs['effect-sidecar.c'].decode().replace('#include "layer_profile_v2.h"', '')
    sidecar = sidecar.replace('const struct ', 'const __attribute__((section("srconst"))) struct ')
    source += '\n' + sidecar + '''
extern const struct slp_profile record10_profile;
int slp2_values(const struct slp_state*s,const struct sfl_event*e,unsigned pitch,unsigned amp,struct svs_values*out){
 if(s && s->profile==&record10_profile)
  return slp2_values_effect(s,e,pitch,amp,&record_effect,out);
 return srwf_legacy_values(s,e,pitch,amp,out);
}
'''
    return source

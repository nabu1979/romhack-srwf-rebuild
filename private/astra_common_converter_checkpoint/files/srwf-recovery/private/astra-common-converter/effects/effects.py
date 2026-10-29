"""Small converter-facing fixed-EXB unread-input proof API."""
from effect_routing import inspect_exb

CORE_COMMIT='a28e0d7e14a3dc04a486ea26f30bc52edad3dc4d'
CORE_SHA256='18cde759943a765a3466bac6724a363d4b225551e158df4200b5ff775615a243'

def prove_disabled_inputs(exb):
    """Return {bus: proof} only for MIXS inputs absent from every IRA selector.

    This proves no dependence of DSP output/state on that input under the fixed
    microprogram. It does not disable/rewrite source RAM or certify another
    bus's PS effect approximation. Source host changes to MPROG invalidate it.
    Coefficient or mixer changes alone cannot create an absent input read.
    """
    info=inspect_exb(exb)
    read={int(k)for k in info['all_ira_mixs_reads']}
    return {bus:dict(kind='fixed_exb_mixs_input_never_read',bus=bus,
        exb_sha256=info['exb_sha256'],microprogram_sha256=info['microprogram_sha256'],
        checked_instruction_count=128,checked_selector='all IRA, irrespective of XSEL/YRL/ADRL',
        observed_mixs_read_steps=info['all_ira_mixs_reads'],
        reference_core_commit=CORE_COMMIT,reference_core_sha256=CORE_SHA256,
        source_semantics='RunDSP IRA 0x20..0x2f loads one MIXS entry; no other MIXS consumer in RunDSP. RunSample clears each MIXS after RunDSP.',
        eon=False,valid_while='Source microprogram is unchanged; host MPROG rewrite invalidates proof.')
        for bus in range(16)if bus not in read}

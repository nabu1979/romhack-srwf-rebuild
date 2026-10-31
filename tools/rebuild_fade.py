"""Keep native fade timing while correcting released custom-voice volumes."""
def generate(source):
    def replace(old, new):
        nonlocal source
        if source.count(old) != 1:
            raise ValueError('fade source shape: ' + old[:80])
        source = source.replace(old, new)
    source = '#include "fast_stop.h"\n' + source
    replace('void srwf_psf_volume_impl(int owner,int left,int right){int enabled;',
            'void srwf_psf_volume_impl(int owner,int left,int right){int enabled;struct srf_fade fade;')
    replace('enabled=enter(0);f_native_volume(owner,left,right);', '''enabled=enter(0);
 if(custom_active&&owner==active_owner)srf_fade_capture(&native,lpr_player()->base.profile.master_left,lpr_player()->base.profile.master_right,&fade);
 f_native_volume(owner,left,right);''')
    replace('if(enabled==1)leave(0);\n}\nvoid srwf_psf_stop_impl', '''if(custom_active&&owner==active_owner&&left>=0&&right>=0)srf_fade_apply(&native,(unsigned)left,(unsigned)right,&fade);
 if(enabled==1)leave(0);
}
void srwf_psf_stop_impl''')
    replace('  f_native_ramp(active_owner,0);', '''  struct srf_fade fade;int enabled=enter(0);
  srf_fade_capture(&native,lpr_player()->base.profile.master_left,lpr_player()->base.profile.master_right,&fade);
  f_native_ramp(active_owner,0);''')
    replace('if(l>127||r>127||lpr_master(l,r)){trial_fault=16;lpr_set_bound(0);return;}', '''if(l>127||r>127||lpr_master(l,r)){trial_fault=16;lpr_set_bound(0);if(enabled==1)leave(0);return;}
  srf_fade_apply(&native,l,r,&fade);if(enabled==1)leave(0);''')
    return source

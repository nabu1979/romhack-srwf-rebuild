"""Uninstalled, disposable RAM-only timer2 scout. No media writer or live I/O.

Input native words are authenticated by build_scout.py; never invented here.
Service-relative one-shots measure/reject latency, NOT a phase clock. All IRQ
calls remain inside this authored blob. Native registrar is main-context only.
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / 'srwf-code-recovery/tools'))
from psf_resident_loader import Asm, R

ISTAT=0x1f801070; IMASK=0x1f801074; TIMER=0x1f801120
TABLE=0x8012dae0; CALLBACK=TABLE+24; SOFTMASK=0x8012db0c
INIT=0x8012dadc; REGISTRAR=0x80102b5c; EXIT=0x8010f69c
TARGET=0x3000; RUN_MODE=0x210
# Independently reviewed pinned timer2 sync-mode0 halt. MODE writes preserve
# reached flags; initialization discards old flags, subsequent halts reject any
# overflow, including endpoint-to-halt. No counter runs between clear and start.
PREP_MODE=0x201
SERVICE_LIMIT=65536
NAMES={v:k for k,v in R.items()}
FIELDS=('attempted active generation callback_generation internal configured '
        'lost fault services stops late_entries cleanup_pending cleaned '
        'entry_max endpoint_max duration_max post_max entry_over96 '
        'endpoint_over96 overflow_count early_count rearms entry_count '
        'endpoint_count end_count guard_bits').split()
O={n:i*4 for i,n in enumerate(FIELDS)}
O.update(entry_hist=128, endpoint_hist=160)
STATE_BYTES=256
FAULT={'NONE':0,'ACQUIRE_CONFLICT':1,'REGISTRATION':2,'OWNER_LOST':3,
       'CONFIG_LOST':4,'OVERFLOW':5,'EARLY':6,'NO_TARGET':7,
       'HALF_PERIOD_DELAY':8,'BUDGET':9,'NATIVE_GUARD':10,
       'REARM_FLAG':11}
SITES={'alternate_guard':0x800fa7e8,'sound_stop_guard':0x800f7698,
       'reset_all_guard':0x8006a234,'shutdown_guard':0x800674b8,
       'registrar_guard':0x80102f68,'config_guard':0x8010f73c,
       'reset_guard':0x8010f874,'native_init_guard':0x80102cc0,
       'native_suspend_guard':0x801030b0}
PROVENANCE=((0x8012eb64,0x8012eb44),(0x8012eb4c,0x80102f68),
            (0x8012eb50,0x80102cc0),(0x8012eb54,0x801030b0),
            (0x8012eb5c,0x80103150),(0x8012eb60,INIT),
            (0x8012eb68,ISTAT),(0x8012eb6c,IMASK))


def generate(*, base, state, enter, hooks, fingerprints):
    a=Asm(base)
    def ld(r,addr,width=4): a.li('t0',addr); a.load(r,0,'t0',width)
    def st(r,addr,width=4):
        a.li('t0',addr)
        if width==4:a.sw(r,0,'t0')
        else:a.i(41,r,'t0',0,'sh')
    def get(r,n):ld(r,state+O[n])
    def put(r,n):st(r,state+O[n])
    def imm(n,v):a.li('t1',v);put('t1',n)
    def inc(n):get('t1',n);a.add('t1','t1',1);put('t1',n)
    def eq(r,v,fail):a.li('t2',v);a.b(5,r,'t2',fail)
    def save():
        a.add('sp','sp',-160)
        for n in range(1,32):
            if n!=29:a.sw(NAMES[n],16+4*(n-1),'sp')
        a.emit(R['t0']<<11|16,'mfhi t0');a.sw('t0',144,'sp')
        a.emit(R['t0']<<11|18,'mflo t0');a.sw('t0',148,'sp')
    def restore():
        a.load('t0',144,'sp');a.emit(R['t0']<<21|17,'mthi t0')
        a.load('t0',148,'sp');a.emit(R['t0']<<21|19,'mtlo t0')
        for n in range(1,32):
            if n!=29:a.load(NAMES[n],16+4*(n-1),'sp')
        a.add('sp','sp',160)
    def provenance(fail):
        for addr,value in PROVENANCE:ld('t1',addr);eq('t1',value,fail)
        ld('t1',INIT,1);eq('t1',1,fail)
        ld('t1',0x8012d54c,1);eq('t1',1,fail)
    def identity(fail):
        provenance(fail)
        ld('t1',CALLBACK);a.addr('t2','callback');a.b(5,'t1','t2',fail)
        for addr in (SOFTMASK,IMASK):
            ld('t1',addr);a.i(12,'t1','t1',64,'andi');a.b(4,'t1','zero',fail)
    def no_conflict(fail):
        provenance(fail)
        ld('t1',CALLBACK);a.b(5,'t1','zero',fail)
        for addr in (SOFTMASK,IMASK,ISTAT):
            ld('t1',addr);a.i(12,'t1','t1',64,'andi');a.b(5,'t1','zero',fail)
    def mode_check(reg,expected,fail):
        a.i(12,'t2',reg,1023,'andi');a.li('t3',expected);a.b(5,'t2','t3',fail)
    def bracket(name,count,need_target=False):
        # First mismatch exits immediately; do not touch COUNT or MODE again.
        a.label(name+'_m0');ld('t4',TIMER+4);mode_check('t4',RUN_MODE,'cb_config_lost')
        a.label(name+'_count');ld(count,TIMER)
        a.label(name+'_m1');ld('t5',TIMER+4);mode_check('t5',RUN_MODE,'cb_config_lost')
        a.rr(37,'t4','t4','t5','or');a.i(12,'t2','t4',0x1000,'andi')
        a.b(5,'t2','zero','cb_overflow')
        if need_target:
            a.i(12,'t2','t4',0x800,'andi');a.b(4,'t2','zero','cb_no_target')
        a.i(11,'t2',count,TARGET,'sltiu');a.b(5,'t2','zero','cb_early')
    def maximum(reg,n,prefix):
        get('t1',n);a.rr(43,'t2','t1',reg,'sltu');a.b(4,'t2','zero',prefix+'_max_done')
        put(reg,n);a.label(prefix+'_max_done')
    def histogram(reg,n,prefix):
        # 0..95,96..191,192..383,384..767,768..1535,1536..3071,
        # 3072..6143,6144+; bounded counters cannot wrap within service budget.
        for i,bound in enumerate((96,192,384,768,1536,3072,6144)):
            a.i(11,'t2',reg,bound,'sltiu');a.b(5,'t2','zero',prefix+'_bin'+str(i))
        a.li('t6',7);a.jump(prefix+'_bin_write')
        for i in range(7):a.label(prefix+'_bin'+str(i));a.li('t6',i);a.jump(prefix+'_bin_write')
        a.label(prefix+'_bin_write');a.shift(0,'t6','t6',2);a.li('t0',state+O[n])
        a.rr(33,'t0','t0','t6','addu');a.load('t1',0,'t0');a.add('t1','t1',1);a.sw('t1',0,'t0')

    a.label('start_wrapper')
    a.add('sp','sp',-24);a.sw('ra',16,'sp');a.call(0x800fa8b8)
    a.load('ra',16,'sp');a.add('sp','sp',24);save();a.call('arm');restore();a.jr('ra')
    for index,(name,h) in enumerate(hooks.items()):
        a.label(name);save()
        if name=='registrar_guard':eq('a0',6,name+'_skip')
        if name in ('config_guard','reset_guard'):
            a.i(12,'t1','a0',65535,'andi');eq('t1',2,name+'_skip')
        if name=='alternate_guard':a.b(5,'v0','zero',name+'_skip')
        get('t1','internal');a.b(5,'t1','zero',name+'_skip')
        get('t1','guard_bits');a.i(13,'t1','t1',1<<index,'ori');put('t1','guard_bits')
        a.call('stop_main_or_irq')
        a.label(name+'_skip');restore();w0,w1=h['words'];pc=h['pc']
        if w0>>26 in (4,5):
            off=w0&65535;off=off-65536 if off&32768 else off
            a.fix.append((len(a.rows),name+'_taken','branch'));a.emit(w0&0xffff0000,'relocated native branch');a.emit(w1,'native delay')
            a.jump(pc+8);a.label(name+'_taken');a.jump(pc+4+off*4)
        else:
            assert w0>>26 not in(1,2,3,6,7) and w1>>26 not in(1,2,3,4,5,6,7)
            a.emit(w0,'native displaced 0');a.emit(w1,'native displaced 1');a.jump(pc+8)

    a.label('arm');a.add('sp','sp',-32);a.sw('ra',24,'sp')
    a.call(enter);a.sw('v0',16,'sp');eq('v0',1,'arm_return')
    get('t1','attempted');a.b(5,'t1','zero','arm_leave');imm('attempted',1)
    for addr,value in fingerprints:ld('t1',addr);eq('t1',value,'arm_conflict')
    a.label('arm_initial_gate');no_conflict('arm_conflict')
    # Preserve complete foreign mask bits across the actual native registrar.
    ld('t1',SOFTMASK);a.i(12,'t1','t1',65535,'andi');a.sw('t1',20,'sp')
    ld('t1',IMASK);a.i(12,'t1','t1',65535,'andi');a.sw('t1',28,'sp')
    a.label('arm_recheck_gate');no_conflict('arm_conflict')
    imm('internal',1);a.li('gp',0x80145184);a.li('a0',6);a.addr('a1','callback');a.call(REGISTRAR);imm('internal',0)
    a.label('arm_registration_post');identity('arm_registration_fail')
    for addr,off in ((SOFTMASK,20),(IMASK,28)):
        ld('t1',addr);a.i(12,'t1','t1',65535,'andi');a.load('t2',off,'sp');a.i(13,'t2','t2',64,'ori');a.b(5,'t1','t2','arm_registration_fail')
    # First destructive MODE access follows successful native registration only.
    imm('configured',1);a.li('t1',PREP_MODE);st('t1',TIMER+4)
    a.li('t1',TARGET);st('t1',TIMER+8)
    ld('t1',TIMER+4);mode_check('t1',PREP_MODE,'arm_owned_config_lost')
    a.li('t1',-65);st('t1',ISTAT,2)
    imm('generation',1);imm('callback_generation',1);imm('active',1)
    a.li('t1',RUN_MODE);st('t1',TIMER+4);a.jump('arm_leave')
    a.label('arm_conflict');imm('fault',FAULT['ACQUIRE_CONFLICT']);a.jump('arm_leave')
    a.label('arm_registration_fail');imm('fault',FAULT['REGISTRATION']);imm('lost',1);a.jump('arm_leave')
    a.label('arm_owned_config_lost');imm('fault',FAULT['CONFIG_LOST']);imm('lost',1)
    a.label('arm_leave');a.call(EXIT)
    a.label('arm_return');a.load('ra',24,'sp');a.add('sp','sp',32);a.jr('ra')

    # Full callback envelope. The work endpoint includes own entry accounting;
    # it deliberately excludes any pitch leaf and cannot qualify future SPU work.
    a.label('callback');save()
    get('t1','active');a.b(4,'t1','zero','cb_return')
    get('t1','generation');get('t2','callback_generation');a.b(5,'t1','t2','cb_owner_lost')
    identity('cb_owner_lost')
    bracket('entry','s0',True);a.add('s1','s0',-TARGET)
    inc('services');put('s0','entry_count');maximum('s1','entry_max','entry');histogram('s1','entry_hist','eh')
    a.i(11,'t2','s1',97,'sltiu');a.b(5,'t2','zero','entry_stat_done');inc('entry_over96');a.label('entry_stat_done')
    a.label('prospective_scout_endpoint')
    identity('cb_owner_lost');bracket('endpoint','s2');a.add('s3','s2',-TARGET)
    put('s2','endpoint_count');maximum('s3','endpoint_max','endpoint');histogram('s3','endpoint_hist','ph')
    a.i(11,'t2','s3',97,'sltiu');a.b(5,'t2','zero','endpoint_stat_done');inc('endpoint_over96');a.label('endpoint_stat_done')
    a.i(11,'t2','s3',TARGET,'sltiu');a.b(4,'t2','zero','cb_delay')
    get('t1','services');a.li('t2',SERVICE_LIMIT);a.b(4,'t1','t2','cb_budget')
    identity('cb_owner_lost');bracket('end','s4');put('s4','end_count')
    a.rr(35,'s5','s4','s0','subu');maximum('s5','duration_max','duration')
    a.rr(35,'s5','s4','s2','subu');maximum('s5','post_max','post')
    a.label('rearm_prepare');identity('cb_owner_lost')
    a.li('t1',PREP_MODE);st('t1',TIMER+4)
    a.label('rearm_flags');ld('t4',TIMER+4);mode_check('t4',PREP_MODE,'cb_config_lost')
    # Overflow observed at ANY owned read remains terminal, never silently cleared.
    a.i(12,'t2','t4',0x1000,'andi');a.b(5,'t2','zero','cb_overflow_prepared')
    inc('rearms');a.label('rearm_start');a.li('t1',RUN_MODE);st('t1',TIMER+4)
    a.jump('cb_return')
    for name,reason in (('owner_lost','OWNER_LOST'),('config_lost','CONFIG_LOST')):
        a.label('cb_'+name);imm('lost',1);a.li('a0',FAULT[reason]);a.call('invalidate');a.jump('cb_return')
    for name,reason in (('overflow','OVERFLOW'),('early','EARLY'),('no_target','NO_TARGET'),('delay','HALF_PERIOD_DELAY'),('budget','BUDGET')):
        a.label('cb_'+name)
        if name=='overflow':inc('overflow_count')
        if name in ('early','no_target'):inc('early_count')
        a.li('a0',FAULT[reason]);a.call('invalidate');a.li('a0',RUN_MODE);a.call('quiesce_owned');a.jump('cb_return')
    a.label('cb_overflow_prepared');inc('overflow_count');a.li('a0',FAULT['OVERFLOW']);a.call('invalidate')
    a.li('a0',PREP_MODE);a.call('quiesce_owned')
    a.label('cb_return');restore();a.jr('ra')

    a.label('invalidate')
    get('t1','active');a.b(4,'t1','zero','invalidate_return')
    put('zero','active');imm('callback_generation',0);put('a0','fault');inc('stops');imm('cleanup_pending',1)
    a.label('invalidate_return');a.jr('ra')

    # a0 = positively expected own low10 MODE. No native calls. Unknown owner
    # or unknown MODE => RAM-only forever. MODE reads are destructive, not passive.
    a.label('quiesce_owned')
    get('t1','lost');a.b(5,'t1','zero','quiesce_return')
    identity('quiesce_lost')
    ld('t1',TIMER+4);a.i(12,'t1','t1',1023,'andi');a.b(5,'t1','a0','quiesce_lost')
    a.li('t1',PREP_MODE);st('t1',TIMER+4);a.li('t1',-65);st('t1',ISTAT,2)
    imm('configured',2);a.jr('ra')
    a.label('quiesce_lost');imm('lost',1)
    a.label('quiesce_return');a.jr('ra')

    a.label('stop_main_or_irq');a.add('sp','sp',-32);a.sw('ra',24,'sp')
    # Verified current helper avoids BIOS EnterCritical when already masked.
    # Do NOT call even that helper from IRQ: inspect current SR directly first.
    a.emit(16<<26|R['t1']<<16|12<<11,'mfc0 t1,SR');a.nop();a.i(12,'t1','t1',0x401,'andi')
    a.li('t2',0x401);a.b(5,'t1','t2','stop_already_masked')
    a.li('gp',0x80145184);a.call(enter);a.sw('v0',16,'sp')
    a.li('t1',1);a.b(5,'v0','t1','stop_failed_exclusion');a.jump('stop_excluded')
    a.label('stop_already_masked');a.sw('zero',16,'sp')
    a.label('stop_excluded');get('t1','attempted');a.b(4,'t1','zero','stop_leave')
    get('t1','lost');a.b(5,'t1','zero','stop_leave')
    get('t1','active');a.b(4,'t1','zero','stop_cleanup')
    a.li('a0',FAULT['NATIVE_GUARD']);a.call('invalidate');a.li('a0',RUN_MODE);a.call('quiesce_owned')
    a.label('stop_cleanup');get('t1','cleanup_pending');a.b(4,'t1','zero','stop_leave')
    get('t1','lost');a.b(5,'t1','zero','stop_leave')
    a.load('t1',16,'sp');a.b(4,'t1','zero','stop_leave')
    identity('stop_lost');ld('t1',TIMER+4);mode_check('t1',PREP_MODE,'stop_lost')
    imm('internal',1);a.li('gp',0x80145184);a.li('a0',6);a.li('a1',0);a.call(REGISTRAR);imm('internal',0)
    ld('t1',CALLBACK);a.b(5,'t1','zero','stop_lost')
    imm('cleanup_pending',0);imm('cleaned',1);a.jump('stop_leave')
    a.label('stop_lost');imm('lost',1)
    a.label('stop_leave');a.load('t1',16,'sp');a.li('t2',1);a.b(5,'t1','t2','stop_return');a.call(EXIT)
    a.jump('stop_return')
    a.label('stop_failed_exclusion');imm('lost',1);a.li('a0',FAULT['OWNER_LOST']);a.call('invalidate')
    a.label('stop_return');a.load('ra',24,'sp');a.add('sp','sp',32);a.jr('ra')
    blob=a.finish();assert base+len(blob)<=state,(len(blob),hex(state-base))
    return blob,a

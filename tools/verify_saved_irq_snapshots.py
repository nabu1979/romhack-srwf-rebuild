"""Read-only private decoded-save callback census. No sav/RAM serialized output.
Uses existing inspected RAM; not a live cadence or interrupt safety proof.
"""
import hashlib,json,struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def inspect(path):
 r=path.read_bytes()
 def u(a):return struct.unpack_from('<I',r,a&0x1fffff)[0]
 table=u(0x8012eb64)
 assert table==0x8012eb44
 assert u(table+20)==0x801032b0
 # Verify registering callback slot a0 writes table[a0] and dispatch iterates 8.
 for a,w in {0x801032b0:0x3c028013,0x801032b4:0x2442eb84,0x801032b8:0x00042080,0x801032bc:0x00822021,0x801032d0:0xac850000,0x80103284:0x0040f809,0x80103290:0x2a220008,0x80103298:0x26100004}.items():
  assert u(a)==w,(hex(a),hex(u(a)))
 return dict(ram_sha256=hashlib.sha256(r).hexdigest(),ram_bytes=len(r),sound_callback=hex(u(0x8012d544)),secondary_callback=hex(u(0x8012d548)),mode_flag=r[0x12d54c],nominal_tick_rate=u(0x801501f4),busy=u(0x801501ec),registration_table=hex(table),registration_function=hex(u(table+20)),irq_registration_function=hex(u(table+8)),callback_slots=[hex(u(0x8012eb84+4*i))for i in range(8)],dispatch_counter=u(0x8012eba4),native_irq_callbacks=[hex(u(0x8012dae0+4*i))for i in range(11)],hardware_register_pointers={hex(a):hex(u(a))for a in [0x8012eb6c,0x8012eb70,0x8012eba8]})
def main():
 out=dict(scope='Two previously decoded private save RAM snapshots, not new emulator execution; no media output',snapshots={k:inspect(ROOT/p)for k,p in [('title','private/title_state/ram.bin'),('battle_mazinger_koji_v004','private/battle_state_v004/ram.bin')]},facts=['Both snapshots retain native sound callback in eight-slot dispatcher index4; other seven slots empty.', 'Dispatcher 0x80103244 iterates nonzero entries using jalr at0x80103284; registrar0x801032b0 writes callback slot by index.', 'Initializer0x801031ec registers dispatcher using generic IRQ registrar with argument0 at0x80103224/28.'],limitations=['Snapshot names identify prior capture context, not proof of concurrent voice/SE active at exact instant.', 'Serialized I_STAT/I_MASK/timer/CP0 layout not inferred; no such fields reported.', 'No high-rate spare IRQ or safe owned-mask Flush split demonstrated.', 'No live callback period, reentrancy, worst-case cost, transition or battle-voice coverage established.'])
 (ROOT/'manifests/saved-irq-snapshots.json').write_text(json.dumps(out,indent=2)+'\n')
 print(json.dumps(out,indent=2))
if __name__=='__main__':main()

"""Bounded private SSF queue probe; publishes timing metrics only.
No installation, source/core modifications, or game/media upload. --run links
an authored harness against existing approved objects and renders one second
into private/. Without --run, analyze the existing private probe.
"""
import argparse
import collections
import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PIN = 'a28e0d7e14a3dc04a486ea26f30bc52edad3dc4d'
DRIVER_SHA = '59301df626b9d2ed95f6dfe2ea7a9241f3602338cda00012bda6b8b397a76da8'


def analyze(csv_path, metadata_path):
    meta = json.loads(metadata_path.read_text())
    if meta['sample_rate'] != 44100 or meta['frames'] != 44100:
        raise ValueError('one-second 44100Hz probe required')
    start = meta['preroll_frames']
    ram, waiting, consumed = {}, {}, []
    pending = current = None
    with csv_path.open() as f:
        for raw in csv.DictReader(f):
            r = {k: int(v) for k, v in raw.items()}
            a, v, t = r['address'], r['value'], r['sample']
            if t < start:
                continue
            if a == 0x8840:
                if pending is not None:
                    raise ValueError('producer changed before payload completed')
                pending = dict(slot=(v-1)&255, enqueue_counter_sample=t)
            elif 0x8a00 <= a < 0x8e00:
                ram[a] = v
                if pending and a == 0x8a00 + pending['slot']*4 + 3:
                    base = 0x8a00 + pending['slot']*4
                    payload = [ram[base+j] for j in range(4)]
                    slot = pending['slot']
                    if slot in waiting:
                        raise ValueError('unconsumed queue slot overwritten')
                    # Retain only classification, never publish event payload.
                    pending.update(note_on=payload[0] == 1 and payload[3] > 0,
                                   enqueue_complete_sample=t)
                    waiting[slot] = pending
                    pending = None
            elif a == 0x8842:
                slot = (v-1)&255
                if slot not in waiting:
                    raise ValueError('consumer without captured producer')
                current = waiting.pop(slot)
                current.update(consume_sample=t, keyon_candidates=[])
                consumed.append(current)
            elif a < 0x400 and a % 32 == 0 and v & 0x18 == 0x18:
                if current:
                    current['keyon_candidates'].append(t)
    notes = []
    for item in consumed:
        if not item['note_on']:
            continue
        candidates = item['keyon_candidates']
        if not candidates:
            raise ValueError('note-on without captured KYONEX/KYONB candidate')
        first = candidates[0]
        notes.append(dict(enqueue_complete_sample=item['enqueue_complete_sample'],
                          consumer_start_sample=item['consume_sample'],
                          first_keyon_candidate_sample=first,
                          queue_wait_samples=item['consume_sample']-item['enqueue_complete_sample'],
                          consumer_to_keyon_samples=first-item['consume_sample'],
                          enqueue_to_keyon_samples=first-item['enqueue_complete_sample'],
                          keyon_candidate_write_count=len(candidates)))
    if not consumed or not notes:
        raise ValueError('empty observation')
    waits = [x['consume_sample']-x['enqueue_complete_sample'] for x in consumed]
    return dict(scope='one-second isolated original-driver queue timing observation; not full-game or all-song bound',
                sample_rate=44100, preroll_frames=start, measured_frames=44100,
                consumed_events=len(consumed), note_on_events=len(notes),
                pending_complete_events=len(waiting), incomplete_producer=pending is not None,
                queue_wait_samples_min=min(waits), queue_wait_samples_max=max(waits),
                note_timing_metrics=notes,
                limits=['Candidate writes include the final slot0 commit; counts are not independent note counts.',
                        'Pairing uses CSV bus order and consumer boundaries; timestamps are sample-quantized.',
                        'Only startup one-second observation; no maximum-latency guarantee.',
                        'Source event issue time is not actual hardware KON time.',
                        'No raw CSV, event payload, RAM image, or audio is included in this manifest.'])


def run_probe(folder):
    root = ROOT/'private/toolchain/ssfplay-a28e0d7'
    src = root/'niekvlessert-ssfplay_tools-a28e0d7'
    verification = json.loads((root/'source-verification.json').read_text())
    if verification['commit'] != PIN or verification['verified_git_blobs'] != 139:
        raise ValueError('approved core revision')
    pinned = json.loads((ROOT/'tools/ssf_reference_source_manifest.json').read_text())
    for entry in pinned['blobs']:
        path = src/entry['path']
        data = os.readlink(path).encode() if entry['mode'] == '120000' else path.read_bytes()
        if hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest() != entry['sha']:
            raise ValueError('approved source changed: '+entry['path'])
    build = json.loads((root/'build-manifest.json').read_text())
    link = next(x for x in build['commands'] if '-o' in x and x[-1].endswith('/ssf2wav'))
    objects = [Path(x) for x in link if x.endswith('.o') and Path(x).stem.isdigit()]
    if not objects or any(not p.is_file() or not p.resolve().is_relative_to(root.resolve()) for p in objects):
        raise ValueError('existing approved build objects unavailable')
    folder.mkdir(exist_ok=True)
    subprocess.run(['c++','-std=c++17','-O2','-DSSFPLAY_STATIC=1',
                    '-I'+str(src/'include'),'-I'+str(src/'src'),
                    str(ROOT/'tools/ssf_queue_timing_harness.cpp')]+[str(p) for p in objects]+
                   ['-lz','-lm','-o',str(folder/'harness')],check=True)
    base = ROOT/'private/source_reference'
    subprocess.run([str(folder/'harness'),str(base/'mio31_initial_batches.ssf'),
                    str(base/'harness_probe_plan.bin'),str(folder/'probe.wav'),
                    str(folder/'probe.json'),'1',str(folder/'writes.csv')],check=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--run',action='store_true')
    args = parser.parse_args()
    driver = ROOT/'private/inputs/ss-f/files/SDDRVS.TSK'
    if hashlib.sha256(driver.read_bytes()).hexdigest() != DRIVER_SHA:
        raise ValueError('driver revision')
    folder = ROOT/'private/queue_timing_probe'
    if args.run:
        run_probe(folder)
    report = analyze(folder/'writes.csv',folder/'probe.json')
    report.update(driver_sha256=DRIVER_SHA, emulator_source_commit=PIN,
                  trace_sha256=hashlib.sha256((folder/'writes.csv').read_bytes()).hexdigest(),
                  evidence_kind='existing approved core with authored private host; original driver unchanged')
    (ROOT/'manifests/source-queue-timing.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:report[k] for k in ['consumed_events','note_on_events','queue_wait_samples_min','queue_wait_samples_max','note_timing_metrics']},indent=2))

if __name__ == '__main__':
    main()

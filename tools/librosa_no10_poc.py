#!/usr/bin/env python3
"""Bounded No.10 librosa PoC; no audio or game assets are emitted."""
import argparse
import csv
import hashlib
import importlib.util
import json
import math
import struct
from pathlib import Path

import librosa
import librosa.display
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from scipy.io import wavfile
from ss_control_analysis import microseconds

FS = 44100
HOP = 441
NFFT = 2048
DURATION = 10
ALIGNMENT_S = 37.14
COMPARE_SHA = '8d0a100fc3e66c1078267455247406cfabd428cefa09963f280b5fa6e8b1d94c'
INPUTS = {
    'ss-record5.wav': '0ba79e944278e99f49060d7b3eb58759a47ed80372df07b56409595b3c39cb6c',
    'ps-capture.wav': '73b9498acbaebeedf3422081ff5fa2a25c077fee99c5555cfe06311952845f8b',
    'ss-aac-control.wav': '22faeca75428bd117f814909bc8196edea4ebc7edcb30154543457f7711a5410',
}
ARCHIVE_SHA = '97730ba414106bc115bc431be096371562e403b5214b3334d44b2acd424b7131'
PLAN_SHA = '78d545545d9cee81983e3cb44352c632650c9955fb5906634b507a89985e1fd7'
INSTRUMENTS_SHA = '08574e99a336cfa1c47e5b19a0d407780dd9cbf5a7fe658909fbf303a4c8aaab'
DRY_SHA = '11fd5187d8bcd46e16f5cb6bdd52d875263d2527ff314dbc62a4b18f7d83eb76'
DRY_META_SHA = 'ebaa6c25dffec38f449b868c0e99315f1531668231edfb16012d4d622fbfbf9f'
CQT_SR = 22050
CQT_HOP = 220
CQT_FMIN = librosa.note_to_hz('C2')
CQT_BINS = 84
BANDS = ((0, 200), (200, 1000), (1000, 3000), (3000, 8000), (8000, 16000))


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1048576), b''):
            h.update(block)
    return h.hexdigest()


def read(path):
    rate, raw = wavfile.read(path)
    if rate != FS or raw.dtype != np.int16 or raw.ndim != 2 or raw.shape[1] != 2:
        raise ValueError('expected stereo 44.1 kHz signed 16-bit WAV')
    return raw.astype(np.float64).T / 32768


def power(audio):
    # Analyze channels separately and add powers; avoids anti-phase mono cancellation.
    return np.sum(np.abs(librosa.stft(audio, n_fft=NFFT, hop_length=HOP, center=True)) ** 2, axis=0)


def cqt_power(audio):
    # C2..B8 fits below the 22.05 kHz resampling Nyquist. Stereo powers stay separate.
    converted = librosa.resample(audio, orig_sr=FS, target_sr=CQT_SR, res_type='soxr_hq', axis=-1)
    return sum(np.abs(librosa.cqt(channel, sr=CQT_SR, hop_length=CQT_HOP, fmin=CQT_FMIN,
                                  n_bins=CQT_BINS, bins_per_octave=12)) ** 2 for channel in converted)


def safe_db(a, b):
    return float(10 * np.log10(max(float(a), 1e-30) / max(float(b), 1e-30)))


def shape_db(a, b, total_a, total_b):
    return safe_db(a, b) - safe_db(total_a, total_b)


def match_onsets(a, b, tolerance=.06):
    # Greedy chronological one-to-one matching within a predefined 60 ms tolerance.
    i = j = paired = 0
    errors, unmatched_a, unmatched_b = [], [], []
    while i < len(a) and j < len(b):
        delta = float(b[j] - a[i])
        if abs(delta) <= tolerance:
            paired += 1
            errors.append(delta)
            i += 1
            j += 1
        elif delta < -tolerance:
            unmatched_b.append(float(b[j]))
            j += 1
        else:
            unmatched_a.append(float(a[i]))
            i += 1
    unmatched_a.extend(float(x) for x in a[i:])
    unmatched_b.extend(float(x) for x in b[j:])
    return {'reference_count': len(a), 'candidate_count': len(b), 'paired_count': paired,
            'reference_unmatched': len(a) - paired, 'candidate_unmatched': len(b) - paired,
            'reference_unmatched_s': [round(x, 3) for x in unmatched_a],
            'candidate_unmatched_s': [round(x, 3) for x in unmatched_b],
            'median_signed_ms': round(float(np.median(errors)) * 1000, 2) if errors else None,
            'tolerance_ms': tolerance * 1000}


def onsets(p):
    log_s = librosa.power_to_db(p, ref=1.0, top_db=80)
    strength = librosa.onset.onset_strength(S=log_s, sr=FS, hop_length=HOP)
    frames = librosa.onset.onset_detect(onset_envelope=strength, sr=FS, hop_length=HOP,
                                       backtrack=False, units='frames')
    return librosa.frames_to_time(frames, sr=FS, hop_length=HOP)


def attenuation_control(audio, low, high, start, end):
    # STFT-domain amplitude attenuation in memory, followed by overlap-add. Input
    # and analysis signals are not time-warped or subjected to gain matching.
    d = librosa.stft(audio, n_fft=NFFT, hop_length=HOP, center=True)
    freq = librosa.fft_frequencies(sr=FS, n_fft=NFFT)
    times = librosa.frames_to_time(np.arange(d.shape[-1]), sr=FS, hop_length=HOP)
    frequency = (freq >= low) & (freq < high)
    frames = (times >= start) & (times < end)
    d[:, frequency, :] *= np.where(frames, 10 ** (-12 / 20), 1)[None, None, :]
    return librosa.istft(d, hop_length=HOP, length=audio.shape[-1], center=True)


def source_events(archive_path, plan_path, instruments_path):
    if (sha(archive_path) != ARCHIVE_SHA or sha(plan_path) != PLAN_SHA
            or sha(instruments_path) != INSTRUMENTS_SHA):
        raise ValueError('source archive/plan identity mismatch')
    raw = archive_path.read_bytes()
    _, seq_start, _, _ = struct.unpack_from('>4I', raw, 5 * 16)
    count, ptr = struct.unpack_from('>HI', raw, seq_start)
    if count != 1:
        raise ValueError('unexpected sequence count')
    base = seq_start + ptr
    ppqn, _, normal, _ = struct.unpack_from('>4H', raw, base)
    tempos = [dict(delta_ticks=ticks, microseconds_per_quarter=usec)
              for ticks, usec in struct.iter_unpack('>II', raw[base + 8:base + normal])]
    notes = json.loads(plan_path.read_text())['first']['notes']
    instruments = json.loads(instruments_path.read_text())['instruments']
    routing = {}
    for instrument in instruments:
        for region in instrument['regions']:
            if not region.get('valid'):
                continue
            key = (instrument['program'], region['sample_id'])
            value = (region['effect_send_byte'] >> 3, region['effect_send_byte'] & 7,
                     region['direct_level'])
            if key in routing and routing[key] != value:
                raise ValueError('ambiguous per-program/sample routing')
            routing[key] = value
    rows = []
    for note in notes:
        at = float(microseconds(note['tick'], tempos, ppqn)) / 1e6
        end = float(microseconds(note['tick'] + note['duration'], tempos, ppqn)) / 1e6
        if at < DURATION and end >= 0:
            bus, send, direct = routing[(note['program'], note['sample_id'])]
            rows.append({'onset_s_nominal': at, 'end_s_nominal': end, 'key': note['key'],
                         'channel': note['channel'], 'program': note['program'],
                         'sample_id': note['sample_id'], 'tick': note['tick'],
                         'source_effect_bus': bus, 'source_send_level': send,
                         'source_direct_level': direct})
    return rows


def window_rows(p_ref, p_ps, p_aac, p_dry, q_ref, q_ps, q_aac, q_dry, events):
    f = librosa.fft_frequencies(sr=FS, n_fft=NFFT)
    t = librosa.frames_to_time(np.arange(p_ref.shape[1]), sr=FS, hop_length=HOP)
    qt = librosa.frames_to_time(np.arange(q_ref.shape[1]), sr=CQT_SR, hop_length=CQT_HOP)
    totals = [float(x.sum()) for x in (p_ref, p_ps, p_aac, p_dry)]
    qtotals = [float(x.sum()) for x in (q_ref, q_ps, q_aac, q_dry)]
    rows = []
    for idx in range(20):
        a, b = idx / 2, (idx + 1) / 2
        use = (t >= a) & (t < b)
        quse = (qt >= a) & (qt < b)
        band = (f >= 8000) & (f < 16000)
        # CQT bin index = MIDI key minus 36; C5..B6 includes actual music notes,
        # not just 8–16 kHz harmonics. These are spectral bins, not isolated voices.
        high_notes = slice(72 - 36, 96 - 36)
        sr, sp, sa, sd = (float(x[band][:, use].sum()) for x in (p_ref, p_ps, p_aac, p_dry))
        qr, qp, qa, qd = (float(x[high_notes, :][:, quse].sum()) for x in (q_ref, q_ps, q_aac, q_dry))
        active = [e for e in events if e['onset_s_nominal'] < b and e['end_s_nominal'] >= a]
        high_active = [e for e in active if e['key'] >= 72]
        rows.append({'start_s': a, 'end_s': b, 'ps_capture_start_s': round(ALIGNMENT_S + a, 2),
                     'highband_raw_db': round(safe_db(sp, sr), 3),
                     'highband_global_shape_db': round(shape_db(sp, sr, totals[1], totals[0]), 3),
                     'aac_highband_global_shape_db': round(shape_db(sa, sr, totals[2], totals[0]), 3),
                     'ss_dry_highband_global_shape_db': round(shape_db(sd, sr, totals[3], totals[0]), 3),
                     'ps_vs_ss_dry_highband_global_shape_db': round(shape_db(sp, sd, totals[1], totals[3]), 3),
                     'cqt_c5_b6_raw_db': round(safe_db(qp, qr), 3),
                     'cqt_c5_b6_global_shape_db': round(shape_db(qp, qr, qtotals[1], qtotals[0]), 3),
                     'aac_cqt_c5_b6_global_shape_db': round(shape_db(qa, qr, qtotals[2], qtotals[0]), 3),
                     'ss_dry_cqt_c5_b6_global_shape_db': round(shape_db(qd, qr, qtotals[3], qtotals[0]), 3),
                     'ps_vs_ss_dry_cqt_c5_b6_global_shape_db': round(shape_db(qp, qd, qtotals[1], qtotals[3]), 3),
                     'nominal_active_layers': len(active), 'nominal_high_key_layers': len(high_active),
                     'nominal_high_keys': sorted({e['key'] for e in high_active}),
                     'nominal_high_channels': sorted({e['channel'] for e in high_active})})
    return rows


def figures(out, pref, pps, qa, qb, rows, events):
    common_ref = max(float(pref.max()), float(pps.max()))
    ref_db = librosa.power_to_db(pref, ref=common_ref, top_db=80)
    ps_db = librosa.power_to_db(pps, ref=common_ref, top_db=80)
    rawdiff = np.clip(10 * np.log10((pps + common_ref * 1e-8) / (pref + common_ref * 1e-8)), -24, 24)
    rawdiff[pref < common_ref * 1e-6] = np.nan
    fig, axes = plt.subplots(3, 1, figsize=(12, 9), constrained_layout=True)
    for ax, data, title in zip(axes, (ref_db, ps_db, rawdiff),
            ('SS isolated reference (dB, common reference)', 'PS F22 capture (dB, common reference)',
             'PS minus SS (dB, raw levels; faint SS bins masked)')):
        im = librosa.display.specshow(data, sr=FS, hop_length=HOP, x_axis='time', y_axis='linear',
                                      ax=ax, cmap='magma' if ax != axes[2] else 'coolwarm',
                                      vmin=-80 if ax != axes[2] else -24,
                                      vmax=0 if ax != axes[2] else 24)
        ax.set_ylim(0, 16000)
        ax.set_title(title)
        fig.colorbar(im, ax=ax, pad=.01, label='dB')
    fig.savefig(out / '01_stft_spectrograms.png', dpi=150)
    plt.close(fig)
    qmax = max(float(qa.max()), float(qb.max()))
    qdiff = 10 * np.log10((qb + qmax * 1e-8) / (qa + qmax * 1e-8))
    # The following shift is one constant over all times and pitches, not per-window gain fitting.
    qdiff -= safe_db(qb.sum(), qa.sum())
    qdiff = np.clip(qdiff, -24, 24)
    qdiff[qa < qmax * 1e-6] = np.nan
    fig, ax = plt.subplots(figsize=(12, 5.5), constrained_layout=True)
    im = librosa.display.specshow(qdiff, sr=CQT_SR, hop_length=CQT_HOP, x_axis='time',
                                  y_axis='cqt_note', fmin=CQT_FMIN, bins_per_octave=12,
                                  ax=ax, cmap='coolwarm', vmin=-24, vmax=24)
    # Mark nominal score onsets only; pitch columns can contain harmonics of other voices.
    for note in events:
        if note['key'] >= 72:
            ax.scatter(note['onset_s_nominal'], librosa.midi_to_hz(note['key']), s=5,
                       c='black', alpha=.35, linewidths=0)
    ax.set_title('CQT PS minus SS (one global energy ratio); black dots: nominal SS key >= C5')
    fig.colorbar(im, ax=ax, pad=.01, label='dB relative to global CQT energy')
    fig.savefig(out / '02_cqt_difference_and_score.png', dpi=150)
    plt.close(fig)
    x = [r['start_s'] + .25 for r in rows]
    fig, axes = plt.subplots(2, 1, figsize=(12, 7), sharex=True, constrained_layout=True)
    for ax, key, ctl, dry, title in ((axes[0], 'highband_global_shape_db', 'aac_highband_global_shape_db', 'ss_dry_highband_global_shape_db', '8–16 kHz spectral band'),
                                      (axes[1], 'cqt_c5_b6_global_shape_db', 'aac_cqt_c5_b6_global_shape_db', 'ss_dry_cqt_c5_b6_global_shape_db', 'CQT bins C5–B6')):
        ax.axhline(0, color='black', lw=.7)
        ax.plot(x, [r[key] for r in rows], marker='o', label='PS vs SS')
        ax.plot(x, [r[ctl] for r in rows], marker='.', label='SS AAC control vs SS')
        ax.plot(x, [r[dry] for r in rows], marker='.', label='SS effect-return-muted vs SS')
        ax.set_title(title + ': difference after one global energy ratio')
        ax.set_ylabel('dB')
        ax.grid(alpha=.25)
        ax.legend()
    axes[-1].set_xlabel('seconds from aligned SS reference start')
    fig.savefig(out / '03_local_band_and_pitch.png', dpi=150)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workspace', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    root, out = args.workspace.resolve(strict=True), args.out.resolve()
    if out.exists() or not out.is_relative_to(root) or 'private' not in out.parts:
        parser.error('output must be a fresh directory inside the private workspace')
    private = root / 'srwf-recovery/private'
    folder = private / 'no10-reference'
    for name, expected in INPUTS.items():
        if sha(folder / name) != expected:
            raise ValueError('audio identity mismatch: ' + name)
    dry_path, dry_meta = folder / 'ss-record5-dry.wav', folder / 'dry-harness.json'
    if sha(dry_path) != DRY_SHA or sha(dry_meta) != DRY_META_SHA:
        raise ValueError('isolated SS effect-return control identity mismatch')
    if json.loads(dry_meta.read_text())['mute_violation_observations'] != 0:
        raise ValueError('isolated SS effect-return mute monitoring failed')
    compare_path = private / 'effect-diagnostic/compare_audio.py'
    if sha(compare_path) != COMPARE_SHA:
        raise ValueError('existing alignment protocol identity mismatch')
    spec = importlib.util.spec_from_file_location('previous_compare', compare_path)
    previous = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(previous)
    reference = read(folder / 'ss-record5.wav')[:, :DURATION * FS]
    capture = read(folder / 'ps-capture.wav')
    aac = read(folder / 'ss-aac-control.wav')[:, :DURATION * FS]
    dry = read(dry_path)[:, :DURATION * FS]
    alignment = previous.compare(reference.T, capture[:, 30 * FS:].T)
    if abs((30 + alignment['capture_start_seconds']) - ALIGNMENT_S) > 1e-9:
        raise ValueError('legacy shift-only alignment has changed')
    candidate = capture[:, round(ALIGNMENT_S * FS):round((ALIGNMENT_S + DURATION) * FS)]
    if reference.shape != candidate.shape or reference.shape != aac.shape or reference.shape != dry.shape:
        raise ValueError('short aligned input')
    archive = private / 'ss-recovered/inputs/ss-f/files/BGM.BIN'
    plan = private / 'reconstruction-v5/canonical-candidate-v3/cache/record-5/shared-plans.json'
    instruments = plan.with_name('instruments.json')
    events = source_events(archive, plan, instruments)
    p_ref, p_ps, p_aac, p_dry = map(power, (reference, candidate, aac, dry))
    q_ref, q_ps, q_aac, q_dry = map(cqt_power, (reference, candidate, aac, dry))
    rows = window_rows(p_ref, p_ps, p_aac, p_dry, q_ref, q_ps, q_aac, q_dry, events)
    qtime = librosa.frames_to_time(np.arange(q_ref.shape[1]), sr=CQT_SR, hop_length=CQT_HOP)
    qrange = (qtime >= 6) & (qtime < 8)
    source_bins = q_ref[:, qrange].sum(axis=1)
    bin_floor = float(source_bins[36:72].max()) * .01
    pitch_bin_rows = []
    for index in range(36, 72):  # C5..B7, spectral bins, not transcribed notes.
        if source_bins[index] < bin_floor:
            continue
        ps_bin = q_ps[index, qrange].sum()
        aac_bin = q_aac[index, qrange].sum()
        pitch_bin_rows.append({'cqt_center_note': librosa.midi_to_note(index + 36),
                               'cqt_center_midi': index + 36,
                               'ps_raw_db': round(safe_db(ps_bin, source_bins[index]), 3),
                               'ps_global_shape_db': round(shape_db(ps_bin, source_bins[index],
                                                                    q_ps.sum(), q_ref.sum()), 3),
                               'aac_global_shape_db': round(shape_db(aac_bin, source_bins[index],
                                                                     q_aac.sum(), q_ref.sum()), 3)})
    pitch_bin_rows.sort(key=lambda row: row['ps_global_shape_db'])
    control = attenuation_control(reference, 8000, 16000, 3, 4)
    pc = power(control)
    f = librosa.fft_frequencies(sr=FS, n_fft=NFFT)
    t = librosa.frames_to_time(np.arange(p_ref.shape[1]), sr=FS, hop_length=HOP)
    band = (f >= 8000) & (f < 16000)
    control_rows = []
    for i in range(20):
        frames = (t >= i / 2) & (t < (i + 1) / 2)
        control_rows.append(round(safe_db(pc[band][:, frames].sum(), p_ref[band][:, frames].sum()), 3))
    # Predeclared threshold for this synthetic -12 dB, 1 s intervention.
    positive = [i for i, value in enumerate(control_rows) if value <= -8]
    # Sensitivity only: retain the published 37.14 s global alignment for all
    # conclusions, but report how the selected window changes if that one
    # constant alignment were off by up to 60 ms. No audio is shifted or warped.
    alignment_sensitivity = []
    source_frames = (t >= 6) & (t < 6.5)
    for milliseconds in (-60, -40, -20, 0, 20, 40, 60):
        shifted = (t >= 6 + milliseconds / 1000) & (t < 6.5 + milliseconds / 1000)
        value = shape_db(p_ps[band][:, shifted].sum(), p_ref[band][:, source_frames].sum(),
                         p_ps.sum(), p_ref.sum())
        alignment_sensitivity.append({'global_offset_delta_ms': milliseconds,
                                      'highband_6_to_6_5_global_shape_db': round(value, 3)})
    pitch_control = attenuation_control(reference, 2000, 4000, 6, 7)
    q_control = cqt_power(pitch_control)
    qcontrol_rows = []
    # C7..B7, whose centers are approximately 2.09–3.95 kHz. CQT filters
    # straddle the intervention boundary, so the response need not be -12 dB.
    for i in range(20):
        frames = (qtime >= i / 2) & (qtime < (i + 1) / 2)
        qcontrol_rows.append(round(safe_db(q_control[60:72, frames].sum(), q_ref[60:72, frames].sum()), 3))
    pitch_positive = [i for i, value in enumerate(qcontrol_rows) if value <= -5]
    onset_ref, onset_ps, onset_aac = map(onsets, (p_ref, p_ps, p_aac))
    ps_onset_match = match_onsets(onset_ref, onset_ps)
    out.mkdir(parents=True)
    with (out / 'no10_windows.csv').open('w', newline='') as fcsv:
        writer = csv.DictWriter(fcsv, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    figures(out, p_ref, p_ps, q_ref, q_ps, rows, events)
    worst = sorted(rows, key=lambda r: r['highband_global_shape_db'])[:6]
    result = {
        'status': 'LIBROSA_POC_FINITE_MIXED_AUDIO_NOT_VOICE_ISOLATION',
        'library_versions': {'librosa': librosa.__version__, 'numpy': np.__version__, 'matplotlib': matplotlib.__version__},
        'input_sha256': INPUTS, 'archive_sha256': ARCHIVE_SHA, 'plan_sha256': PLAN_SHA,
        'instruments_sha256': INSTRUMENTS_SHA,
        'isolated_ss_dry_control_sha256': DRY_SHA, 'dry_metadata_sha256': DRY_META_SHA,
        'time_alignment': {'reference_seconds': [0, DURATION], 'capture_seconds': [ALIGNMENT_S, ALIGNMENT_S + DURATION],
                           'method': 'existing shift-only envelope/chroma protocol, recomputed and asserted',
                           'previous': alignment, 'time_stretch': False, 'local_gain_correction': False},
        'normalization': {'method': 'one fixed ratio of total STFT or total CQT energy per recording over all 10 seconds',
                          'applied_to_audio': False, 'window_duration_s': .5},
        'onset_matching': {'ss_vs_ps': ps_onset_match,
                           'ss_vs_aac_control': match_onsets(onset_ref, onset_aac)},
        'nominal_score_events_near_unmatched_ss_onsets': [
            {'detected_ss_onset_s': onset,
             'nearby_nominal_onsets': [
                 {**event, 'onset_s_nominal': round(event['onset_s_nominal'], 4),
                  'end_s_nominal': round(event['end_s_nominal'], 4)}
                 for event in events if abs(event['onset_s_nominal'] - onset) <= .1]}
            for onset in ps_onset_match['reference_unmatched_s']],
        'synthetic_high_band_control': {'intervention_seconds': [3, 4], 'attenuation_db': -12,
                                       'band_hz': [8000, 16000], 'threshold_db': -8,
                                       'observed_window_db': control_rows,
                                       'flagged_window_indices': positive,
                                       'expected_window_indices': [6, 7],
                                       'detected_both_expected_windows': all(i in positive for i in (6, 7)),
                                       'false_positive_windows': [i for i in positive if i not in (6, 7)]},
        'synthetic_cqt_control': {'intervention_seconds': [6, 7], 'attenuation_db': -12,
                                  'band_hz': [2000, 4000], 'evaluated_bins': 'C7..B7',
                                  'threshold_db': -5, 'observed_window_db': qcontrol_rows,
                                  'flagged_window_indices': pitch_positive,
                                  'expected_window_indices': [12, 13],
                                  'detected_both_expected_windows': all(i in pitch_positive for i in (12, 13)),
                                  'false_positive_windows': [i for i in pitch_positive if i not in (12, 13)]},
        'alignment_sensitivity_6_to_6_5': alignment_sensitivity,
        'nominal_score_events_in_6_to_8_s_high_keys': [
            {**event, 'onset_s_nominal': round(event['onset_s_nominal'], 4),
             'end_s_nominal': round(event['end_s_nominal'], 4)}
            for event in events if event['key'] >= 72 and event['onset_s_nominal'] < 8
            and event['end_s_nominal'] >= 6],
        'cqt_bins_6_to_8_s_sorted_by_deficit': pitch_bin_rows,
        'worst_highband_shape_windows': worst,
        'windows': rows,
        'limits': ['SS reference is isolated source-driver emulation, not a full Saturn game or hardware recording.',
                   'The PS recording contains AAC; local SS AAC control is similar bitrate, not identical encoder history.',
                   'The separate SS dry control mutes all 16 effect returns in an isolated driver harness, not individual source notes.',
                   'Global normalization is a single analysis ratio; raw differences remain in the CSV.',
                   'CQT pitch bins and onset detections are mixed spectral evidence, not individual note or voice identification.',
                   'Source score events use nominal tempo arithmetic; exact driver timing and PS voice execution are not proven.',
                   'Different mixing, DSP, envelope and harmonic content can produce apparent pitch-bin differences.',
                   'Artificial attenuation verifies localization for that intervention only, not sensitivity to arbitrary missing notes.']}
    (out / 'no10_librosa_report.json').write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps({'status': result['status'], 'alignment': result['time_alignment']['capture_seconds'],
                      'onset_matching': result['onset_matching'], 'synthetic_control': result['synthetic_high_band_control'],
                      'worst_highband_shape_windows': worst}, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()

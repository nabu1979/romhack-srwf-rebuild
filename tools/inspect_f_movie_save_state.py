#!/usr/bin/env python3
"""Authenticate MOVIE_SAVE01 code/hooks and extract movie/card receipts."""
import argparse, hashlib, json, struct
from pathlib import Path
from inspect_f_skip_state import read_state
from inspect_f_skip_media_state import inspect_media


def inspect_movie_save(raw, core, media, music):
    result = inspect_media(raw, core, media, music)
    _, ram = read_state(raw)
    def words(address, fmt):
        return struct.unpack_from(fmt, ram, address - 0x80000000)
    result['state_sha256'] = hashlib.sha256(raw).hexdigest()
    card = media['card_silence']['symbols']['f_card_silence']
    result['card_silence'] = dict(zip(
        'save_calls directory_calls pauses resumes errors discarded_ticks lease generation'.split(),
        words(card, '<8I')))
    result['queue'] = list(words(0x8057f150, '<3I'))
    result['player_paused'] = ram[0x57d415]
    # Fixed ABI verified by the pinned builder; do not reuse on other cores.
    result['movie'] = dict(zip(
        'calls active id start_frame end_frame posted_before taken_before posted_after taken_after discarded video_frame empty_polls result pause_result resume_result'.split(),
        words(0x805cce00, '<12I3i')))
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('state', 'core', 'media-build', 'music-build'):
        p.add_argument('--' + name, type=Path, required=True)
    a = p.parse_args()
    media = json.loads(a.media_build.read_text())
    if media['schema'] != 'srwf-movie-save-silence-media-v1':
        raise ValueError('MOVIE_SAVE01 media required')
    print(json.dumps(inspect_movie_save(a.state.read_bytes(), a.core.read_bytes(),
                                      media, json.loads(a.music_build.read_text())), indent=2))

if __name__ == '__main__':
    main()

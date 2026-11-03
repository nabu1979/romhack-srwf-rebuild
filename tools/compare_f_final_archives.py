#!/usr/bin/env python3
"""Compare private F and Final PS archives by complete entry and SEQ hashes.

Exact SEQ matches support shared score data, not identical game cue semantics.
No original game bytes are emitted.
"""
import argparse, hashlib, json
from pathlib import Path
from ps1_analysis_archive import audit


def compare(f_path, final_path):
    def rows(path, paired):
        data = path.read_bytes()
        report = audit(path, paired)
        for row in report['entries']:
            if not row.get('empty'):
                start = row['start'] + 8
                row['seq_sha256'] = hashlib.sha256(data[start:start + row['seq_size']]).hexdigest()
        return report
    f, final = rows(f_path, True), rows(final_path, False)
    matches = []
    for row in final['entries']:
        if row.get('empty'):
            continue
        matches.append({'final_archive_index': row['index'],
                        'entry_sha256': row['sha256'], 'seq_sha256': row['seq_sha256'],
                        'identical_f_entries': [x['index'] for x in f['entries'] if x.get('sha256') == row['sha256']],
                        'identical_f_sequences': [x['index'] for x in f['entries'] if x.get('seq_sha256') == row['seq_sha256']]})
    return {'f_sha256': f['file_sha256'], 'final_sha256': final['file_sha256'],
            'final_nonempty_count': len(matches), 'matches': matches,
            'limits': ['No song names inferred.', 'No runtime hooks or playback verified.']}

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--f', type=Path, required=True)
    p.add_argument('--final', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    a.out.write_text(json.dumps(compare(a.f, a.final), indent=2) + '\n')

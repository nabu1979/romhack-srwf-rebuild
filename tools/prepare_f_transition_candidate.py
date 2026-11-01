#!/usr/bin/env python3
"""Replace the idle component in the identified pre-map-transition state only."""
import argparse,json
from pathlib import Path
from prepare_f_portrait_candidate import prepare
STATE_SHA='98906e9f69612d1f1c9bda8c17456f119ae63f3a355338c70f81e2650ba3ceba'
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('state','from-package','to-package','music-build','out'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();print(json.dumps(prepare(a.state,a.from_package,a.to_package,a.music_build,a.out,STATE_SHA),indent=2))
if __name__=='__main__':main()

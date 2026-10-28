#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
gcc -std=c99 -Wall -Wextra -Werror -fPIC -shared -Idriver -Iprivate/owned_commit_model private/owned_commit_model/owned_commit.c private/owned_commit_model/probe.c driver/srwf_voice_lease.c driver/srwf_voice_shadow.c driver/srwf_owned_voice.c driver/srwf_release_tail.c -o private/owned_commit_model/probe.so
python3 private/owned_commit_model/test_commit.py

#!/usr/bin/env python3
"""Read REDESIGN01_TRIAL01 snapshots using its exact, pinned core/build layout.

Same CPU/player/generic-bank/native-queue fields as the F42 inspector. No state
resume, mutation, media acceptance or inference of permanent non-progress.
"""
import inspect_f42_wait as reader
reader.CORE_SHA = '5351d5b6646c05b20c073f209ca13333836ec4fb7250e4f543c824f953cd859d'
reader.BUILD_SHA = '3ad8a258b6a5fa323e1ca50b834535ac4eb921c821c932454e6bc39bd493dd64'
if __name__ == '__main__':
    reader.main()

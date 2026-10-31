#!/usr/bin/env python3
"""Read REDESIGN02_TRIAL01 snapshots using its pinned core/build layout."""
import inspect_f42_wait as reader
reader.CORE_SHA = '7084ea243b804d1049a12f0f7172e748c5e7ba8167630d68f16566941492501f'
reader.BUILD_SHA = 'b0b179eea870cf4ad41882ad74b993b282ef3c6a249811fcf3c25a4db2016c44'
if __name__ == '__main__':
    reader.main()

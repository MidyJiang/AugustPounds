"""One-time recovery of all available timestamped quotes from legacy overlap branches."""
import argparse
import json
import math
import os
from pathlib import Path

import pandas as pd
from verify_history import KEY, PRICE, load, verify

def merge(paths, destination):
    paths = [Path(p) for p in paths]
    destination = Path(destination)
    frames = [load(p) for p in paths]
    combined = pd.concat(frames, ignore_index=True, sort=False)
    combined[PRICE] = pd.to_numeric(combined[PRICE], errors='raise')
    if not combined[PRICE].map(math.isfinite).all():
        raise ValueError('Non-finite legacy quote')
    spread = combined.groupby(KEY)[PRICE].agg(['min', 'max'])
    conflict = (spread['max'] - spread['min']).abs() > (1e-9 + 1e-12 * spread['max'].abs())
    if conflict.any():
        raise ValueError('Conflicting prices for the same bank timestamp: ' + str(spread.index[conflict][:10].tolist()))
    # Newest source supplied last; use its non-null fields first.
    merged = combined.iloc[::-1].groupby(KEY, sort=True, as_index=False).first()
    tmp = destination.with_name(destination.name + '.migration.tmp')
    merged.to_csv(tmp, index=False, encoding='utf16')
    for p in paths:
        verify(p, tmp)
    report = {'input_rows': [len(f) for f in frames],
              'input_unique_timestamps': [f[KEY].nunique() for f in frames],
              'merged_unique_timestamps': len(merged),
              'recovered_vs_last': len(merged)-frames[-1][KEY].nunique()}
    print('LEGACY MERGE VERIFIED:', json.dumps(report), flush=True)
    os.replace(tmp, destination)

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('destination')
    parser.add_argument('sources', nargs='+')
    args = parser.parse_args()
    merge(args.sources, args.destination)

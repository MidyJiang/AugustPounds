"""Verify inherited production history before publishing the next artifact."""
import argparse
import json
import math
import pandas as pd

KEY, PRICE = '发布日期', '现汇卖出价'

def load(path):
    frame = pd.read_csv(path, encoding='utf16')
    if frame.empty or not {KEY, PRICE}.issubset(frame.columns):
        raise ValueError('Missing history or required columns: ' + str(path))
    frame[KEY] = pd.to_datetime(frame[KEY], errors='raise', format='mixed')
    if frame[KEY].isna().any():
        raise ValueError('Missing timestamps: ' + str(path))
    return frame

def verify(old_path, new_path):
    old = load(old_path).drop_duplicates(KEY).set_index(KEY)
    new = load(new_path)
    if new[KEY].duplicated().any():
        raise ValueError('Duplicate final timestamps')
    new = new.set_index(KEY)
    if not set(old.columns).issubset(new.columns):
        raise ValueError('Historical columns lost')
    if not old.index.isin(new.index).all():
        raise ValueError('Historical timestamps lost')
    for ts, value in old[PRICE].items():
        if not math.isclose(float(value), float(new.at[ts, PRICE]), rel_tol=1e-12, abs_tol=1e-9):
            raise ValueError('Historical selling price changed: ' + str(ts))
    result = {'history_before': len(old), 'history_after': len(new), 'history_added': len(new)-len(old)}
    print('HISTORY VERIFIED:', json.dumps(result), flush=True)
    print('HISTORY TAIL(10):\n' + new[[PRICE]].sort_index().tail(10).to_string(), flush=True)
    return result

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('old')
    parser.add_argument('new')
    args = parser.parse_args()
    verify(args.old, args.new)

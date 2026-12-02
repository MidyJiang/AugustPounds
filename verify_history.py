"""Verify production history and, optionally, a smoke-test observation ledger."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import pandas as pd

KEY, PRICE = '发布日期', '现汇卖出价'
AUDIT = ['observation_id', 'run_id', 'observed_at_utc', 'bank_timestamp', 'price']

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

def audit_load(path):
    frame = pd.read_csv(path, dtype=str, keep_default_na=False)
    if list(frame.columns) != AUDIT:
        raise ValueError('Unexpected observation ledger schema')
    if frame['observation_id'].duplicated().any():
        raise ValueError('Duplicate observation ID')
    return frame

def verify_audit(old_path, new_path, run_id):
    old, new = audit_load(old_path), audit_load(new_path)
    if not new.iloc[:len(old)].reset_index(drop=True).equals(old.reset_index(drop=True)):
        raise ValueError('Predecessor observations lost or altered')
    added = new.iloc[len(old):]
    if len(added) < 2 or not added['run_id'].eq(str(run_id)).all():
        raise ValueError('Fewer than two live observations from this run, or wrong run ID')
    for field in ['observed_at_utc', 'bank_timestamp']:
        if pd.to_datetime(new[field], errors='raise', utc=True, format='mixed').isna().any():
            raise ValueError('Missing observation timestamp')
    if not pd.to_numeric(new['price'], errors='raise').map(math.isfinite).all():
        raise ValueError('Non-finite observed price')
    result = {'observations_before': len(old), 'observations_added': len(added), 'observations_after': len(new),
              'prior_ledger_sha256': hashlib.sha256(Path(old_path).read_bytes()).hexdigest(),
              'ledger_sha256': hashlib.sha256(Path(new_path).read_bytes()).hexdigest()}
    print('OBSERVATIONS VERIFIED:', json.dumps(result), flush=True)
    print('OBSERVATION TAIL(10):\n' + new.tail(10).to_string(index=False), flush=True)
    return result

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('old')
    parser.add_argument('new')
    parser.add_argument('--old-audit')
    parser.add_argument('--new-audit')
    parser.add_argument('--run-id')
    parser.add_argument('--report')
    args = parser.parse_args()
    result = verify(args.old, args.new)
    if args.old_audit:
        result.update(verify_audit(args.old_audit, args.new_audit, args.run_id))
    if args.report:
        Path(args.report).write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')

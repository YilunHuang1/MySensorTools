"""Compare ISP JSON objects, including individual array elements."""
import argparse
from collections import Counter
import json
from pathlib import Path


def load_json(filepath):
    with Path(filepath).open(encoding='utf-8-sig') as stream:
        return json.load(stream)


def differences(old, new, path=''):
    if isinstance(old, dict) and isinstance(new, dict):
        for key in old:
            child = f'{path}.{key}' if path else key
            if key not in new:
                yield 'REMOVED', child, old[key], None
            else:
                yield from differences(old[key], new[key], child)
        for key in new:
            if key not in old:
                yield 'ADDED', f'{path}.{key}' if path else key, None, new[key]
    elif isinstance(old, list) and isinstance(new, list):
        for index, (left, right) in enumerate(zip(old, new)):
            yield from differences(left, right, f'{path}[{index}]')
        for index in range(len(new), len(old)):
            yield 'REMOVED', f'{path}[{index}]', old[index], None
        for index in range(len(old), len(new)):
            yield 'ADDED', f'{path}[{index}]', None, new[index]
    elif old != new or isinstance(old, bool) != isinstance(new, bool):
        # JSON booleans and numeric switches have different types even when True == 1.
        yield 'MODIFIED', path, old, new


def compare_dicts(d1, d2, path='', *, limit=None, summary=False):
    if not isinstance(d1, dict) or not isinstance(d2, dict):
        raise ValueError('Both JSON roots must be objects')
    counts = Counter()
    lines = []
    for index, (kind, key, old, new) in enumerate(differences(d1, d2, path)):
        counts[kind] += 1
        if summary or (limit is not None and index >= limit):
            continue
        lines.append(f'{kind}: {key}')
        if kind != 'ADDED':
            lines.append(f'  OLD: {json.dumps(old, ensure_ascii=False)}')
        if kind != 'REMOVED':
            lines.append(f'  NEW: {json.dumps(new, ensure_ascii=False)}')
    if counts and (limit is not None or summary):
        lines.append('Total ' + ', '.join(f'{key}={counts[key]}' for key in ('MODIFIED', 'ADDED', 'REMOVED')))
    return lines


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('before', type=Path)
    parser.add_argument('after', type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--limit', type=int, help='Show the first N changes and counts for the full files')
    mode.add_argument('--summary', action='store_true', help='Only count changes')
    args = parser.parse_args()
    if args.limit is not None and args.limit < 0:
        parser.error('--limit must be nonnegative')
    try:
        lines = compare_dicts(load_json(args.before), load_json(args.after),
                              limit=args.limit, summary=args.summary)
    except (OSError, ValueError) as error:
        parser.exit(1, f'error: {error}\n')
    print(f'Comparison: {args.before.name} -> {args.after.name}')
    print('\n'.join(lines) if lines else 'No differences found.')


if __name__ == '__main__':
    main()

import argparse
from .engine import search, export


def main():
    p = argparse.ArgumentParser(description='Search local document content')
    p.add_argument('path'); p.add_argument('query')
    p.add_argument('--mode', choices=['exact','normalized','flexible','fuzzy'], default='flexible')
    p.add_argument('--threshold', type=float, default=.85)
    p.add_argument('--output', help='New CSV or JSON report path')
    a = p.parse_args()
    try:
        r = search(a.path,a.query,a.mode,a.threshold)
        if a.output: export(r,a.output)
    except (ValueError,OSError) as exc: p.exit(2,f'{exc}\n')
    for h in r.hits: print(f'{h.path} | {h.location} | {h.context}')
    for i in r.issues: print(f'WARNING: {i.path}: {i.message}')
    print(f'{len(r.hits)} matches; {r.files_attempted}/{r.files_found} files attempted; {len(r.issues)} warnings; truncated={r.truncated}')
    return 1 if r.issues or r.truncated or r.cancelled else 0

if __name__ == "__main__":
    raise SystemExit(main())

"""Check the index and local references of a directory of module notes."""
import argparse
from pathlib import Path
import sys

import yaml

from validate_note import body, relative_links


def validate_notebook(overview):
    overview = overview.resolve()
    if not overview.is_file():
        raise FileNotFoundError(overview)
    modules = sorted(path for path in overview.parent.glob('*.md')
                     if path != overview and path.is_file())
    issues = []
    if not modules:
        issues.append(f'{overview}: No module notes in the same directory')
    indexed = set()
    for note in [overview, *modules]:
        lines = note.read_text(encoding='utf-8-sig').splitlines()
        if not lines or lines[0] != '---' or '---' not in lines[1:]:
            issues.append(f'{note}:1: Missing YAML frontmatter')
            continue
        end = lines.index('---', 1)
        try:
            meta = yaml.safe_load('\n'.join(lines[1:end]))
            rows = list(body([''] * (end + 1) + lines[end + 1:]))
        except (ValueError, yaml.YAMLError) as exc:
            issues.append(f'{note}: {exc}')
            continue
        if not isinstance(meta, dict):
            issues.append(f'{note}:2: Invalid YAML mapping')
            continue
        sources = meta.get('source')
        if not isinstance(sources, list) or not sources:
            issues.append(f'{note}:2: Missing sources')
        else:
            for source in sources:
                if not isinstance(source, dict):
                    issues.append(f'{note}:2: Invalid source entry')
                elif 'path' in source:
                    path = source['path']
                    if not isinstance(path, str) or not path.strip() or not (note.parent / path).exists():
                        issues.append(f'{note}:2: Invalid or missing source path {path!r}')
        for number, line in rows:
            for raw, path in relative_links(line):
                target = note.parent / path
                if not target.exists():
                    issues.append(f'{note}:{number}: Missing link {raw}')
                elif note == overview:
                    indexed.add(target.resolve())
    for module in modules:
        if module.resolve() not in indexed:
            issues.append(f'{overview}: Missing index link to {module.name}')
    return issues


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('overview', type=Path)
    try:
        issues = validate_notebook(parser.parse_args().overview)
    except (OSError, ValueError) as exc:
        print(exc, file=sys.stderr)
        sys.exit(2)
    for issue in issues:
        print(issue)
    sys.exit(int(bool(issues)))

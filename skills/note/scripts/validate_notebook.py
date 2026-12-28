"""Check the index and local references of a directory of module notes."""
import argparse
from pathlib import Path
import sys

import yaml

from validate_note import body, relative_links


def read_note(note, issues):
    lines = note.read_text(encoding='utf-8-sig').splitlines()
    if not lines or lines[0] != '---' or '---' not in lines[1:]:
        issues.append(f'{note}:1: Missing YAML frontmatter')
        return None
    end = lines.index('---', 1)
    try:
        meta = yaml.safe_load('\n'.join(lines[1:end]))
        rows = list(body([''] * (end + 1) + lines[end + 1:]))
    except (ValueError, yaml.YAMLError) as exc:
        issues.append(f'{note}: {exc}')
        return None
    if not isinstance(meta, dict):
        issues.append(f'{note}:2: Invalid YAML mapping')
        return None
    return meta, rows


def validate_notebook(overview):
    overview = overview.resolve()
    if not overview.is_file():
        raise FileNotFoundError(overview)
    issues = []
    overview_data = read_note(overview, issues)
    if overview_data is None:
        return issues
    overview_meta, _ = overview_data
    version = overview_meta.get('template_version')
    nested = overview_meta.get('template') == 'repo-overview' and type(version) is int and version >= 3
    root = overview.parent
    candidates = root.rglob('*.md') if nested else root.glob('*.md')
    modules = sorted(path for path in candidates if path != overview and path.is_file())
    if not modules:
        scope = 'under the notebook directory' if nested else 'in the same directory'
        issues.append(f'{overview}: No module notes {scope}')
    index_links = {}
    for note in [overview, *modules]:
        note_data = overview_data if note == overview else read_note(note, issues)
        if note_data is None:
            continue
        meta, rows = note_data
        is_index = note == overview or (nested and meta.get('template') == 'repo-overview')
        links = set()
        if is_index:
            index_links[note.resolve()] = links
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
                elif is_index:
                    links.add(target.resolve())

    indexed = {overview}
    pending = [overview]
    while pending:
        children = index_links.get(pending.pop(), set()) - indexed
        indexed.update(children)
        pending.extend(child for child in children if child in index_links)
    for module in modules:
        if module.resolve() not in indexed:
            issues.append(f'{overview}: Missing index link to {module.relative_to(root).as_posix()}')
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

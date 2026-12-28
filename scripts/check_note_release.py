"""Compare the note skill files with the recorded release."""
import argparse
import hashlib
from pathlib import Path
import re
import sys

import yaml


ROOT = Path(__file__).resolve().parents[1]
VERSION = re.compile(r'(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)')
TEXT_SUFFIXES = {'.json', '.md', '.mmd', '.ps1', '.py', '.sh', '.svg', '.toml', '.txt', '.yaml', '.yml'}


def skill_digest(skill):
    digest = hashlib.sha256()
    for path in sorted(skill.rglob('*'), key=lambda path: path.relative_to(skill).as_posix()):
        relative = path.relative_to(skill)
        if not path.is_file() or path.suffix in ('.pyc', '.pyo'):
            continue
        if {'__pycache__', '.venv', '.pytest_cache'}.intersection(relative.parts):
            continue
        content = path.read_bytes()
        if path.suffix in TEXT_SUFFIXES:
            content = content.replace(b'\r\n', b'\n')
        digest.update(relative.as_posix().encode('utf-8') + b'\0')
        digest.update(hashlib.sha256(content).digest())
    return digest.hexdigest()


def check_release(root):
    skill = root / 'skills' / 'note'
    frontmatter = re.match(r'^---\n(.*?)\n---(?:\n|$)',
                           (skill / 'SKILL.md').read_text(encoding='utf-8-sig'), re.S)
    if not frontmatter:
        raise ValueError('Missing SKILL.md frontmatter')
    fields = yaml.safe_load(frontmatter[1])
    metadata = fields.get('metadata') if isinstance(fields, dict) else None
    version = metadata.get('version') if isinstance(metadata, dict) else None
    if not isinstance(version, str) or not VERSION.fullmatch(version):
        raise ValueError('Set SKILL.md metadata.version to a quoted MAJOR.MINOR.PATCH')

    readme = (root / 'README.md').read_text(encoding='utf-8-sig')
    readme_versions = re.findall(r'^`note` 当前版本为 `([^`]+)`。$', readme, re.M)
    if readme_versions != [version]:
        raise ValueError(f'README.md must display note version {version}')

    releases = root / 'changelog' / 'note'
    records = {}
    for record in sorted(releases.glob('*.x.md')):
        major = record.name.removesuffix('.x.md')
        contents = record.read_text(encoding='utf-8-sig')
        if not re.fullmatch(r'0|[1-9][0-9]*', major) or contents.splitlines()[:1] != [f'# note {major}.x']:
            raise ValueError(f'{record.name}: invalid major-version file or heading')
        sections = re.split(r'^## (.+)$', contents, flags=re.M)
        for release, body in zip(sections[1::2], sections[2::2]):
            if not VERSION.fullmatch(release) or release.split('.')[0] != major:
                raise ValueError(f'{record.name}: invalid version section {release}')
            if release in records:
                raise ValueError(f'{record.name}: duplicate release section {release}')
            records[release] = body
    if version not in records:
        raise ValueError(f'Missing release section {version} in changelog/note')
    if version != max(records, key=lambda value: tuple(map(int, value.split('.')))):
        raise ValueError('SKILL.md metadata.version is older than the latest release record')

    recorded = re.findall(r'^- 技能文件 SHA-256 `([a-f0-9]{64})`$', records[version], re.M)
    if recorded != [skill_digest(skill)]:
        raise ValueError('Skill files differ from the release record. Update the version and record; see changelog/README.md.')
    return version


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--digest', action='store_true', help='Print the digest for a new record')
    args = parser.parse_args()
    try:
        if args.digest:
            print(skill_digest(ROOT / 'skills' / 'note'))
        else:
            print(f'note {check_release(ROOT)}: release record matches skill files')
    except (OSError, ValueError, yaml.YAMLError) as exc:
        print(exc, file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())

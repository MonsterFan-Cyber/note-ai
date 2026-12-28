"""Read-only Markdown note structure and relative link validator."""
import argparse
import datetime
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit


PAPER_INFO_HEADING = '## 论文信息'
PAPER_INFO_FIELDS = ('作者', '作者单位', '论文链接')
SOURCE_LINE_FIELDS = {'line', 'lines', 'lineno', 'line_number', 'line_start', 'line_end',
                      'start_line', 'end_line'}
SOURCE_FILE = (r'\.(?:py|pyi|js|jsx|mjs|cjs|ts|tsx|c|h|cc|cpp|hpp|cu|cuh|rs|go|java|kt|'
               r'cs|swift|rb|php|sh|ps1|lua|jl|json|yaml|yml|toml|vue|svelte)')
LINE_RANGE = r'\d+(?:\s*[-–—~～至]\s*\d+)?'
SOURCE_LINE_REFERENCE = re.compile(
    rf'{SOURCE_FILE}(?:#(?:L\d+(?:-L?\d+)?|lines?[-=]\d+)|:\d+)(?![\w-])'
    rf'|{SOURCE_FILE}`?[ \t]*[（(]?[ \t]*第[ \t]*{LINE_RANGE}[ \t]*行'
    rf'|(?:源代码|源码|源文件)(?:的)?[ \t]*(?:第[ \t]*{LINE_RANGE}[ \t]*行|行号[：: \t]*\d+)',
    re.IGNORECASE,
)


def body(lines, *, include_mermaid=False):
    fence = None
    mermaid = False
    for i, line in enumerate(lines, 1):
        if fence:
            if re.fullmatch(r' {0,3}'+fence[0]+'{'+str(len(fence))+r',}\s*', line):
                fence = None
            elif include_mermaid and mermaid:
                yield i, line
            continue
        match = re.match(r' {0,3}([~]{3,}|[\x60]{3,})', line)
        if match:
            fence = match[1]
            mermaid = line[match.end():].strip() == 'mermaid'
        else:
            yield i, line
    if fence:
        raise ValueError('Unclosed code fence')


def headings(rows):
    return [(i, s.strip()) for i,s in rows if re.match(r'^ {0,3}#{1,6}\s', s)]


def ai_src_execution_headings(note_headings, fail):
    """Check the variable chapter 3 headings and reduce them to the template skeleton."""
    fixed = []
    next_section = None
    for number, heading in note_headings:
        if heading.startswith(('# ', '## ')):
            next_section = None
        if heading == '### 3.1 执行路径概览':
            next_section = 2
        elif next_section is not None and heading.startswith('### '):
            section = re.fullmatch(r'### 3\.(\d+) (.+)', heading)
            if not section or section[1] != str(next_section):
                fail(number, f'Expected a level-three heading numbered 3.{next_section}')
            if section and section[2] == '分支与状态生命周期':
                fixed.append((number, '### 3.3 分支与状态生命周期'))
                next_section = None
                continue
            if next_section == 2:
                fixed.append((number, '### 3.2 关键计算与张量形状'))
            next_section += 1
            continue
        fixed.append((number, heading))
    return fixed


def relative_links(line):
    line = re.sub(r'\x60[^\x60]*\x60', '', line)
    for raw in re.findall(r'\]\(([^)]+)\)', line):
        link = urlsplit(raw.strip('<>'))
        if not link.scheme and not link.netloc and link.path:
            yield raw, Path(unquote(link.path))


def paper_info_issues(rows, note_headings):
    for index, (start, heading) in enumerate(note_headings):
        if heading == PAPER_INFO_HEADING:
            break
    else:
        return  # The heading check already reports a missing section.

    stop = note_headings[index + 1][0] if index + 1 < len(note_headings) else float('inf')
    fields = {}
    for number, line in rows:
        if not start < number < stop:
            continue
        match = re.match(r'^ {0,3}-\s+\*\*([^*]+)\*\*\s*(.*)$', line)
        if not match or match[1] not in PAPER_INFO_FIELDS:
            continue
        field, value = match[1], match[2].strip()
        if field in fields:
            yield number, f'Duplicate paper information field {field}'
        else:
            fields[field] = (number, value)

    for field in PAPER_INFO_FIELDS:
        number, value = fields.get(field, (start, ''))
        if not value:
            yield number, f'Missing paper information field {field}'
            continue
        if value.startswith('材料不足'):
            if not value.removeprefix('材料不足').strip(' ：:()（）'):
                yield number, f'Explain why {field} is unavailable'
        elif field == '论文链接' and not re.search(r'\[[^\]]+\]\(\s*[^)\s][^)]*\)', value):
            yield number, 'Expected a Markdown link for 论文链接'


def validate(a):
    import yaml
    lines = a.note.read_text(encoding='utf-8-sig').splitlines()
    errors = []
    def fail(n, why):
        errors.append(f'{a.note}:{n}: {why}')
    if not lines or lines[0] != '---' or '---' not in lines[1:]:
        return [f'{a.note}:1: Missing YAML frontmatter']
    end = lines.index('---', 1)
    try:
        meta = yaml.safe_load('\n'.join(lines[1:end]))
    except yaml.YAMLError as e:
        return [f'{a.note}:2: {e}']
    if not isinstance(meta, dict):
        return [f'{a.note}:1: Invalid YAML mapping']
    is_overview = a.template.stem == 'repo-overview'
    if is_overview:
        form = 'src'
        if meta.get('domain') not in ('ai', 'algo'):
            fail(2, 'Expected domain=ai or algo')
    else:
        domain, form = a.template.stem.split('-')
        if meta.get('domain') != domain:
            fail(2, f'Expected domain={domain}')
    template = a.template.read_text(encoding='utf-8-sig')
    version = int(re.search(r'template_version: (\d+)', template)[1])
    supplied_version = meta.get('template_version')
    if type(supplied_version) is not int or not 1 <= supplied_version <= version:
        fail(2, f'Expected template_version={version}')
        return errors
    legacy_paper = form == 'paper' and supplied_version == 1
    for key, value in dict(template=a.template.stem, form=form).items():
        if meta.get(key) != value:
            fail(2, f'Expected {key}={value}')
    for key in ('created','updated'):
        try:
            datetime.date.fromisoformat(str(meta.get(key)))
        except ValueError:
            fail(2, f'Invalid date: {key}')
    sources = meta.get('source')
    if not isinstance(sources, list) or not sources or not all(
        isinstance(s, dict) and any(s.get(k) for k in ('url','path','doi')) for s in sources):
        fail(2, 'Invalid source list')
    else:
        for source in sources:
            if SOURCE_LINE_FIELDS.intersection(source) or any(
                isinstance(source.get(key), str) and SOURCE_LINE_REFERENCE.search(source[key])
                for key in ('path', 'url', 'symbol')
            ):
                fail(2, 'Replace source line numbers with a file path and symbol')
    if bool(a.outline) != bool(meta.get('custom_outline')):
        fail(2, 'custom_outline and --outline must agree')
    if a.background and (form != 'src' or is_overview):
        fail(2, 'Paper background requires a module source template')
    if not meta.get('title'):
        fail(2, 'Missing title')
    outline = a.outline.read_text(encoding='utf-8-sig') if a.outline else template
    default_ai_src = not a.outline and a.template.stem == 'ai-src'
    if default_ai_src and supplied_version <= 3 and version >= 4:
        archive = a.template.parent / 'history' / 'ai-src-v3.md'
        outline = archive.read_text(encoding='utf-8-sig')
    default_ai_paper = not a.outline and a.template.stem == 'ai-paper'
    if default_ai_paper and supplied_version < version and supplied_version <= 4:
        archived_version = max(supplied_version, 3)
        archive = a.template.parent / 'history' / f'ai-paper-v{archived_version}.md'
        outline = archive.read_text(encoding='utf-8-sig')
    expected = ['# '+str(meta.get('title'))]
    for _, heading in headings(body(outline.splitlines())):
        if heading.startswith('# '):
            continue
        if heading == '## 0. 论文背景' and not (a.background or a.outline):
            continue
        if heading == PAPER_INFO_HEADING and legacy_paper and not a.outline:
            continue
        expected.append(heading)
    try:
        content = ['']*(end+1)+lines[end+1:]
        rows = list(body(content))
    except ValueError as e:
        fail(len(lines), str(e))
        return errors
    got = headings(rows)
    if default_ai_src and supplied_version >= 7:
        got = ai_src_execution_headings(got, fail)
    elif default_ai_src and supplied_version >= 4:
        fixed = []
        in_calculations = False
        for number, heading in got:
            if heading.startswith(('# ', '## ', '### ')):
                in_calculations = heading == '### 3.2 关键计算与张量形状'
            if not (in_calculations and heading.startswith('#### ')):
                fixed.append((number, heading))
        got = fixed
    if default_ai_paper and supplied_version == 4:
        got = [(number, heading) for number, heading in got if not heading.startswith('#### ')]
    if default_ai_paper and supplied_version >= 5:
        fixed = []
        in_core = False
        module_count = 0
        for number, heading in got:
            if heading.startswith('## '):
                in_core = heading == '## 4. 核心机制与推导'
            if in_core and heading.startswith('### '):
                module_count += 1
                continue
            if not heading.startswith('#### '):
                fixed.append((number, heading))
        if not module_count:
            fail(len(lines)+1, '第 4 章至少需要一个三级标题')
        got = fixed
    for j in range(max(len(got), len(expected))):
        n, actual = got[j] if j < len(got) else (len(lines)+1, '<missing>')
        target = expected[j] if j < len(expected) else '<unexpected>'
        if actual != target:
            fail(n, f'Expected {target}, got {actual}')
    if form == 'paper' and version >= 2 and not (legacy_paper or a.outline):
        for number, issue in paper_info_issues(rows, got):
            fail(number, issue)
    if default_ai_paper and supplied_version >= 6:
        for (start, heading), (stop, _) in zip(got, got[1:]):
            if heading not in ('### 1.1 任务与输入输出', '### 1.2 已有技术与假设'):
                continue
            section = [(number, line.strip()) for number, line in rows
                       if start < number < stop]
            for index, (_, line) in enumerate(section[1:-1], 1):
                if re.fullmatch(r'\|(?:\s*:?-{3,}:?\s*\|)+', line):
                    header = section[index - 1][1]
                    if header.startswith('|') and section[index + 1][1].startswith('|'):
                        break
            else:
                fail(start, f'Expected a populated Markdown table under {heading}')
                continue
            if heading.startswith('### 1.2'):
                if not header.endswith('| 代表文献 |'):
                    fail(start, 'Expected 代表文献 as the last table column')
                for number, line in section[index + 1:]:
                    if not line.startswith('|'):
                        break
                    reference = line.rstrip('|').rsplit('|', 1)[-1].strip()
                    missing_reason = reference.startswith('材料不足') and reference.removeprefix(
                        '材料不足').strip(' ：:()（）')
                    if not missing_reason and not (
                        re.search(r'\b\d{4}\b', reference)
                        and re.search(r'\[[^\]\d][^\]]*\]\([^)]+\)', reference)
                    ):
                        fail(number, 'Expected a year and linked paper title, or a reason the source is unavailable')
    for number, line in body(content, include_mermaid=True):
        if SOURCE_LINE_REFERENCE.search(line):
            fail(number, 'Replace source line numbers with a file path and symbol')
    for i, s in rows:
        s = re.sub(r'\x60[^\x60]*\x60', '', s)
        if re.search(r'\{\{.+?\}\}|<!--|^\s*(TODO|TBD)\b', s):
            fail(i, 'Unresolved placeholder or template comment')
        for raw, path in relative_links(s):
            if not (a.note.parent / path).exists():
                fail(i, 'Missing link '+raw)
    return errors


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('note', type=Path)
    p.add_argument('--template', required=True, type=Path)
    p.add_argument('--outline', type=Path)
    p.add_argument('--with-paper-background', dest='background', action='store_true')
    try:
        issues = validate(p.parse_args())
    except Exception as exc:
        print(exc, file=sys.stderr)
        sys.exit(2)
    for issue in issues:
        print(issue)
    sys.exit(int(bool(issues)))

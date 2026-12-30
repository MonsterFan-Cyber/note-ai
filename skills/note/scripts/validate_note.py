"""Read-only Markdown note structure, links and optional formula validation."""
import argparse
import datetime
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit

from model_tools.mermaid_renderer import PALETTE
from note_math import check_formulas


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


def body(lines, *, include_mermaid=False, diagrams=None):
    fence = None
    mermaid = False
    for i, line in enumerate(lines, 1):
        if fence:
            if re.fullmatch(r' {0,3}'+fence[0]+'{'+str(len(fence))+r',}\s*', line):
                fence = None
            elif mermaid and diagrams is not None:
                diagrams[start].append(line)
            elif include_mermaid and mermaid:
                yield i, line
            continue
        match = re.match(r' {0,3}([~]{3,}|[\x60]{3,})', line)
        if match:
            fence = match[1]
            mermaid = line[match.end():].strip() == 'mermaid'
            if mermaid and diagrams is not None:
                start = i
                diagrams[start] = []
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


# (parent heading, minimum children, allow grandchildren). Other headings stay fixed.
PAPER_CORE = '## 4. 核心机制与推导'
DETAIL_SECTIONS = {
    'ai-paper': [(PAPER_CORE, 1, True)],
    'algo-paper': [(PAPER_CORE, 1, True)],
    'accel-paper': [(PAPER_CORE, 1, True)],
    'sys-paper': [('## 4. 核心机制与策略', 1, False)],
    'ai-src': [('### 3.5 其他成员函数', 0, False), ('### 4.3 关键子步骤', 1, False)],
    'algo-src': [('### 5.2 关键子步骤', 1, False)],
    'accel-src': [('### 4.2 关键子步骤', 1, False)],
    'sys-src': [('### 4.2 关键子步骤', 1, False)],
}


def fixed_headings(stem, note_headings, fail):
    """Match only the fixed skeleton, counting named children inside each section."""
    sections = {h: (minimum, nested) for h, minimum, nested in DETAIL_SECTIONS[stem]}
    fixed = []
    i = 0
    while i < len(note_headings):
        start, parent = note_headings[i]
        fixed.append((start, parent))
        i += 1
        if parent not in sections:
            continue
        minimum, nested = sections[parent]
        level = parent.index(' ') + 1
        count = 0
        while i < len(note_headings):
            heading = note_headings[i][1]
            if heading.startswith('#' * level + ' '):
                count += 1
            elif not (nested and count and heading.startswith('#' * (level + 1) + ' ')):
                break
            i += 1
        if count < minimum:
            fail(start, f'{parent} 至少需要一个{"三级" if level == 3 else "四级"}标题')
    return fixed


def normalize_color(value):
    value = value.strip().upper()
    if re.fullmatch(r'#[0-9A-F]{3}', value):
        return '#' + ''.join(char * 2 for char in value[1:])
    return value


def valid_source_path(note, path):
    return isinstance(path, str) and bool(path.strip()) and (note.parent / path).exists()


def check_source_diagrams(rows, headings, diagrams, version, fail):
    palette = {normalize_color(fill): normalize_color(stroke) for fill, stroke in PALETTE.values()}
    if version == 8:
        chart_headings = ('### 2.1 子模块与依赖', '### 3.1 执行路径概览')
        shape_heading = chart_headings[-1]
    else:
        chart_headings = ('### 2.1 模块依赖关系', '### 2.2 前向计算图')
        shape_heading = '### 2.3 数据流维度变化总览'
    required_charts = set()
    for (start, heading), (stop, _) in zip(headings, headings[1:]):
        if heading not in chart_headings and heading != shape_heading:
            continue
        section = [line.strip() for i, line in rows if start < i < stop]
        tables = [line for line in section if line.startswith('|')]
        if heading in chart_headings:
            charts = [i for i in diagrams if start < i < stop]
            required_charts.update(charts)
            if not charts and not (len(tables) >= 3 and any('绘图限制' in line for line in section)):
                fail(start, '缺少 Mermaid 图或绘图限制及替代表')
        if heading == shape_heading:
            shape_header = r'\|\s*阶段\s*\|\s*形状变化\s*\|\s*说明\s*\|'
            if version == 8:
                has_shapes = len(tables) >= 3 and any(re.fullmatch(shape_header, line) for line in tables)
            else:
                has_shapes = any(
                    re.fullmatch(shape_header, header)
                    and re.fullmatch(r'\|(?:\s*:?-{3,}:?\s*\|){3}', separator)
                    and re.fullmatch(r'\|(?:\s*[^|\s][^|]*\|){3}', row)
                    for header, separator, row in zip(section, section[1:], section[2:])
                )
            if not has_shapes:
                fail(start, '缺少维度变化表')
    for number, lines in diagrams.items():
        chart = '\n'.join(lines)
        if not re.search(r'(?m)^\s*(flowchart|graph)\s', chart):
            if number in required_charts:
                fail(number, '需要 Mermaid 流程图')
            continue
        styles = {}
        for name, rule in re.findall(r'classDef\s+([\w-]+)[ \t]+([^;\n]+)', chart):
            colors = {key.strip().lower(): normalize_color(value)
                      for part in rule.split(',') if ':' in part
                      for key, value in [part.split(':', 1)]}
            fill = colors.get('fill')
            if (fill in palette and palette[fill] == colors.get('stroke')
                    and colors.get('color') == '#FFFFFF'):
                styles[name] = fill
        nodes = re.findall(r'[\w-]+(?:\["[^"]*"\]|\{"[^"]*"\}|\("[^"]*"\))(?:[:]{3}([\w-]+))?', chart)
        if not nodes or any(name not in styles for name in nodes) or len(set(styles.values())) > 5:
            fail(number, '检查 Mermaid 节点配色、classDef 和 ::: 类别绑定')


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
        if meta.get('domain') not in ('ai', 'algo', 'accel', 'sys'):
            fail(2, 'Expected domain=ai, algo, accel or sys')
    else:
        domain, form = a.template.stem.split('-')
        if meta.get('domain') != domain:
            fail(2, f'Expected domain={domain}')
    template = a.template.read_text(encoding='utf-8-sig')
    version = int(re.search(r'template_version: (\d+)', template)[1])
    supplied_version = meta.get('template_version')
    stem = a.template.stem
    # These two paper templates debuted with the v2 paper information block.
    minimum = 2 if stem in ('accel-paper', 'sys-paper') else 1
    if type(supplied_version) is not int or not minimum <= supplied_version <= version:
        fail(2, f'Expected template_version={version}')
        return errors
    default_ai_src = not a.outline and a.template.stem == 'ai-src'
    default_ai_paper = not a.outline and a.template.stem == 'ai-paper'
    needs_retired_outline = (
        default_ai_src and (supplied_version <= 3 < version or supplied_version <= 8 < version)
        or default_ai_paper and supplied_version <= 4 and supplied_version < version
        or not a.outline and stem == 'algo-src' and supplied_version < min(4, version)
        or not a.outline and stem == 'algo-paper' and supplied_version < min(5, version)
    )
    if needs_retired_outline:
        fail(2, f'No bundled outline for {a.template.stem} template_version={supplied_version}. '
                f'Current template_version={version}. '
                'Use the original template or an approved custom outline.')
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
            if 'path' in source and not valid_source_path(a.note, source['path']):
                fail(2, f"Invalid or missing source path {source['path']!r}")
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
    previous_comparison = {
        'accel-src': (3, '### 7.4 与论文或相邻模块对照'),
        'sys-src': (2, '### 7.4 与论文或相邻组件对照'),
    }
    split_version, combined = previous_comparison.get(stem, (0, None))
    use_combined = not a.outline and supplied_version < split_version <= version
    expected = ['# '+str(meta.get('title'))]
    for _, heading in headings(body(outline.splitlines())):
        if heading.startswith('# '):
            continue
        if heading == '## 0. 论文背景' and not (a.background or a.outline):
            continue
        if heading == PAPER_INFO_HEADING and legacy_paper and not a.outline:
            continue
        # Older source templates used a single 7.4 for both comparisons.
        if use_combined:
            if heading == '### 7.4 与论文的对照':
                heading = combined
            elif heading.startswith('### 7.5 '):
                continue
        expected.append(heading)
    try:
        content = ['']*(end+1)+lines[end+1:]
        diagrams = {}
        rows = list(body(content, diagrams=diagrams))
    except ValueError as e:
        fail(len(lines), str(e))
        return errors
    got = headings(rows)
    if default_ai_src and supplied_version >= 8:
        check_source_diagrams(rows, got, diagrams, supplied_version, fail)
    if (not a.outline and stem in DETAIL_SECTIONS
            and supplied_version >= {'ai-src': 9, 'ai-paper': 5}.get(stem, 1)):
        got = fixed_headings(stem, got, fail)
    elif default_ai_src and supplied_version >= 7:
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
                        and re.search(r'\[(?!\s*\d+\s*\])[^\]]+\]\([^)]+\)', reference)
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
    if getattr(a, 'math', False):
        check_formulas(rows, fail)
    return errors


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('note', type=Path)
    p.add_argument('--template', required=True, type=Path)
    p.add_argument('--outline', type=Path)
    p.add_argument('--with-paper-background', dest='background', action='store_true')
    p.add_argument('--math', action='store_true', help='Check formulas with local Node.js and KaTeX')
    try:
        issues = validate(p.parse_args())
    except Exception as exc:
        print(exc, file=sys.stderr)
        sys.exit(2)
    for issue in issues:
        print(issue)
    sys.exit(int(bool(issues)))

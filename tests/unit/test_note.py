"""python -B -m unittest discover -s tests/unit -v"""
from pathlib import Path
from argparse import Namespace
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
NOTE = ROOT / 'skills/note'
sys.path.insert(0, str(NOTE / 'scripts'))
from validate_note import body, validate
from validate_notebook import validate_notebook
from model_tools import source_parser, config_reader, mermaid_renderer
from note_math import extract_formulas


class NoteTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix='note tests ')
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)
        (self.path / "test.py").touch()

    def sample(self, template, background=False, overview_domain='ai', version=None):
        if template.stem == 'repo-overview':
            domain, form = overview_domain, 'src'
        else:
            domain, form = template.stem.split('-')
        raw = template.read_text(encoding='utf8')
        if version is None:
            version = int(re.search(r'template_version: (\d+)', raw)[1])
        if template.stem == 'ai-paper' and version >= 5:
            raw = raw.replace('## 5.', '### 4.1 示例模块\n\n## 5.', 1)
        if template.stem == 'algo-paper' and version >= 4:
            raw = raw.replace('## 5.', '### 4.1 示例机制\n\n## 5.', 1)
        if template.stem == 'algo-src' and version >= 3:
            raw = raw.replace('### 5.3', '#### 示例操作\n\n### 5.3', 1)
        if template.stem in ('accel-paper', 'sys-paper'):
            raw = raw.replace('## 5.', '### 4.1 示例机制\n\n## 5.', 1)
        if template.stem in ('accel-src', 'sys-src'):
            raw = raw.replace('### 4.3', '#### 示例操作\n\n### 4.3', 1)
            if version < (3 if domain == 'accel' else 2):
                previous = '模块' if domain == 'accel' else '组件'
                raw = re.sub(r'### 7\.4 .*?(?=## 8\.)',
                             f'### 7.4 与论文或相邻{previous}对照\n\n', raw, flags=re.S)
        if template.stem == 'ai-src' and version >= 9:
            raw = raw.replace('### 4.4', '#### 示例操作\n\n### 4.4', 1)
        head = f"""---
title: Sample
template: {template.stem}
template_version: {version}
domain: {domain}
form: {form}
source: [{{path: test.py}}]
created: 2026-12-28
updated: 2026-12-28
---
"""
        raw = raw.replace('{{title}}', 'Sample')
        raw = re.sub('<!--.*?-->', 'Example.', raw).split('# ',1)[1]
        if template.stem == 'ai-paper' and version >= 6:
            raw = raw.replace('### 1.1 任务与输入输出', '### 1.1 任务与输入输出\n\n'
                              '| 项目 | 含义 |\n| --- | --- |\n| 输入 | 词元 |')
            raw = raw.replace('### 1.2 已有技术与假设', '### 1.2 已有技术与假设\n\n'
                              '| 已有技术 | 作用机制 | 代表文献 |\n| --- | --- | --- |\n'
                              '| RNN | 递推 | Example（1997），[Paper](https://example.com/rnn) |')
        if form == 'paper' and version == 1:
            raw = re.sub(r'^## 论文信息\n.*?(?=^## )', '', raw, flags=re.S | re.M)
        elif form == 'paper':
            raw = (raw.replace('{{authors}}', 'Example Author')
                   .replace('{{affiliations}}', 'Example University')
                   .replace('{{paper_link}}', '[论文原文](https://example.com/paper)'))
        if template.stem == 'ai-src' and version >= 9:
            diagram = ('\n\n```mermaid\nflowchart TD\n'
                       'classDef data fill:#5F6877,stroke:#3F4854,color:#fff\n'
                       'X["Input"]:::data --> Y["Output"]:::data\n```\n')
            for heading in ('### 2.1 模块依赖关系', '### 2.2 前向计算图'):
                raw = raw.replace(heading, heading + diagram)
            shape_heading = '### 2.3 数据流维度变化总览'
            raw = raw.replace(shape_heading, shape_heading
                              + '\n\n| 阶段 | 形状变化 | 说明 |\n| --- | --- | --- |\n'
                              '| 输出 | 同输入 | 示例 |\n')
        if not background:
            raw = re.sub('## 0[.] .*?## 1', '## 1', raw, flags=re.S)
        path = self.path/'sample.md'
        path.write_text(head+'# '+raw, encoding='utf8')
        return Namespace(note=path, template=template, background=background, outline=None)

    def test_embedded_drawing(self):
        # A confirmed asset scope with a non-ASCII slug. The helper must never edit the note.
        a = self.sample(NOTE/'outlines/algo-src.md')
        initial = a.note.read_bytes()
        dest = self.path / 'assets/src/矩阵乘法'
        cmd = [sys.executable, '-B', '-X', 'utf8', str(NOTE.parent/'note-draw/scripts/draw.py'),
               'la02', '--out', str(dest), '--prefix', 'fig-2-', '--formats', 'svg',
               '--relative-to', str(a.note), '--proof', str(self.path / '.cache')]
        result = subprocess.run(cmd, check=True, capture_output=True, encoding='utf8')
        self.assertEqual(initial, a.note.read_bytes())
        self.assertEqual(len(result.stdout.splitlines()), 2)
        self.assertEqual(len(list(dest.glob('*.svg'))), 2)
        self.assertEqual(len(list((self.path/'.cache').glob('*.png'))), 2)
        with a.note.open('a', encoding='utf8') as file:
            file.write('\n'+result.stdout+'\n> **图 2 说明** 分块乘法示例。\n')
        self.assertEqual(validate(a), [])
        self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
        next(dest.glob('*.svg')).unlink()
        self.assertTrue(any('Missing link' in error for error in validate(a)))

    def test_templates(self):
        for stem, count in [('ai-src',7),('ai-paper',7),('algo-src',8),('algo-paper',10),
                            ('accel-src',8),('accel-paper',9),('sys-src',8),('sys-paper',9)]:
            t = NOTE/'outlines'/(stem+'.md')
            for bg in ([True,False] if stem.endswith('src') else [False]):
                with self.subTest(stem=stem, bg=bg):
                    a = self.sample(t,bg)
                    original = a.note.read_bytes()
                    self.assertEqual(original.count(b'\n## '),count+int(bg))
                    for _ in range(2):
                        self.assertEqual(validate(a), [])
                    self.assertEqual(original, a.note.read_bytes())

    def test_paper_information_fields(self):
        for stem in ('ai-paper', 'algo-paper', 'accel-paper', 'sys-paper'):
            with self.subTest(template=stem):
                a = self.sample(NOTE/'outlines'/(stem+'.md'))
                original = a.note.read_text(encoding='utf8')
                for label in ('作者', '作者单位', '论文链接'):
                    missing = re.sub(rf'^- \*\*{label}\*\*.*\n', '', original, flags=re.M)
                    a.note.write_text(missing, encoding='utf8')
                    self.assertTrue(any(f'Missing paper information field {label}' in issue
                                        for issue in validate(a)))

                link = '[论文原文](https://example.com/paper)'
                a.note.write_text(original.replace(link, '论文原文'), encoding='utf8')
                self.assertTrue(any('Expected a Markdown link' in issue for issue in validate(a)))
                a.note.write_text(original.replace(link, '材料不足'), encoding='utf8')
                self.assertTrue(any('Explain why 论文链接' in issue for issue in validate(a)))
                a.note.write_text(original.replace(link, '材料不足（现有摘录未标明出处）'),
                                  encoding='utf8')
                self.assertEqual(validate(a), [])

                a.note.write_text(original.replace(link, '[本地 PDF](paper.pdf)'), encoding='utf8')
                self.assertTrue(any('Missing link paper.pdf' in issue for issue in validate(a)))
                (self.path/'paper.pdf').touch()
                self.assertEqual(validate(a), [])
                (self.path/'paper.pdf').unlink()

    def test_first_released_versions(self):
        a = self.sample(NOTE/'outlines/repo-overview.md', version=1)
        self.assertEqual(validate(a), [])
        for stem in ('accel-paper', 'sys-paper'):
            with self.subTest(stem=stem):
                a = self.sample(NOTE/'outlines'/f'{stem}.md', version=1)
                self.assertTrue(any('Expected template_version' in e for e in validate(a)))

    def test_compatible_templates(self):
        for stem, version in (('algo-src', 4), ('algo-paper', 5), ('accel-paper', 2),
                              ('accel-src', 1), ('accel-src', 2), ('sys-src', 1)):
            with self.subTest(stem=stem, version=version):
                a = self.sample(NOTE/'outlines'/f'{stem}.md', version=version)
                self.assertEqual(validate(a), [])
                if stem in ('accel-src', 'sys-src'):
                    text = a.note.read_text(encoding='utf8')
                    self.assertIn('### 7.4 与论文或相邻', text)
                    current = 3 if stem == 'accel-src' else 2
                    a.note.write_text(text.replace(f'template_version: {version}',
                                                   f'template_version: {current}'), encoding='utf8')
                    self.assertTrue(validate(a))

    def test_dynamic_section_boundaries(self):
        for stem in ('accel-src', 'sys-src', 'ai-src', 'accel-paper', 'sys-paper'):
            for bg in ([False, True] if stem.endswith('src') else [False]):
                with self.subTest(stem=stem, background=bg):
                    a = self.sample(NOTE/'outlines'/f'{stem}.md', background=bg)
                    text = a.note.read_text(encoding='utf8')
                    paper = stem.endswith('paper')
                    detail = '### 4.1 示例机制' if paper else '#### 示例操作'
                    self.assertIn(detail, text)
                    second = '### 4.2 机制二' if paper else '#### 操作二'
                    a.note.write_text(text.replace(detail, detail+'\n'+second), encoding='utf8')
                    self.assertEqual(validate(a), [])
                    for replacement in ('', '#' + detail):
                        a.note.write_text(text.replace(detail, replacement), encoding='utf8')
                        self.assertTrue(any('至少需要一个' in e for e in validate(a)))
                    a.note.write_text(text.replace('## 1.', detail+'\n## 1.', 1), encoding='utf8')
                    self.assertTrue(validate(a))
                    a.note.write_text(text.replace('## 1.', '**补充** 说明。\n## 1.', 1), encoding='utf8')
                    self.assertEqual(validate(a), [])

    def test_single_note_sources(self):
        a = self.sample(NOTE/'outlines/sys-src.md')
        text = a.note.read_text(encoding='utf8')
        for path in ('missing.py', '42', '"  "'):
            a.note.write_text(text.replace('test.py', path), encoding='utf8')
            self.assertTrue(any('missing source path' in e for e in validate(a)))
        for source in (f"path: '{self.path / 'test.py'}'", 'doi: 10.1234/abc'):
            a.note.write_text(text.replace('path: test.py', source), encoding='utf8')
            self.assertEqual(validate(a), [])

    def test_stable_source_references(self):
        (self.path/'test.py').touch()
        for stem, version in [('ai-src', None), ('ai-paper', None), ('repo-overview', 2)]:
            with self.subTest(template=stem, version=version):
                a = self.sample(NOTE/'outlines'/(stem+'.md'), version=version)
                original = a.note.read_text(encoding='utf8')
                for reference in (
                    '[实现](test.py#L42-L45)',
                    '[实现](https://example.com/test.py#L42)',
                    '[ref]: test.py#L42',
                    '`test.py:42:6`',
                    '`test.py`（第 42–45 行）',
                    '源码第 42 行',
                    '```mermaid\nflowchart TD\n    A["test.py:42"]\n```',
                ):
                    with self.subTest(reference=reference):
                        a.note.write_text(original+'\n'+reference+'\n', encoding='utf8')
                        self.assertTrue(any('Replace source line numbers' in issue
                                            for issue in validate(a)))
                for source in ('path: test.py, line: 42', 'path: test.py#L42',
                               'url: https://example.com/test.py#L42'):
                    a.note.write_text(original.replace('path: test.py', source), encoding='utf8')
                    self.assertTrue(any('Replace source line numbers' in issue
                                        for issue in validate(a)))

                a.note.write_text(original+'\n[实现](test.py) 中的 `Block.forward`。'
                                  '\n见论文第 42 页及公式（12），取矩阵第 3 行。'
                                  '\n```python\nmessage = "test.py:42"\n```\n',
                                  encoding='utf8')
                self.assertEqual(validate(a), [])

    def test_ai_paper_outline(self):
        template = NOTE / 'outlines/ai-paper.md'
        self.assertEqual(validate(self.sample(template, version=5)), [])
        current = self.sample(template)
        content = current.note.read_text(encoding='utf8')
        with_modules = content.replace('## 5.', '### 4.2 多头注意力\n\n#### 张量形状\n\n## 5.', 1)
        current.note.write_text(with_modules, encoding='utf8')
        self.assertEqual(validate(current), [])
        current.note.write_text(content.replace('### 4.1 示例模块', ''), encoding='utf8')
        self.assertTrue(any('至少需要一个三级标题' in issue for issue in validate(current)))
        current.note.write_text(content.replace('### 3.1 总体结构图', '### 3.1 阅读说明'),
                                encoding='utf8')
        self.assertTrue(any('Expected ### 3.1 总体结构图' in issue for issue in validate(current)))

    def test_retired_template_versions_report_unavailable_outline(self):
        for stem, retired in (('ai-src', range(1, 9)), ('ai-paper', range(1, 5)),
                              ('algo-src', range(1, 4)), ('algo-paper', range(1, 5))):
            current = self.sample(NOTE / 'outlines' / f'{stem}.md')
            content = current.note.read_text(encoding='utf8')
            for version in retired:
                with self.subTest(template=stem, version=version):
                    note = re.sub(r'^template_version: \d+$', f'template_version: {version}',
                                  content, flags=re.M)
                    current.note.write_text(note, encoding='utf8')
                    issues = validate(current)
                    self.assertEqual(len(issues), 1)
                    self.assertIn(f'No bundled outline for {stem} template_version={version}', issues[0])
                    self.assertIn('Use the original template or an approved custom outline', issues[0])

    def test_algorithm_mechanisms_and_prerequisites(self):
        for stem, heading, detail in (
                ('algo-paper', '### 1.3 已有技术、用途与来源', '### 4.1 示例机制'),
                ('algo-src', '### 2.1 已有技术、用途与来源', '#### 示例操作')):
            with self.subTest(template=stem):
                current = self.sample(NOTE / 'outlines' / f'{stem}.md')
                original = current.note.read_text(encoding='utf8')
                self.assertEqual(validate(current), [])
                current.note.write_text(original.replace(heading, ''), encoding='utf8')
                self.assertTrue(validate(current))
                current.note.write_text(original.replace(detail, ''), encoding='utf8')
                self.assertTrue(any('至少需要一个' in issue
                                    for issue in validate(current)))

    def test_ai_src_diagrams(self):
        current = self.sample(NOTE / 'outlines/ai-src.md')
        content = current.note.read_text(encoding='utf8')
        self.assertEqual(validate(current), [])
        for style in ('fill:#5f6877, stroke: #3F4854, color:#ffffff',
                      'color: #FFF, fill: #5F6877, stroke:#3F4854'):
            current.note.write_text(content.replace('fill:#5F6877,stroke:#3F4854,color:#fff', style),
                                    encoding='utf8')
            self.assertEqual(validate(current), [])
        for token in (':::data', '#5F6877', '形状变化', 'mermaid'):
            current.note.write_text(content.replace(token, '', 1), encoding='utf8')
            self.assertTrue(validate(current), token)

        fallback = re.sub(r'```mermaid.*?```', '绘图限制（无渲染器）', content, flags=re.S)
        current.note.write_text(fallback, encoding='utf8')
        self.assertTrue(validate(current))
        fallback = fallback.replace(
            '绘图限制（无渲染器）',
            '绘图限制（无渲染器）\n\n| 调用 | 依赖 |\n| --- | --- |\n| A | B |')
        current.note.write_text(fallback, encoding='utf8')
        self.assertEqual(validate(current), [])

    def test_ai_src_v9_section_boundaries(self):
        template = NOTE / 'outlines/ai-src.md'
        current = self.sample(template)
        content = current.note.read_text(encoding='utf8')

        with_details = content.replace('### 4.4', '#### Q/K/V 投影\n\n### 4.4')
        with_details = with_details.replace('## 4. 执行入口与关键路径',
                                            '#### `prepare_inputs`\n\n## 4. 执行入口与关键路径')
        current.note.write_text(with_details, encoding='utf8')
        self.assertEqual(validate(current), [])
        current.note.write_text(content.replace('### 6.2', '#### Q/K/V 投影\n\n### 6.2'),
                                encoding='utf8')
        self.assertTrue(validate(current))

        chart = re.search(r'```mermaid.*?```', content, re.S)[0]
        moved_chart = content.replace(chart, '', 1).replace('### 4.1', chart + '\n\n### 4.1')
        current.note.write_text(moved_chart, encoding='utf8')
        self.assertTrue(any('缺少 Mermaid 图' in issue for issue in validate(current)))
        current.note.write_text(content.replace('| 输出 | 同输入 | 示例 |', ''), encoding='utf8')
        self.assertTrue(any('缺少维度变化表' in issue for issue in validate(current)))

    def test_note_math_delimiters(self):
        lines = [
            'Escaped \\$ and \x60\x60literal $ math\x60\x60. Formula $x_1$.',
            '~~~python',
            'ignored = "$"',
            '~~~',
            r'| candidate | $\kappa_c=\min(K_{\mathrm{idx}}, C_p)$ |',
            '$$',
            r'\frac{x}{2}',
            '$$',
            'Broken $x.',
            '$$',
            'y',
        ]
        issues = []
        formulas = extract_formulas(body(lines), lambda line, issue: issues.append((line, issue)))
        self.assertEqual(formulas, [
            (1, 'x_1', False),
            (5, r'\kappa_c=\min(K_{\mathrm{idx}}, C_p)', False),
            (6, '\n' + r'\frac{x}{2}' + '\n', True),
        ])
        self.assertEqual(issues, [
            (9, 'Unclosed inline math delimiter $'),
            (10, 'Unclosed display math delimiter $$'),
        ])

    def test_katex_rejects_unescaped_underscore_in_table(self):
        node = shutil.which('node')
        if not node or subprocess.run(
                [node, '-e', "require.resolve('katex')"], capture_output=True).returncode:
            self.skipTest('Local Node.js and KaTeX are optional')
        current = self.sample(NOTE / 'outlines/ai-src.md')
        original = current.note.read_text(encoding='utf-8')
        valid = r'\min(K_{\mathrm{idx}},C_p)'
        invalid = r'\min(\texttt{index_topk},C_p)'
        content = original.replace('| 输出 | 同输入 | 示例 |', f'| 输出 | 同输入 | ${valid}$ |')
        current.note.write_text(content, encoding='utf-8')
        current.math = True
        self.assertEqual(validate(current), [])
        current.note.write_text(content.replace(valid, invalid), encoding='utf-8')
        issues = validate(current)
        line = next(i for i, row in enumerate(content.splitlines(), 1) if valid in row)
        self.assertEqual(len(issues), 1)
        self.assertIn(f':{line}: KaTeX parse error', issues[0])
        self.assertIn("got '_'", issues[0])

    def test_ai_src_combines_three_related_submodules(self):
        a = self.sample(NOTE/'outlines/ai-src.md')
        content = a.note.read_text(encoding='utf8')
        modules = ('#### 投影\n\n映射查询和键值。\n\n'
                   '#### 掩码\n\n限制可见位置。\n\n'
                   '#### 聚合\n\n按权重汇总值向量。\n\n')
        content = content.replace('#### 示例操作', modules)
        a.note.write_text(content, encoding='utf8')
        self.assertEqual(validate(a), [])

        for before, after in (
            ('#### 掩码', '### 掩码'),
            ('### 4.3 关键子步骤', '### 4.3 子步骤'),
            ('### 4.4 输出处理', '#### 输出处理'),
        ):
            with self.subTest(heading=after):
                a.note.write_text(content.replace(before, after), encoding='utf8')
                self.assertTrue(validate(a))

    def test_ai_paper_background_tables(self):
        a = self.sample(NOTE/'outlines/ai-paper.md')
        text = a.note.read_text(encoding='utf8')
        a.note.write_text(text.replace('[Paper]', '[3D Gaussian Splatting]'), encoding='utf8')
        self.assertEqual(validate(a), [])
        a.note.write_text(text.replace('[Paper]', '[12]'), encoding='utf8')
        self.assertTrue(any('linked paper title' in issue for issue in validate(a)))
        a.note.write_text(text.replace('| 输入 | 词元 |', '输入是词元。'), encoding='utf8')
        self.assertTrue(any('populated Markdown table' in issue for issue in validate(a)))
        a.note.write_text(text.replace('Example（1997），[Paper](https://example.com/rnn)', '[12]'),
                          encoding='utf8')
        self.assertTrue(any('linked paper title' in issue for issue in validate(a)))

    def test_invalid_and_custom(self):
        a = self.sample(NOTE/'outlines/ai-paper.md')
        original = a.note.read_text(encoding='utf8')
        for extra in ['## 4. duplicate', '[bad](missing.md)', '{{title}}']:
            a.note.write_text(original+'\n'+extra,encoding='utf8')
            self.assertTrue(validate(a))
        a.note.write_text(original+'\n~~~\n## fake\n~~~\n',encoding='utf8')
        self.assertFalse(validate(a))
        a.outline = self.path/'approved.md'
        a.outline.write_text('## Custom',encoding='utf8')
        a.note.write_text(original.split('## ')[0].replace('form:', 'custom_outline: true\nform:')+
                          '## Custom\ntext',encoding='utf8')
        self.assertFalse(validate(a))

    def test_document_uses_approved_outline(self):
        for stem in ('sys-src', 'accel-paper'):
            with self.subTest(stem=stem):
                a = self.sample(NOTE/'outlines'/f'{stem}.md')
                a.outline = self.path / 'approved.md'
                a.outline.write_text('## 适用版本\n## 行为与限制\n', encoding='utf8')
                meta = a.note.read_text(encoding='utf8').split('# Sample')[0]
                meta = meta.replace('form:', 'custom_outline: true\nform:')
                doc = meta + '# Sample\n## 适用版本\n示例。\n## 行为与限制\n**补充** 边界条件。\n'
                a.note.write_text(doc, encoding='utf8')
                self.assertEqual(validate(a), [])
                a.note.write_text(doc + '### 新小节\n', encoding='utf8')
                self.assertTrue(validate(a))

    def test_overview_template(self):
        template = NOTE/'outlines/repo-overview.md'
        for domain in ('ai', 'algo', 'accel', 'sys'):
            with self.subTest(domain=domain):
                a = self.sample(template, overview_domain=domain)
                self.assertEqual(validate(a), [])
                a.background = True
                self.assertTrue(validate(a))

    def test_notebook_index_and_local_references(self):
        (self.path/'test.py').touch()
        module = self.sample(NOTE/'outlines/ai-src.md').note.rename(self.path/'attention.md')
        overview = self.sample(NOTE/'outlines/repo-overview.md').note
        original = overview.read_text(encoding='utf8')
        self.assertTrue(any('Missing index link' in issue for issue in validate_notebook(overview)))

        overview.write_text(original+'\n[Attention](attention.md#section)\n', encoding='utf8')
        self.assertEqual(validate_notebook(overview), [])

        module.write_text(module.read_text(encoding='utf8').replace('test.py', 'missing.py') +
                          '\n[Broken link](missing.md)\n', encoding='utf8')
        issues = validate_notebook(overview)
        self.assertEqual(len(issues), 2)
        self.assertTrue(any('missing source path' in issue for issue in issues))
        self.assertTrue(any('Missing link' in issue for issue in issues))

    def test_notebook_subsystem_indexes(self):
        (self.path/'test.py').touch()
        (self.path/'encoder').mkdir()
        (self.path/'decoder').mkdir()
        templates = NOTE/'outlines'
        overview = self.sample(templates/'repo-overview.md').note.rename(self.path/'00-overview.md')
        encoder = self.sample(templates/'repo-overview.md').note.rename(self.path/'encoder/00-overview.md')
        attention = self.sample(templates/'ai-src.md').note.rename(self.path/'encoder/attention.md')
        decoder = self.sample(templates/'ai-src.md').note.rename(self.path/'decoder/attention.md')

        for note in (encoder, attention, decoder):
            data = note.read_text(encoding='utf8').replace('path: test.py', 'path: ../test.py')
            note.write_text(data, encoding='utf8')
        root_text = overview.read_text(encoding='utf8')
        encoder_text = encoder.read_text(encoding='utf8')
        overview.write_text(root_text+'\n[编码器](encoder/00-overview.md)\n'
                            '[解码器注意力](decoder/attention.md)\n', encoding='utf8')
        encoder.write_text(encoder_text+'\n[注意力](attention.md)\n'
                           '[返回顶层](../00-overview.md)\n', encoding='utf8')
        self.assertEqual(validate_notebook(overview), [])

        encoder.write_text(encoder_text, encoding='utf8')
        decoder.write_text(decoder.read_text(encoding='utf8')+'\n[相关](../encoder/attention.md)\n',
                           encoding='utf8')
        issues = validate_notebook(overview)
        self.assertEqual(len(issues), 1)
        self.assertIn('Missing index link to encoder/attention.md', issues[0])

        encoder.write_text(encoder_text+'\n[注意力](attention.md)\n', encoding='utf8')
        attention.write_text(attention.read_text(encoding='utf8').replace('../test.py', 'test.py'),
                             encoding='utf8')
        self.assertTrue(any('Invalid or missing source path' in issue
                            for issue in validate_notebook(overview)))

    def test_older_notebook_keeps_flat_scope(self):
        (self.path/'test.py').touch()
        (self.path/'unrelated').mkdir()
        (self.path/'unrelated/README.md').write_text('Independent material.', encoding='utf8')
        module = self.sample(NOTE/'outlines/ai-src.md').note.rename(self.path/'attention.md')
        overview = self.sample(NOTE/'outlines/repo-overview.md', version=2).note
        original = overview.read_text(encoding='utf8')
        overview.write_text(original+f'\n[Attention]({module.name})\n', encoding='utf8')
        self.assertEqual(validate_notebook(overview), [])

    def test_static_only(self):
        path = self.path/'read.py'
        path.write_text('raise Exception()\nclass Block:\n def __init__(self):\n  self.proj = Linear()\n  setattr(self, key, Layer())\n')
        data = source_parser.parse(path)
        self.assertIn('proj', mermaid_renderer.render(data))
        self.assertIn(5,data['unresolved'])
        self.assertEqual(data,source_parser.parse(path))

    def test_static_mermaid_groups_assignment_candidates(self):
        path = self.path/'branch.py'
        path.write_text('class Block:\n def __init__(self, use_index):\n'
                        '  if use_index:\n   self.index = Indexer()\n'
                        '  else:\n   self.index = None\n', encoding='utf8')
        data = source_parser.parse(path)
        self.assertEqual([row['type'] for row in data['modules'] if row['path'] == 'Block.index'],
                         ['Indexer', None])
        chart = mermaid_renderer.render(data)
        self.assertEqual(chart.count('index · assignments: Indexer / ?'), 1)
        self.assertEqual(chart.count(' --> '), 2)
        self.assertEqual(chart.count(':::module'), 3)

    def test_local_headers(self):
        import struct
        path = self.path/'model.safetensors'
        path.write_bytes(struct.pack('<Q',999))
        with self.assertRaises(ValueError):
            config_reader.metadata(path)
        path.unlink()
        (self.path/'config.json').write_text('{"model_type":"unknown"}')
        self.assertEqual(config_reader.metadata(self.path)['tensors'],{})

    def test_guide_matches_template_versions(self):
        guide = (NOTE/'references/tools.md').read_text(encoding='utf8')
        for domain, label in [('ai', 'AI '), ('algo', '算法'), ('sys', '系统与调度'), ('accel', '加速器算子')]:
            for form, suffix in [('paper', '论文'), ('src', '源码')]:
                path = NOTE / 'outlines' / f'{domain}-{form}.md'
                version = re.search(r'template_version: (\d+)', path.read_text(encoding='utf8'))[1]
                self.assertIn(f'| {label}{suffix} | {version} |', guide)

    def test_resource_links(self):
        for file in [ROOT/'README.md', *(ROOT/'skills').rglob('*.md')]:
            for link in re.findall(r'\]\(([^)]+\.md)\)',file.read_text(encoding='utf8')):
                if '://' not in link:
                    self.assertTrue((file.parent/link).is_file(), link)

    def test_hooks_removed(self):
        import torch
        from model_tools.shape_tracer import observe
        model = torch.nn.Linear(4,2).eval()
        for n in (1,3):
            result = observe(model, {'input':torch.zeros(n,4)})
            self.assertEqual(result['calls'][0]['output']['shape'],[n,2])
        with self.assertRaises(RuntimeError):
            observe(model, {'input':torch.zeros(2,5)})
        self.assertFalse(model._forward_hooks)

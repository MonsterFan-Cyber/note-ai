"""python -B -m unittest discover -s tests -v"""
from pathlib import Path
from argparse import Namespace
import re
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
NOTE = ROOT / 'skills/note'
sys.path.insert(0, str(NOTE / 'scripts'))
from validate_note import validate
from validate_notebook import validate_notebook
from model_tools import source_parser, config_reader, mermaid_renderer


class NoteTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix='note tests ')
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)

    def sample(self, template, background=False, overview_domain='ai', version=None):
        if template.stem == 'repo-overview':
            domain, form = overview_domain, 'src'
        else:
            domain, form = template.stem.split('-')
        raw = template.read_text(encoding='utf8')
        if version is None:
            version = int(re.search(r'template_version: (\d+)', raw)[1])
        if template.stem == 'ai-paper' and version <= 4:
            archive = template.parent / 'history' / f'ai-paper-v{max(version, 3)}.md'
            raw = archive.read_text(encoding='utf8')
        if template.stem == 'ai-src' and version <= 3:
            archive = template.parent / 'history' / 'ai-src-v3.md'
            raw = archive.read_text(encoding='utf8')
        if template.stem == 'ai-paper' and version >= 5:
            raw = raw.replace('## 5.', '### 4.1 示例模块\n\n## 5.', 1)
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
        if not background:
            raw = re.sub('## 0[.] .*?## 1', '## 1', raw, flags=re.S)
        path = self.path/'sample.md'
        path.write_text(head+'# '+raw, encoding='utf8')
        return Namespace(note=path, template=template, background=background, outline=None)

    def test_templates(self):
        for stem, count in [('ai-src',5),('ai-paper',7),('algo-src',9),('algo-paper',9)]:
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
        for stem in ('ai-paper', 'algo-paper'):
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

    def test_version_one_notes(self):
        for stem in ('ai-paper', 'algo-paper', 'ai-src', 'algo-src', 'repo-overview'):
            with self.subTest(template=stem):
                a = self.sample(NOTE/'outlines'/(stem+'.md'), version=1)
                self.assertEqual(validate(a), [])
                if stem.endswith('paper'):
                    original = a.note.read_text(encoding='utf8')
                    a.note.write_text(original.replace('template_version: 1', 'template_version: 2'),
                                      encoding='utf8')
                    self.assertTrue(any('Expected ## 论文信息' in issue for issue in validate(a)))

    def test_stable_source_references(self):
        (self.path/'test.py').touch()
        for stem, version in [('ai-src', 3), ('ai-paper', 2), ('repo-overview', 2)]:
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

    def test_ai_paper_outline_versions(self):
        template = NOTE / 'outlines/ai-paper.md'
        legacy = self.sample(template, version=3)
        self.assertEqual(validate(legacy), [])
        self.assertEqual(validate(self.sample(template, version=4)), [])
        self.assertEqual(validate(self.sample(template, version=5)), [])
        current = self.sample(template)
        content = current.note.read_text(encoding='utf8')
        with_modules = content.replace('## 5.', '### 4.2 多头注意力\n\n#### 张量形状\n\n## 5.', 1)
        current.note.write_text(with_modules, encoding='utf8')
        self.assertEqual(validate(current), [])
        current.note.write_text(content.replace('### 4.1 示例模块', ''), encoding='utf8')
        self.assertTrue(any('第 4 章至少需要一个三级标题' in issue for issue in validate(current)))
        current.note.write_text(content.replace('### 3.1 总体结构图', '### 3.1 阅读说明'),
                                encoding='utf8')
        self.assertTrue(any('Expected ### 3.1 总体结构图' in issue for issue in validate(current)))

    def test_ai_src_outline_versions(self):
        template = NOTE / 'outlines/ai-src.md'
        for version in (1, 2, 3):
            with self.subTest(version=version):
                legacy = self.sample(template, version=version)
                self.assertEqual(validate(legacy), [])
        old_text = legacy.note.read_text(encoding='utf8')
        legacy.note.write_text(old_text.replace('template_version: 3', 'template_version: 4'),
                               encoding='utf8')
        self.assertTrue(any('Expected ## 1. 模块定位与接口' in issue for issue in validate(legacy)))

        for version in (4, 5, 6):
            with self.subTest(version=version):
                current = self.sample(template, background=True, version=version)
                content = current.note.read_text(encoding='utf8')
                self.assertIn('## 0. 论文背景', content)
                current.note.write_text(content.replace('### 3.3', '#### 分头投影\n\n### 3.3', 1),
                                        encoding='utf8')
                self.assertEqual(validate(current), [])
                current.note.write_text(content.replace('### 5.1', '#### 分头投影\n\n### 5.1', 1),
                                        encoding='utf8')
                self.assertTrue(validate(current))

    def test_ai_src_combines_three_related_submodules(self):
        a = self.sample(NOTE/'outlines/ai-src.md')
        content = a.note.read_text(encoding='utf8')
        modules = ('### 3.2 投影\n\n映射查询和键值。\n\n'
                   '### 3.3 掩码\n\n限制可见位置。\n\n'
                   '### 3.4 聚合\n\n按权重汇总值向量。')
        content = (content.replace('### 3.3 分支与状态生命周期', '### 3.5 分支与状态生命周期')
                   .replace('### 3.2 关键计算与张量形状', modules))
        a.note.write_text(content, encoding='utf8')
        self.assertEqual(validate(a), [])

        for before, after in (
            ('### 3.3 掩码', '#### 掩码'),
            ('### 3.3 掩码', '### 3.4 掩码'),
            ('### 3.5 分支与状态生命周期', '### 3.3 分支与状态生命周期'),
            ('### 3.5 分支与状态生命周期', '### 3.5 后续步骤'),
        ):
            with self.subTest(heading=after):
                a.note.write_text(content.replace(before, after), encoding='utf8')
                self.assertTrue(validate(a))

    def test_ai_paper_background_tables(self):
        a = self.sample(NOTE/'outlines/ai-paper.md')
        text = a.note.read_text(encoding='utf8')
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

    def test_overview_template(self):
        template = NOTE/'outlines/repo-overview.md'
        for domain in ('ai', 'algo'):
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

    def test_local_headers(self):
        import struct
        path = self.path/'model.safetensors'
        path.write_bytes(struct.pack('<Q',999))
        with self.assertRaises(ValueError):
            config_reader.metadata(path)
        path.unlink()
        (self.path/'config.json').write_text('{"model_type":"unknown"}')
        self.assertEqual(config_reader.metadata(self.path)['tensors'],{})

    def test_resource_links(self):
        for file in (ROOT/'skills').rglob('*.md'):
            for link in re.findall(r'\]\(([^)]+\.md)\)',file.read_text(encoding='utf8')):
                self.assertTrue((file.parent/link).is_file(),link)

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

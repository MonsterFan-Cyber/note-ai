"""Regression tests for the TensorFlow Mermaid converter."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPTS = Path(__file__).resolve().parents[2] / 'skills/note/scripts'
sys.path.insert(0, str(SCRIPTS))
from model_tools import source_flow, tensorflow_graph


class TensorFlowMermaidTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)

    def run_converter(self, *args, script='tensorflow_to_mermaid.py'):
        return subprocess.run([sys.executable, '-B', '-X', 'utf8',
                               str(SCRIPTS / script), *map(str, args)],
                              capture_output=True, text=True, encoding='utf-8')

    def test_source_entry_and_output(self):
        source = self.directory / 'model.py'
        source.write_text('raise RuntimeError("must not import the source")\n'
                          'class Block:\n'
                          '    def call(self, x, training):\n'
                          '        if training:\n'
                          '            return x\n'
                          '        y = tf.layers.dense(x, 32)\n'
                          '        return y\n', encoding='utf-8')
        output = self.directory / 'flow.mmd'
        result = self.run_converter(source, '--entry', 'Block.call', '--out', output)
        self.assertEqual(result.returncode, 0, result.stderr)
        chart = output.read_text(encoding='utf-8')
        self.assertIn('{"training"}:::op', chart)
        self.assertIn('-.->', chart)
        self.assertIn('classDef layer fill:#54509F', chart)
        self.assertIn('y = tf.layers.dense(x, 32)"]:::layer', chart)
        self.assertNotIn('RuntimeError', chart)
        self.assertNotEqual(self.run_converter(source, '--entry', 'Block.call', '--out', output).returncode, 0)
        self.assertEqual(output.read_text(encoding='utf-8'), chart)
        self.assertNotEqual(self.run_converter(source, '--entry', 'Block.missing').returncode, 0)

    def test_source_loop_edges_and_nested_entry(self):
        source = self.directory / 'model.py'
        source.write_text('def outer():\n'
                          '    def inner(values):\n'
                          '        for value in values:\n'
                          '            if value < 0:\n'
                          '                continue\n'
                          '            if value > 1:\n'
                          '                break\n'
                          '        else:\n'
                          '            return 0\n'
                          '        return value\n', encoding='utf-8')
        chart = source_flow.convert(source, 'outer.inner').render('static test')
        self.assertIn('n4 --> n2', chart)  # Continue rechecks availability.
        self.assertIn('n6 --> n9', chart)  # Break skips the loop else.
        self.assertIn('n2 -->|"Exhausted"| n7', chart)
        self.assertNotIn('n6 --> n7', chart)

    def test_source_tensorflow_cond_callbacks(self):
        source = self.directory / 'model.py'
        source.write_text('def call(x, training):\n'
                          '    y = tf.cond(training, true_fn=lambda: train(x), false_fn=infer)\n'
                          '    return y\n', encoding='utf-8')
        chart = source_flow.convert(source, 'call').render('static test')
        self.assertIn('{"tf.cond<br/>training"}', chart)
        self.assertIn('true_fn<br/>lambda: train(x)', chart)
        self.assertIn('false_fn<br/>infer', chart)
        self.assertIn('n2 --> n4', chart)
        self.assertIn('n3 --> n4', chart)

    def test_generic_python_flow_and_filtered_tree(self):
        source = self.directory / 'model.py'
        source.write_text('import unavailable_dependency\n'
                          'class Block:\n'
                          '    def __init__(self, args):\n'
                          '        self.width = args.width\n'
                          '        self.proj = Linear(args.width)\n'
                          '    def forward(self, x):\n'
                          '        return self.proj(x)\n'
                          'class Other:\n'
                          '    pass\n', encoding='utf-8')
        script = 'inspect_model.py'
        result = self.run_converter(source, '--entry', 'Block.forward', '--json', script=script)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('return self.proj(x)', json.loads(result.stdout)['mermaid'])
        result = self.run_converter(source, '--tree', '--mermaid', '--json',
                                    '--module', 'Block', script=script)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, '')
        data = json.loads(result.stdout)
        self.assertIn('Block.width', [row['path'] for row in data['modules']])
        self.assertNotIn('width', data['mermaid'])
        self.assertNotIn('Other', data['mermaid'])
        self.assertIn('proj', data['mermaid'])

    def test_opt_in_partial_recovery_marks_missing_control_flow(self):
        source = self.directory / 'truncated.py'
        source.write_text('from unavailable import Layer\n'
                          'class Block:\n'
                          '    def __init__(self):\n'
                          '        self.proj = Layer()\n'
                          '    def forward(self, x):\n'
                          '        x = self.proj(x)\n'
                          '        if x:\n'
                          '            return (\n', encoding='utf-8')
        for script in ('inspect_model.py', 'tensorflow_to_mermaid.py'):
            with self.subTest(script=script):
                result = self.run_converter(source, '--entry', 'Block.forward', script=script)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('--allow-partial', result.stderr)
                result = self.run_converter(source, '--entry', 'Block.forward',
                                            '--allow-partial', script=script)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn('Partial source prefix', result.stdout)
                self.assertIn('End of known flow', result.stdout)
                self.assertIn('x = self.proj(x)', result.stdout)
                self.assertNotIn('Return None', result.stdout)
                self.assertIn('only lines 1–6 parsed', result.stderr)
                result = self.run_converter(source, '--entry', 'Block.missing',
                                            '--allow-partial', script=script)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('Entry unavailable', result.stderr)
        result = self.run_converter(source, '--tree', '--mermaid', '--json', '--allow-partial',
                                    script='inspect_model.py')
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data['omitted_source']['last_line'], 6)
        self.assertIn('partial source prefix', data['mermaid'])

    def test_partial_recovery_rejects_empty_prefix(self):
        source = self.directory / 'empty_prefix.py'
        source.write_text('def broken(', encoding='utf-8')
        result = self.run_converter(source, '--tree', '--allow-partial', script='inspect_model.py')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('No syntactically valid source prefix', result.stderr)

    @unittest.skipUnless(importlib.util.find_spec('tensorboard'), 'TensorBoard protobufs are optional')
    def test_graph_formats_and_dependencies(self):
        from google.protobuf import text_format
        from tensorboard.compat.proto import graph_pb2, meta_graph_pb2

        graph = graph_pb2.GraphDef()
        graph.node.add(name='x', op='Placeholder').attr['shape'].shape.dim.add(size=-1)
        graph.node.add(name='w', op='Const').attr['value'].tensor.tensor_shape.dim.add(size=32)
        graph.node.add(name='train_switch', op='NoOp')
        output = graph.node.add(name='project', op='MatMul', input=['x:1', 'w', '^train_switch'])
        output.attr['_output_shapes'].list.shape.add().dim.add(size=64)
        conditional = graph.node.add(name='unrelated', op='If', input=['x'])
        conditional.attr['then_branch'].func.name = 'train'
        conditional.attr['else_branch'].func.name = 'infer'
        self.assertIn('then_branch train<br/>else_branch infer',
                      tensorflow_graph.convert(graph, ['unrelated'], 2).render('GraphDef test'))

        for suffix in ('.pb', '.pbtxt', '.meta'):
            with self.subTest(suffix=suffix):
                path = self.directory / ('graph' + suffix)
                if suffix == '.pbtxt':
                    path.write_text(text_format.MessageToString(graph), encoding='utf-8')
                elif suffix == '.meta':
                    path.write_bytes(meta_graph_pb2.MetaGraphDef(graph_def=graph).SerializeToString())
                else:
                    path.write_bytes(graph.SerializeToString())
                chart = tensorflow_graph.convert(tensorflow_graph.read_graph(path),
                                                 ['project:0'], 4).render('GraphDef test')
                self.assertIn('outputs 0: [64]', chart)
                self.assertIn('shape attr [?]', chart)
                self.assertIn('n0 -->|"1 to 0"| n3', chart)
                self.assertIn('n2 -.->|"control"| n3', chart)
                self.assertNotIn('unrelated', chart)

        answer = self.run_converter(path, '--target', 'project:0', '--max-nodes', '3')
        self.assertNotEqual(answer.returncode, 0)
        self.assertIn('Selected 4 nodes', answer.stderr)

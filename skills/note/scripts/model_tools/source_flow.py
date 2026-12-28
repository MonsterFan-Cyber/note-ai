"""Draw the syntactic control flow of a selected Python function."""
import ast
from dataclasses import dataclass, field
from textwrap import fill

from .mermaid_renderer import Flowchart
from .source_parser import PARTIAL_EVIDENCE, read_tree


CALL_CATEGORIES = {
    'common_attention.multihead_attention': 'attention',
    'common_attention.dot_product_attention': 'attention',
    'common_layers.layer_norm': 'norm',
    'tf.nn.batch_normalization': 'norm',
    'tf.keras.layers.LayerNormalization': 'norm',
    'tf.keras.layers.BatchNormalization': 'norm',
    'tf.layers.dense': 'layer',
    'tf.keras.layers.Dense': 'layer',
    'tf.keras.layers.Conv2D': 'layer',
}
COND_CALLS = {'tf.cond', 'tf.compat.v1.cond', 'tensorflow.cond', 'tensorflow.compat.v1.cond'}
EVIDENCE = 'Static Python control flow. Calls are not inlined.'


@dataclass
class Loop:
    head: str
    breaks: list = field(default_factory=list)


def function_at(tree, entry):
    scope = tree
    for name in entry.split('.'):
        matches = [node for node in scope.body
                   if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
                   and node.name == name]
        if len(matches) != 1:
            raise ValueError(f'Entry must identify one function or method: {entry}')
        scope = matches[0]
    if not isinstance(scope, (ast.FunctionDef, ast.AsyncFunctionDef)):
        raise ValueError(f'Entry must identify a function or method: {entry}')
    return scope


def statement_label(statement):
    if isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        kind = 'class' if isinstance(statement, ast.ClassDef) else 'def'
        return f'{kind} {statement.name}\nnested definition'
    if isinstance(statement, (ast.Try, ast.TryStar, ast.Match)):
        return f'{type(statement).__name__}\ninner paths not expanded'
    return fill(ast.unparse(statement), width=88, break_long_words=False, break_on_hyphens=False)


def statement_category(statement):
    if isinstance(statement, (ast.Return, ast.Raise)):
        return 'data'
    value = getattr(statement, 'value', None)
    if isinstance(value, ast.Call):
        return CALL_CATEGORIES.get(ast.unparse(value.func), 'op')
    return 'op'


def conditional_call(statement):
    call = getattr(statement, 'value', None)
    if not isinstance(call, ast.Call) or ast.unparse(call.func) not in COND_CALLS:
        return None
    if any(isinstance(arg, ast.Starred) for arg in call.args):
        return None
    values = dict(zip(('pred', 'true_fn', 'false_fn'), call.args))
    values.update((arg.arg, arg.value) for arg in call.keywords)
    if {'pred', 'true_fn', 'false_fn'} <= values.keys():
        return values['pred'], values['true_fn'], values['false_fn']
    return None


class SourceFlow:
    def __init__(self):
        self.chart = Flowchart()
        self.exits = {}

    def connect(self, incoming, destination):
        for source, label in incoming:
            self.chart.connect(source, destination, label)

    def exit(self, kind):
        if kind not in self.exits:
            self.exits[kind] = self.chart.node(kind, 'data')
        return self.exits[kind]

    def block(self, statements, incoming, loop=None):
        for statement in statements:
            if not incoming:
                break
            incoming = self.statement(statement, incoming, loop)
        return incoming

    def statement(self, statement, incoming, loop):
        if isinstance(statement, (ast.Break, ast.Continue)) and loop is None:
            raise ValueError(f'{ast.unparse(statement)} outside a loop in the selected source')
        if isinstance(statement, ast.If):
            decision = self.chart.node(ast.unparse(statement.test), decision=True)
            self.connect(incoming, decision)
            return (self.block(statement.body, [(decision, 'True')], loop)
                    + self.block(statement.orelse, [(decision, 'False')], loop))
        if isinstance(statement, (ast.For, ast.AsyncFor, ast.While)):
            return self.loop(statement, incoming, loop)
        if isinstance(statement, (ast.With, ast.AsyncWith)):
            keyword = 'async with' if isinstance(statement, ast.AsyncWith) else 'with'
            context = ', '.join(ast.unparse(item) for item in statement.items)
            node = self.chart.node(f'{keyword} {context}')
            self.connect(incoming, node)
            return self.block(statement.body, [(node, '')], loop)

        conditional = conditional_call(statement)
        if conditional:
            predicate, true_fn, false_fn = conditional
            decision = self.chart.node(f'tf.cond\n{ast.unparse(predicate)}', decision=True)
            self.connect(incoming, decision)
            incoming = []
            for label, branch in (('True', true_fn), ('False', false_fn)):
                branch_node = self.chart.node(f'{label.lower()}_fn\n{ast.unparse(branch)}')
                self.chart.connect(decision, branch_node, label)
                incoming.append((branch_node, ''))

        node = self.chart.node(statement_label(statement), statement_category(statement))
        self.connect(incoming, node)
        if isinstance(statement, (ast.Return, ast.Raise)):
            kind = 'Return' if isinstance(statement, ast.Return) else 'Raise'
            self.chart.connect(node, self.exit(kind), dashed=True)
            return []
        if isinstance(statement, ast.Break):
            loop.breaks.append((node, ''))
            return []
        if isinstance(statement, ast.Continue):
            self.chart.connect(node, loop.head)
            return []
        return [(node, '')]

    def loop(self, statement, incoming, outer_loop):
        if isinstance(statement, ast.While):
            head = self.chart.node(ast.unparse(statement.test), decision=True)
            self.connect(incoming, head)
            iterate, finish = 'True', 'False'
        else:
            keyword = 'async for' if isinstance(statement, ast.AsyncFor) else 'for'
            setup = self.chart.node(f'{keyword} {ast.unparse(statement.target)} in '
                                    f'{ast.unparse(statement.iter)}')
            self.connect(incoming, setup)
            head = self.chart.node('Next item available', decision=True)
            self.chart.connect(setup, head)
            iterate, finish = 'Next item', 'Exhausted'
        loop = Loop(head)
        self.connect(self.block(statement.body, [(head, iterate)], loop), head)
        return self.block(statement.orelse, [(head, finish)], outer_loop) + loop.breaks


def convert(path, entry):
    chart, _ = read_flow(path, entry)
    return chart


def read_flow(path, entry, *, allow_partial=False):
    tree, omission = read_tree(path, allow_partial=allow_partial)
    try:
        function = function_at(tree, entry)
    except ValueError as exc:
        if omission:
            raise ValueError(f'{exc}. Entry unavailable in the recovered source prefix.') from exc
        raise
    statements = function.body
    if ast.get_docstring(function) is not None:
        statements = statements[1:]
    flow = SourceFlow()
    label = f'{entry}\n({ast.unparse(function.args)})'
    if omission:
        label += '\nPartial source prefix'
    start = flow.chart.node(label, 'data')
    incoming = flow.block(statements, [(start, '')])
    if incoming:
        end = 'End of known flow' if omission else 'Return None'
        flow.connect(incoming, flow.exit(end))
    return flow.chart, omission


def render(chart, omission, max_nodes):
    if len(chart.nodes) > max_nodes:
        raise ValueError(f'Selected {len(chart.nodes)} nodes. Increase --max-nodes.')
    evidence = f'{EVIDENCE} {PARTIAL_EVIDENCE}' if omission else EVIDENCE
    return chart.render(evidence)

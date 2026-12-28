"""Read TensorFlow graph protobufs without importing or running a model."""
from collections import deque

from .mermaid_renderer import Flowchart


FORMATS = {'.pb', '.pbtxt', '.meta'}
DATA_OPS = {'Placeholder', 'PlaceholderV2', 'PlaceholderWithDefault', 'Const', '_Arg',
            'Variable', 'VariableV2', 'VarHandleOp', 'ReadVariableOp'}
LAYER_OPS = {'Conv2D', 'Conv3D', 'DepthwiseConv2dNative', 'MatMul', 'BatchMatMul',
             'BatchMatMulV2', 'BiasAdd'}
NORM_OPS = {'FusedBatchNorm', 'FusedBatchNormV2', 'FusedBatchNormV3', 'LayerNorm', 'RmsNorm'}
ATTENTION_OPS = {'ScaledDotProductAttention', 'FusedScaledDotProductAttention', 'FlashAttention'}


def read_graph(path):
    try:
        from google.protobuf import text_format
        from google.protobuf.message import DecodeError
        from tensorboard.compat.proto import graph_pb2, meta_graph_pb2
    except ImportError as exc:
        raise ValueError('Graph files require TensorBoard protobufs. Install tensorboard.') from exc

    graph = graph_pb2.GraphDef()
    try:
        if path.suffix.lower() == '.pbtxt':
            text_format.Parse(path.read_text(encoding='utf-8-sig'), graph)
        elif path.suffix.lower() == '.meta':
            meta = meta_graph_pb2.MetaGraphDef()
            meta.ParseFromString(path.read_bytes())
            graph = meta.graph_def
        else:
            graph.ParseFromString(path.read_bytes())
    except (DecodeError, text_format.ParseError) as exc:
        raise ValueError(f'Cannot read {path.suffix} as a TensorFlow graph: {exc}') from exc
    if not graph.node:
        raise ValueError('TensorFlow graph has no top-level nodes')
    return graph


def input_ref(ref):
    """Split a NodeDef input into producer, output index, and control flag."""
    if ref.startswith('^'):
        return ref[1:], '', True
    name, _, port = ref.partition(':')
    return name, port or '0', False


def selected_nodes(nodes, targets):
    if not targets:
        return nodes.keys()
    queue = deque(input_ref(target)[0] for target in targets)
    selected = set()
    while queue:
        name = queue.popleft()
        if name in selected:
            continue
        if name not in nodes:
            raise ValueError(f'No TensorFlow graph node named {name!r}')
        selected.add(name)
        queue.extend(input_ref(ref)[0] for ref in nodes[name].input)
    return selected


def shape_text(shape):
    if shape.unknown_rank:
        return 'unknown rank'
    return '[' + ','.join(str(dim.size) if dim.size >= 0 else '?' for dim in shape.dim) + ']'


def node_label(node):
    text = f'{node.name}\n{node.op}'
    attrs = node.attr
    for branch in ('then_branch', 'else_branch'):
        if branch in attrs and attrs[branch].HasField('func'):
            text += f'\n{branch} {attrs[branch].func.name}'
    if '_output_shapes' in attrs and attrs['_output_shapes'].list.shape:
        shapes = ' | '.join(f'{index}: {shape_text(shape)}'
                            for index, shape in enumerate(attrs['_output_shapes'].list.shape))
        return text + '\noutputs ' + shapes
    if node.op == 'Const' and 'value' in attrs and attrs['value'].tensor.HasField('tensor_shape'):
        return text + '\nvalue ' + shape_text(attrs['value'].tensor.tensor_shape)
    if 'shape' in attrs and attrs['shape'].HasField('shape'):
        return text + '\nshape attr ' + shape_text(attrs['shape'].shape)
    return text


def category(op):
    if op in DATA_OPS:
        return 'data'
    if op in LAYER_OPS:
        return 'layer'
    if op in NORM_OPS:
        return 'norm'
    if op in ATTENTION_OPS:
        return 'attention'
    return 'op'


def convert(graph, targets, max_nodes):
    nodes = {node.name: node for node in graph.node}
    if len(nodes) != len(graph.node):
        raise ValueError('Duplicate node names in TensorFlow graph')
    selected = selected_nodes(nodes, targets)
    if len(selected) > max_nodes:
        raise ValueError(f'Selected {len(selected)} nodes. Use --target or increase --max-nodes.')
    chart = Flowchart()
    ids = {name: chart.node(node_label(node), category(node.op))
           for name, node in nodes.items() if name in selected}
    for name, node_id in ids.items():
        for index, ref in enumerate(nodes[name].input):
            producer, port, control = input_ref(ref)
            if producer not in ids:
                raise ValueError(f'Unknown producer {producer!r} for {name!r}')
            label = 'control' if control else f'{port} to {index}'
            chart.connect(ids[producer], node_id, label, dashed=control)
    return chart

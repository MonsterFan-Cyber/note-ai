"""Convert a Python source entry or exported TensorFlow graph to Mermaid."""
import argparse
from pathlib import Path
import sys

from model_tools import source_flow, source_parser, tensorflow_graph


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path', type=Path, help='Python source, GraphDef .pb/.pbtxt, or MetaGraphDef .meta')
    parser.add_argument('--entry', help='Qualified Python entry, e.g. Transformer.body')
    parser.add_argument('--allow-partial', action='store_true',
                        help='Recover a syntactically valid Python prefix if parsing fails')
    parser.add_argument('--target', action='append', default=[],
                        help='Graph operation or tensor whose ancestors to draw; repeat for multiple targets')
    parser.add_argument('--max-nodes', type=int, default=250, help='Reject graphs larger than this limit')
    parser.add_argument('--out', type=Path, help='Write a new .mmd file instead of printing to stdout')
    args = parser.parse_args()
    if args.max_nodes < 1:
        parser.error('--max-nodes must be positive')

    suffix = args.path.suffix.lower()
    if suffix == '.py':
        if not args.entry or args.target:
            parser.error('Python source requires --entry and does not accept --target')
    elif suffix in tensorflow_graph.FORMATS:
        if args.entry or args.allow_partial:
            parser.error('TensorFlow graph files use --target and do not accept Python source options')
    else:
        parser.error('Expected .py, .pb, .pbtxt, or .meta')

    try:
        omission = None
        if suffix == '.py':
            chart, omission = source_flow.read_flow(args.path, args.entry,
                                                    allow_partial=args.allow_partial)
            result = source_flow.render(chart, omission, args.max_nodes)
        else:
            graph = tensorflow_graph.read_graph(args.path)
            chart = tensorflow_graph.convert(graph, args.target, args.max_nodes)
            evidence = 'TensorFlow GraphDef data and control dependencies. Function bodies are not expanded.'
            result = chart.render(evidence)
        result += '\n'
        if args.out:
            with args.out.open('x', encoding='utf-8') as output:
                output.write(result)
        else:
            print(result, end='')
        if omission:
            print(source_parser.partial_notice(omission), file=sys.stderr)
    except (OSError, SyntaxError, ValueError) as exc:
        print(f'{type(exc).__name__}: {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())

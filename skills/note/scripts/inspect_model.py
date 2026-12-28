"""Local inspection. No downloads, viewer, execution or file output by default."""
import argparse
import json
from pathlib import Path
import sys

from model_tools import config_reader, mermaid_renderer, module_tree, source_flow, source_parser


def inspect(a):
    path = a.path.resolve(strict=True)
    if (a.entry or a.allow_partial) and path.suffix != '.py':
        raise ValueError('--entry and --allow-partial require a Python source file')
    if path.suffix == '.pt2':
        if not a.netron or a.module or a.shapes or a.export or a.fx:
            raise ValueError('Existing .pt2 supports --netron only')
        return {'source':str(path), 'evidence':'existing graph'}, path
    run = a.shapes or a.export or a.fx or a.netron
    if path.suffix == '.py':
        if run:
            raise ValueError('Python files are static-only')
        if a.entry:
            if a.tree or a.module:
                raise ValueError('Choose --entry or a structure inspection for Python source')
            chart, omission = source_flow.read_flow(path, a.entry, allow_partial=a.allow_partial)
            data = dict(source=str(path), entry=a.entry, evidence=source_flow.EVIDENCE,
                        mermaid=source_flow.render(chart, omission, a.max_nodes))
            if omission:
                data['omitted_source'] = omission
            return data, None
        return source_parser.parse(path, allow_partial=a.allow_partial, module=a.module), None
    data = config_reader.metadata(path)
    if not (a.tree or a.mermaid or a.module or run or a.weights):
        return data, None
    if a.netron and path.suffix == '.safetensors' and not (a.module or a.shapes or a.export or a.fx):
        return data, path
    if run and not a.weights:
        raise ValueError('Execution requires --weights with trusted local Safetensors')
    if (a.export or a.netron) and not a.out:
        raise ValueError('Supply --out for an export')
    directory = path if path.is_dir() else path.parent
    if 'config' not in data:
        raise ValueError('No configuration. Use --config --json for metadata only.')
    model, versions = module_tree.load(directory, a.weights)
    if a.module:
        try:
            model = model.get_submodule(a.module)
        except AttributeError as e:
            raise ValueError('Unknown module. Examples: '+', '.join(n for n,_ in list(model.named_modules())[1:18])) from e
    data.update(modules=module_tree.describe(model, a.expand, a.with_params),
                evidence='local weights' if a.weights else 'configuration (meta)',
                module=a.module, versions=versions)
    graph = None
    if a.fx:
        import torch
        try:
            data['fx'] = str(torch.fx.symbolic_trace(model).graph)
        except Exception as e:
            data['unresolved'].append('FX: '+str(e))
    if a.shapes or a.export or a.netron:
        from model_tools import shape_tracer, graph_exporter
        if not a.inputs:
            raise ValueError('Supply --inputs JSON with keyword tensor specs')
        spec = shape_tracer.inputs(a.inputs, model)
        if a.shapes:
            data['observed'] = shape_tracer.observe(model, spec)
        if a.export or a.netron:
            a.out.mkdir(parents=True, exist_ok=True)
            graph = a.out / 'graph.pt2'
            data['export'] = graph_exporter.export(model, spec, graph)
    return data, graph if a.netron else None


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('path', type=Path)
    for flag in 'tree config mermaid json with-params weights shapes fx export netron'.split():
        p.add_argument('--'+flag, action='store_true')
    p.add_argument('--out', type=Path)
    p.add_argument('--module', default='')
    p.add_argument('--expand', type=int, default=0)
    p.add_argument('--inputs', type=Path)
    p.add_argument('--entry', help='Draw static Python control flow for a qualified function or method')
    p.add_argument('--max-nodes', type=int, default=250, help='Maximum number of nodes with --entry')
    p.add_argument('--allow-partial', action='store_true',
                   help='Recover a syntactically valid Python prefix if parsing fails')
    a = p.parse_args()
    if a.max_nodes < 1:
        p.error('--max-nodes must be positive')
    data, viewer = inspect(a)
    outputs = {}
    if a.entry:
        output_graph = 'flow.mmd'
        outputs[output_graph] = data.pop('mermaid')
    elif a.mermaid:
        if 'modules' not in data:
            raise ValueError('This input has no verified module tree')
        output_graph = 'tree.mmd'
        outputs['tree.mmd'] = mermaid_renderer.render(data)
    else:
        output_graph = None
    if a.json or not output_graph or a.shapes or a.fx:
        outputs['structure.json'] = json.dumps(data, ensure_ascii=False, indent=2)
    if a.out:
        a.out.mkdir(parents=True, exist_ok=True)
        for name in outputs:
            if (a.out/name).exists():
                raise FileExistsError(a.out/name)
        for name, content in outputs.items():
            with (a.out/name).open('x', encoding='utf-8') as f:
                f.write(content+'\n')
            print(a.out/name)
    elif a.json and output_graph:
        data['mermaid'] = outputs[output_graph]
        print(json.dumps(data, ensure_ascii=False, indent=2))
    elif not viewer or a.json:
        print('\n'.join(outputs.values()))
    if viewer:
        from model_tools.netron_viewer import view
        view(viewer)
    if data.get('omitted_source'):
        print(source_parser.partial_notice(data['omitted_source']), file=sys.stderr)
    if a.fx and data.get('unresolved'):
        print('Unresolved:', data['unresolved'], file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as exc:
        sys.exit(f'{type(exc).__name__}: {exc}')

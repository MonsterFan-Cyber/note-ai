"""Syntactic relationships only. Never import the target."""
import ast
import tokenize


PARTIAL_EVIDENCE = 'Partial source: trailing statements were omitted.'


def read_tree(path, *, allow_partial=False):
    """Read the AST and, if requested, recover a syntactically valid prefix."""
    with tokenize.open(path) as f:
        source = f.read()
    try:
        return ast.parse(source, filename=str(path)), None
    except SyntaxError as original:
        if not allow_partial:
            raise ValueError(f'{original}. Use --allow-partial to try the valid source prefix.') from original
        lines = source.split('\n')
        stop = min(len(lines), (original.lineno or 1) - 1)
        while stop > 0:
            try:
                tree = ast.parse('\n'.join(lines[:stop]) + '\n', filename=str(path))
            except SyntaxError as error:
                # The cut can leave an open suite, expression or string.
                stop = min(stop - 1, (error.lineno or 1) - 1)
                continue
            if tree.body:
                return tree, dict(last_line=stop, error_line=original.lineno,
                                  reason=original.msg)
            break
        raise ValueError(f'No syntactically valid source prefix with statements: {original}') from original


def partial_notice(omission):
    return (f'Partial source: only lines 1–{omission["last_line"]} parsed. '
            f'Syntax error at line {omission["error_line"]}: {omission["reason"]}.')


def parse(path, *, allow_partial=False, module=''):
    root, omission = read_tree(path, allow_partial=allow_partial)
    classes = [node for node in root.body if isinstance(node, ast.ClassDef)]
    if module:
        classes = [cls for cls in classes if cls.name == module]
        if len(classes) != 1:
            scope = 'the recovered source prefix' if omission else 'the source'
            raise ValueError(f'Expected one top-level class named {module!r} in {scope}')
    rows = [{'path': '', 'type': path.name}]
    calls, unknown = [], []
    for cls in classes:
        rows.append(dict(path=cls.name, type='class', line=cls.lineno,
                         bases=[ast.unparse(x) for x in cls.bases]))
        for fn in cls.body:
            if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for node in ast.walk(fn):
                if isinstance(node, ast.Call):
                    target = ast.unparse(node.func)
                    calls.append(dict(caller=cls.name+'.'+fn.name, target=target, line=node.lineno))
                    if target in ('setattr', 'getattr', 'eval') or not isinstance(node.func, (ast.Name, ast.Attribute)):
                        unknown.append(node.lineno)
                if fn.name != '__init__' or not isinstance(node, (ast.Assign, ast.AnnAssign)):
                    continue
                for t in getattr(node, 'targets', None) or [node.target]:
                    if isinstance(t, ast.Attribute) and ast.unparse(t.value) == 'self':
                        v = node.value
                        kind = ast.unparse(v.func) if isinstance(v, ast.Call) else None
                        rows.append(dict(path=cls.name+'.'+t.attr, type=kind, line=node.lineno))
                        if kind is None:
                            unknown.append(node.lineno)
    data = dict(source=str(path), evidence='static assignments (not execution)', modules=rows,
                calls=calls, unresolved=sorted(set(unknown)))
    if module:
        data['module'] = module
    if omission:
        data['omitted_source'] = omission
    return data

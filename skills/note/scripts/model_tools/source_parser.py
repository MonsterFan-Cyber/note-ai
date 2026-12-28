"""Syntactic relationships only. Never import the target."""
import ast
import tokenize


def parse(path):
    with tokenize.open(path) as f:
        root = ast.parse(f.read(), filename=str(path))
    rows = [{'path': '', 'type': path.name}]
    calls, unknown = [], []
    for cls in root.body:
        if not isinstance(cls, ast.ClassDef):
            continue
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
    return dict(source=str(path), evidence='static assignments (not execution)', modules=rows,
                calls=calls, unresolved=sorted(set(unknown)))

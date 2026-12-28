def export(model, kwargs, path):
    import torch
    from torch.utils._pytree import tree_flatten
    if path.exists():
        raise FileExistsError(path)
    with torch.no_grad():
        expected = model(**kwargs)
        graph = torch.export.export(model, (), kwargs=kwargs)
        with path.open('xb') as f:
            torch.export.save(graph, f)
        actual = torch.export.load(path).module()(**kwargs)
        torch.testing.assert_close(tree_flatten(actual)[0], tree_flatten(expected)[0])
    return dict(file=str(path), verified=True, constraints=str(graph.range_constraints),
                inputs={k:[list(v.shape), str(v.dtype)] for k,v in kwargs.items()})

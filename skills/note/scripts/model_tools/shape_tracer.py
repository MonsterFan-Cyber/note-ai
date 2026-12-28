import json
import math


def inputs(spec, model):
    import torch
    args = {}
    budget = 16_000_000
    for key, entry in json.loads(spec.read_text(encoding='utf-8')).items():
        shape = entry['shape']
        budget -= math.prod(shape)
        if budget < 0 or any(type(x) is not int or x < 0 for x in shape):
            raise ValueError('Invalid or excessive input size')
        dtype = {'float': next(model.parameters(), torch.empty(0)).dtype,
                 'int64': torch.int64, 'bool': torch.bool}[entry.get('dtype', 'float')]
        args[key] = torch.full(shape, entry.get('fill', 0), dtype=dtype)
    return args


def observe(model, kwargs):
    import torch
    def shape(x):
        if isinstance(x, torch.Tensor):
            return {'shape': list(x.shape), 'dtype': str(x.dtype)}
        if isinstance(x, (list, tuple)):
            return [shape(v) for v in x]
        if isinstance(x, dict):
            return {k:shape(v) for k,v in x.items()}
        return None
    records, handles = [], []
    try:
        for name, mod in model.named_modules():
            def hook(module, args, kw, out, name=name):
                records.append(dict(path=name, args=shape(args), kwargs=shape(kw), output=shape(out)))
            handles.append(mod.register_forward_hook(hook, with_kwargs=True))
        with torch.no_grad():
            model(**kwargs)
    finally:
        for h in handles:
            h.remove()
    return dict(mode='eval', input=shape(kwargs), calls=records)

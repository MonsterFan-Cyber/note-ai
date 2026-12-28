def load(directory, weights=False):
    import torch
    import transformers as hf
    cfg = hf.AutoConfig.from_pretrained(str(directory), local_files_only=True, trust_remote_code=False)
    names = getattr(cfg, 'architectures', None) or []
    # Only built-in Transformers classes. Never import a class from the project.
    cls = getattr(hf, names[0], None) if names else None
    if not isinstance(cls, type) or not issubclass(cls, hf.PreTrainedModel):
        cls = hf.AutoModel
    if weights:
        model = cls.from_pretrained(str(directory), config=cfg, local_files_only=True,
                                    trust_remote_code=False, use_safetensors=True)
    else:
        with torch.device('meta'):
            model = cls.from_config(cfg, trust_remote_code=False) if cls is hf.AutoModel else cls(cfg)
    return model.eval(), dict(torch=str(torch.__version__), transformers=hf.__version__)


def describe(model, expand, counts):
    import torch
    rows = []
    for name, mod in model.named_modules():
        params = dict(mod.named_parameters(recurse=False))
        buffers = dict(mod.named_buffers(recurse=False))
        row = dict(path=name, type=type(mod).__name__,
                   parameters={k:list(v.shape) for k,v in params.items()},
                   buffers={k:list(v.shape) for k,v in buffers.items()})
        if counts:
            row['direct_parameters'] = sum(p.numel() for p in params.values())
        if isinstance(mod, (torch.nn.ModuleList, torch.nn.Sequential)) and len(mod) >= 3:
            signatures = {(type(m), tuple((k, tuple(v.shape)) for k,v in m.named_parameters())) for m in mod}
            if len(signatures) == 1:
                if not 0 <= expand < len(mod):
                    raise ValueError('Invalid expansion index for ' + name)
                row.update(repeated=len(mod), expanded=expand)
        rows.append(row)
    return rows

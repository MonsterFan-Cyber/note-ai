"""Read local headers without loading model code or tensor data."""
import json
import struct


def metadata(path):
    config = path / 'config.json' if path.is_dir() else path
    data = {'source': str(path), 'evidence': 'metadata', 'tensors': {}, 'unresolved': []}
    if config.name == 'config.json' and config.is_file():
        data['config'] = json.loads(config.read_text(encoding='utf-8'))
    index = path / 'model.safetensors.index.json' if path.is_dir() else path
    if index.name.endswith('.index.json') and index.is_file():
        data['weight_map'] = json.loads(index.read_text(encoding='utf-8'))['weight_map']
    files = sorted(path.glob('*.safetensors')) if path.is_dir() else [path]
    for file in files:
        if file.suffix != '.safetensors':
            continue
        with file.open('rb') as f:
            length, = struct.unpack('<Q', f.read(8))
            if length > min(file.stat().st_size - 8, 100_000_000):
                raise ValueError('Invalid Safetensors header length')
            header = json.loads(f.read(length))
        for name, item in header.items():
            if name != '__metadata__':
                if name in data['tensors']:
                    raise ValueError('Duplicate tensor name: ' + name)
                data['tensors'][name] = dict(shape=item['shape'], dtype=item['dtype'], file=file.name)
    if not (data.get('config') or data.get('weight_map') or data['tensors']):
        raise ValueError('No local config or tensor metadata found')
    return data

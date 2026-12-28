import html

from .source_parser import PARTIAL_EVIDENCE


PALETTE = {
    'data': ('#5F6877', '#3F4854'),
    'layer': ('#54509F', '#484284'),
    'norm': ('#8B7DA6', '#333'),
    'op': ('#4A6B7A', '#2D4A58'),
    'loss': ('#8B4A4A', '#6B3030'),
    'attention': ('#A67C52', '#7A5B38'),
    'embedding': ('#4D7A6B', '#2D5A4A'),
}


def class_def(name, category):
    fill, stroke = PALETTE[category]
    return f'  classDef {name} fill:{fill},stroke:{stroke},color:#fff'


class Flowchart:
    def __init__(self):
        self.nodes = []
        self.edges = []

    def node(self, label, category='op', *, decision=False):
        node_id = f'n{len(self.nodes)}'
        text = '<br/>'.join(html.escape(line) for line in label.splitlines())
        shape = f'{{"{text}"}}' if decision else f'["{text}"]'
        self.nodes.append((f'  {node_id}{shape}:::{category}', category))
        return node_id

    def connect(self, source, target, label='', *, dashed=False):
        arrow = '-.->' if dashed else '-->'
        detail = f'|"{html.escape(label)}"|' if label else ''
        self.edges.append(f'  {source} {arrow}{detail} {target}')

    def render(self, evidence):
        categories = dict.fromkeys(category for _, category in self.nodes)
        lines = ['flowchart TD', f'  %% {evidence}']
        lines.extend(class_def(category, category) for category in categories)
        lines.extend(node for node, _ in self.nodes)
        lines.extend(self.edges)
        return '\n'.join(lines)


def render(data):
    lines = ['flowchart TD', class_def('module', 'layer')]
    if data.get('omitted_source'):
        lines.insert(1, f'  %% {PARTIAL_EVIDENCE}')
    ids, collapsed = {}, {}
    rows_by_path = {}
    for row in data['modules']:
        rows_by_path.setdefault(row['path'], []).append(row)
    for i, (path, rows) in enumerate(rows_by_path.items()):
        if any(path.startswith(prefix) and path[len(prefix):].split('.')[0] != str(idx)
               for prefix, idx in collapsed.items()):
            continue
        row = rows[0]
        # Preserve all assignments in JSON, but draw only constructor-call
        # candidates and their class. Include alternate values for those candidates.
        if 'line' in row and '.' in path and not any(item['type'] for item in rows):
            continue
        parent, _, short = path.rpartition('.')
        label = (short + ' · ' if short else '') + (row['type'] or '?')
        if not path and data.get('omitted_source'):
            label += ' · partial source prefix'
        if len(rows) > 1:
            candidates = dict.fromkeys(candidate['type'] or '?' for candidate in rows)
            label = f"{short} · assignments: {' / '.join(candidates)}"
        if 'weight' in row.get('parameters', {}):
            label += ' W[' + ','.join(map(str, row['parameters']['weight'])) + ']'
        if 'repeated' in row:
            label += ' × ' + str(row['repeated'])
            collapsed[path+'.' if path else ''] = row['expanded']
        if 'direct_parameters' in row:
            label += ' params=' + str(row['direct_parameters'])
        lines.append(f'  n{i}["{html.escape(label)}"]:::module')
        if path:
            lines.append(f'  n{ids[parent]} --> n{i}')
        ids[path] = i
    return '\n'.join(lines)

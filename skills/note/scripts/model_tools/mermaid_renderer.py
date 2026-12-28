import html


def render(data):
    lines = ['flowchart TD']
    ids, collapsed = {}, {}
    rows_by_path = {}
    for row in data['modules']:
        rows_by_path.setdefault(row['path'], []).append(row)
    for i, (path, rows) in enumerate(rows_by_path.items()):
        if any(path.startswith(prefix) and path[len(prefix):].split('.')[0] != str(idx)
               for prefix, idx in collapsed.items()):
            continue
        row = rows[0]
        parent, _, short = path.rpartition('.')
        label = (short + ' · ' if short else '') + (row['type'] or '?')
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
        lines.append(f'  n{i}["{html.escape(label)}"]')
        if path:
            lines.append(f'  n{ids[parent]} --> n{i}')
        ids[path] = i
    return '\n'.join(lines)

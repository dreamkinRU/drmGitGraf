"""Parse resolver output supplied by a host; structural validation is not provenance."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Resolution:
    features: tuple
    edges: tuple

def parse_resolution(document):
    if document.get('version') != 1 or not isinstance(document.get('resolve'), dict):
        raise ValueError('full Cargo metadata required')
    packages = [p['id'] for p in document['packages']]
    nodes = document['resolve']['nodes']
    ids = [n['id'] for n in nodes]
    if len(set(packages)) != len(packages) or len(set(ids)) != len(ids) or set(ids) != set(packages):
        raise ValueError('incomplete resolver graph')
    features, edges = [], []
    for node in nodes:
        if not isinstance(node['features'], list) or not all(isinstance(f,str) for f in node['features']):
            raise ValueError('invalid resolved features')
        features.append((node['id'], tuple(sorted(node['features']))))
        for dep in node['deps']:
            if dep['pkg'] not in ids:
                raise ValueError('unknown resolved dependency')
            for kind in dep['dep_kinds']:
                edges.append((node['id'], dep['pkg'], dep['name'], kind['kind'], kind['target']))
    return Resolution(tuple(features), tuple(edges))

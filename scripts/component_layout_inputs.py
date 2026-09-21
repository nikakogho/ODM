"""Strict provisional component mass-layout inputs, not a dynamics initializer.

Uniform-box inertia is always an assumed mass distribution. A measured outer
dimension does not prove uniform density or a measured inertia tensor.
"""
import json
from scripts import mass_properties as mass


def exact(value, keys):
    if not isinstance(value, dict) or set(value) != set(keys):
        raise ValueError('Exact documented object fields required')


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result: raise ValueError('Duplicate JSON key')
        result[key] = value
    return result


def provenance(value):
    exact(value, ('status', 'source'))
    if value['status'] not in ('assumed', 'published', 'measured') or not isinstance(value['source'], str) or not value['source'].strip():
        raise ValueError('Explicit provenance status and nonempty source required')


def parse(raw):
    if not isinstance(raw, bytes) or len(raw) > 1048576:
        raise ValueError('UTF-8 layout JSON bytes within 1 MiB required')
    try:
        doc = json.loads(raw.decode('utf-8'), object_pairs_hook=unique,
                         parse_constant=lambda _: (_ for _ in ()).throw(ValueError('Finite JSON required')))
    except (UnicodeError, RecursionError) as error:
        raise ValueError('Bounded UTF-8 JSON required') from error
    exact(doc, ('schema', 'name', 'units', 'components', 'envelope'))
    if doc['schema'] != 'component-mass-layout-v1' or doc['units'] != 'kg-m-radians' or not isinstance(doc['name'], str) or not doc['name'].strip():
        raise ValueError('Named component mass layout with SI units required')
    if not isinstance(doc['components'], list) or not 1 <= len(doc['components']) <= 128:
        raise ValueError('One to 128 explicit components required')
    components = []; names = set()
    for item in doc['components']:
        exact(item, ('name', 'mass_kg', 'center_m', 'rotation', 'inertia', 'provenance'))
        name = item['name']
        if not isinstance(name, str) or not name.strip() or name in names:
            raise ValueError('Unique nonempty component names required')
        names.add(name)
        exact(item['provenance'], ('mass_kg', 'center_m', 'rotation', 'inertia'))
        for entry in item['provenance'].values(): provenance(entry)
        inertia = item['inertia']
        if not isinstance(inertia, dict): raise ValueError('Explicit inertia method required')
        if inertia.get('method') == 'uniform_box':
            exact(inertia, ('method', 'full_dimensions_m', 'density_assumption'))
            if inertia['density_assumption'] != 'uniform' or item['provenance']['inertia']['status'] != 'assumed':
                raise ValueError('Uniform-box inertia must explicitly remain an assumed mass distribution')
            tensor = mass.box_inertia(item['mass_kg'], inertia['full_dimensions_m'])
        elif inertia.get('method') == 'tensor':
            exact(inertia, ('method', 'com_tensor_kg_m2'))
            tensor = mass.inertia_tensor(inertia['com_tensor_kg_m2'])
        else:
            raise ValueError('Supported explicit inertia method required')
        components.append(mass.Component(item['mass_kg'], item['center_m'], tensor, item['rotation']))
    aggregate = mass.combine(components)
    envelope = doc['envelope']; screen = None
    if envelope is not None:
        exact(envelope, ('full_dimensions_m', 'center_m', 'provenance'))
        exact(envelope['provenance'], ('full_dimensions_m', 'center_m'))
        for entry in envelope['provenance'].values(): provenance(entry)
        screen = mass.box_screen(aggregate, envelope['full_dimensions_m'], envelope['center_m'])
    return dict(components=tuple(components), aggregate=aggregate, envelope_screen=screen,
                scope='Mass properties only. No collision/strength check, selected BOM, rotor ownership conversion or initialized dynamics.'), doc

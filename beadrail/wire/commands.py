"""Validate the operator protocol before accessing a station."""
from ..contracts import AssayError, identity


FIELDS = {
    'open': {'name', 'destination'}, 'feed': {'name', 'fragment'}, 'finish': {'name'},
    'card': {'name', 'number'}, 'raw': {'name', 'start', 'end'}, 'ribbon': {'name'},
    'quote': {'job', 'name', 'start', 'count'}, 'pull': {'job'}, 'paper': {'job'},
    'window': {'job', 'first', 'count'}, 'sources': {'job'}, 'receipt': {'job'},
    'rail': {'name', 'first', 'count'}, 'box': {'number'}, 'find': {'mark', 'limit'},
    'delivery': {'name', 'number'}, 'locate': {'name', 'position'}, 'beads': {'name', 'first', 'count'},
    'compare': {'job'}, 'specimen': {'box', 'index'}, 'census': {'mark'}, 'assortment': {'first', 'count'},
    'status': set(), 'audit': set(), 'traffic': set(),
}


def command(record):
    op = record.get('op')
    if not isinstance(op, str) or op not in FIELDS:
        raise AssayError('unknown_operation')
    values = {key: value for key, value in record.items() if key not in ('op', 'station')}
    if values.keys() != FIELDS[op]:
        raise AssayError('wrong_fields')
    station = identity(record.get('station', 'bench'))
    for field in ('name', 'job'):
        if field in values:
            identity(values[field])
    return station, op, values

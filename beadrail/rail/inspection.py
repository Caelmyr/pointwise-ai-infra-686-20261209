"""Reconcile confirmed deliveries against physical samples already inside boxes."""
from collections import Counter

from ..contracts import MAX_READ, integer, stamp


def census(bench, mark):
    if mark is not None:
        stamp(mark)
    views = []
    for track in bench.tracks:
        values = {'received': 0, 'boxed': 0, 'waiting': 0}
        for index, bead in enumerate(track.arrived):
            if mark is None or bead.mark == mark:
                values['received'] += 1
                target = 'boxed' if index < track.taken else 'waiting'
                values[target] += 1
        views.append({'lane': track.name, **values})
    return {'census': mark, 'rails': views, 'boxes': len(bench.boxes)}


def assortment(bench, first, count):
    integer(first, 0, 2 ** 31 - 1, 'bad_box')
    integer(count, 0, MAX_READ, 'count_limit')
    views = []
    for archived in bench.boxes[first:first+count]:
        actual = Counter(bead.mark for _, bead in archived.stored)
        rails = Counter(track for track, _ in archived.stored)
        views.append({'box': archived.number, 'ticket': archived.ticket, 'marks': dict(actual),
                      'lanes': dict(rails), 'size': len(archived.stored)})
    return {'assortment': [first, first + count], 'boxes': views}


def specimen(bench, box, index):
    integer(box, 0, 2 ** 31 - 1, 'bad_box')
    integer(index, 0, MAX_READ - 1, 'outside_box')
    details = {'specimen': [box, index]}
    if box >= len(bench.boxes):
        return {**details, 'state': 'unknown_box'}
    secured = bench.boxes[box]
    if index >= len(secured.stored):
        return {**details, 'state': 'outside_box'}
    lane, bead = secured.stored[index]
    return {**details, 'state': 'read', 'ticket': secured.ticket, 'lane': lane,
            'actual': bead.view(), 'expected': secured.requirement[index]}

"""Relate actual deliveries to the card positions visible to a sampling operator."""
from dataclasses import dataclass

from ..contracts import AssayError, MAX_MARKS, MAX_READ, integer


@dataclass(frozen=True, slots=True)
class Delivery:
    start: int
    end: int
    first_card: int
    card_count: int
    first_bead: int
    bead_count: int

    def view(self, number, tape):
        return {'delivery': number, 'ribbon': tape.name, 'start': self.start, 'end': self.end,
                'first_card': self.first_card, 'card_count': self.card_count,
                'first_bead': self.first_bead, 'bead_count': self.bead_count,
                'raw': tape.raw[self.start:self.end].decode('ascii')}


def delivery(tape, number):
    integer(number, 0, len(tape.raw), 'bad_delivery')
    if number >= len(tape.deliveries):
        return {'delivery': number, 'ribbon': tape.name, 'state': 'missing'}
    return {'state': 'read', **tape.deliveries[number].view(number, tape)}


def bead_window(tape, first, count):
    integer(first, 0, MAX_MARKS, 'outside_ribbon')
    integer(count, 0, MAX_READ, 'count_limit')
    span = tape.beads[first:first+count]
    return {'beads': tape.name, 'first': first, 'count': len(span), 'confirmed': len(tape.beads),
            'range': [first, first + len(span)], 'marks': [bead.view() for bead in span]}


def card_at(tape, position):
    integer(position, 0, len(tape.raw), 'outside_tape')
    start, end = 0, len(tape.cards)
    while start < end:
        midpoint = (start + end) // 2
        if tape.cards[midpoint].offset <= position:
            start = midpoint + 1
        else:
            end = midpoint
    if start:
        candidate = tape.cards[start - 1]
        if position < candidate.offset + len(candidate.raw):
            return {'locate': tape.name, 'offset': position, 'state': 'read', **candidate.view()}
    if position == len(tape.raw):
        raise AssayError('outside_tape')
    return {'locate': tape.name, 'offset': position, 'state': 'unconfirmed'}

"""Read the actual outfeed boxes and current lane heads after taking samples."""
from dataclasses import dataclass

from ..contracts import LANES, MAX_READ, integer, lane, stamp
from .selection import choose
from .track import Track


@dataclass(slots=True)
class Box:
    ticket: str
    number: int
    stored: tuple
    requirement: tuple

    def view(self):
        result = [{'lane': bin_, **bead.view()} for bin_, bead in self.stored]
        correct = all(bead.mark == expected for (_, bead), expected in zip(self.stored, self.requirement))
        return {'box': self.number, 'ticket': self.ticket, 'matches': correct,
                'order': self.requirement, 'samples': result}


class Sampling:
    def __init__(self):
        self.tracks = tuple(Track(name) for name in LANES)
        self.closed = {}
        self.boxes = []

    def deliver(self, name, beads):
        if name != 'reference':
            self.tracks[LANES.index(lane(name))].deliver(beads)

    def snapshot(self):
        return [track.status() for track in self.tracks]

    def pull(self, job, ticket):
        old = self.closed.get(job)
        if old is not None:
            return {'pull': job, 'state': 'already_taken', **old.view()}
        if ticket is None:
            return {'pull': job, 'state': 'unknown_paper'}
        wanted = ticket.wanted
        selection = choose(*self.tracks, wanted)
        if selection is None:
            return {'pull': job, 'state': 'held'}
        consumed = [0, 0]
        actual = []
        for number in selection:
            track = self.tracks[number]
            actual.append((track.name, track.get(consumed[number])))
            consumed[number] += 1
        archived = Box(job, len(self.boxes), tuple(actual), wanted)
        for track, use in zip(self.tracks, consumed):
            track.taken += use
        self.boxes.append(archived)
        self.closed[job] = archived
        return {'pull': job, 'state': 'taken', **archived.view(), 'remaining': self.snapshot()}

    def rail(self, name, first, count):
        return self.tracks[LANES.index(lane(name))].at(first, count)

    def box(self, number):
        integer(number, 0, 2 ** 31 - 1, 'bad_box')
        if number >= len(self.boxes):
            return {'box': number, 'state': 'unknown_box'}
        return {'state': 'sealed', **self.boxes[number].view()}

    def receipt(self, job):
        box = self.closed.get(job)
        if box is None:
            return {'receipt': job, 'state': 'missing'}
        return {'receipt': job, 'state': 'sealed', **box.view()}

    def find(self, mark, limit):
        stamp(mark)
        integer(limit, 1, MAX_READ, 'count_limit')
        receipts = []
        for track in self.tracks:
            remaining = []
            for position in range(track.taken, len(track.arrived)):
                bead = track.arrived[position]
                if bead.mark == mark:
                    remaining.append({'relative': position - track.taken, **bead.view()})
                    if len(remaining) == limit:
                        break
            receipts.append({'lane': track.name, 'candidates': remaining})
        return {'find': mark, 'rails': receipts}

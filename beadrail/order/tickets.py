"""Issue immutable sample requests from a reference ribbon's physical marks."""
from dataclasses import dataclass

from ..contracts import AssayError, MAX_MARKS, MAX_READ, integer


@dataclass(frozen=True, slots=True)
class Ticket:
    job: str
    ribbon: str
    start: int
    count: int
    reference: tuple

    def view(self):
        return {'quote': self.job, 'state': 'issued', 'ribbon': self.ribbon,
                'start': self.start, 'count': self.count, 'marks': [bead.view() for bead in self.reference]}

    @property
    def wanted(self):
        return tuple(bead.mark for bead in self.reference)


class Tickets:
    def __init__(self, ribbons):
        self.ribbons = ribbons
        self.issued = {}

    def quote(self, job, name, start, count):
        integer(start, 0, MAX_MARKS - 1, 'outside_ribbon')
        integer(count, 1, min(MAX_READ, MAX_MARKS - start), 'count_limit')
        old = self.issued.get(job)
        if old is not None:
            if (old.ribbon, old.start, old.count) != (name, start, count):
                return {'quote': job, 'state': 'different_paper'}
            return old.view()
        tape = self.ribbons.get(name)
        if tape.destination != 'reference':
            raise AssayError('reference_required')
        if start + count > len(tape.beads):
            return {'quote': job, 'state': 'waiting_for_stamp'}
        issued = Ticket(job, name, start, count, tuple(tape.beads[start:start + count]))
        self.issued[job] = issued
        return issued.view()

    def paper(self, job):
        ticket = self.issued.get(job)
        if ticket is None:
            return {'paper': job, 'state': 'unknown_paper'}
        answer = ticket.view()
        answer.pop('quote')
        return {'paper': job, **answer}

    def inventory(self):
        return [{key: getattr(ticket, key) for key in ('job', 'ribbon', 'start', 'count')}
                for ticket in self.issued.values()]

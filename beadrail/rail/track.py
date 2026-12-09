"""One physical lane retains original identities at every delivered position."""
from ..contracts import AssayError, MAX_MARKS, MAX_READ, integer


class Track:
    def __init__(self, name):
        self.name = name
        self.arrived = []
        self.taken = 0

    def __len__(self):
        return len(self.arrived) - self.taken

    def deliver(self, marks):
        if len(self.arrived) + len(marks) > MAX_MARKS:
            raise AssayError('rail_limit')
        self.arrived.extend(marks)

    def peak(self):
        if self.taken == len(self.arrived):
            return None
        return self.arrived[self.taken]

    def get(self, index):
        return self.arrived[self.taken + index]

    def at(self, first, count):
        integer(first, 0, len(self), 'outside_rail')
        integer(count, 0, MAX_READ, 'count_limit')
        start = self.taken + first
        return {'rail': self.name, 'seen': len(self.arrived), 'taken': self.taken, 'first': first,
                'remaining': len(self), 'beads': [mark.view() for mark in self.arrived[start:start + count]]}

    def status(self):
        head = self.peak()
        return {'lane': self.name, 'next': None if head is None else head.view(), 'taken': self.taken,
                'seen': len(self.arrived), 'remaining': len(self)}

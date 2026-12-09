"""Select the requested order of sample stamps from the feeding rails."""


def choose(left, right, wanted):
    first = second = 0
    choices = []
    for mark in wanted:
        if first < len(left) and left.arrived[first].mark == mark:
            choices.append(0)
            first += 1
        elif second < len(right) and right.arrived[second].mark == mark:
            choices.append(1)
            second += 1
        else:
            return None
    return tuple(choices)

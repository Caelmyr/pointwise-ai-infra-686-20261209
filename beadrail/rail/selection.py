"""Select the requested order of sample stamps from the feeding rails.

A pull may only pop the current head of a lane.  The requested ticket is an
ordered sequence of marks, so a compliant plan is an interleaving of prefixes
of the two remaining queues whose marks reproduce the ticket order.  Any such
plan is accepted.  The left-first greedy plan is used whenever it succeeds so
the physical choice stays deterministic and matches the natural desk order;
when greedy paints into a corner a complete bitset reachability search finds
any other compliant interleaving (or proves the box must wait).
"""

_REV_BYTE = bytes(int(f'{byte:08b}'[::-1], 2) for byte in range(256))


def _reverse_bits(value, width):
    """Reverse the low ``width`` bits of ``value`` (bit p moves to width-1-p)."""
    if width <= 0:
        return 0
    byte_count = (width + 7) // 8
    raw = value.to_bytes(byte_count, 'big')
    reversed_bytes = bytes(_REV_BYTE[byte] for byte in reversed(raw))
    reversed_wide = int.from_bytes(reversed_bytes, 'big')
    return reversed_wide >> (8 * byte_count - width)


def _greedy(left, right, wanted):
    """Left-first head matching without any look-ahead."""
    used = [0, 0]
    tracks = (left, right)
    choices = []
    for mark in wanted:
        picked = -1
        for lane_index in (0, 1):
            track = tracks[lane_index]
            absolute = track.taken + used[lane_index]
            if absolute < len(track.arrived) and track.arrived[absolute].mark == mark:
                picked = lane_index
                break
        if picked < 0:
            return None
        choices.append(picked)
        used[picked] += 1
    return tuple(choices)


def _complete(left, right, wanted):
    """Find any head-only interleaving via bitset reachability.

    At depth ``i`` (``i`` marks matched), bit ``a`` of ``reach`` is set when
    ``a`` left beads and ``i-a`` right beads can have been taken.  Layers are
    retained to reconstruct one plan, preferring the left lane on ties.
    """
    left_beads = left.arrived
    right_beads = right.arrived
    left_base = left.taken
    right_base = right.taken
    left_length = len(left_beads) - left_base
    right_length = len(right_beads) - right_base
    size = len(wanted)

    left_masks = {}
    for a in range(left_length):
        mark = left_beads[left_base + a].mark
        left_masks[mark] = left_masks.get(mark, 0) | (1 << a)
    right_masks = {}
    for b in range(right_length):
        mark = right_beads[right_base + b].mark
        right_masks[mark] = right_masks.get(mark, 0) | (1 << b)

    layers = [1]  # depth 0: a == 0
    reach = 1
    for depth, mark in enumerate(wanted):
        following = (reach & left_masks.get(mark, 0)) << 1
        right_positions = right_masks.get(mark, 0) & ((1 << (depth + 1)) - 1)
        right_sources = _reverse_bits(right_positions, depth + 1)
        following |= reach & right_sources
        reach = following
        layers.append(reach)
        if not reach:
            return None

    endpoint = reach & -reach  # lowest set bit: deterministic endpoint
    a = endpoint.bit_length() - 1
    choices = [0] * size
    for depth in range(size, 0, -1):
        mark = wanted[depth - 1]
        left_previous = a - 1
        if (left_previous >= 0 and (layers[depth - 1] >> left_previous) & 1
                and left_masks.get(mark, 0) & (1 << left_previous)):
            choices[depth - 1] = 0
            a = left_previous
            continue
        b_previous = (depth - 1) - a
        if (b_previous >= 0 and (layers[depth - 1] >> a) & 1
                and right_masks.get(mark, 0) & (1 << b_previous)):
            choices[depth - 1] = 1
            continue
        return None  # reconstruction should never fail for a reachable endpoint
    return tuple(choices)


def choose(left, right, wanted):
    plan = _greedy(left, right, wanted)
    if plan is not None:
        return plan
    return _complete(left, right, wanted)

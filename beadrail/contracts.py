"""Shared limits for the two sampling chutes and their measuring cards."""
import re


LANES = ('left', 'right')
MAX_CARD = 4096
MAX_CARDS = 4096
MAX_MARKS = 8192
MAX_READ = 2048
MARK = re.compile(r'[A-Z][0-9]{1,3}\Z')


class AssayError(ValueError):
    pass


def integer(value, low, high, reason):
    if type(value) is not int or not low <= value <= high:
        raise AssayError(reason)
    return value


def identity(value):
    if not isinstance(value, str) or not 1 <= len(value) <= 160 or any(
        ord(ch) < 32 or 0xD800 <= ord(ch) <= 0xDFFF for ch in value
    ):
        raise AssayError('bad_name')
    return value


def stamp(value):
    if not isinstance(value, str) or not MARK.fullmatch(value):
        raise AssayError('bad_stamp')
    return value


def lane(value):
    if value not in LANES:
        raise AssayError('unknown_lane')
    return value

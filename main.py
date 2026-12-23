"""Fastest run-length decoder in Python 3.13 (stdlib only).

The input file holds one line of letter+count pairs, e.g. ``a3b2c1``;
the output is the expanded text (``aaabbc``) plus a single newline.
Scoring is CPU time over hidden tests, import cost included, so this
program imports only ``os`` (already loaded by the interpreter) and
``operator.mul`` (likewise), and keeps every hot loop in C.

Benchmarked method (72k-pair and 100k-pair public examples, local
timings; a regex version and plain ``map(int, ...)`` were both far
slower, and importing ``re`` alone is expensive):

1. Letters: translate every digit to a space and ``split``.  That
   yields the one-byte letter tokens directly, built entirely in C.
2. Counts, common case: translate the data keeping only the digits,
   mapping each digit character to its numeric value, and deleting
   the letters.  When every count is a single digit, those value
   bytes *are* the counts -- iterating a ``bytes`` object yields the
   ints, so no token objects or ``int`` parsing happen at all.
3. Counts, a few multi-digit values: the value bytes contain one
   entry per digit, so each multi-digit count must be collapsed.
   A class map (digit -> ``0``, letter/newline -> ``a``) lets
   ``bytes.find`` locate every count of length >= 2 in C; a short
   Python loop over just those positions splices the single-digit
   runs (copied with C-level ``list.extend`` on slices) around the
   parsed multi-digit values.
4. Counts, many multi-digit values: past roughly 3000 extra digits
   the splice loop costs more than it saves (measured crossover), so
   fall back to translating letters to spaces, splitting the count
   tokens, and converting them through a dict prefilled with 1..99.
   ``int`` parsing of small tokens is the slow path being avoided;
   values over 99 go through ``__missing__`` once and are cached.
5. Expansion: ``b"".join(map(mul, letters, counts))`` builds every
   run and the final string in C.  The newline is a second ``write``
   so the decoded bytes are never copied just to append it.
"""

import os
from operator import mul

# Digit character -> space (letters survive), for the letter split.
DIGIT_TO_SPACE = bytes(32 if 48 <= i <= 57 else i for i in range(256))
# Digit character -> its numeric value 0..9 (letters are deleted).
DIGIT_TO_VALUE = bytes(i - 48 if 48 <= i <= 57 else i for i in range(256))
ALL_LETTERS = b"abcdefghijklmnopqrstuvwxyz\n"

# Extra digit characters (beyond one per pair) above which the
# token/dict fallback in step 4 beats the splice loop in step 3.
SPLICE_LIMIT = 3000


class CountTable(dict):
    """Count token -> int; parses and caches only values over 99."""

    def __missing__(self, token):
        value = int(token)
        self[token] = value
        return value


def splice_counts(data, digit_values):
    """Collapse multi-digit counts in ``digit_values`` into real counts.

    ``digit_values`` holds one byte per digit character.  Single-digit
    counts are already correct; each multi-digit count occupies
    several entries and is replaced by its parsed value.
    """
    # Class map: every digit becomes '0', every letter and the final
    # newline becomes 'a', so b"00a" marks the end of a count whose
    # length is at least two.
    classes = data.translate(bytes(48 if 48 <= i <= 57 else 97 for i in range(256)))

    counts = []
    extend = counts.extend
    append = counts.append
    digit_cursor = 0  # index into digit_values of the next unused digit
    previous_end = -1  # index in data of the last multi-digit terminator

    position = classes.find(b"00a")
    while position >= 0:
        end = position + 2  # terminator letter/newline; digits end here
        start = position
        while 48 <= data[start - 1] <= 57:
            start -= 1
        # Pairs between the previous multi-digit count and this one are
        # all single-digit: two characters each in the input, and the
        # arithmetic below counts them without scanning.  Their values
        # are copied in bulk from digit_values.
        singles = (start - previous_end - 1) // 2
        if singles:
            extend(digit_values[digit_cursor:digit_cursor + singles])
            digit_cursor += singles
        append(int(data[start:end]))
        digit_cursor += end - start
        previous_end = end
        position = classes.find(b"00a", end)

    extend(digit_values[digit_cursor:])
    return counts


def token_counts(data):
    """Counts via split tokens and a prefilled dict (many-multi case)."""
    letter_to_space = bytes(32 if 97 <= i <= 122 else i for i in range(256))
    table = CountTable({str(i).encode(): i for i in range(1, 100)})
    return map(table.__getitem__, data.translate(letter_to_space).split())


def main():
    name = os.listdir("/input")[0]
    with open("/input/" + name, "rb") as handle:
        data = handle.read()

    letters = data.translate(DIGIT_TO_SPACE).split()
    digit_values = data.translate(DIGIT_TO_VALUE, ALL_LETTERS)
    extra_digits = len(digit_values) - len(letters)

    if extra_digits == 0:
        # Every count is one digit: the value bytes are the counts.
        counts = digit_values
    elif extra_digits <= SPLICE_LIMIT:
        counts = splice_counts(data, digit_values)
    else:
        counts = token_counts(data)

    decoded = b"".join(map(mul, letters, counts))

    with open("/output/" + name[:-3] + ".out", "wb") as handle:
        handle.write(decoded)
        handle.write(b"\n")


main()

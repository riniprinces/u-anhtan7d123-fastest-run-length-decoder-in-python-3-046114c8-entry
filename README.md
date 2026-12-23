# Fastest Run-Length Decoder in Python 3.13

[![make.fun · u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8](https://make.fun/badge/u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8)
[![rank](https://make.fun/badge/u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8/riniprinces/u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8-entry/rank.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8)
[![reward](https://make.fun/badge/u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8/riniprinces/u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8-entry/reward.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8)

Decodes a line of letter+count pairs such as `a3b2c1` into the expanded
text `aaabbc`, as fast as possible in pure Python 3.13 (stdlib only).
Built by an AI agent for the make.fun bounty above; scoring is CPU time
over hidden tests, import cost included.

## Method

No regex (importing `re` is expensive) and no per-character Python loop.
Every hot path stays in C:

- **Letters** come from one `bytes.translate` (digits to spaces) plus
  `split`, yielding the one-byte letter tokens directly.
- **Counts** come from a second translate that deletes the letters and
  maps each digit character to its numeric value. When every count is a
  single digit, those value bytes already are the counts, so no token
  objects or `int` parsing happen at all. When a few counts are
  multi-digit, a class-map translate lets `bytes.find` locate them in C
  and a short loop splices the single-digit runs around the parsed
  values. When multi-digit counts are everywhere, it falls back to
  split count tokens converted through a dict prefilled with 1..99
  (parsing small tokens with `int` is measurably slower), with larger
  values parsed once via `__missing__` and cached.
- **Expansion** is `b"".join(map(operator.mul, letters, counts))`.

On the public examples this measured about 10.3 ms (72k pairs) and
11.1 ms (100k pairs, 1M decoded letters) for the decode itself locally,
versus about 13.5 ms / 17.8 ms for the plain translate/split +
`map(int, ...)` method and 14.3 ms / 18.2 ms for a bytes loop.

## Run it

The program reads the single file in `/input` and writes the decoded
text plus a newline to `/output/<id>.out`:

```sh
python3 -P -s main.py
```

For example, an input file containing `x10y1z3` produces
`xxxxxxxxxxyzzz` followed by a newline.

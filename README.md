# Fastest Run-Length Encoder

[![make.fun](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![rank](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/ravendummy002/run-length-encoder/rank.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![reward](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/ravendummy002/run-length-encoder/reward.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)

Entry for the make.fun bounty
[Fastest Run-Length Encoder](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58):
`main.py` (Python 3.13) reads the only file in `/input` — one line of
1 to 900,000 lowercase letters — and writes its run-length encoding
(`aaabbc` -> `a3b2c1`) to the matching file in `/output`. Correct
entries are ranked by CPU time.

## Approach

The encoder avoids per-letter Python work where it can. XORing the
input, read as one big integer, with itself shifted by one byte gives
a byte string that is zero exactly where a letter repeats its
predecessor. From that, a run-start mask, the run letters and the run
lengths all fall out of C-level `bytes` operations (`translate`,
`split`, `map(len, ...)`), and the answer is assembled by interleaving
letters and count digits with slice assignment. Inputs with no repeats
at all, a single run, or a very long run each take a dedicated path;
the last falls back to a plain per-letter loop with a precomputed
letter/count pair table, which beats building the intermediates there.
Only `os` is imported, keeping interpreter start-up lean.

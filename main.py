"""Fastest run-length encoder.

Reads the only file in the input directory (MAKEFUN_INPUT_DIR, else
/input): one line of 1 to 900,000 lowercase letters ending in a line
feed.  Writes the run-length encoding (aaabbc -> a3b2c1) as one line
to the matching file in the output directory (MAKEFUN_OUTPUT_DIR,
else /output).

Ranked by CPU time, so the encoder avoids per-letter Python work
where it can.  XORing the input, read as one big integer, with itself
shifted by one byte gives a byte string that is zero exactly where a
letter repeats its predecessor; from that, run-start masks, the run
letters and the run lengths all fall out of C-level bytes operations
(translate, split, map(len, ...)).  A plain loop remains as the
fallback for inputs holding a very long run, where it beats building
those intermediates.
"""

from os import environ, listdir

# diff byte 0 (a repeat) -> 0, any other diff byte -> 0xFF run-start mark
_MASK_TABLE = b"\x00" + b"\xff" * 255
# run length - 1 (0..8) -> digit '1'..'9'; 9 or more -> 0 placeholder
_LEN_TABLE = b"123456789" + b"\x00" * 247
# letter 'a'..'z' -> 0..25
_OFFSET_TABLE = b"\x00" * 97 + bytes(range(26)) + b"\x00" * 133


def _interleave(letters, digits):
    """letters and digits of equal length -> l0 d0 l1 d1 ..."""
    out = bytearray(2 * len(letters))
    out[0::2] = letters
    out[1::2] = digits
    return bytes(out)


def _plain(data):
    """Straightforward per-letter loop; best when a run is very long."""
    pairs = [
        bytes((97 + i,)) + str(n).encode()
        for i in range(26)
        for n in range(1, 16)
    ]
    out = bytearray()
    extend = out.extend
    prev = data[0]
    count = 1
    for c in data[1:]:
        if c == prev:
            count += 1
        else:
            if count < 16:
                extend(pairs[(prev - 97) * 15 + count - 1])
            else:
                extend(bytes((prev,)) + str(count).encode())
            prev = c
            count = 1
    if count < 16:
        extend(pairs[(prev - 97) * 15 + count - 1])
    else:
        extend(bytes((prev,)) + str(count).encode())
    return bytes(out)


def _encode(data):
    n = len(data)
    if n < 2:
        return data + b"1" if n else b""

    value = int.from_bytes(data, "big")
    # diff[i] is 0 exactly when data[i] == data[i + 1]; the last byte
    # is data[-1] itself (nonzero), marking the final run's end.
    diff = (value ^ int.from_bytes(data[1:] + b"\x00", "big")).to_bytes(n, "big")

    if b"\x00" not in diff:
        # No letter repeats: every run has length 1.
        return _interleave(data, b"1" * n)
    if b"\x00" * 99 in diff:
        # A run of 100 or more: the plain loop wins, unless the whole
        # line is that one run.
        if data.count(data[0:1]) == n:
            return data[0:1] + str(n).encode()
        return _plain(data)

    # 0xFF at each run start, 0 elsewhere.
    mask = b"\xff" + diff.translate(_MASK_TABLE)[:-1]
    # Keep only the run-start letters, in order.
    letters = (value & int.from_bytes(mask, "big")).to_bytes(n, "big")
    letters = letters.translate(None, b"\x00")
    # Splitting the mask on its marks leaves one zero string per run,
    # of length (run length - 1).
    parts = mask.split(b"\xff")
    del parts[0]
    lens = bytes(map(len, parts))  # run length - 1, each at most 98
    digits = lens.translate(_LEN_TABLE)

    long_runs = digits.count(0)  # runs of 10 or more, placeholder 0
    if not long_runs:
        return _interleave(letters, digits)
    if long_runs < 2000:
        # Patch each placeholder segment by segment.
        out = []
        pos = 0
        while True:
            z = digits.find(b"\x00", pos)
            if z < 0:
                break
            if z > pos:
                out.append(_interleave(letters[pos:z], digits[pos:z]))
            out.append(letters[z:z + 1] + str(lens[z] + 1).encode())
            pos = z + 1
        if pos < len(digits):
            out.append(_interleave(letters[pos:], digits[pos:]))
        return b"".join(out)

    # Many long runs: combine (letter, length) into one code point
    # per run and expand each to its pair with a single translate.
    table = {
        offset + 256 * (length - 1): chr(97 + offset) + str(length)
        for length in range(1, 100)
        for offset in range(26)
    }
    buf = bytearray(2 * len(letters))
    buf[0::2] = letters.translate(_OFFSET_TABLE)
    buf[1::2] = lens
    return buf.decode("utf-16-le").translate(table).encode()


def main():
    in_dir = environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    name = listdir(in_dir)[0]
    with open(in_dir + "/" + name, "rb") as handle:
        data = handle.read().rstrip(b"\r\n")
    stem = name[:-3] if name.endswith(".in") else name
    with open(out_dir + "/" + stem + ".out", "wb") as handle:
        handle.write(_encode(data))
        handle.write(b"\n")


main()

import os

TENS = bytes((0 if v < 10 else 48 + min(v // 10, 9)) for v in range(256))
ONES = bytes((48 + v % 10) for v in range(256))


def encode(data):
    n = len(data)
    if n == 0:
        return b""
    if (
        n > 8192
        and data[:4096].count(data[0]) == 4096
        and data[-4096:].count(data[0]) == 4096
        and data.count(data[:1]) == n
    ):
        return data[:1] + str(n).encode()
    d = int.from_bytes(data, "big")
    e = d ^ (d >> 8)
    m1 = int.from_bytes(b"\x01" * n, "big")
    m7 = m1 * 127
    m8 = m1 << 7
    nz = (((e & m7) + m7) | e) & m8
    start01 = nz >> 7
    dup01 = m1 ^ start01
    if not dup01:
        out = bytearray(2 * n)
        out[0::2] = data
        out[1::2] = b"1" * n
        return bytes(out)
    sm = start01 * 255
    letters = (d & sm).to_bytes(n, "big").translate(None, b"\x00")
    a1 = dup01 << 8
    a = a1
    v = a
    a2 = 0
    s = 1
    while s < 8 and a:
        v = v + ((v << (8 * s)) & (a * 255))
        a = a & (a << (8 * s))
        s *= 2
        if s == 2:
            a2 = a
    cand = a & (a1 << 64) & start01 if s == 8 else 0
    if cand and cand.bit_count() > 2500:
        a32 = a64 = 0
        while s < 128 and a:
            v = v + ((v << (8 * s)) & (a * 255))
            a = a & (a << (8 * s))
            s *= 2
            if s == 32:
                a32 = a
            elif s == 64:
                a64 = a
        vals = ((v + start01) & sm).to_bytes(n, "big").translate(None, b"\x00")
        out = bytearray(3 * len(letters))
        out[0::3] = letters
        out[1::3] = vals.translate(TENS)
        out[2::3] = vals.translate(ONES)
        if s < 128:
            return bytes(out).translate(None, b"\x00")
        cand99 = a64 & (a32 << 512) & (a2 << 768) & (a1 << 784) & start01
        if not cand99:
            return bytes(out).translate(None, b"\x00")
        cand_b = cand99.to_bytes(n, "big")
        start_b = start01.to_bytes(n, "big")
        dup_b = dup01.to_bytes(n, "big")
        parts = []
        last_run = 0
        prev_pos = 0
        pos = cand_b.find(1)
        while pos != -1:
            run_idx = last_run + start_b.count(1, prev_pos, pos)
            end = dup_b.find(0, pos + 1)
            if end == -1:
                end = n
            parts.append(out[3 * last_run:3 * run_idx + 1])
            parts.append(str(end - pos).encode())
            last_run = run_idx + 1
            prev_pos = pos + 1
            pos = cand_b.find(1, pos + 1)
        parts.append(out[3 * last_run:])
        return b"".join(parts).translate(None, b"\x00")
    digits = ((v + (start01 * 49)) & sm).to_bytes(n, "big").translate(None, b"\x00")
    out = bytearray(2 * len(letters))
    out[0::2] = letters
    out[1::2] = digits
    if cand:
        cand_b = cand.to_bytes(n, "big")
        start_b = start01.to_bytes(n, "big")
        dup_b = dup01.to_bytes(n, "big")
        res = bytearray()
        last_run = 0
        prev_pos = 0
        pos = cand_b.find(1)
        while pos != -1:
            run_idx = last_run + start_b.count(1, prev_pos, pos)
            end = dup_b.find(0, pos + 1)
            if end == -1:
                end = n
            res += out[2 * last_run:2 * run_idx + 1]
            res += str(end - pos).encode()
            last_run = run_idx + 1
            prev_pos = pos + 1
            pos = cand_b.find(1, pos + 1)
        res += out[2 * last_run:]
        return bytes(res)
    return bytes(out)


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    names = [name for name in os.listdir(in_dir) if name.endswith(".in")]
    name = names[0] if names else os.listdir(in_dir)[0]
    with open(os.path.join(in_dir, name), "rb") as f:
        data = f.read().rstrip(b"\r\n")
    os.umask(0o022)
    os.makedirs(out_dir, mode=0o755, exist_ok=True)
    out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
    with open(os.path.join(out_dir, out_name), "wb") as f:
        f.write(encode(data))


main()

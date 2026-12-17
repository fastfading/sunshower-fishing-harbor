#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Strip all ancillary text/time/EXIF chunks from PNG files (keeps pixels identical)."""
import sys, struct, os

KEEP = {b'IHDR', b'PLTE', b'IDAT', b'IEND', b'tRNS', b'gAMA', b'cHRM', b'sRGB', b'pHYs'}

def clean(path):
    data = open(path, 'rb').read()
    if data[:8] != b'\x89PNG\r\n\x1a\n':
        raise SystemExit('not a png: ' + path)
    out = bytearray(data[:8])
    pos = 8
    while pos < len(data):
        length = struct.unpack('>I', data[pos:pos + 4])[0]
        ctype = data[pos + 4:pos + 8]
        chunk = data[pos:pos + 12 + length]
        if ctype in KEEP:
            out += chunk
        pos += 12 + length
    open(path, 'wb').write(out)
    return len(data), len(out)

if __name__ == '__main__':
    for p in sys.argv[1:]:
        a, b = clean(p)
        print('[png-clean]', os.path.basename(p), a, '->', b, 'bytes')

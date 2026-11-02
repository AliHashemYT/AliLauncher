"""Generate the diagnostic package's original pixel icon using Python's stdlib."""
import struct
import sys
import zlib
from pathlib import Path

def chunk(kind, data):
    return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data) & 0xffffffff)

rows = []
for y in range(512):
    row = bytearray([0])
    for x in range(512):
        color = (12, 20, 37, 255)
        if 40 <= x < 472 and 40 <= y < 472:
            color = (23, 40, 67, 255)
        if (110 <= x < 142 and 155 <= y < 355) or (142 <= x < 230 and (155 <= y < 187 or 242 <= y < 274)) or (198 <= x < 230 and 187 <= y < 242):
            color = (86, 223, 175, 255)
        if (280 <= x < 312 and 155 <= y < 300) or (280 <= x < 400 and 268 <= y < 300) or (368 <= x < 400 and 155 <= y < 355):
            color = (232, 238, 248, 255)
        row.extend(color)
    rows.append(bytes(row))
png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', 512, 512, 8, 6, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(b''.join(rows), 9)) + chunk(b'IEND', b'')
path = Path(sys.argv[1])
path.parent.mkdir(parents=True, exist_ok=True)
path.write_bytes(png)

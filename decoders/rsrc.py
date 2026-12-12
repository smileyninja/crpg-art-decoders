"""Classic Mac resource fork reader (Inside Macintosh: More Toolbox, Resource Manager format)."""
import struct
def parse(data):
    if len(data) < 16: return {}
    doff, moff, dlen, mlen = struct.unpack_from('>IIII', data, 0)
    m = data[moff:moff + mlen]
    tl_off, nl_off = struct.unpack_from('>HH', m, 24)
    ntypes = struct.unpack_from('>H', m, tl_off)[0] + 1
    out = {}
    for i in range(ntypes):
        t, n, ref = struct.unpack_from('>4sHH', m, tl_off + 2 + 8 * i)
        t = t.decode('mac_roman')
        for k in range(n + 1):
            rid, noff, attr_off = struct.unpack_from('>hHI', m, tl_off + ref + 12 * k)
            off = attr_off & 0xFFFFFF
            ln = struct.unpack_from('>I', data, doff + off)[0]
            name = None
            if noff != 0xFFFF:
                p = nl_off + noff; name = m[p + 1:p + 1 + m[p]].decode('mac_roman')
            out.setdefault(t, []).append((rid, name, data[doff + off + 4: doff + off + 4 + ln]))
    return out


def fork(data):
    """AppleDouble/AppleSingle (unar -k visible) -> raw resource fork; raw forks pass through."""
    if data[:4] in (b'\x00\x05\x16\x07', b'\x00\x05\x16\x00'):
        n = struct.unpack_from('>H', data, 24)[0]
        for i in range(n):
            eid, off, ln = struct.unpack_from('>III', data, 26 + 12 * i)
            if eid == 2: return data[off:off + ln]
        return b''
    return data


def load(path):
    return parse(fork(open(path, 'rb').read()))

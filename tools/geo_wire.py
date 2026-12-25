"""Minimal wire codec shared by GeoIP and GeoSite."""
import re


def vint(n):
    if not 0 <= n < (1 << 64):
        raise ValueError('invalid protobuf integer')
    result = bytearray()
    while n > 127:
        result.append((n & 127) | 128)
        n >>= 7
    result.append(n)
    return bytes(result)


def _check_field_number(n):
    if not 1 <= n < 1 << 29:
        raise ValueError('invalid protobuf field number')


def fld(n, value):
    _check_field_number(n)
    return vint((n << 3) | 2) + vint(len(value)) + value


def fields(data):
    def read_varint(offset):
        n = shift = 0
        while offset < len(data) and shift < 70:
            byte = data[offset]
            offset += 1
            n |= (byte & 127) << shift
            if n >= 1 << 64:
                raise ValueError('protobuf integer overflow')
            if byte < 128:
                return n, offset
            shift += 7
        raise ValueError('invalid protobuf varint')

    offset = 0
    while offset < len(data):
        key, offset = read_varint(offset)
        wire = key & 7
        number = key >> 3
        _check_field_number(number)
        if wire == 0:
            value, offset = read_varint(offset)
        else:
            if wire == 2:
                size, offset = read_varint(offset)
            elif wire in (1, 5):
                size = 8 if wire == 1 else 4
            else:
                raise ValueError('unsupported protobuf wire type')
            if offset + size > len(data):
                raise ValueError('truncated protobuf field')
            value = data[offset:offset + size]
            offset += size
        yield number, wire, value


# v2fly/v2ray-core app/router/routercommon/common.proto. Keep attributes
# as their original byte strings, including false and signed int64 values.
def attribute_key(raw):
    key = None
    typed = False
    for tag, wire, value in fields(raw):
        if (tag, wire) == (1, 2) and key is None:
            key = value.decode()
        elif wire == 0 and tag in (2, 3) and not typed and (tag == 3 or value in (0, 1)):
            typed = True
        else:
            raise ValueError('invalid GeoSite attribute field')
    if not key or not re.fullmatch(r'[\w!.:-]+', key):
        raise ValueError('invalid GeoSite attribute key')
    return key


def read_domain(raw):
    kind = value = None
    attrs = {}
    for tag, wire, item in fields(raw):
        if (tag, wire) == (1, 0) and kind is None:
            kind = item
        elif (tag, wire) == (2, 2) and value is None:
            value = item.decode()
        elif (tag, wire) == (3, 2):
            key = attribute_key(item)
            if key in attrs:
                raise ValueError('duplicate GeoSite attribute')
            attrs[key] = item
        else:
            raise ValueError('invalid GeoSite domain field')
    if kind is None:
        kind = 0  # proto3 default = Plain
    if kind not in range(4) or not value or any(c in value for c in '\0\r\n\t'):
        raise ValueError('invalid GeoSite domain type or value')
    return (kind, value), tuple(sorted(attrs.values()))


def decode(data, *, upstream=False):
    groups = {}
    for tag, wire, entry in fields(data):
        if (tag, wire) != (1, 2):
            raise ValueError('invalid GeoSite list')
        code = None
        records = {}
        for key, typ, item in fields(entry):
            if (key, typ) == (1, 2) and code is None:
                code = item.decode()
            elif (key, typ) == (2, 2):
                pair, attrs = read_domain(item)
                if pair in records:
                    if not upstream:
                        raise ValueError(f'duplicate GeoSite domain in {code}: {pair}')
                    # Upstream includes sometimes repeat a rule with other attributes.
                    attrs = tuple(sorted(set(attrs).union(records[pair])))
                    if len({attribute_key(a) for a in attrs}) != len(attrs):
                        raise ValueError(f'conflicting GeoSite attributes: {code} {pair}')
                records[pair] = attrs
            else:
                raise ValueError('invalid GeoSite group field')
        if not code or code in groups or code != code.upper() or any(c in code for c in '\0\r\n\t@'):
            raise ValueError(f'invalid or duplicate GeoSite group: {code!r}')
        if upstream and (not records or not re.fullmatch('[A-Z0-9_.!-]+', code)):
            raise ValueError(f'invalid or empty upstream group: {code}')
        groups[code] = records
    if not groups:
        raise ValueError('empty GeoSite')
    return groups


def encode(groups):
    entries = []
    for code, records in sorted(groups.items()):
        entry = bytearray(fld(1, code.encode()))
        for (kind, value), attrs in sorted(records.items()):
            domain = b'\x08' + vint(kind) + fld(2, value.encode())
            domain += b''.join(fld(3, attr) for attr in attrs)
            entry.extend(fld(2, domain))
        entries.append(fld(1, entry))
    return b''.join(entries)

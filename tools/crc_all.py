from elftools.elf.elffile import ELFFile
import struct, json

e = ELFFile(open('vmlinux_34.elf', 'rb'))
st = e.get_section_by_name('.symtab')
syms = {s.name: s['st_value'] for s in st.iter_symbols() if s.name}
segs = []
for s in e.iter_sections():
    if s['sh_addr'] and s['sh_size'] and s['sh_type'] != 'SHT_NOBITS':
        segs.append((s['sh_addr'], s['sh_addr'] + s['sh_size'], s.data()))

def read(va, n):
    for a, b, d in segs:
        if a <= va and va + n <= b:
            return d[va - a: va - a + n]
    return None

def s32(va): return struct.unpack('<i', read(va, 4))[0]
def u32(va): return struct.unpack('<I', read(va, 4))[0]

def cstr(va):
    out = b''
    for i in range(200):
        b = read(va + i, 1)
        if not b or b == b'\x00': break
        out += b
    return out.decode('latin-1')

def parse(ks_name, kc_name):
    ks0 = syms['__start___' + ks_name]; ks1 = syms['__stop___' + ks_name]
    kc0 = syms['__start___' + kc_name]; kc1 = syms['__stop___' + kc_name]
    n = (ks1 - ks0) // 8
    m = (kc1 - kc0) // 4
    assert n == m, (n, m)
    out = {}
    for i in range(n):
        ea = ks0 + i * 8
        no = s32(ea + 4)
        nm = cstr(ea + 4 + no)
        out[nm] = u32(kc0 + i * 4)
    return out

allcrc = {}
allcrc.update(parse('ksymtab', 'kcrctab'))
allcrc.update(parse('ksymtab_gpl', 'kcrctab_gpl'))
print('total crc symbols', len(allcrc))
json.dump(allcrc, open('crc34_all.json', 'w'))

# ko __versions
e2 = ELFFile(open('assets/pkg/ko/ksu_dev_ok.ko', 'rb'))
ver = None
for s in e2.iter_sections():
    if s.name == '__versions':
        ver = s.data()
ksymtab = None
for s in e2.iter_sections():
    if s.name == '__ksymtab_strings':
        ksymtab = s.data()
entries = []
for i in range(len(ver) // 64):
    ent = ver[i * 64:(i + 1) * 64]
    crc = struct.unpack_from('<Q', ent, 0)[0] & 0xffffffff
    name = ent[8:].split(b'\0')[0].decode()
    entries.append((name, crc))

mis = []
for name, crc in entries:
    c34 = allcrc.get(name)
    if c34 is None:
        mis.append((name, crc, None))
    elif c34 != crc:
        mis.append((name, crc, c34))

print('ko __versions entries', len(entries), 'mismatches', len(mis))
for name, a, b in mis:
    print('  %-28s ko=0x%08x  k34=%s' % (name, a, ('0x%08x' % b) if b is not None else 'MISSING'))

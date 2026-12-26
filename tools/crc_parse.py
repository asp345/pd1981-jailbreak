from elftools.elf.elffile import ELFFile
import struct

e = ELFFile(open('vmlinux_34.elf', 'rb'))
st = e.get_section_by_name('.symtab')
syms = {s.name: s['st_value'] for s in st.iter_symbols() if s.name}

# build va -> bytes reader from sections
segs = []
for s in e.iter_sections():
    if s['sh_addr'] and s['sh_size'] and s['sh_type'] != 'SHT_NOBITS':
        segs.append((s['sh_addr'], s['sh_addr'] + s['sh_size'], s.name, s.data()))

def read(va, n):
    for a, b, nm, data in segs:
        if a <= va and va + n <= b:
            return data[va - a: va - a + n]
    return None

def u32(va):
    d = read(va, 4)
    return struct.unpack('<I', d)[0] if d else None

def s32(va):
    d = read(va, 4)
    return struct.unpack('<i', d)[0] if d else None

def cstr(va):
    out = b''
    for i in range(0, 200, 1):
        b = read(va + i, 1)
        if not b or b == b'\x00':
            break
        out += b
    return out.decode('latin-1')

ks_start = syms['__start___ksymtab']
ks_stop = syms['__stop___ksymtab']
kc_start = syms['__start___kcrctab']
kc_stop = syms['__stop___kcrctab']
print('ksymtab', hex(ks_start), hex(ks_stop), 'size', ks_stop - ks_start, 'entries', (ks_stop - ks_start) // 8)
print('kcrctab', hex(kc_start), hex(kc_stop), 'size', kc_stop - kc_start, 'entries', (kc_stop - kc_start) // 4)

out = {}
for i in range((ks_stop - ks_start) // 8):
    ea = ks_start + i * 8
    vo = s32(ea)
    no = s32(ea + 4)
    name_va = ea + 4 + no
    nm = cstr(name_va)
    crc_va = kc_start + i * 4
    c = u32(crc_va)
    crc = (crc_va + c) & 0xffffffff
    out[nm] = crc
    if nm in ('module_layout', 'param_ops_ulong', '__memcpy_toio', '__memcpy_fromio', 'ioremap_cache', 'kimage_voffset', 'printk'):
        print('%-24s crc=0x%08x' % (nm, crc))

import json
json.dump(out, open('crc34.json', 'w'))
print('total', len(out))

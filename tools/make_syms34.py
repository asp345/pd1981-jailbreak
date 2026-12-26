from elftools.elf.elffile import ELFFile
import struct, json

# 1) .34 symbol table from reconstructed vmlinux
e = ELFFile(open('vmlinux_34.elf', 'rb'))
st = e.get_section_by_name('.symtab')
sym34 = {}
for s in st.iter_symbols():
    if s.name and s.name not in sym34:
        sym34[s.name] = s['st_value']

# 2) rebuild syms file for .34
lines = [l.split() for l in open('assets/pkg/ko/syms_static.txt') if l.strip()]
out = []
missing = []
for addr, name in lines:
    v = sym34.get(name)
    if v is None:
        if name == '__set_fixmap':
            v = 0xffffff80080ab3b0  # verified by disassembly (.34 identical)
        else:
            missing.append(name)
            v = int(addr, 16)
    out.append((v, name))
with open('syms34.txt', 'w') as f:
    for v, n in out:
        f.write('%016x %s\n' % (v, n))
print('syms34 written', len(out), 'missing', missing)

# 3) patch ko __versions with .34 CRCs
crc34 = json.load(open('crc34_all.json'))
ko = bytearray(open('assets/pkg/ko/ksu_dev_ok.ko', 'rb').read())
e2 = ELFFile(open('assets/pkg/ko/ksu_dev_ok.ko', 'rb'))
sec = e2.get_section_by_name('__versions')
off = sec['sh_offset']; size = sec['sh_size']
n = size // 64
patched = 0; unknown = []
for i in range(n):
    o = off + i * 64
    crc = struct.unpack_from('<Q', ko, o)[0]
    name = bytes(ko[o + 8:o + 64]).split(b'\0')[0].decode()
    c = crc34.get(name)
    if c is None:
        unknown.append(name); continue
    if (crc & 0xffffffff) != c:
        struct.pack_into('<Q', ko, o, c)
        patched += 1
open('ksu_dev_ok_34.ko', 'wb').write(ko)
print('__versions entries', n, 'patched', patched, 'unknown', unknown)

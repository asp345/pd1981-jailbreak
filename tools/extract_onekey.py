import zipfile, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
z = zipfile.ZipFile('PD1981-OneKey.apk')
for n in z.namelist():
    if not n.startswith('assets/'):
        continue
    t = n.replace(chr(92), '/')
    if t.endswith('/'):
        continue
    os.makedirs(os.path.dirname(t), exist_ok=True)
    with open(t, 'wb') as f:
        f.write(z.read(n))
print("done")

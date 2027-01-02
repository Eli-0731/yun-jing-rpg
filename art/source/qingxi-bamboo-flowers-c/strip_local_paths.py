"""Take this machine's folder names out of an exported .fbx / .blend before it goes into the repo.

    python art/source/qingxi-bamboo-flowers-c/strip_local_paths.py <export folder>

Blender writes the absolute texture path into every FBX and its own folders into every .blend. Both are plain strings, so
they are overwritten with the same number of bytes; nothing else in the file moves. FBX: C:\\...\\ID\\ID.fbm\\x.png becomes
.\\.\\ID.fbm\\x.png (the relative path beside it is left as it is). .blend: the string is blanked.
"""
from pathlib import Path
import re
import sys

out = Path(sys.argv[1]).resolve()
name = re.escape(out.name.encode())
SHARED = rb'Textures'                                                              # QP06a: maps shared by several pieces, ..\Textures\x.png


def dots(m):
    n = len(m.group())
    return b'.\\' * (n // 2) + b'\\' * (n % 2)


for f in sorted(out.glob('*.fbx')) + sorted(out.glob('*.blend')):
    a = f.read_bytes()
    assert not a.startswith(b'\x28\xb5\x2f\xfd'), f'{f.name} is a compressed .blend: save it uncompressed first'
    if f.suffix == '.fbx':
        b = re.sub(rb'[A-Za-z]:[\\/][^\x00-\x1f"]{0,300}?[\\/]' + name + rb'[\\/](?=' + name + rb'\.)', dots, a)
        b = re.sub(rb'[A-Za-z]:[\\/][^\x00-\x1f"]{0,300}?[\\/](?=' + SHARED + rb'[\\/])', dots, b)
    else:
        b = re.sub(rb'[A-Za-z]:[\\/](?:Users|[^\x00-\x1f"]{0,200}?workspaces)[\\/][^\x00]{0,600}', lambda m: bytes(len(m.group())), a)
        b = re.sub(rb'(?<=\x00)[^\x00-\x1f]{0,40}eli-0731[^\x00-\x1f]{0,300}(?=\x00)', lambda m: bytes(len(m.group())), b)
    assert len(a) == len(b)
    left = re.findall(rb'(?i)[A-Z]:[\\/](?:users|[^\x00-\x1f"]{0,80}workspaces)[^\x00]{0,60}', b)
    if a != b:
        f.write_bytes(b)
    print(f.name, sum(x != y for x, y in zip(a, b)) if a != b else 0, 'bytes changed; still there:', left)

"""Local mesh exchange. No Blender imports or network access."""
import math,os,re,struct,uuid
from pathlib import Path
MAX_VERTICES=600000
MAX_BATCHES=256
MAX_TEXTURES=8
MAX_BYTES=32*1024*1024

def encode(batches, texture_count=0, revision=None):
    revision=revision or uuid.uuid4().hex
    if not re.fullmatch(r'[0-9a-f]{32}',revision):raise ValueError('Invalid revision')
    if not 0<=texture_count<=MAX_TEXTURES or len(batches)>MAX_BATCHES or (not batches and texture_count):raise ValueError('Preview budget exceeded')
    out=bytearray(b'AURXLP01'+revision.encode('ascii')+struct.pack('<II',len(batches),texture_count));total=0
    for color,texture,vertices in batches:
        size=len(vertices);total+=size
        if not size or size%3 or size>60000 or total>MAX_VERTICES:raise ValueError('Maximum 200,000 triangles; batch limit 20,000')
        if len(color)!=4 or any(not math.isfinite(c) or not 0<=c<=1 for c in color):raise ValueError('Invalid color')
        if texture!=0xFFFFFFFF and not 0<=texture<texture_count:raise ValueError('Invalid texture index')
        out.extend(struct.pack('<4fII',*color,texture,size))
        for v in vertices:
            if len(v)!=8 or not all(math.isfinite(c) for c in v):raise ValueError('Invalid coordinates')
            if any(abs(c)>256 for c in v[:3]):raise ValueError('Mesh extends over 256 m from its origin')
            if any(abs(c)>1.01 for c in v[3:6]) or not .5<=sum(c*c for c in v[3:6])<=1.5:raise ValueError('Invalid normal')
            if any(abs(c)>100000 for c in v[6:]):raise ValueError('Invalid UV')
            out.extend(struct.pack('<8f',*v))
    if len(out)>MAX_BYTES:raise ValueError('Preview exceeds 32 MB')
    return revision,bytes(out)

def publish(folder,payload):
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    target=folder/'preview.aurx';tmp=folder/('preview_'+uuid.uuid4().hex+'.tmp')
    try:
        with tmp.open('xb') as f:f.write(payload);f.flush();os.fsync(f.fileno())
        os.replace(tmp,target)
    finally:tmp.unlink(missing_ok=True)
    return target

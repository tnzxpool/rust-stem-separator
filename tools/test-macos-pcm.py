"""Exercise the public VoiceFollowing server on native Intel and Apple Silicon hosts."""
import gzip
import hashlib
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import test_studio_pcm

servers = {'x86_64': {'url': 'https://htnzlab.it/prodotti/voicefollowing/mac-d558f405b00a9bcd905d59798cb1fffd.gz', 'sha': 'd558f405b00a9bcd905d59798cb1fffd77c8d6777357d0a3b671a755c4c3f7bd', 'gzip': '6398f62da0ea870389065bbe9ec07a897badd986482fe3ba3dfc387774375252'}, 'aarch64': {'url': 'https://htnzlab.it/prodotti/voicefollowing/mac-9b6f082c30c87ef9837cec156c6f68eb.gz', 'sha': '9b6f082c30c87ef9837cec156c6f68eb44e1d611c37b739314c9247851820078', 'gzip': 'fe9803e9698162ec1797a8032f30337c0ae1684d0f380b9b6f4a7a060081a55e'}}
decoders = {'arm64': ('8923876afa8db5585022d7860ec7e589af192f441c56793971276d450ed3bbfa', 'a90e3db6a3fd35f6074b013f948b1aa45b31c6375489d39e572bea3f18336584'), 'x64': ('929b375c1182d956c51f7ac25e0b2b0411fb01f6f407aa15c9758efeb4242106', 'ebdddc936f61e14049a2d4b549a412b8a40deeff6540e58a9f2a2da9e6b18894')}

def fetch(url, packed, plain, binary):
    body = subprocess.check_output(['curl','-fsSL','--max-time','90','--retry','2',url])
    assert hashlib.sha256(body).hexdigest()==packed
    data = gzip.decompress(body)
    assert hashlib.sha256(data).hexdigest()==plain
    binary.write_bytes(data)
    binary.chmod(0o700)

arch = platform.machine()
cpu = {'x86_64':'x64','arm64':'arm64'}[arch]
info = servers[{'x64':'x86_64','arm64':'aarch64'}[cpu]]
with tempfile.TemporaryDirectory() as work:
    server = Path(work)/'vf-server-rs'
    fetch(info['url'],info['gzip'],info['sha'],server)
    subprocess.run(['lipo',server,'-verify_arch',arch],check=True)
    subprocess.run(['codesign','--force','--sign','-',server],check=True)
    subprocess.run(['codesign','--verify','--strict',server],check=True)
    fetch(f'https://github.com/eugeneware/ffmpeg-static/releases/download/b6.1.1/ffmpeg-darwin-{cpu}.gz',
          *decoders[cpu],Path(work)/'ffmpeg')
    os.environ['PATH']=work+':'+os.environ['PATH']
    sys.argv=[sys.argv[0],str(server)]
    test_studio_pcm.main()
    print('PASS native',arch)

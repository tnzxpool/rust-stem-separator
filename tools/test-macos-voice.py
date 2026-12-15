import hashlib,gzip,platform,shutil,tempfile,subprocess,zipfile
from pathlib import Path
import test_studio_voice

def fetch(url,sha,target):
    subprocess.run(['curl','-fsSL','--max-time','130','--retry','2','-o',target,url],check=True)
    assert hashlib.sha256(target.read_bytes()).hexdigest()==sha

servers={'x86_64': {'url': 'https://htnzlab.it/prodotti/voicefollowing/mac-8bc7f54d05b241c4006776dcf14cfe50.gz', 'sha': '8bc7f54d05b241c4006776dcf14cfe5091d365587ea871a71a0185939608aef9', 'gzip': '3ba0ff492d3fa10f066f95ff597778566253c7b75e68cb0604db35f738752ee2'}, 'aarch64': {'url': 'https://htnzlab.it/prodotti/voicefollowing/mac-72e58293df082b639a2101ff1a712a2b.gz', 'sha': '72e58293df082b639a2101ff1a712a2bff0a39a1a1cfae45fcd808936e300be3', 'gzip': '2b19bc8495c153b08a4300729d402d56c7523a70110b8a9a0124a9daa601a3a6'}}
arch=platform.machine()
item=servers[{'arm64':'aarch64','x86_64':'x86_64'}[arch]]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    app=root/'Programma'
    voice=app/'VoiceEngine'
    for path in ('ui','data','StemBatch','.runtime','sources','exports','VoiceEngine'):
        (app/path).mkdir(parents=True)
    (app/'SYNTHETIC-VF-TEST-ONLY').touch()
    (app/'VF-PORTABLE-EXPERIMENTAL').write_bytes(b'voicefollowing-portable-prototype-v1\n')
    (app/'data/catalog.json').write_bytes(b'{"songs":[]}')
    (app/'data/state.json').write_bytes(b'{"setlists":[],"pendingSongs":{}}')
    fetch(item['url'],item['gzip'],root/'test.gz')
    data=gzip.decompress((root/'test.gz').read_bytes())
    assert hashlib.sha256(data).hexdigest()==item['sha']
    (root/'test.zip').write_bytes(data)
    with zipfile.ZipFile(root/'test.zip') as z:
        for name,d in [('vf-voice-stream',voice),('vf-server-rs',app),('it.wav',root),('en.wav',root)]:
            (d/name).write_bytes(z.read(name))
    fetch('https://github.com/alphacep/vosk-api/releases/download/v0.3.42/vosk-osx-0.3.42.zip',
        '65395f196c9d0583d79949142b25560acaf9c295f36284e18433097f3adb0ea1',root/'lib.zip')
    with zipfile.ZipFile(root/'lib.zip') as z:
        (voice/'libvosk.dylib').write_bytes(z.read('vosk-osx-0.3.42/libvosk.dylib'))
    for binary in (app/'vf-server-rs',voice/'vf-voice-stream',voice/'libvosk.dylib'):
        binary.chmod(0o755)
        subprocess.run(['lipo',binary,'-verify_arch',arch],check=True)
        subprocess.run(['codesign','--force','--sign','-',binary],check=True)
        subprocess.run(['codesign','--verify','--strict',binary],check=True)
    win='VoiceFollowing-1.1.0-RC3-Windows-x64-r1'
    fetch('https://github.com/tnzxpool/VoiceFollowing-Releases/releases/download/v1.1.0-rc3-r4/'+win+'.zip',
        '1f31e4fe09c0c9ad99371f684820072ca0409e50b73f083c659118d744196272',root/'models.zip')
    with zipfile.ZipFile(root/'models.zip') as z:
        for name in z.namelist():
            if name.startswith(win+'/Programma/VoiceEngine/model/') and not name.endswith('/'):
                assert '..' not in name.split('/')
                dest=app/name.split('/Programma/')[1]
                dest.parent.mkdir(parents=True,exist_ok=True)
                dest.write_bytes(z.read(name))
    import ctypes,struct,json
    lib=ctypes.CDLL(str(voice/'libvosk.dylib'))
    for k in ('model_new','recognizer_new_grm','recognizer_accept_waveform','recognizer_result','recognizer_partial_result','set_log_level','recognizer_free','model_free'):
        print(k,bool(getattr(lib,'vosk_'+k,None)))
    def pkt(b):return struct.pack('<I',len(b))+b
    text=test_studio_voice.SONGS['en-us']
    data=pkt(text.encode())+pkt(json.dumps(text.splitlines()+["[unk]"]).encode())+bytes(4)+pkt(bytes(3200))
    probe=subprocess.run([voice/'vf-voice-stream',voice/'libvosk.dylib',voice/'model/vosk-model-small-en-us-0.15'],input=data,capture_output=True,timeout=22)
    print("SYNTHETIC_PROBE",probe.returncode,probe.stdout[:200],probe.stderr[:400])
    test_studio_voice.main(app,root)
    out=Path('signed')
    out.mkdir()
    for binary in (app/'vf-server-rs',voice/'vf-voice-stream',voice/'libvosk.dylib'):
        shutil.copy(binary,out/binary.name)
        print('SIGNED',binary.name,hashlib.sha256(binary.read_bytes()).hexdigest())
    print('PASS native',arch)

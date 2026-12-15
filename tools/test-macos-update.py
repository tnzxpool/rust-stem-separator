"""Assemble the public Mac host with the tested specialist, then test a clean extraction."""
from pathlib import Path
import copy
import gzip
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import tarfile
import tempfile
import time
import urllib.request
import urllib.error
import zipfile


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def call(*args, **kwargs):
    return subprocess.check_output(args, timeout=100, **kwargs)


def get(url, dest):
    call("curl", "--max-time", "75", "-fsSL", "--retry", "2", "-o", dest, url)


def package(work, arch):
    name = f"VoiceFollowing-1.1.0-RC3-macOS-{arch}-r3"
    url = "https://github.com/tnzxpool/VoiceFollowing-Releases/releases/download/v1.1.0-rc3-r3/"
    host = work / "host.zip"
    get(url + name + ".zip", host)
    expected = {
        "Intel": "72bb68c3c7deb8181704fe0a4a702654fbf2b30c8fa61f144a9502f6f225cec8",
        "Silicon": "a1cdb116d150345cef839b6afcec35b60a4522388eac809029d4a25cffb94655",
    }
    assert digest(host) == expected[arch]
    host_hash = {"Intel": "093f798033fdf10147d404f619c5d60aeeb03b2e37bda249c269fe97527c5854", "Silicon": "d3e4eb01fa4244b776c21be629986600df4c3e7baf80cdb8565786b5a6ae3a96"}[arch]
    binary = work / "vf-server-rs"
    get("https://htnzlab.it/prodotti/voicefollowing/mac-" + host_hash[:32] + ".gz", binary)
    binary.write_bytes(gzip.decompress(binary.read_bytes()))
    assert digest(binary) == host_hash
    binary.chmod(0o755)
    call("codesign","--force","--sign","-",binary)
    call("codesign","--verify","--strict",binary)
    call("lipo",binary,"-verify_arch",platform.machine())
    print("BINARY vf-server-rs",digest(binary),flush=True)
    new_name=name[:-1]+"4"
    output=Path(new_name+".zip")
    with zipfile.ZipFile(host) as src,zipfile.ZipFile(output,"x") as dst:
        for record in src.infolist():
            assert record.filename.startswith(name+"/")
            key=record.filename[len(name)+1:]
            data=src.read(record)
            if key=="Programma/vf-server-rs":
                data=binary.read_bytes()
            if key=="VoiceFollowing.command":
                assert data.count(b"--portable --port")==1
                data=data.replace(b"--portable --port",b"--portable --enable-archive-import --port")
            if key=="STUDIO.txt":
                data=data.decode().replace("revisione 3","revisione 4").replace(
                    "importazione degli archivi Windows, microfono e percorso PCM nativo","microfono e percorso PCM nativo")
                data=(data+"\n\n"+"Puoi rimuovere una traccia dal brano con la croce. Il programma conserva il mix originale e impedisce la rimozione dell’ultima traccia riproducibile.\nPer conservare i brani sul secondo computer importa la scaletta con audio. Apri .vfset in LIVE permette invece di suonare senza importare."+"\n").encode()
            info=copy.copy(record)
            info.filename=new_name+"/"+key
            dst.writestr(info,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=5)
    call("ditto","-x","-k",output,work)
    print("PACKAGE", digest(output), output, flush=True)
    return work / new_name


def prepare(root):
    app = root / "Programma"
    tools = app / "StemBatch/.tools"
    launcher = (root / "VoiceFollowing.command").read_text()
    cpu = {"arm64": "arm64", "x86_64": "x64"}[platform.machine()]
    call("bash", "-n", root / "VoiceFollowing.command")
    assert os.access(root / "VoiceFollowing.command", os.X_OK)
    for binary in [app / "vf-server-rs", tools / "stem-specialist", tools / "stems-rs", tools / "stembatch-rs"]:
        call("codesign", "--verify", "--strict", binary)
        call("lipo", binary, "-verify_arch", platform.machine())
    for name in ["ffmpeg", "ffprobe"]:
        packed, plain = re.search(name + "-" + cpu + r"\) packed=([a-f0-9]{64}); plain=([a-f0-9]{64})", launcher).groups()
        archive = root / (name + ".gz")
        get(f"https://github.com/eugeneware/ffmpeg-static/releases/download/b6.1.1/{name}-darwin-{cpu}.gz", archive)
        assert digest(archive) == packed
        binary = tools / name
        binary.write_bytes(gzip.decompress(archive.read_bytes()))
        assert digest(binary) == plain
        binary.chmod(0o700)
        call(binary, "-version")
    media = Path("data/imported-songs") / sid
    (app / media).mkdir(parents=True)
    with zipfile.ZipFile(root / "Quattro-accordi.vfset") as demo:
        sample = demo.read(next(n for n in demo.namelist() if n.endswith("/audio.wav")))
    call(tools / "ffmpeg", "-v", "error", "-i", "pipe:0", "-ac", "2", "-ar", "44100", "-b:a", "320k",
         app / media / "other.mp3", input=sample)
    shutil.copyfile(app / media / "other.mp3", app / media / "audio.mp3")
    voice = app / media / "vocals.mp3"
    shutil.copyfile(app / media / "other.mp3",voice)
    song = dict(id=sid, title="Synthetic test", artist="Demo", frames=352800, sampleRate=44100,
                audio=str(media / "audio.mp3"), audioFormat="mp3", tracks=[
                    dict(id="vocals", label="Vocals", format="mp3", defaultGain=0, file=str(media / "vocals.mp3")),
                    dict(id="other", label="Other", format="mp3", defaultGain=65, file=str(media / "other.mp3"))])
    (app / "data/catalog.json").write_text(json.dumps({"songs": [song]}))
    print("PASS signed programs, launcher syntax and synthetic audio", flush=True)


def exercise(root):
    app = root / "Programma"
    tools = app / "StemBatch/.tools"
    track = app / "data/imported-songs" / sid / "other.mp3"
    voice=track.with_name('vocals.mp3')
    original = digest(track)
    command = [app / "vf-server-rs", "--portable","--enable-archive-import", "--port", "0"]
    server = subprocess.Popen(command, cwd=app, stdout=subprocess.PIPE, text=True)
    try:
        line = server.stdout.readline().strip()
        assert line, f"server stopped with code {server.poll()}"
        base = line.split()[-1]
        assert re.fullmatch(r"http://127\.0\.0\.1:\d+/", base)
        def request(route, payload=None):
            data = None if payload is None else json.dumps(payload).encode()
            req = urllib.request.Request(base + "api/" + route, data=data,
                                         headers={"Origin": base[:-1], "Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=80) as r:
                    return json.load(r)
            except urllib.error.HTTPError as ex:
                raise RuntimeError(route, ex.code, ex.read(500)) from ex
        state = request("state")
        cap=state["capabilities"]
        print("CAPS",cap["trackDelete"],cap["archiveImport"])
        assert cap["trackDelete"] and cap["archiveImport"]
        assert request("tracks/delete",dict(songId=sid,trackId="vocals"))["status"]=="deleted"
        assert not voice.exists() and digest(track)==original
        assert [x['id'] for x in request("state")['library'][0]['tracks']]==['other']
        print('TRACK_DELETE_OK')
        def upload(data):
            req=urllib.request.Request(base+'api/transfer-import',data=data,headers={'Origin':base[:-1],'Content-Type':'application/zip'})
            try:
                with urllib.request.urlopen(req,timeout=60) as f:return f.status,json.load(f)
            except urllib.error.HTTPError as e:return e.code,e.read()[:250]
        assert upload(b"broken"*16)[0]==400
        sample=(root/'Quattro-accordi.vfset').read_bytes()
        code,result=upload(sample)
        print("TRANSFER",code,result)
        assert code==200 and result['status']=='imported'
        assert digest(track)==original and len(request('state')['library'])==2
        print("TRANSFER_OK")
        code,result=upload(sample)
        print("REPLAY",code)
        assert code==409 and len(request('state')['library'])==2
        print("NO_DUPLICATE")
    finally:
        server.terminate()
        server.wait(timeout=10)
sid="fedcba9876543210"
with tempfile.TemporaryDirectory() as work:
    package_root = package(Path(work).resolve(), os.environ["ARCH"])
    prepare(package_root)
    exercise(package_root)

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
    name = f"VoiceFollowing-1.1.0-RC3-macOS-{arch}-r2"
    url = "https://github.com/tnzxpool/VoiceFollowing-Releases/releases/download/v1.1.0-rc3-r2/"
    host = work / "host.zip"
    get(url + name + ".zip", host)
    expected = {
        "Intel": "213b89d02c6c6bb55f538f457202d3808e09fb28919e50ea729cba958ebf233c",
        "Silicon": "0cae4b8adf2f5c0482da3915410f889c235140c978276410ea2aceb3a684a289",
    }
    assert digest(host) == expected[arch]
    host_hash = {"Intel": "03c7e96c43bab448b7af0a678fe9486324bdc0bd9926c392b2298996534757f1", "Silicon": "d1277ee4c683433c188664f6d48fc8e010f3a3e8a045733f912c06e546769705"}[arch]
    bundle = work / "update.zip"
    get("https://htnzlab.it/prodotti/voicefollowing/mac-" + host_hash[:32] + ".gz", bundle)
    bundle.write_bytes(gzip.decompress(bundle.read_bytes()))
    assert digest(bundle) == host_hash
    prefix = "Programma/StemBatch/.tools/"
    with zipfile.ZipFile(bundle) as update:
        assert set(update.namelist()) == {"vf-server-rs","vf-lyrics-base","vf-crema","app.js","Manuale.html"}
        files = {"Manuale.html":update.read("Manuale.html"),"Programma/ui/app.js":update.read("app.js")}
        for key in ["vf-server-rs","vf-lyrics-base","vf-crema","whisper-cli"]:
            binary = work / key
            binary.write_bytes(Path("whisper.cpp/build/bin/whisper-cli").read_bytes() if key=="whisper-cli" else update.read(key))
            binary.chmod(0o755)
            call("codesign","--force","--sign","-",binary)
            call("codesign","--verify","--strict",binary)
            call("lipo",binary,"-verify_arch",platform.machine())
            rel = {"vf-server-rs":"Programma/vf-server-rs","vf-crema":prefix+"crema/vf-crema"}.get(key,prefix+key)
            print("BINARY",key,digest(binary),flush=True)
            files[rel]=binary.read_bytes()
    files[prefix+"whisper-LICENSE.txt"]=Path("whisper.cpp/LICENSE").read_bytes()
    linux=work/"linux.tar.gz"
    get(url+"VoiceFollowing-1.1.0-RC3-Linux-x86_64-r2.tar.gz",linux)
    assert digest(linux)=="186e7890ed5b33ecb5b1974fe85c0486dc63ac2cf87b3003d755381aef3c70bc"
    with tarfile.open(linux) as tg:
        for entry in ("crema_chords.onnx","LICENSE","NOTICE.md","CREMA.md"):
            key=prefix+"crema/"+entry
            files[key]=tg.extractfile("VoiceFollowing-1.1.0-RC3-Linux-x86_64-r2/"+key).read()
    new_name=name[:-1]+"3"
    output=Path(new_name+".zip")
    with zipfile.ZipFile(host) as src,zipfile.ZipFile(output,"x") as dst:
        for record in src.infolist():
            assert record.filename.startswith(name+"/")
            key=record.filename[len(name)+1:]
            data=files.pop(key,src.read(record))
            if key=="STUDIO.txt":
                data=data.decode().replace("revisione 2","revisione 3").replace(
                    "Whisper Base e il riconoscimento CREMA non sono inclusi nella versione Mac.",
                    """Trascrivi voce crea una bozza in italiano o inglese. In Brani scegli la lingua e conferma il primo download di Whisper Base (circa 60 MB). Se c’è una traccia vocale viene usata per prima. Il brano resta sul computer. Correggi il testo e salvalo per riallineare le parole. Controlla il risultato prima del LIVE.
CREMA riconosce gli accordi localmente. Su un brano strumentale puoi usare le battute senza inserire testo.""").encode()
            info=copy.copy(record)
            info.filename=new_name+"/"+key
            dst.writestr(info,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=5)
        for key,data in files.items():
            assert key.startswith(prefix)
            info=zipfile.ZipInfo(new_name+"/"+key)
            info.create_system=3
            info.external_attr=(0o100755 if key.endswith(("vf-lyrics-base","whisper-cli","vf-crema")) else 0o100644)<<16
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
    call(tools / "ffmpeg", "-v", "error", "-i", Path(os.environ["SAMPLE"]), "-ac", "2", "-ar", "44100", "-b:a", "320k", voice)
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
    original = digest(track)
    command = [app / "vf-server-rs", "--portable", "--port", "0"]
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
        profiles = state["studioProfiles"]
        assert len(profiles) == 31 and all(p["engineReady"] for p in profiles)
        assert ["other", "strings", "studio-strings"] in state["capabilities"]["studioFilters"]
        assert subprocess.run(command, cwd=app, capture_output=True, timeout=10).returncode
        print("PASS server, 31 profiles, single instance", flush=True)
        if Path("/Applications/Google Chrome.app").exists():
            subprocess.run(["node", "tools/smoke-mac.cjs", base, root], check=True, timeout=100)
        else:
            print("No Chrome browser installed on this runner")
        assert state["capabilities"]["lyricsAlign"]
        chords = request("chords", {"action":"preview","songId":sid,"force":True})
        labels = [e["label"] for e in chords["events"]]
        print("PASS CREMA", labels, flush=True)
        assert chords["status"]=="ready" and "CREMA" in chords["analyzer"] and len(labels)>=3
        profile_id = "whisper-base-q5"
        def model():
            return next(m for m in request("model-status")["localProfiles"] if m["id"]==profile_id)
        p=model()
        print("MODEL", p, flush=True)
        assert p["engineReady"] and not p["installed"]
        listen = dict(songId=sid,language="en",listen=True,preview=True)
        assert request("lyrics/retry",listen)["status"]=="missing-model"
        request("model-download-profile", {"id":profile_id, "consent":True})
        for i in range(90):
            p=model()
            if p["available"]: break
            if i%15==0: print("WAIT",p,flush=True)
            time.sleep(2)
        assert p["available"],p
        draft=request("lyrics/retry",listen)
        print("PREVIEW", draft.get("status"), len(draft.get("text","")), flush=True)
        assert draft["status"]=="preview" and "country" in draft["text"].lower()
        assert draft["wordStartsMs"] and draft["lrc"]
        print("PASS Whisper Base timed draft",len(draft["text"].split()),flush=True)
        edit = draft["text"].replace("country","country!",1)
        assert request("chordpro",dict(songId=sid,text=edit))["status"]=="saved"
        aligned=request("lyrics/align",dict(songId=sid,language="en",profile=profile_id))
        print("SYNC",aligned,flush=True)
        assert aligned["status"]=="done" and aligned["coverage"]>=0.8 and aligned["wordStartsMs"]
        assert request("lyrics/retry",listen)["status"]=="existing"
        assert not list((app/".runtime/lyrics-sync").glob("*/.speech-*"))
        assert digest(track)==original
        print("PASS realignment and preserved original",flush=True)
    finally:
        server.terminate()
        server.wait(timeout=10)


sid = "0123456789abcdef"
with tempfile.TemporaryDirectory() as work:
    package_root = package(Path(work).resolve(), os.environ["ARCH"])
    prepare(package_root)
    exercise(package_root)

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
    name = f"VoiceFollowing-1.1.0-RC3-macOS-{arch}"
    url = "https://github.com/tnzxpool/VoiceFollowing-Releases/releases/download/v1.1.0-rc3-r1/"
    host = work / "host.zip"
    get(url + name + ".zip", host)
    expected = {
        "Intel": "f183d59e7c8edc9235189cc0ac3517371c80a97a7fa2edc080b4c61e8256a3a1",
        "Silicon": "c3da4ee5eebd0200a9432523bb8ea6d0fec5e35150f846ff06b7543cb274145a",
    }
    assert digest(host) == expected[arch]
    source = Path("specialist.zip")
    assert digest(source) == os.environ["ARTIFACT_SHA"]
    with zipfile.ZipFile(source) as wrapper:
        with tarfile.open(fileobj=wrapper.open(f"specialist-{arch}.tar.gz"), mode="r:gz") as tg:
            entry = tg.getmember("stem-specialist")
            assert entry.isfile() and entry.size < 50_000_000
            binary = tg.extractfile(entry).read()
    host_hash = {"Intel": "f68c374ff90a23ea906f3a3b1a900b44d408181ea8e9dab2a3f4429844966d65", "Silicon": "086431b267bc387d1f2628a925e2802a95618aaf487a428bb561dacd333bcb22"}[arch]
    compiled = work / "vf-server-rs"
    get("https://htnzlab.it/prodotti/voicefollowing/mac-" + host_hash[:32] + ".gz", compiled)
    compiled.write_bytes(gzip.decompress(compiled.read_bytes()))
    assert digest(compiled) == host_hash
    compiled.chmod(0o755)
    call("codesign", "--force", "--sign", "-", compiled)
    call("codesign", "--verify", "--strict", compiled)
    print("SERVER",digest(compiled),flush=True)
    new_name = name + "-r2"
    output = Path(new_name + ".zip")
    tool = "Programma/StemBatch/.tools/stem-specialist"
    with zipfile.ZipFile(host) as src, zipfile.ZipFile(output, "x") as dst:
        for record in src.infolist():
            assert record.filename.startswith(name + "/")
            key = record.filename[len(name) + 1:]
            data = src.read(record)
            if key == "Programma/vf-server-rs":
                data = compiled.read_bytes()
            if key == tool:
                assert data != binary
                data = binary
            if key == "STUDIO.txt":
                intro = """VoiceFollowing 1.1.0 RC3 · revisione 2 per Mac

Apri VoiceFollowing.command. I componenti hanno firma locale e non sono notarizzati.
Per una prova apri Scalette, scegli Apri .vfset in LIVE e seleziona Quattro-accordi.vfset.
Il nuovo separatore evita un secondo calcolo quando il modello usa lo stesso segnale.
Il server aggiornato controlla lo spazio disponibile sul Mac per i modelli.
Quando lo specialista elabora più blocchi, dopo il secondo compare la stima del tempo residuo.
Tieni aperta la pagina durante il lavoro. Le nuove tracce entrano nel mixer a volume zero.
Per risultati misti o sostituzioni conferma le tracce da conservare.
Whisper Base e il riconoscimento CREMA non sono inclusi nella versione Mac.
"""
                text = data.decode("utf-8").split("\n\n", 1)[1]
                data = (intro + "\n" + text.replace("Su macOS 13 o", "Su macOS 13.4 o")).encode()
            info = copy.copy(record)
            info.filename = new_name + "/" + key
            dst.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=5)
    call("ditto", "-x", "-k", output, work)
    root = work / new_name
    assert (root / tool).read_bytes() == binary
    print("PACKAGE", digest(output), output, flush=True)
    return root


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
    song = dict(id=sid, title="Synthetic test", artist="Demo", frames=352800, sampleRate=44100,
                audio=str(media / "audio.mp3"), audioFormat="mp3", tracks=[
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
        request("model-download-profile", {"id": "studio-strings", "consent": True})
        for i in range(100):
            profile = next(p for p in request("state")["studioProfiles"] if p["id"] == "studio-strings")
            if profile["available"]:
                break
            time.sleep(2)
        assert profile["available"], profile.get("reason")
        print("PASS strings model ready", flush=True)
        route = "track-recalculations"
        job = request(route, dict(songId=sid, sourceRole="other", targetRole="strings",
                                  modelId="studio-strings", autoAdd=True))
        route += "/" + job["id"]
        seen_progress = False
        for i in range(210):
            time.sleep(2)
            job = request(route)
            if job.get("blocks") and not seen_progress:
                print("BLOCKS", job["blocks"])
                seen_progress = True
            if job["status"] not in ("queued", "running"):
                break
        assert job["status"] == "accepted", (job["status"], job.get("error"))
        with urllib.request.urlopen(base + "media/" + sid + "/strings", timeout=10) as response:
            preview = response.read()
        assert len(preview) > 10000
        out = root / "preview.mp3"
        out.write_bytes(preview)
        def frames(file):
            return len(call(tools / "ffmpeg", "-v", "error", "-i", file, "-ar", "44100", "-ac", "2", "-f", "s16le", "-")) // 4
        sizes = frames(track), frames(out)
        assert abs(sizes[0] - sizes[1]) <= 1152, sizes
        assert job["addedRoles"] == ["strings"]
        assert digest(track) == original
        song = next(s for s in request("state")["library"] if s["id"] == sid)
        assert {t["id"] for t in song["tracks"]} >= {"strings", "other"}
        assert next(t for t in song["tracks"] if t["id"] == "strings")["defaultGain"] == 0
        print("PASS strings extraction, preview and save", sizes, flush=True)
    finally:
        server.terminate()
        server.wait(timeout=10)


sid = "0123456789abcdef"
with tempfile.TemporaryDirectory() as work:
    package_root = package(Path(work).resolve(), os.environ["ARCH"])
    prepare(package_root)
    exercise(package_root)

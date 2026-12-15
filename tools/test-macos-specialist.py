"""Check the signed specialist with an already published, checksum-pinned host."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import urllib.request
import zipfile


def run(*cmd):
    subprocess.run(cmd, check=True, timeout=100)


checksums = {
    "Intel": "f183d59e7c8edc9235189cc0ac3517371c80a97a7fa2edc080b4c61e8256a3a1",
    "Silicon": "c3da4ee5eebd0200a9432523bb8ea6d0fec5e35150f846ff06b7543cb274145a",
}
arch = os.environ["ARCH"]
name = f"VoiceFollowing-1.1.0-RC3-macOS-{arch}"
base = "https://github.com/tnzxpool/VoiceFollowing-Releases/releases/download/v1.1.0-rc3-r1/"
with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp).resolve()
    archive = work / "host.zip"
    run("curl", "-fsSL", "--retry", "2", "-o", archive, base + name + ".zip")
    assert hashlib.sha256(archive.read_bytes()).hexdigest() == checksums[arch]
    run("ditto", "-x", "-k", archive, work)
    host = work / name
    app = host / "Programma"
    tools = app / "StemBatch/.tools"
    specialist = tools / "stem-specialist"
    specialist.unlink()
    shutil.copy2("stem-specialist", specialist)
    run("bash", "-n", host / "VoiceFollowing.command")
    for path in [app / "vf-server-rs", tools / "stembatch-rs", specialist, tools / "stems-rs"]:
        run("codesign", "--verify", "--strict", path)
        run("lipo", path, "-verify_arch", os.environ["CPU"])
    with zipfile.ZipFile(host / "Quattro-accordi.vfset") as demo:
        assert demo.testzip() is None
        assert json.loads(demo.read("manifest.json"))["songs"][0]["duration"] == 8
    catalog = subprocess.check_output([tools / "stembatch-rs", "model-catalog"], timeout=15)
    assert b"strings" in catalog
    cmd = [app / "vf-server-rs", "--portable", "--port", "0"]
    server = subprocess.Popen(cmd, cwd=app, stdout=subprocess.PIPE, text=True)
    try:
        url = server.stdout.readline().strip().split()[-1]
        assert re.fullmatch(r"http://127\.0\.0\.1:\d+/", url)
        for route in ["", "api/jobs", "api/state"]:
            with urllib.request.urlopen(url + route, timeout=10) as response:
                data = response.read()
                assert response.status == 200 and data
                if route:
                    state = json.loads(data)
        profiles = state["studioProfiles"]
        assert len(profiles) == 31 and all(p["engineReady"] for p in profiles)
        filters = state["capabilities"]["studioFilters"]
        assert ["other", "strings", "studio-strings"] in filters
        second = subprocess.run(cmd, cwd=app, capture_output=True, timeout=15)
        assert second.returncode and server.poll() is None
        print("PASS", arch, "server, single instance, demo,", len(profiles), "profiles,", len(filters), "filters")
    finally:
        server.terminate()
        server.wait(timeout=10)

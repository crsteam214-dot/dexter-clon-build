#!/usr/bin/env python3
"""Build DexterClon-Setup.exe on a Windows runner (GitHub Actions).

Design: NO Dexter frontend/asar in git. The runner downloads the official
Dexter installer from the public update feed, extracts app.asar, patches the
backend host to http://127.0.0.1:18080 (7 substitutions in 3 JS files),
stages Electron 30.5.1 stock + patched frontend + clone backend (this repo)
+ Python embeddable, and packs a 7-Zip SFX installer (unsigned).
Verbose logging everywhere; every step prints sizes/hashes/counts.
"""
import hashlib, json, os, shutil, struct, subprocess, sys, urllib.request, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / "work"
STAGE = WORK / "stage"
APP = STAGE / "app"
OUT = ROOT / "dist"
FEED = "https://pub-74bbdb71b8694c30a1d545f83a85ed5e.r2.dev/prod"
URLS = {
    "electron.zip": "https://github.com/electron/electron/releases/download/v30.5.1/electron-v30.5.1-win32-x64.zip",
    "python.zip": "https://www.python.org/ftp/python/3.12.7/python-3.12.7-embed-amd64.zip",
    "Dexter-Setup.exe": f"{FEED}/Dexter-Windows-3.5.7-Setup.exe",
}
SEVEN = Path(r"C:\Program Files\7-Zip\7z.exe")
OLD = b"https://dexter-backend-prod.up.railway.app"
NEW = b"http://127.0.0.1:18080"

def log(*a): print("[build]", *a, flush=True)
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""): h.update(c)
    return h.hexdigest()
def run(*a, **kw):
    log("+", " ".join(str(x) for x in a))
    subprocess.run([str(x) for x in a], check=True, **kw)

def download(name, url):
    dst = WORK / name
    log("download", url)
    req = urllib.request.Request(url, headers={"User-Agent": "dexter-clon-build"})
    with urllib.request.urlopen(req, timeout=600) as r, open(dst, "wb") as f:
        shutil.copyfileobj(r, f, 1 << 20)
    log(name, dst.stat().st_size, "sha256", sha(dst)[:16])
    return dst

def extract_asar(asar: Path, dest: Path):
    """Pure-python asar extractor (no npm dependency)."""
    data = asar.read_bytes()
    # Chromium pickle: u32 payload_size, u32 header_size, u32 header_payload, u32 json_len
    json_len = struct.unpack_from("<I", data, 12)[0]
    header = json.loads(data[16:16 + json_len])
    base = 16 + json_len
    # align base to 4
    if base % 4: base += 4 - base % 4
    count = [0]
    def walk(node, rel):
        for name, meta in node.get("files", {}).items():
            p = rel / name
            if "files" in meta:
                walk(meta, p)
            elif meta.get("unpacked"):
                count[0] += 1  # copied later from app.asar.unpacked
            else:
                off = base + int(meta["offset"]); size = int(meta["size"])
                out = dest / p; out.parent.mkdir(parents=True, exist_ok=True)
                out.write_bytes(data[off:off + size]); count[0] += 1
    walk(header, Path("."))
    log("asar extracted entries", count[0])
    return count[0]

def main():
    if WORK.exists(): shutil.rmtree(WORK)
    STAGE.mkdir(parents=True); OUT.mkdir(exist_ok=True)
    for name, url in URLS.items(): download(name, url)

    # Electron stock
    APP.mkdir(parents=True)
    with zipfile.ZipFile(WORK / "electron.zip") as z: z.extractall(APP)
    (APP / "electron.exe").rename(APP / "DexterClon.exe")
    d = APP / "resources/default_app.asar"
    if d.exists(): d.unlink()
    log("electron staged", sum(1 for _ in APP.rglob("*") if _.is_file()))

    # Official installer -> NSIS payload -> app.asar (+unpacked)
    run(SEVEN, "x", "-y", f"-o{WORK}/nsis", WORK / "Dexter-Setup.exe")
    payloads = list((WORK / "nsis").rglob("app-64.7z")) + list((WORK / "nsis").rglob("*.7z"))
    log("nsis payloads", [str(p.relative_to(WORK)) for p in payloads])
    assert payloads, "no NSIS payload found"
    run(SEVEN, "x", "-y", f"-o{WORK}/payload", payloads[0])
    asars = list((WORK / "payload").rglob("app.asar"))
    log("asars", [str(p.relative_to(WORK)) for p in asars])
    assert asars, "app.asar not found in payload"
    front = APP / "resources/app"; front.mkdir(parents=True)
    extract_asar(asars[0], front)
    unpacked = asars[0].parent / "app.asar.unpacked"
    if unpacked.exists():
        shutil.copytree(unpacked, front, dirs_exist_ok=True)
        log("unpacked merged", sum(1 for _ in unpacked.rglob("*") if _.is_file()))

    # Patch backend host (exact known substitution)
    total = 0
    for js in list(front.rglob("*.js")):
        b = js.read_bytes(); n = b.count(OLD)
        if n:
            js.write_bytes(b.replace(OLD, NEW)); total += n
            log("patched", js.relative_to(front), n)
    log("patch total substitutions", total)
    assert total >= 1, "backend host not found to patch"
    main_js = (front / "dist-electron/main.js").read_bytes()
    assert NEW in main_js and OLD not in main_js

    # Python embeddable + backend from repo
    py = STAGE / "python"; py.mkdir()
    with zipfile.ZipFile(WORK / "python.zip") as z: z.extractall(py)
    shutil.copytree(ROOT / "backend", STAGE / "backend",
                    ignore=shutil.ignore_patterns("__pycache__", "*.db"))
    log("backend staged", sum(1 for _ in (STAGE / "backend").rglob("*") if _.is_file()))

    (STAGE / "iniciar.ps1").write_text(
        "$ErrorActionPreference='SilentlyContinue'\r\n"
        "$root=Split-Path -Parent $MyInvocation.MyCommand.Path\r\n"
        "$back=Start-Process -FilePath \"$root\\python\\pythonw.exe\" "
        "-ArgumentList \"`\"$root\\backend\\server.py`\" --port 18080 "
        "--db `\"$root\\backend\\dexter-clon.db`\"\" -WorkingDirectory \"$root\\backend\" -PassThru\r\n"
        "for($i=0;$i -lt 60;$i++){ try{ $r=Invoke-WebRequest -UseBasicParsing "
        "http://127.0.0.1:18080/health -TimeoutSec 2; if($r.StatusCode -eq 200){break} }catch{}; "
        "Start-Sleep -Milliseconds 500 }\r\n"
        "$app=Start-Process -FilePath \"$root\\app\\DexterClon.exe\" -PassThru\r\n"
        "$app.WaitForExit()\r\n"
        "if($back -and -not $back.HasExited){ Stop-Process -Id $back.Id -Force }\r\n")
    (STAGE / "DexterClon.bat").write_text(
        "@echo off\r\npowershell -NoProfile -ExecutionPolicy Bypass -File \"%~dp0iniciar.ps1\"\r\n")
    (STAGE / "instalar.bat").write_text(
        "@echo off\r\nset DEST=%LOCALAPPDATA%\\DexterClon\r\n"
        "robocopy \"%~dp0.\" \"%DEST%\" /E /NFL /NDL /NJH /NJS >nul\r\n"
        "powershell -NoProfile -Command \"$s=(New-Object -ComObject WScript.Shell)."
        "CreateShortcut([Environment]::GetFolderPath('Desktop')+'\\DexterClon.lnk');"
        "$s.TargetPath='%DEST%\\DexterClon.bat';$s.WorkingDirectory='%DEST%';$s.Save()\"\r\n"
        "start \"\" \"%DEST%\\DexterClon.bat\"\r\n")
    (STAGE / "README-SIN-FIRMAR.txt").write_text(
        "DexterClon - instalador SIN FIRMAR (SmartScreen puede avisar).\r\n"
        "Frontend oficial parcheado a http://127.0.0.1:18080 + backend clon.\r\n"
        "AutoBlur: OBS >=32 + Composite Blur 1.6.1; Boxes sin plugin.\r\n")

    manifest = {str(p.relative_to(STAGE)): {"bytes": p.stat().st_size, "sha256": sha(p)}
                for p in sorted(STAGE.rglob("*")) if p.is_file()}
    (STAGE / "MANIFIESTO-HASHES.json").write_text(json.dumps(manifest, indent=1))
    log("stage files", len(manifest), "bytes", sum(v["bytes"] for v in manifest.values()))

    # SFX
    sfx = SEVEN.parent / "7z.sfx"
    assert sfx.exists(), f"7z.sfx missing at {sfx}"
    config = WORK / "config.txt"
    config.write_text(';!@Install@!UTF-8!\r\nTitle="DexterClon (sin firmar)"\r\n'
                      'BeginPrompt="Instalar DexterClon (SIN FIRMAR) y arrancar?"\r\n'
                      'RunProgram="instalar.bat"\r\n;!@InstallEnd@!\r\n')
    archive = WORK / "dexterclon.7z"
    run(SEVEN, "a", "-t7z", "-mx=9", "-mmt=on", archive, str(STAGE) + r"\*")
    exe = OUT / "DexterClon-Setup.exe"
    with open(exe, "wb") as out:
        for part in (sfx, config, archive):
            with open(part, "rb") as f: shutil.copyfileobj(f, out, 1 << 20)
    log("EXE", exe.stat().st_size, "sha256", sha(exe), "md5",
        hashlib.md5(exe.read_bytes()).hexdigest())
    run(SEVEN, "t", exe)
    (OUT / "DexterClon-Setup.exe.sha256").write_text(f"{sha(exe)}  DexterClon-Setup.exe\n")
    log("OK", exe)

if __name__ == "__main__":
    main()

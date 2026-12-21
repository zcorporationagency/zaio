#!/usr/bin/env python3
"""zaio - tools serbaguna untuk Termux / Linux."""
import argparse, base64, csv, glob, hashlib, io, json, os, platform, re, secrets, shlex, shutil, socket, string, subprocess, sys, textwrap, zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

IMG = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif"}
TERMUX = "com.termux" in os.environ.get("PREFIX", "")

COLOR = sys.stdout.isatty() and "NO_COLOR" not in os.environ


def paint(code, text):
    return f"\033[{code}m{text}\033[0m" if COLOR else str(text)


def die(msg):
    sys.exit(paint(31, f"[x] {msg}"))


def ok(path):
    print(paint(32, f"[✓] Selesai: {path}"))


def size(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} TB"


def run(cmd):
    if not shutil.which(cmd[0]):
        die(f"'{cmd[0]}' belum ada. Jalankan: zaio setup")
    if subprocess.run(cmd).returncode:
        die(f"{cmd[0]} gagal")


# ---------- lokasi & output ----------
def resolve(p, loc):
    p = Path(p).expanduser()
    return p if p.is_absolute() or not loc else Path(loc).expanduser() / p


def src(a, folder=False):
    p = resolve(a.input, a.loc)
    if not (p.is_dir() if folder else p.is_file()):
        die(f"{'Folder' if folder else 'File'} tidak ditemukan: {p}")
    return p.resolve()


def dest(a, source, name, ext=""):
    base = Path(a.loc).expanduser() if a.loc else source.parent
    if a.out:
        p = resolve(a.out, a.loc)
        if ext and (a.out.endswith("/") or p.is_dir()):
            p = p / (name + ext)
        elif ext and p.suffix.lower() != ext:
            p = p.with_name(p.name + ext)
    else:
        p = base / (name + ext)
    if not a.force:  # jangan menimpa file lama
        first, n = p, 1
        while p.exists():
            p = first.with_name(f"{first.stem}_{n}{first.suffix}")
            n += 1
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


# ---------- media ----------
def gif(a):
    s = src(a)
    out = dest(a, s, s.stem, ".gif")
    cut = (["-ss", a.start] if a.start else []) + (["-t", a.duration] if a.duration else [])
    vf = (f"fps={a.fps},scale={a.width}:-1:flags=lanczos,split[x][y];"
          "[x]palettegen[p];[y][p]paletteuse")
    run(["ffmpeg", "-y", *cut, "-i", str(s), "-vf", vf, "-loop", "0", str(out)])
    ok(out)


def mp3(a):
    s = src(a)
    out = dest(a, s, s.stem, ".mp3")
    run(["ffmpeg", "-y", "-i", str(s), "-vn", "-q:a", "2", str(out)])
    ok(out)


def compress(a):
    s = src(a)
    out = dest(a, s, s.stem + "_kecil", ".mp4")
    if out.resolve() == s:
        die("Output tidak boleh sama dengan input")
    run(["ffmpeg", "-y", "-i", str(s), "-c:v", "libx264", "-crf", str(a.crf),
         "-preset", "veryfast", "-c:a", "aac", "-b:a", "128k", str(out)])
    ok(out)


def dl(a):
    folder = Path(a.loc or ".").expanduser()
    name = "%(title).80s"
    if a.out:
        p = resolve(a.out, a.loc)
        if a.out.endswith("/") or p.is_dir():
            folder = p
        else:
            folder, name = p.parent, p.name
    folder.mkdir(parents=True, exist_ok=True)
    cmd = ["yt-dlp", "-P", str(folder), "-o", name + ".%(ext)s"]
    if a.audio:
        cmd += ["-x", "--audio-format", "mp3"]
    else:
        h = f"[height<={a.quality}]" if a.quality else ""
        cmd += ["-f", f"bv*{h}+ba/b{h}", "--merge-output-format", "mp4"]
    run(cmd + ["--", a.url])
    ok(folder)


# ---------- PDF ----------
def images_to_pdf(blobs, out):
    try:
        from PIL import Image, ImageOps
    except ImportError:
        die("Pillow belum ada. Jalankan: zaio setup")
    pages = []
    for b in blobs:
        im = ImageOps.exif_transpose(Image.open(io.BytesIO(b))).convert("RGBA")
        bg = Image.new("RGB", im.size, "white")
        bg.paste(im, mask=im.getchannel("A"))
        pages.append(bg)
    if not pages:
        die("Tidak ada foto")
    pages[0].save(out, "PDF", save_all=True, append_images=pages[1:])
    ok(out)


def natural(s):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", str(s))]


def zip2pdf(a):
    s = src(a)
    with zipfile.ZipFile(s) as z:
        names = sorted((n for n in z.namelist() if Path(n).suffix.lower() in IMG
                        and not n.startswith("__MACOSX")), key=natural)
        images_to_pdf((z.read(n) for n in names), dest(a, s, s.stem, ".pdf"))


def img2pdf(a):
    s = src(a, folder=True)
    files = sorted((f for f in s.iterdir() if f.suffix.lower() in IMG), key=natural)
    images_to_pdf((f.read_bytes() for f in files), dest(a, s, s.name, ".pdf"))


def txt2pdf(a):
    s = src(a)
    out = dest(a, s, s.stem, ".pdf")
    write_pdf(s.read_text("utf-8-sig", errors="replace"), out)


def write_pdf(text, out):
    lines = []
    for raw in text.expandtabs(4).splitlines():
        lines += textwrap.wrap(raw, 80, replace_whitespace=False) or [""]
    pages = [lines[i:i + 60] for i in range(0, len(lines), 60)] or [[""]]
    esc = lambda t: t.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    kids = " ".join(f"{4 + i * 2} 0 R" for i in range(len(pages)))
    objs = ["<< /Type /Catalog /Pages 2 0 R >>",
            f"<< /Type /Pages /Kids [{kids}] /Count {len(pages)} >>",
            "<< /Type /Font /Subtype /Type1 /BaseFont /Courier /Encoding /WinAnsiEncoding >>"]
    for i, page in enumerate(pages):
        body = "BT /F1 10 Tf 12 TL 57 790 Td " + " ".join(f"({esc(l)}) '" for l in page) + " ET"
        size = len(body.encode("cp1252", "replace"))
        objs.append("<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
                    f"/Resources << /Font << /F1 3 0 R >> >> /Contents {5 + i * 2} 0 R >>")
        objs.append(f"<< /Length {size} >>\nstream\n{body}\nendstream")
    data, offs = bytearray(b"%PDF-1.4\n"), []
    for i, o in enumerate(objs, 1):
        offs.append(len(data))
        data += f"{i} 0 obj\n{o}\nendobj\n".encode("cp1252", "replace")
    xref = len(data)
    data += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    data += "".join(f"{o:010d} 00000 n \n" for o in offs).encode()
    data += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    out.write_bytes(data)
    ok(out)


# ---------- teks ----------
def txt2csv(a):
    s = src(a)
    out = dest(a, s, s.stem, ".csv")
    lines = [l for l in s.read_text("utf-8-sig", errors="replace").splitlines() if l.strip()]
    d = a.delimiter or next((c for c in "\t|;," if lines and c in lines[0]), None)
    if d == "\\t":
        d = "\t"
    with open(out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        for l in lines:
            w.writerow([c.strip() for c in (l.split(d) if d else l.split())])
    ok(out)


def txt2svg(a):
    from xml.sax.saxutils import escape
    s = src(a)
    out = dest(a, s, s.stem, ".svg")
    text = s.read_text("utf-8-sig", errors="replace").expandtabs(4)
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", text)
    lines = text.splitlines() or [""]
    w, h = max(map(len, lines)) * 10 + 40, len(lines) * 20 + 30
    rows = "".join(f'<text x="20" y="{30 + i * 20}" xml:space="preserve">{escape(l)}</text>\n'
                   for i, l in enumerate(lines))
    out.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
                   'font-family="monospace" font-size="16">\n<rect width="100%" height="100%" '
                   f'fill="white"/>\n{rows}</svg>\n', "utf-8")
    ok(out)


def docx_text(path):
    ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read("word/document.xml"))
    parts = {ns + "tab": "\t", ns + "br": "\n"}
    return "\n".join("".join((e.text or "") if e.tag == ns + "t" else parts.get(e.tag, "")
                             for r in p.iter(ns + "r") for e in r)
                     for p in root.iter(ns + "p")) + "\n"


def docx2txt(a):
    s = src(a)
    out = dest(a, s, s.stem, ".txt")
    out.write_text(docx_text(s), "utf-8")
    ok(out)


def docx2pdf(a):
    s = src(a)
    print("Catatan: hanya teks yang dipindah (tanpa gambar dan format).")
    write_pdf(docx_text(s), dest(a, s, s.stem, ".pdf"))


def txt2docx(a):
    from xml.sax.saxutils import escape
    s = src(a)
    out = dest(a, s, s.stem, ".docx")
    text = s.read_text("utf-8-sig", errors="replace")
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]", "", text)
    body = ""
    for line in text.splitlines() or [""]:
        runs = "<w:tab/>".join(f'<w:t xml:space="preserve">{escape(t)}</w:t>'
                               for t in line.split("\t"))
        body += f"<w:p><w:r>{runs}</w:r></w:p>"
    ct = "application/vnd.openxmlformats-"
    rel = "http://schemas.openxmlformats.org/"
    files = {
        "[Content_Types].xml":
            f'<Types xmlns="{rel}package/2006/content-types">'
            f'<Default Extension="rels" ContentType="{ct}package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/word/document.xml" '
            f'ContentType="{ct}officedocument.wordprocessingml.document.main+xml"/></Types>',
        "_rels/.rels":
            f'<Relationships xmlns="{rel}package/2006/relationships"><Relationship Id="rId1" '
            f'Type="{rel}officeDocument/2006/relationships/officeDocument" '
            'Target="word/document.xml"/></Relationships>',
        "word/document.xml":
            f'<w:document xmlns:w="{rel}wordprocessingml/2006/main"><w:body>{body}'
            '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1440" w:right="1440" '
            'w:bottom="1440" w:left="1440"/></w:sectPr></w:body></w:document>',
    }
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name, xml in files.items():
            z.writestr(name, xml)
    ok(out)


# ---------- zip ----------
def do_zip(a):
    s = src(a, folder=True)
    out = dest(a, s, s.name, ".zip")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, strict_timestamps=False) as z:
        for f in s.rglob("*"):
            if f.resolve() != out.resolve():
                z.write(f, Path(s.name) / f.relative_to(s))
    ok(out)


def unzip(a):
    s = src(a)
    if a.out and a.out.endswith("/"):
        a.out, folder = None, resolve(a.out, a.loc).resolve()
        keep, a.loc = a.loc, str(folder)
        out = dest(a, s, s.stem)
        a.out, a.loc = str(folder) + "/", keep
    else:
        out = dest(a, s, s.stem)
    with zipfile.ZipFile(s) as z:
        z.extractall(out)
    ok(out)


def sha(a):
    s = src(a)
    digest = file_hash(s, a.algo)
    if a.check:
        if digest != a.check.strip().lower():
            die(f"TIDAK COCOK: {s.name}\n  hasil : {digest}\n  target: {a.check.strip().lower()}")
        print(paint(32, f"[✓] Cocok ({a.algo}): {s.name}"))
    else:
        print(digest, s.name)


def mute(a):
    s = src(a)
    out = dest(a, s, s.stem + "_bisu", s.suffix.lower())
    if out.resolve() == s:
        die("Output tidak boleh sama dengan input")
    run(["ffmpeg", "-y", "-i", str(s), "-an", "-c:v", "copy", str(out)])
    ok(out)


def file_hash(path, algo="sha256"):
    h = hashlib.new(algo)
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ---------- git ----------
def git(*args):
    run(["git", *args])


def git_menu(a):
    presets = {
        "1": ("Nama", "user.name"), "2": ("Email", "user.email"),
        "3": ("Branch default (main)", "init.defaultBranch"),
        "4": ("Editor (nano/vim)", "core.editor"),
        "5": ("Pull rebase (true/false)", "pull.rebase"),
        "6": ("Warna (auto/never)", "color.ui"),
        "7": ("Line ending (input/true/false)", "core.autocrlf"),
        "8": ("Simpan login (cache/store; store = teks polos)", "credential.helper"),
        "9": ("Cek izin file (false untuk /sdcard)", "core.fileMode"),
        "10": ("Auto upstream saat push (true)", "push.autoSetupRemote"),
    }
    while True:
        print("\n=== GIT CONFIGURATION (global) ===")
        for k, (label, key) in presets.items():
            print(f"{k:>3}. {label}  [{key}]")
        print(" 11. Pasang alias (st co br cm lg)\n 12. Trust folder (safe.directory)\n"
              " 13. Buat SSH key\n 14. Set key lain (bebas)\n 15. Hapus key\n"
              " 16. Lihat semua config\n 17. Edit file config\n  0. Keluar")
        c = input("Pilih: ").strip()
        try:
            if c == "0":
                return
            elif c in presets:
                v = input(f"{presets[c][0]}: ").strip()
                if v:
                    git("config", "--global", presets[c][1], v)
            elif c == "11":
                for k, v in {"st": "status", "co": "checkout", "br": "branch", "cm": "commit -m",
                             "lg": "log --oneline --graph --all"}.items():
                    git("config", "--global", "alias." + k, v)
            elif c == "12":
                p = input("Path folder repo: ").strip()
                if p:
                    git("config", "--global", "--add", "safe.directory", str(Path(p).expanduser()))
            elif c == "13":
                key = Path.home() / ".ssh" / "id_ed25519"
                key.parent.mkdir(mode=0o700, exist_ok=True)
                if not key.exists():
                    run(["ssh-keygen", "-t", "ed25519", "-C", input("Email: "), "-f", str(key)])
                print("\nTempel public key ini di GitHub > Settings > SSH keys:\n")
                print(Path(str(key) + ".pub").read_text())
            elif c == "14":
                git("config", "--global", input("Key: ").strip(), input("Value: "))
            elif c == "15":
                git("config", "--global", "--unset-all", input("Key: ").strip())
            elif c == "16":
                git("config", "--global", "--list")
            elif c == "17":
                git("config", "--global", "--edit")
        except SystemExit as e:  # error tidak menutup menu
            print(e)


# ---------- git cepat ----------
def git_out(folder, *args):
    r = subprocess.run(["git", "-C", str(folder), *args], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def git_set(a):
    name = a.folder or input("Folder project: ").strip()
    if not name:
        return
    d = resolve(name, a.loc).resolve()
    if not d.is_dir():
        die(f"Folder tidak ditemukan: {d}")
    branch = a.branch or (input("Branch [main]: ").strip() if not a.folder else "") or "main"
    url = a.remote
    if str(d).startswith(("/sdcard", "/storage")):
        if str(d) not in git_out(".", "config", "--global", "--get-all", "safe.directory").splitlines():
            git("config", "--global", "--add", "safe.directory", str(d))
    g = ["-C", str(d)]
    if not (d / ".git").exists():
        git(*g, "init")
        git(*g, "symbolic-ref", "HEAD", "refs/heads/" + branch)
    if str(d).startswith(("/sdcard", "/storage")):
        git(*g, "config", "core.fileMode", "false")
    if git_out(d, "symbolic-ref", "--short", "HEAD") != branch:
        exists = git_out(d, "rev-parse", "--verify", "refs/heads/" + branch)
        git(*g, "switch", *([] if exists else ["-c"]), branch)
    if not url and not git_out(d, "remote", "get-url", "origin"):
        url = input("URL repo GitHub (kosong = commit lokal saja): ").strip()
    if url:
        action = "set-url" if git_out(d, "remote", "get-url", "origin") else "add"
        git(*g, "remote", action, "origin", url)

    git(*g, "add", "-A")
    files = git_out(d, "diff", "--cached", "--name-only").splitlines()
    secret = [f for f in files if re.search(r"(^|/)(\.env[^/]*|id_rsa|id_ed25519)$|\.(pem|key|jks|keystore)$", f)]
    if secret:
        print("File rahasia terdeteksi:", ", ".join(secret))
        if input("Tetap ikutkan? (y/N): ").lower() != "y":
            git(*g, "reset", "-q")
            die("Dibatalkan. Masukkan file itu ke .gitignore dulu.")
    if files:
        git(*g, "commit", "-m", a.message or "update")
    if not git_out(d, "rev-parse", "--verify", "HEAD"):
        die("Belum ada file untuk di-commit")
    remote = git_out(d, "remote", "get-url", "origin")
    if remote:
        if not a.yes and input(f"Push '{branch}' ke {remote}? (y/N): ").lower() != "y":
            return print("Push dilewati.")
        git(*g, "push", "-u", "origin", branch)
    ok(f"{d} -> {branch}")


def git_quick(a):
    d = resolve(a.folder, a.loc)
    args = {"st": ["status", "-sb"], "pull": ["pull", "--ff-only"],
            "log": ["log", "--oneline", "--graph", "-15"]}[a.cmd]
    git("-C", str(d), *args)


# ---------- alias ----------
def rc_files():
    home = Path.home()
    rcs = [home / ".bashrc"]
    if (home / ".zshrc").exists() or os.environ.get("SHELL", "").endswith("zsh"):
        rcs.append(home / ".zshrc")
    fish = home / ".config" / "fish" / "config.fish"
    if fish.exists():
        rcs.append(fish)
    return rcs


def read_lines(rc):
    return rc.read_text("utf-8", errors="surrogateescape").splitlines() if rc.exists() else []


def write_lines(rc, lines):
    rc.write_text("\n".join(lines) + "\n", "utf-8", errors="surrogateescape")


def self_cmd():
    return [sys.executable if not shutil.which("python") else "python",
            str(Path(__file__).resolve())]


def make_alias(argv):
    """alias -l | alias -d NAMA | alias NAMA [argumen zaio...]"""
    if not argv or argv == ["-l"]:
        found = {l for rc in rc_files() for l in read_lines(rc)
                 if l.startswith("alias ") and "zaio" in l}
        print("\n".join(sorted(found)) or "Belum ada alias. Contoh: zaio alias z")
        return
    delete = argv[0] == "-d"
    if delete:
        argv = argv[1:]
    if not argv or not re.fullmatch(r"[A-Za-z_][\w-]*", argv[0]):
        die("Contoh: zaio alias z  |  zaio alias -d z  |  zaio alias pm -set projek -2 main")
    name = argv[0]
    line = f"alias {name}={shlex.quote(shlex.join([*self_cmd(), *argv[1:]]))}"
    for rc in rc_files():
        old = read_lines(rc)
        keep = [l for l in old if not l.startswith(f"alias {name}=")]
        if delete and keep == old:
            continue
        rc.parent.mkdir(parents=True, exist_ok=True)
        write_lines(rc, keep if delete else keep + [line])
    ok(f"alias {name} {'dihapus' if delete else 'dibuat'} (buka terminal baru)")


# ---------- alat tambahan ----------
def trim(a):
    s = src(a)
    out = dest(a, s, s.stem + "_potong", s.suffix.lower())
    if out.resolve() == s:
        die("Output tidak boleh sama dengan input")
    cut = ["-ss", a.start] + (["-t", a.duration] if a.duration else [])
    run(["ffmpeg", "-y", *cut, "-i", str(s), "-c", "copy", str(out)])
    ok(out)


def foto(a):
    s = src(a)
    out = dest(a, s, s.stem + "_kecil", ".jpg")
    if out.resolve() == s:
        die("Output tidak boleh sama dengan input")
    try:
        from PIL import Image, ImageOps
    except ImportError:
        die("Pillow belum ada. Jalankan: zaio setup")
    im = ImageOps.exif_transpose(Image.open(s)).convert("RGBA")
    bg = Image.new("RGB", im.size, "white")
    bg.paste(im, mask=im.getchannel("A"))
    bg.thumbnail((a.width, a.width))
    bg.save(out, "JPEG", quality=a.quality, optimize=True)
    ok(f"{out}  ({size(s.stat().st_size)} -> {size(out.stat().st_size)})")


def big(a):
    d = resolve(a.folder, a.loc)
    if not d.is_dir():
        die(f"Folder tidak ditemukan: {d}")
    files = []
    for root, _, names in os.walk(d):
        for n in names:
            f = os.path.join(root, n)
            if not os.path.islink(f):
                try:
                    files.append((os.path.getsize(f), f))
                except OSError:
                    pass
    for n, f in sorted(files, reverse=True)[:a.count]:
        print(f"{paint(33, f'{size(n):>10}')}  {f}")


def dupe(a):
    """Cari file kembar. Hanya menampilkan, tidak menghapus."""
    d = resolve(a.folder, a.loc)
    if not d.is_dir():
        die(f"Folder tidak ditemukan: {d}")
    by_size = {}
    for root, dirs, names in os.walk(d):
        dirs[:] = [x for x in dirs if x != ".git"]
        for n in names:
            f = os.path.join(root, n)
            try:
                if os.path.isfile(f) and not os.path.islink(f) and os.path.getsize(f):
                    by_size.setdefault(os.path.getsize(f), []).append(f)
            except OSError:
                pass
    groups = []
    for n, files in by_size.items():
        if len(files) < 2:
            continue
        same = {}
        for f in files:
            try:
                same.setdefault(file_hash(f), []).append(f)
            except OSError:
                pass
        groups += [(n, sorted(g)) for g in same.values() if len(g) > 1]
    for n, files in sorted(groups, reverse=True):
        print(paint(33, f"{size(n)} x {len(files)}"))
        print("".join(f"  {f}\n" for f in files), end="")
    wasted = sum(n * (len(g) - 1) for n, g in groups)
    print(f"{len(groups)} kelompok kembar, {size(wasted)} terbuang" if groups else "Tidak ada file kembar.")


def local_ip():
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as c:
            c.connect(("10.255.255.255", 1))
            return c.getsockname()[0]
    except OSError:
        return "127.0.0.1"


def serve(a):
    d = resolve(a.folder, a.loc)
    if not d.is_dir():
        die(f"Folder tidak ditemukan: {d}")
    print(paint(33, "Semua orang di WiFi yang sama bisa melihat isi folder ini."))
    print(f"Buka: http://{local_ip()}:{a.port}   (Ctrl+C untuk berhenti)")
    subprocess.run([sys.executable, "-m", "http.server", str(a.port), "-d", str(d)])


def info(a):
    disk = shutil.disk_usage(Path.home())
    print(f"Sistem : {'Termux' if TERMUX else platform.system()} ({platform.machine()})")
    print(f"Python : {platform.python_version()}")
    print(f"Disk   : {size(disk.free)} kosong dari {size(disk.total)}")
    print(f"IP     : {local_ip()}")
    for tool in ("ffmpeg", "git", "yt-dlp", "ssh"):
        found = shutil.which(tool)
        print(f"{tool:<7}: {paint(32, 'ada') if found else paint(31, 'belum')}")


def password(a):
    if a.length < 8:
        die("Minimal 8 karakter")
    chars = string.ascii_letters + string.digits + "!@#$%^&*-_"
    print("".join(secrets.choice(chars) for _ in range(a.length)))


# ---------- fitur lanjutan ----------
def frames(a):
    s = src(a)
    out = dest(a, s, s.stem + "_frames")
    out.mkdir(exist_ok=True)
    run(["ffmpeg", "-y", "-i", str(s), "-vf", f"fps={a.fps}", "-q:v", "2",
         str(out / "frame_%04d.jpg")])
    ok(f"{out}  ({len(list(out.glob('frame_*.jpg')))} gambar)")


def atempo(x):
    """atempo hanya menerima 0.5-2.0 per filter, jadi dirantai."""
    parts = []
    while x > 2.0:
        parts.append(2.0)
        x /= 2.0
    while x < 0.5:
        parts.append(0.5)
        x /= 0.5
    return ",".join(f"atempo={v:g}" for v in parts + [x])


def speed(a):
    if not 0.25 <= a.x <= 4:
        die("Kecepatan harus antara 0.25 dan 4")
    s = src(a)
    out = dest(a, s, f"{s.stem}_{a.x:g}x", s.suffix.lower())
    if out.resolve() == s:
        die("Output tidak boleh sama dengan input")
    has_audio = "Audio:" in subprocess.run(["ffmpeg", "-i", str(s)], capture_output=True,
                                          text=True).stderr if shutil.which("ffmpeg") else True
    cmd = ["ffmpeg", "-y", "-i", str(s), "-vf", f"setpts=PTS/{a.x:g}"]
    cmd += ["-af", atempo(a.x)] if has_audio else ["-an"]
    run(cmd + [str(out)])
    ok(out)


def b64(a):
    s = src(a)
    decode = a.decode or s.suffix.lower() == ".b64"
    if decode:
        out = dest(a, s, s.stem if s.suffix.lower() == ".b64" else s.name + ".dec")
        out.write_bytes(base64.b64decode(s.read_bytes(), validate=False))
    else:
        out = dest(a, s, s.name, ".b64")
        out.write_text(base64.b64encode(s.read_bytes()).decode() + "\n", "ascii")
    ok(out)


def jsonfmt(a):
    s = src(a)
    out = dest(a, s, s.stem + ("_min" if a.minify else "_rapi"), ".json")
    if out.resolve() == s:
        die("Output tidak boleh sama dengan input")
    data = json.loads(s.read_text("utf-8-sig"))
    text = (json.dumps(data, ensure_ascii=False, separators=(",", ":")) if a.minify
            else json.dumps(data, ensure_ascii=False, indent=2))
    out.write_text(text + "\n", "utf-8")
    ok(out)


def ren(a):
    """Ganti nama banyak file sekaligus. Tanpa -y hanya pratinjau."""
    if not a.name:
        die("Tentukan pola: zaio ren foto -n 'liburan_{n:03}'  ({n}=nomor, {name}=nama lama)")
    d = resolve(a.folder, a.loc)
    if not d.is_dir():
        die(f"Folder tidak ditemukan: {d}")
    ext = "." + a.ext.lstrip(".").lower() if a.ext else None
    files = sorted((f for f in d.iterdir() if f.is_file() and not f.name.startswith(".")
                    and (not ext or f.suffix.lower() == ext)), key=lambda f: natural(f.name))
    if not files:
        die("Tidak ada file yang cocok")
    plan = []
    for i, f in enumerate(files, a.start):
        try:
            new = a.name.format(n=i, name=f.stem) + f.suffix
        except (KeyError, IndexError, ValueError):
            die("Pola tidak valid. Yang boleh dipakai hanya {n} dan {name}, mis. 'foto_{n:03}'")
        if "/" in new or "\\" in new or new in (".", ".."):
            die(f"Nama tidak valid: {new}")
        plan.append((f, d / new))
    targets = [t.name for _, t in plan]
    if len(set(targets)) < len(targets):
        die("Pola menghasilkan nama kembar. Tambahkan {n}, mis. -n 'foto_{n:03}'")
    diam = {x.name for x in d.iterdir()} - {f.name for f, _ in plan}
    if bentrok := [t for t in targets if t in diam]:
        die(f"Bentrok dengan file yang sudah ada: {', '.join(bentrok[:3])}")
    changes = [(f, t) for f, t in plan if f != t]
    for f, t in changes:
        print(f"  {f.name}  {paint(35, '->')}  {paint(32, t.name)}")
    if not changes:
        return print("Nama sudah sesuai.")
    if not a.yes:
        return print(paint(33, f"Pratinjau {len(changes)} file. Tambahkan -y untuk menerapkan."))
    temp = [(f, f.with_name(f".zaio_tmp_{i}"), t) for i, (f, t) in enumerate(changes)]
    for f, tmp, _ in temp:  # dua tahap supaya tukar nama tidak saling timpa
        f.rename(tmp)
    for _, tmp, t in temp:
        tmp.rename(t)
    ok(f"{len(changes)} file diganti namanya")


def update(a):
    here = Path(__file__).resolve().parent
    if not (here / ".git").exists():
        die("Folder zaio bukan hasil git clone. Pasang ulang: git clone https://github.com/zcorporationagency/zaio")
    git("-C", str(here), "pull", "--ff-only")
    ok("zaio sudah yang terbaru")


# ---------- setup ----------
def bin_dir():
    if TERMUX:
        return Path(os.environ["PREFIX"]) / "bin"
    return Path.home() / ".local" / "bin"


def install(a):
    """Pasang alias zaio='python /path/zaio.py' dan z (tanpa internet)."""
    me = Path(__file__).resolve()
    old = bin_dir() / "zaio"  # salinan dari versi 2.0
    if old.is_file() and old.resolve() != me and "Z All In One" in old.read_text("utf-8", "ignore"):
        old.unlink()
    make_alias(["zaio"])
    used = any(l.startswith("alias z=") and "zaio" not in l
               for rc in rc_files() for l in read_lines(rc))
    if used or shutil.which("z"):
        print("Nama 'z' sudah dipakai, hanya alias 'zaio' yang dipasang.")
    else:
        make_alias(["z"])
    print(f"Jangan pindahkan {me}. Kalau dipindah, jalankan install lagi.")


def setup(a):
    if TERMUX:
        run(["pkg", "install", "-y", "python", "ffmpeg", "git", "openssh", "python-pillow"])
        run([sys.executable, "-m", "pip", "install", "-U", "yt-dlp"])
        if not Path("~/storage").expanduser().exists():
            run(["termux-setup-storage"])
    elif shutil.which("apt"):
        run(["sudo", "apt", "install", "-y", "ffmpeg", "git", "openssh-client",
             "python3-pil", "yt-dlp"])
    else:
        print("Install manual: ffmpeg git openssh pillow yt-dlp")
    install(a)


# ---------- CLI ----------
COMMANDS = {  # nama: (fungsi, argumen, keterangan)
    "gif": (gif, "input", "Video ke GIF"),
    "zip2pdf": (zip2pdf, "input", "ZIP berisi foto ke PDF"),
    "img2pdf": (img2pdf, "input", "Folder foto ke PDF"),
    "txt2pdf": (txt2pdf, "input", "TXT ke PDF"),
    "txt2csv": (txt2csv, "input", "TXT ke CSV"),
    "txt2svg": (txt2svg, "input", "TXT ke SVG"),
    "docx2txt": (docx2txt, "input", "Word (.docx) ke TXT"),
    "txt2docx": (txt2docx, "input", "TXT ke Word (.docx)"),
    "docx2pdf": (docx2pdf, "input", "Word ke PDF (teks saja)"),
    "zip": (do_zip, "input", "Folder ke ZIP"),
    "unzip": (unzip, "input", "ZIP ke folder"),
    "dl": (dl, "url", "Download video (yt-dlp)"),
    "mp3": (mp3, "input", "Video ke MP3"),
    "compress": (compress, "input", "Kecilkan video"),
    "hash": (sha, "input", "SHA-256 file"),
    "git": (git_menu, None, "Konfigurasi Git"),
    "trim": (trim, "input", "Potong video/audio"),
    "foto": (foto, "input", "Kecilkan foto"),
    "big": (big, None, "Cari file terbesar"),
    "serve": (serve, None, "Bagikan folder via WiFi"),
    "pass": (password, None, "Buat password acak"),
    "info": (info, None, "Info sistem"),
    "setup": (setup, None, "Install kebutuhan"),
    "install": (install, None, "Pasang alias zaio + z"),
    "mute": (mute, "input", "Hapus suara video"),
    "dupe": (dupe, None, "Cari file kembar"),
    "set": (git_set, None, "Folder ke branch (commit + push)"),
    "frames": (frames, "input", "Video ke kumpulan gambar JPG"),
    "speed": (speed, "input", "Percepat / perlambat video"),
    "b64": (b64, "input", "Base64 encode / decode file"),
    "json": (jsonfmt, "input", "Rapikan / kecilkan JSON"),
    "ren": (ren, None, "Ganti nama banyak file (pratinjau dulu)"),
    "update": (update, None, "Perbarui zaio dari GitHub"),
}


def parser():
    p = argparse.ArgumentParser(prog="zaio", description="zaio")
    sub = p.add_subparsers(dest="cmd")
    for name, (func, arg, info) in COMMANDS.items():
        s = sub.add_parser(name, help=info)
        s.set_defaults(func=func)
        if arg:
            s.add_argument(arg, nargs="+")
            s.add_argument("-loc", dest="loc", help="lokasi kerja, mis. /sdcard/Download")
            s.add_argument("-o", dest="out", help="nama/path output")
            s.add_argument("-f", dest="force", action="store_true", help="timpa file lama")
        if name == "set":
            s.add_argument("folder", nargs="?")
            s.add_argument("-2", dest="branch", help="branch tujuan")
            s.add_argument("-r", dest="remote", help="URL repo")
            s.add_argument("-m", dest="message", help="pesan commit")
            s.add_argument("-y", dest="yes", action="store_true", help="push tanpa tanya")
            s.add_argument("-loc", dest="loc")
        if name in ("big", "serve", "dupe"):
            s.add_argument("folder", nargs="?", default=".")
            s.add_argument("-loc", dest="loc")
        if name == "big":
            s.add_argument("-n", dest="count", type=int, default=10)
        if name == "serve":
            s.add_argument("-p", dest="port", type=int, default=8000)
        if name == "pass":
            s.add_argument("-n", dest="length", type=int, default=16)
        if name == "hash":
            s.add_argument("-a", dest="algo", default="sha256",
                           choices=["sha256", "sha1", "sha512", "md5"])
            s.add_argument("-c", dest="check", help="hash yang diharapkan (verifikasi)")
        if name == "frames":
            s.add_argument("--fps", type=float, default=1, help="gambar per detik")
        if name == "speed":
            s.add_argument("--x", type=float, default=2, help="0.25 - 4 (2 = dua kali lipat)")
        if name == "b64":
            s.add_argument("-d", dest="decode", action="store_true", help="paksa decode")
        if name == "json":
            s.add_argument("--min", dest="minify", action="store_true", help="kecilkan, bukan rapikan")
        if name == "ren":
            s.add_argument("folder", nargs="?", default=".")
            s.add_argument("-loc", dest="loc")
            s.add_argument("-n", dest="name", help="pola, mis. 'foto_{n:03}'")
            s.add_argument("-e", dest="ext", help="hanya ekstensi ini, mis. jpg")
            s.add_argument("--start", type=int, default=1, help="nomor awal")
            s.add_argument("-y", dest="yes", action="store_true", help="terapkan (tanpa ini = pratinjau)")
        if name == "trim":
            s.add_argument("--start", default="0", help="mis. 00:01:30")
            s.add_argument("--duration", help="lama, detik")
        if name == "foto":
            s.add_argument("--width", type=int, default=1600, help="sisi terpanjang")
            s.add_argument("-q", dest="quality", type=int, default=75)
        if name == "gif":
            s.add_argument("--fps", type=int, default=12)
            s.add_argument("--width", type=int, default=480)
            s.add_argument("--start")
            s.add_argument("--duration")
        if name == "compress":
            s.add_argument("--crf", type=int, default=28, help="18 bagus - 35 kecil")
        if name == "txt2csv":
            s.add_argument("-d", dest="delimiter", help="pemisah kolom")
        if name == "dl":
            s.add_argument("-a", dest="audio", action="store_true", help="MP3 saja")
            s.add_argument("-q", dest="quality", type=int, help="maks tinggi, mis. 720")
    for name, info in (("st", "Status repo"), ("pull", "Tarik update"), ("log", "Riwayat commit")):
        s = sub.add_parser(name, help=info)
        s.set_defaults(func=git_quick)
        s.add_argument("folder", nargs="?", default=".")
        s.add_argument("-loc", dest="loc")
    sub.add_parser("alias", help="Buat alias shell")
    return p


def expand(values, loc):
    """Pola seperti '*.mp4' juga berlaku di dalam -loc."""
    found = []
    for v in values:
        p = resolve(v, loc)
        if "://" not in v and not p.exists() and glob.has_magic(v):
            matches = sorted(glob.glob(str(p)), key=natural)
            found += [str(Path(m).absolute()) for m in matches] or [v]
        else:
            found.append(v)
    return found


def execute(argv):
    if argv[:1] == ["alias"]:
        return make_alias(argv[1:])
    if argv[:1] == ["-set"]:
        argv = ["set", *argv[1:]]
    elif argv and argv[0] not in COMMANDS and argv[0] not in ("st", "pull", "log"):
        m = re.fullmatch(r"(.+)2([A-Za-z][\w./-]*)", argv[0])  # projek2main
        if m:
            argv = ["set", m[1], "-2", m[2], *argv[1:]]
    p = parser()
    a = p.parse_args(argv)
    if not a.cmd:
        return p.print_help()
    errors = (OSError, zipfile.BadZipFile, KeyError, IndexError, ValueError, RuntimeError)
    if not isinstance(getattr(a, "input", None), list):
        try:
            return a.func(a)
        except errors as e:
            die(e)
    items = expand(a.input, a.loc)
    if len(items) > 1 and a.out:
        a.out = a.out.rstrip("/") + "/"  # banyak input: -o dianggap folder
    failed = 0
    for item in items:
        a.input = item
        try:
            a.func(a)
        except SystemExit as e:
            failed += 1
            print(e.code)
        except errors as e:
            failed += 1
            print(paint(31, f"[x] {item}: {e}"))
    if failed:
        die(f"{failed} dari {len(items)} gagal")


GROUPS = (
    ("MEDIA", "gif mp3 compress trim mute speed frames foto dl"),
    ("DOKUMEN", "zip2pdf img2pdf txt2pdf txt2csv txt2svg txt2docx docx2txt docx2pdf"),
    ("FILE", "zip unzip hash b64 json ren big dupe serve"),
    ("GIT & SISTEM", "git set pass info update setup install"),
)


def draw_menu():
    width = max(30, min(shutil.get_terminal_size().columns, 46))
    line = "─" * (width - 2)
    print("\n" + paint(35, f"┌{line}┐"))
    print(paint(35, "│") + paint("1;97", "z a i o".center(width - 2)) + paint(35, "│"))
    print(paint(35, f"└{line}┘"))
    names = []
    for layer, (group, members) in enumerate(GROUPS, 1):
        head = f"── LAYER {layer:02} · {group} "
        print(paint("1;35", head + "─" * max(0, width - len(head))))
        for n in members.split():
            names.append(n)
            print(f"  {paint(32, f'{len(names):>2}')}  {COMMANDS[n][2]}")
    print(f"  {paint(31, ' 0')}  Keluar")
    return names


def unquote(text):
    """Path hasil tempel/drag sering terbungkus tanda kutip."""
    if len(text) > 1 and text[0] == text[-1] and text[0] in "'\"":
        return text[1:-1]
    return text


def menu():
    while True:
        names = draw_menu()
        c = input(paint("1;32", "zaio ❯ ")).strip().lower()
        if c in ("0", "q"):
            return
        if c in names:
            name = c
        elif c.isdecimal() and 1 <= int(c) <= len(names):
            name = names[int(c) - 1]
        else:
            print(paint(31, "Pilihan tidak ada."))
            continue
        arg = COMMANDS[name][1]
        argv = [name]
        if name == "ren":
            folder = unquote(input("Folder (Enter = folder sekarang): ").strip()) or "."
            pola = input("Pola nama, mis. foto_{n:03}: ").strip()
            if pola:
                argv += ["-n", pola, "--", folder]
                try:
                    execute(argv)
                    if input("Terapkan? (y/N): ").lower() == "y":
                        execute(argv[:1] + ["-y"] + argv[1:])
                except SystemExit as e:
                    if e.code:
                        print(e.code)
            input(paint(90, "\nEnter untuk kembali ke menu..."))
            continue
        if arg:
            loc = unquote(input("Lokasi (Enter = folder sekarang): ").strip())
            value = unquote(input("URL: " if arg == "url" else "File/folder input: ").strip())
            out = unquote(input("Nama output (Enter = otomatis): ").strip())
            if not value:
                continue
            argv += (["-loc=" + loc] if loc else []) + (["-o=" + out] if out else [])
            if name == "trim":
                argv += ["--start=" + (input("Mulai (mis. 00:00:10): ").strip() or "0")]
                lama = input("Durasi detik (Enter = sampai habis): ").strip()
                argv += ["--duration=" + lama] if lama else []
            argv += ["--", value]
        try:
            execute(argv)
        except SystemExit as e:
            if e.code:
                print(e.code)
        input(paint(90, "\nEnter untuk kembali ke menu..."))


if __name__ == "__main__":
    try:
        execute(sys.argv[1:]) if sys.argv[1:] else menu()
    except (KeyboardInterrupt, EOFError):
        print("\nKoneksi ditutup.")

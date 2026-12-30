import argparse
from base64 import b64encode
import hashlib
from io import BytesIO
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from xml.etree import ElementTree
from zipfile import ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
NOTICES = ("LICENSE.txt", "NOTICE.txt", "AUTHORS.txt")
VERSION = "1.2.0"
UTF8 = 0x0800


class Utf8ZipInfo(ZipInfo):
    def FileHeader(self, zip64=None):
        # zipfile resets flag_bits before writing the first local header.
        self.flag_bits |= UTF8
        return super().FileHeader(zip64)


def encode_zip(entries):
    buffer = BytesIO()
    with ZipFile(buffer, "w", allowZip64=False) as archive:
        for file, data in sorted(entries.items()):
            info = Utf8ZipInfo(file, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data)
    return buffer.getvalue()


def verify_zip(name, data, entries):
    with ZipFile(BytesIO(data)) as archive:
        if archive.namelist() != sorted(entries):
            raise ValueError(f"{name}: unexpected ZIP entries")
        for info in archive.infolist():
            offset = info.header_offset + 6
            local_flags = int.from_bytes(data[offset : offset + 2], "little")
            if local_flags != UTF8 or info.flag_bits != UTF8:
                raise ValueError(
                    f"{name}/{info.filename}: expected ZIP flags {UTF8:#06x}, "
                    f"got local {local_flags:#06x}, central {info.flag_bits:#06x}"
                )
            if archive.read(info) != entries[info.filename]:
                raise ValueError(f"{name}/{info.filename}: ZIP contents differ from source")


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate key {key}")
        result[key] = value
    return result


def pack_files(folder):
    shared = {file: (folder / file).read_bytes() for file in NOTICES}
    if not all(value.strip() for value in shared.values()):
        raise ValueError("Empty license or attribution")
    shared["manifest.json"] = (folder / "manifest.json").read_bytes()
    manifest = json.loads(shared["manifest.json"], object_pairs_hook=unique_keys)
    if manifest["format"] != "luceicon/2" or not manifest["name"].strip() or not manifest["icons"]:
        raise ValueError("Expected a named luceicon/2 pack with icons")

    provenance = json.loads((folder / "sources.json").read_bytes(), object_pairs_hook=unique_keys)
    images = provenance["files"]
    if not provenance["upstream"].strip() or not all(path.strip() for path in images.values()):
        raise ValueError("Missing upstream or original image path in sources.json")
    local = {"icons/" + path.name for path in (folder / "icons").iterdir()}
    if local != images.keys():
        raise ValueError(f"icons/ differs from sources.json for {sorted(local ^ images.keys())}")
    missing = set(manifest["icons"].values()) - local
    if missing:
        raise ValueError(f"Missing icons: {sorted(missing)}")
    seen = {}
    for file in sorted(images):
        if not re.fullmatch(r"icons/[A-Za-z0-9_-][A-Za-z0-9_.-]*\.(png|svg)", file):
            raise ValueError(f"Invalid image path {file}")
        data = (folder / file).read_bytes()
        if file.endswith(".svg"):
            if ElementTree.fromstring(data).tag != "{http://www.w3.org/2000/svg}svg":
                raise ValueError(f"Expected SVG in {file}")
        elif not data.startswith(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"):
            raise ValueError(f"Expected PNG in {file}")
        if data in seen:
            raise ValueError(f"Reuse {seen[data]} for duplicate {file}")
        seen[data] = file
        shared[file] = data
    print(f"{folder.name}: {len(manifest['icons'])} IDs, {len(images)} images", flush=True)
    return manifest["name"], shared


def plugin_json(slug, name):
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", slug):
        raise ValueError("Expected a lower-case pack slug")
    plugin_id = f"lucefold.icons.{slug}"
    contribution = {
        "id": plugin_id + ".icons",
        "name": name,
        "map": "manifest.json",
        "images": "icons/",
    }
    plugin = {
        "api": "1.22",
        "id": plugin_id,
        "name": name,
        "version": VERSION,
        "author": "Lucefold (packaging) · Artwork credits in AUTHORS.txt",
        "files": ["manifest.json", "icons/", *NOTICES],
        "contributes": {"iconPacks": [contribution]},
    }
    return (json.dumps(plugin, indent=2, ensure_ascii=False) + "\n").encode()


def verify_luceicon(cli, folder, shared):
    with TemporaryDirectory(dir=ROOT) as temp:
        output = Path(temp) / f"{folder.name}.luceicon"
        subprocess.run(["node", cli, folder, output], check=True)
        with ZipFile(output) as archive:
            diff = set(archive.namelist()) ^ shared.keys()
            if diff:
                raise ValueError(f"LuceIcon file list differs for {sorted(diff)}")
            for file, data in shared.items():
                if archive.read(file) != data:
                    raise ValueError(f"LuceIcon output differs for {file}")


def gallery_page(archives):
    packs = []
    for filename, entries in archives.items():
        if not filename.endswith(".luceicon"):
            continue
        manifest = json.loads(entries["manifest.json"])
        license_line, source = entries["NOTICE.txt"].decode().splitlines()[:2]
        if not source.startswith("https://github.com/"):
            raise ValueError(f"Expected an upstream GitHub link for {filename}")
        groups = {}
        for app_id, image in manifest["icons"].items():
            groups.setdefault(image, []).append(app_id)
        images = []
        for image, ids in groups.items():
            mime = "svg+xml" if image.endswith(".svg") else "png"
            data = b64encode(entries[image]).decode("ascii")
            images.append({"ids": ids, "url": f"data:image/{mime};base64,{data}"})
        packs.append({
            "slug": filename.removesuffix(".luceicon"),
            "name": manifest["name"],
            "count": len(manifest["icons"]),
            "tint": manifest.get("tint", "none"),
            "license": license_line.split(" · ")[-1],
            "source": source,
            "images": images,
        })
    payload = json.dumps(packs, separators=(",", ":")).replace("<", "\\u003c")
    template = (ROOT / "gallery.html").read_text(encoding="utf-8")
    return template.replace("__LUCEICON_COLLECTION__", payload).encode()


def build(cli):
    archives = {}
    sources = {
        file: (ROOT / file).read_bytes()
        for file in ("build.py", "gallery.html", "README.md", "LICENSE", ".gitattributes")
    }
    for folder in sorted((ROOT / "packs").iterdir()):
        try:
            name, shared = pack_files(folder)
            plugin = plugin_json(folder.name, name)
            if cli:
                verify_luceicon(cli, folder, shared)
        except (
            ValueError,
            KeyError,
            TypeError,
            AttributeError,
            ElementTree.ParseError,
            subprocess.CalledProcessError,
        ) as error:
            raise SystemExit(f"{folder.name}: {error}") from error
        archives[folder.name + ".luceicon"] = shared
        archives[folder.name + ".luceplugin"] = {"plugin.json": plugin, **shared}
        for file, data in shared.items():
            sources[f"packs/{folder.name}/{file}"] = data
        for path in [folder / "sources.json", *(folder / "originals").glob("*.png")]:
            sources[path.relative_to(ROOT).as_posix()] = path.read_bytes()
    if not archives:
        raise SystemExit("No packs found")
    return {**archives, "luceicon-packs-source.zip": sources}


def main():
    parser = argparse.ArgumentParser(description="Validate and build the LuceIcon collection")
    parser.add_argument("command", choices=("check", "build"))
    parser.add_argument(
        "--luceicon-pack", type=Path, help="Also verify with @lucefold/luceicon's dist/pack.js"
    )
    args = parser.parse_args()
    entries = build(args.luceicon_pack)
    archives = {}
    sums = []

    def add_archive(name, files):
        data = encode_zip(files)
        verify_zip(name, data, files)
        archives[name] = data
        sums.append(f"{hashlib.sha256(data).hexdigest()}  {name}\n")

    for name, files in entries.items():
        add_archive(name, files)
    collection = {f"packs/{name}": data for name, data in archives.items()}
    collection["packs/SHA256SUMS"] = "".join(sums).encode()
    collection["index.html"] = gallery_page(entries)
    add_archive(f"LuceIcon-Packs-{VERSION}.zip", collection)
    if args.command == "check":
        return
    DIST.mkdir(exist_ok=True)
    for name, data in archives.items():
        (DIST / name).write_bytes(data)
    (DIST / "SHA256SUMS").write_bytes("".join(sums).encode())


if __name__ == "__main__":
    main()

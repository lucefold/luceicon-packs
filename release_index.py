import argparse
from base64 import b64encode
import hashlib
from io import BytesIO
import json
from pathlib import Path
import re
import subprocess
from zipfile import BadZipFile, ZipFile

# Short artwork credits, in gallery order. Each credit must appear in AUTHORS.txt.
CREDITS = {
    "arcticons": "Onno van den Dungen and the Arcticons community",
    "lawnicons": "Lawnchair team and Lawnicons contributors",
    "circo": "Mookiies and Circo Icon Pack contributors",
}
PREFERRED = (
    "Tencent.WeChat",
    "Tencent.QQ",
    "Google.Chrome",
    "Valve.Steam",
    "Spotify.Spotify",
    "NetEase.CloudMusic",
    "Mozilla.Firefox",
    "Telegram.Telegram",
    "Microsoft.Clock",
)


def checksums(directory):
    hashes = {}
    for line in (directory / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        digest, filename = line.split(maxsplit=1)
        if filename.endswith(".luceplugin"):
            slug = filename.removesuffix(".luceplugin")
            if slug in hashes:
                raise ValueError(f"Duplicate checksum for {filename}")
            hashes[slug] = digest
    if hashes.keys() != CREDITS.keys():
        raise ValueError(f"Unexpected release pack list: {sorted(hashes.keys() ^ CREDITS.keys())}")
    return hashes


def sample_paths(manifest):
    icons = manifest["icons"]
    variants = {key.lower(): value for key, value in manifest.get("variants", {}).items()}
    order = (*PREFERRED, *sorted(icons))
    candidates = {}
    representatives = {}
    for key in order:
        if key not in icons:
            continue
        variant = variants.get(key.lower(), {})
        light = variant.get("light", icons[key])
        dark = variant.get("dark", icons[key])
        tint = variant.get("tint", manifest.get("tint", "none"))
        if not re.fullmatch(r"none|foreground|accent|#[a-fA-F0-9]{6}", tint):
            raise ValueError(f"{slug}: invalid tint for {key}")
        sample = (light, dark, tint.lower())
        candidates[sample] = None
        if light != dark:
            representatives.setdefault("dark", sample)
        if tint in ("accent", "foreground"):
            representatives.setdefault(tint, sample)
    selected = set(representatives.values())
    for sample in candidates:
        if len(selected) == 6:
            break
        selected.add(sample)
    return [sample for sample in candidates if sample in selected]


def read_pack(directory, slug, checksum):
    data = (directory / f"{slug}.luceplugin").read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if digest != checksum:
        raise ValueError(f"{slug}: SHA-256 mismatch")
    with ZipFile(BytesIO(data)) as archive:
        plugin = json.loads(archive.read("plugin.json"))
        manifest = json.loads(archive.read("manifest.json"))
        title, license = archive.read("NOTICE.txt").decode().splitlines()[0].split(" · ")
        credits = archive.read("AUTHORS.txt").decode()
        author = CREDITS[slug]
        if author not in credits or not 0 < len(author) <= 120 or not 0 < len(license) <= 60:
            raise ValueError(f"{slug}: review artwork credits and license")
        if (
            plugin["id"] != f"lucefold.icons.{slug}"
            or plugin["contributes"]["iconPacks"][0]["map"] != "manifest.json"
            or plugin["name"] != manifest["name"]
            or title != manifest["name"]
            or manifest["format"] != "luceicon/2"
        ):
            raise ValueError(f"{slug}: inconsistent plugin, manifest or notice")
        icons = manifest["icons"]
        designs = set(icons.values())
        if not designs.issubset(archive.namelist()) or len(designs) < 6:
            raise ValueError(f"{slug}: incomplete artwork")
        samples = []
        for light, dark, tint in sample_paths(manifest):
            sample = {"light": b64encode(archive.read(light)).decode()}
            if light != dark:
                sample["dark"] = b64encode(archive.read(dark)).decode()
            if tint != "none":
                sample["tint"] = tint
            samples.append(sample)
        pack = {
            "slug": slug,
            "name": manifest["name"],
            "author": author,
            "license": license,
            "iconCount": len(designs),
            "size": len(data),
            "sha256": digest,
            "ids": sorted(icons),
        }
        return plugin["version"], pack, samples


def release_index(directory, canvas):
    hashes = checksums(directory)
    packs = []
    previews = []
    versions = set()
    for slug in CREDITS:
        version, pack, images = read_pack(directory, slug, hashes[slug])
        versions.add(version)
        packs.append(pack)
        previews.append(images)
    if len(versions) != 1:
        raise ValueError(f"Inconsistent plugin versions: {sorted(versions)}")
    renderer = Path(__file__).with_name("render_samples.cjs")
    result = subprocess.run(
        ["node", renderer, canvas],
        input=json.dumps(previews).encode(),
        stdout=subprocess.PIPE,
        check=True,
    )
    for pack, samples in zip(packs, json.loads(result.stdout), strict=True):
        if len(samples) != 6:
            raise ValueError(f"{pack['slug']}: expected six samples")
        pack["samples"] = samples
    index = {"schema": 1, "version": versions.pop(), "packs": packs}
    payload = json.dumps(index, ensure_ascii=False, separators=(",", ":")).encode()
    if len(payload) > 1024 * 1024:
        raise ValueError("index.json exceeds 1 MiB")
    return payload


def main():
    parser = argparse.ArgumentParser(
        description="Generate index.json from verified release plugins"
    )
    parser.add_argument(
        "release", type=Path, help="Directory containing SHA256SUMS and the three .luceplugin files"
    )
    parser.add_argument(
        "--canvas",
        default="@napi-rs/canvas",
        help="Module name or absolute path to @napi-rs/canvas",
    )
    parser.add_argument(
        "--check", action="store_true", help="Recreate and compare index.json without writing"
    )
    args = parser.parse_args()
    output = args.release / "index.json"
    try:
        data = release_index(args.release, args.canvas)
        if args.check:
            if data != output.read_bytes():
                raise ValueError(f"{output} differs from the release inputs")
        else:
            output.write_bytes(data)
    except (OSError, ValueError, KeyError, BadZipFile, subprocess.CalledProcessError) as error:
        raise SystemExit(str(error)) from error
    print(
        f"{output}: {len(CREDITS)} packs, {len(data)} bytes, SHA-256 {hashlib.sha256(data).hexdigest()}"
    )


if __name__ == "__main__":
    main()

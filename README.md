# LuceIcon packs

Three icon sets cover the same desktop applications, file formats, folders, drives and system locations. Choose thin lines, bold lines or two-tone silhouettes. Every design maps to a [LuceApp](https://github.com/lucefold/luceapp) ID.

[Browse published collections and individual downloads](https://github.com/lucefold/luceicon-packs/releases/latest)

<img src="packs/arcticons/icons/Tencent.WeChat.svg" alt="Arcticons WeChat" width="54"> <img src="packs/lawnicons/icons/Tencent.WeChat.svg" alt="Lawnicons WeChat" width="54"> <img src="packs/circo/icons/Tencent.WeChat.png" alt="Circo WeChat" width="54">

## Use a pack

Extract the collection and open `index.html` to browse and search offline. Choose one format per pack. Open the `.luceicon` file in LuceDesk to review the icons and install them, or select the matching `.luceplugin` in Plugin Management. Choose the installed pack in the content library to apply it. Both formats require a host that reads `luceicon/2` manifests as icon maps. The plugin declares API 1.22.

For the standalone library, open the source directory of a pack in the [LuceIcon preview](https://github.com/lucefold/luceapp/tree/v0.3.0/packages/luceicon). Arcticons and Lawnicons follow the foreground color. Circo includes two extra images to style unmatched icons.

Each style includes a distinct design for each of 531 application IDs, plus 146 designs covering 341 file formats, folders, drives and system locations. Each pack contains 677 selectable images and 872 ID mappings. Related file formats can share a design. Unrecognized programs keep their own visual identity.

| Pack | Artwork base | Style | Artwork license |
| --- | --- | --- | --- |
| [Arcticons Day and Night](packs/arcticons) | 16.0.0 | Thin outlines | CC BY-SA 4.0 |
| [Lawnicons](packs/lawnicons) | v2.19.0 | Bold outlines | Apache 2.0 |
| [Circo](packs/circo) | b481af80 | Solid silhouettes on color discs | Apache 2.0 |

## Build locally

Use Python 3.11 or newer with the standard library. Run these commands from the repository or an extracted source archive.

```sh
python build.py check
python build.py build
```

`check` verifies the source inventory, base icon references, image files and required license and credit files. It builds the archives in memory, checks both ZIP headers for every entry and reads back each file to compare its contents with the source. LuceDesk requires the UTF-8 flag (`0x0800`) in both the local file header and central directory, even for ASCII names.

`build` writes both formats for each pack, `luceicon-packs-source.zip`, the offline collection `LuceIcon-Packs-1.2.0.zip` and `SHA256SUMS` into `dist/`. ZIP members use sorted paths, fixed timestamps and uncompressed storage. Rebuilding the source ZIP in a fresh directory reproduces the checksums.

For full manifest validation, use Node.js 22.18+ and an existing build of [@lucefold/luceicon](https://github.com/lucefold/luceapp/tree/main/packages/luceicon) that includes the `luceicon-pack` CLI. Pass its JavaScript entry point to either command.

```sh
python build.py check --luceicon-pack path/to/luceicon/dist/pack.js
```

The official CLI checks IDs against LuceApp, validates appearance settings and collects every referenced file, including variants and fallback layers. The script compares that archive's file list and contents against the shared package files. This optional check runs locally and requires the CLI's peer dependency `luceapp` in its own environment.

The collection archive also includes the local gallery and `packs/SHA256SUMS`. The release checksums cover the collection itself.

## Generate the online catalog

Run this separately from the archive build. Start with an existing release directory containing its original `SHA256SUMS` and all three `.luceplugin` files. The generator reads only those inputs and writes `index.json` alongside them. Keep the published archives and their checksum file together when adding the catalog to a release.

Use Python 3.11+, Node.js 24 and an existing `@napi-rs/canvas` 1.2.1 module. Pass its absolute JavaScript entry path with `--canvas` or omit that option when Node can resolve the package directly. Use the same renderer version and platform when comparing PNG bytes.

```sh
python release_index.py dist --canvas /path/to/@napi-rs/canvas/index.js
python release_index.py dist --canvas /path/to/@napi-rs/canvas/index.js --check
python test_release_index.py dist
```

`--check` regenerates the catalog in memory and compares it byte for byte. The tests check the JSON fields, full ID lists, archive sizes, checksums, artwork credits, PNG headers and size limits. The generator checks every plugin hash before reading its ZIP contents and requires one common `plugin.json` version. It counts unique image paths in `manifest.json`'s `icons` table, excluding fallback layers. Short credits are checked against `AUTHORS.txt` and licenses come from `NOTICE.txt`.

Schema 1 embeds six transparent 96 × 96 PNG samples per pack. Each PNG is at most 32 KiB and the complete UTF-8 JSON file is at most 1 MiB. A fixed image uses a PNG data URL string. A sample that changes by appearance or uses tint has a `light` PNG data URL, an optional `dark` URL when the rendered image differs, and an optional `tint` (`foreground`, `accent` or `#rrggbb`). Each mode falls back to the base icon independently. The per-icon tint overrides the pack default, including `none` to preserve the original colors. Tinted previews use white alpha masks for the client to color.

Selection keeps the preferred order and reserves space for a light/dark pair, an accent icon and a foreground icon when available. Review the ordered artwork credits and sample preferences in `release_index.py` when updating the collection.

## Edit a pack

1. Keep the directory slug stable. It determines the plugin ID `lucefold.icons.<slug>` and the contribution ID `lucefold.icons.<slug>.icons`. Set the collection's plugin version in `build.py` before a release.
2. Edit the SVG or PNG in `icons/`. Match `Provider.Name` IDs in `manifest.json` to paths such as `icons/Tencent.WeChat.svg`. Point multiple IDs at one image when appropriate. `variants` may add `light`, `dark` or `tint` per existing ID. A pack-level `tint` applies by default. `unmatched` supports PNG `back`, `mask`, `upon` and a `scale` in (0, 1].
3. Update `sources.json` with the pinned upstream and each image's original path. Keep `AUTHORS.txt`, `LICENSE.txt` and `NOTICE.txt` current, including changes and dates. Record additional PNG design masters under `originals/` for the source ZIP only.
4. Run `python build.py build`. Both archives contain the exact source `manifest.json`, images and notices. The plugin adds only `plugin.json`. Its `iconPacks` contribution sets `map` to `manifest.json` and `images` to `icons/`, so LuceDesk reads the original LuceIcon manifest directly.

Maintain the two line styles and the solid-color style together. Add the same IDs to all three packs. Keep a separate image per application. Use transparent cutouts in line icons and a solid glyph on a single flat disc in Circo. Compare every addition with the original style on light and dark backgrounds at 64, 32 and 16 pixels. Check recognition, spacing, stroke weight, silhouettes and tint cutouts.

The initial selection uses LuceApp Android mappings including counterparts. Its line icons are editable conversions of Android vectors. In `sources.json`, paths beginning with `packs/<slug>/` refer to the editable SVG in this repository. Other paths are relative to the pinned `upstream` revision. New artwork carries the license of its pack.

## Credits and redistribution

The root [MIT license](LICENSE) covers the build tooling and documentation. The artwork and pack adaptations use the individual pack terms. For each set consult `NOTICE.txt` for its revision and changes, `AUTHORS.txt` for credits and `LICENSE.txt` for the full text. Project credits apply where individual artists are unavailable. Names and logos may be trademarks of their respective owners.

## Prepare attachments manually

Build in a clean checkout. Alternatively, run **Actions → Build icon packs → Run workflow** on a selected revision and download `luceicon-packs-<commit>`. The manual workflow prepares a build artifact only. Verify its contents with `sha256sum -c SHA256SUMS` from `dist/` or the extracted artifact directory. When distributing packs, provide `luceicon-packs-source.zip` from the same build alongside both formats and the checksums, with the same access to source and binaries. Keep license notices and attribution with each copy.

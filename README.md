# LuceIcon packs

Seven icon sets for desktop apps, files, folders, drives and system locations. They provide 1,090 mappings across 602 [LuceApp](https://github.com/lucefold/luceapp) IDs and 875 selectable designs.

[Download the complete collection and offline gallery](https://github.com/lucefold/luceicon-packs/releases/latest/download/LuceIcon-Packs-1.0.0.zip) · [Browse individual downloads](https://github.com/lucefold/luceicon-packs/releases/latest)

<img src="packs/aurora/icons/Folder.Downloads.svg" alt="Aurora Downloads" width="54"> <img src="packs/papirus-desktop/icons/Adobe.Photoshop.svg" alt="Papirus Photoshop" width="54"> <img src="packs/lawnicons/icons/Tencent.WeChat.svg" alt="Lawnicons WeChat" width="54"> <img src="packs/arcticons/icons/Valve.Steam.svg" alt="Arcticons Steam" width="54"> <img src="packs/circo/icons/Google.Chrome.png" alt="Circo Chrome" width="54"> <img src="packs/papirus-android/icons/Spotify.Spotify.svg" alt="Papirus Spotify" width="54"> <img src="packs/materialos/icons/Mozilla.Firefox.png" alt="MaterialOS Firefox" width="54">

## Use a pack

Extract the collection and open `index.html` to browse and search offline. Choose one format per pack. Open the `.luceicon` file in LuceDesk to review the icons and install them, or select the matching `.luceplugin` in Plugin Management. Choose the installed pack in the content library to apply it. Both formats require a host that reads `luceicon/2` manifests as icon maps. The plugin declares API 1.22.

For the standalone library, open the source directory of a pack in the [LuceIcon preview](https://github.com/lucefold/luceapp/tree/v0.3.0/packages/luceicon). Arcticons and Lawnicons follow the foreground color. Circo includes two extra images to style unmatched icons.

| Pack | Upstream revision | IDs | Images | Artwork license |
| --- | --- | ---: | ---: | --- |
| [Aurora](packs/aurora) | LuceIcon 0.2.0 | 12 | 12 | MIT |
| [Papirus Desktop](packs/papirus-desktop) | 20260801 | 394 | 183 | GPL v3 |
| [Arcticons Day and Night](packs/arcticons) | 16.0.0 | 247 | 245 | CC BY-SA 4.0 |
| [Lawnicons](packs/lawnicons) | v2.19.0 | 229 | 227 | Apache 2.0 |
| [MaterialOS](packs/materialos) | v1.0.1 | 23 | 23 | CC BY 4.0 |
| [Papirus Android](packs/papirus-android) | b901e193 | 136 | 136 | GPL v3, `src/LICENSE` |
| [Circo](packs/circo) | b481af80 | 49 | 51 | Apache 2.0 |

## Build locally

Use Python 3.11 or newer with the standard library. Run these commands from the repository or an extracted source archive.

```sh
python build.py check
python build.py build
```

`check` verifies the source inventory, base icon references, image files and required license and credit files. It builds the archives in memory, checks both ZIP headers for every entry and reads back each file to compare its contents with the source. LuceDesk requires the UTF-8 flag (`0x0800`) in both the local file header and central directory, even for ASCII names.

`build` writes both formats for each pack, `luceicon-packs-source.zip`, the offline collection `LuceIcon-Packs-1.0.0.zip` and `SHA256SUMS` into `dist/`. ZIP members use sorted paths, fixed timestamps and uncompressed storage. Rebuilding the source ZIP in a fresh directory reproduces the checksums.

For full manifest validation, use Node.js 22.18+ and an existing build of [@lucefold/luceicon](https://github.com/lucefold/luceapp/tree/main/packages/luceicon) that includes the `luceicon-pack` CLI. Pass its JavaScript entry point to either command.

```sh
python build.py check --luceicon-pack path/to/luceicon/dist/pack.js
```

The official CLI checks IDs against LuceApp, validates appearance settings and collects every referenced file, including variants and fallback layers. The script compares that archive's file list and contents against the shared package files. This optional check runs locally and requires the CLI's peer dependency `luceapp` in its own environment.

The collection archive also includes the local gallery and `packs/SHA256SUMS`. The release checksums cover the collection itself.

## Edit a pack

1. Keep the directory slug stable. It determines the plugin ID `lucefold.icons.<slug>` and the contribution ID `lucefold.icons.<slug>.icons`. Set the collection's plugin version in `build.py` before a release.
2. Edit the SVG or PNG in `icons/`. Match `Provider.Name` IDs in `manifest.json` to paths such as `icons/Tencent.WeChat.svg`. Point multiple IDs at one image when appropriate. `variants` may add `light`, `dark` or `tint` per existing ID. A pack-level `tint` applies by default. `unmatched` supports PNG `back`, `mask`, `upon` and a `scale` in (0, 1].
3. Update `sources.json` with the pinned upstream and each image's original path. Keep `AUTHORS.txt`, `LICENSE.txt` and `NOTICE.txt` current, including changes and dates. Record additional PNG design masters under `originals/` for the source ZIP only.
4. Run `python build.py build`. Both archives contain the exact source `manifest.json`, images and notices. The plugin adds only `plugin.json`. Its `iconPacks` contribution sets `map` to `manifest.json` and `images` to `icons/`, so LuceDesk reads the original LuceIcon manifest directly.

The initial selection uses LuceApp 0.2.0 Android mappings including counterparts. For the two line packs the checked-in SVGs are editable conversions of Android vectors. Each source record points to the corresponding upstream design. MaterialOS uses upstream PNGs verified against the Android resources after alpha premultiplication.

## Credits and redistribution

The root [MIT license](LICENSE) covers the build tooling and documentation. The artwork and pack adaptations use the individual pack terms. For each set consult `NOTICE.txt` for its revision and changes, `AUTHORS.txt` for credits and `LICENSE.txt` for the full text. Project credits apply where individual artists are unavailable. Names and logos may be trademarks of their respective owners.

Material Design Iconography is credited to the MOS Contributors under CC BY 4.0. The MaterialOS credits also list the individual artists identified from that revision. Firefox carries the collective attribution.

## Prepare attachments manually

Build in a clean checkout. Alternatively, run **Actions → Build icon packs → Run workflow** on a selected revision and download `luceicon-packs-<commit>`. The manual workflow prepares a build artifact only. Verify its contents with `sha256sum -c SHA256SUMS` from `dist/` or the extracted artifact directory. When distributing packs, provide `luceicon-packs-source.zip` from the same build alongside both formats and the checksums, with the same access to source and binaries. Keep license notices and attribution with each copy.

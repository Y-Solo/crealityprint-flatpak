# CrealityPrint Flatpak — personal repository, auto-updated from official releases

This repository packages the official Creality Print Linux x86_64 AppImage as
a Flatpak and publishes it as a personal Flatpak repository on GitHub Pages.

## Why this repository exists

Creality does publish Linux builds on its GitHub repository
[`CrealityOfficial/CrealityPrint`](https://github.com/CrealityOfficial/CrealityPrint)
(an AppImage and sometimes a `.flatpak` bundle), but:

- **Creality hosts no Flatpak repository**: with the official AppImage or
  bundle, there is **no automatic update** through `flatpak update`;
- the third-party **FlatPark** repository (`io.github.crealityofficial.CrealityPrint`)
  provides auto-updates, but its manifest, wrapper and checksum are controlled
  by an unverified third party and can change at any time;
- the user wanted **automatic updates** for Creality Print while keeping
  control of the packaging chain.

This repository therefore exists to provide an **auditable, personal
alternative**: the Flatpak is built from Creality's official AppImage, with a
public GitHub Actions workflow that detects new releases, updates the URL and
SHA-256, builds the package, signs the repository and publishes it. All
packaging code is in this repository; no binary is hidden or prebuilt here.

This repository is **not affiliated with Creality**, is not official, and is
not published on Flathub.

## Trust chain

| Item | Who controls it / what is verified |
|---|---|
| Application code | AppImage downloaded **only** from `github.com/CrealityOfficial/CrealityPrint/releases/...` (URL and SHA-256 pinned in the manifest). |
| Flatpak packaging | Files in this repository (`flatpak/`), built by GitHub Actions on GitHub runners from the manifest. |
| Manifest updates | `scripts/update-manifest.py`, run by the scheduled workflow, which reads Creality's GitHub API. |
| Flatpak repository signature | Dedicated GPG key, **private key stored only in GitHub Actions secrets**; public key in `creality.flatpakrepo`. It is only used to sign this repository. |
| Hosting | GitHub Pages for this repository. |
| GitHub API / HTTPS | GitHub. |

What this does **not** guarantee:

- Creality does not GPG-sign the AppImage: trust rests on the official
  `CrealityOfficial` GitHub account and on HTTPS;
- the GitHub account owning this repository (and its Actions secrets)
  controls the updates published here;
- this repository tracks GitHub **pre-releases** (Creality publishes finished
  Linux builds as pre-releases before promoting them; `8.0.0.7738` was already
  such a case). A release marked as pre-release can therefore arrive
  automatically. To restrict to stable releases, change
  `scripts/update-manifest.py`.

## Flatpak permissions

The manifest is hardened for **local slicing only**:

- **removed**: network (`--share=network`), all devices (`--device=all`),
  `/media`;
- **kept**: `home` (read 3D models, write G-code), `/run/media` (export to
  USB/SD), `xdg-run/gvfs`, spacenav socket, Wayland/X11, IPC, `LC_ALL=C.UTF-8`.

Practical consequences: the application can read/modify anything in your home
directory, but **cannot** connect to the Internet, drive a USB/serial printer,
or access `/dev` or `/media`. Verifiable after installation:

```bash
flatpak info --user --show-permissions io.github.crealityofficial.CrealityPrint
```

## How it works

- The Flatpak uses **extra-data**: the small metadata files are hosted here,
  and the ~227 MB AppImage is downloaded by Flatpak from Creality's official
  GitHub release at install or update time (checksum pinned in the manifest).
- Packaging files (`apply_extra.sh`, wrapper, `fonts.conf`, desktop file,
  metainfo, icon) are adapted from the MIT-licensed
  [`flatpark/flatpark`](https://github.com/flatpark/flatpark) registry. See
  `LICENSE.flatpark`.

## Install on your machine

```bash
flatpak remote-add --user --if-not-exists creality \
  https://y-solo.github.io/crealityprint-flatpak/creality.flatpakrepo
flatpak install --user creality io.github.crealityofficial.CrealityPrint
```

Automatic updates are then handled by Bluefin's `uupd` (`flatpak update --user`),
like any other user Flatpak. Manual update:

```bash
flatpak update --user io.github.crealityofficial.CrealityPrint
```

If a FlatPark version is already installed, remove it first:

```bash
flatpak uninstall --user io.github.crealityofficial.CrealityPrint
flatpak remote-delete --user flatpark   # optional
```

## Verify what you install

1. Read the manifest: `flatpak/io.github.crealityofficial.CrealityPrint.yml`.
   The AppImage URL, SHA-256 and size are in the `BEGIN MANAGED EXTRA-DATA`
   block.
2. Compare that SHA-256 with the official asset on the GitHub API:
   `https://api.github.com/repos/CrealityOfficial/CrealityPrint/releases`.
3. Read the workflow: `.github/workflows/publish.yml`.
4. After installation, check permissions:
   `flatpak info --user --show-permissions io.github.crealityofficial.CrealityPrint`.

## One-time repository setup (maintainer)

1. Generate a dedicated signing key (no passphrase) and export it:

   ```bash
   export GNUPGHOME=$(mktemp -d)
   gpg --batch --quick-generate-key "CrealityPrint Flatpak <crealityprint-flatpak@users.noreply.github.com>" ed25519 sign 5y
   KEY_ID=$(gpg --list-secret-keys --with-colons | awk -F: '$1=="sec"{print $5; exit}')
   gpg --armor --export-secret-keys "$KEY_ID" > key.asc
   gh secret set GPG_PRIVATE_KEY < key.asc
   gh secret set GPG_KEY_ID --body "$KEY_ID"
   ```

2. Enable GitHub Pages with "GitHub Actions" as the source:

   ```bash
   gh api -X POST "repos/$OWNER/$REPO/pages" -f build_type=workflow
   ```

3. Run the workflow once (Actions → "Build and publish CrealityPrint Flatpak"
   → Run workflow) or wait for the daily schedule.

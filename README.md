# Podman Desktop for Fedora Copr

Podman Desktop 1.31.0 for the `fedora-44-x86_64`, `fedora-45-x86_64`, and `fedora-rawhide-x86_64` Copr chroots.

## Copr SCM settings

| Field | Value |
| --- | --- |
| Clone URL | `https://github.com/fedora-rpms/podman-desktop.git` |
| Committish | `main` |
| Spec file | `podman-desktop.spec` |
| SRPM build method | `make srpm` (`make_srpm`) |

## Installation

The same commands work on all three targets. Podman and the desktop libraries come from Fedora. The RPM includes its own Electron 45.3.2 and does not require an additional Electron repository.

```sh
sudo dnf copr enable vertigo-red/packages
sudo dnf install podman-desktop
```

## Source preparation

```sh
make -f .copr/Makefile srpm outdir="$PWD/srpms"
```

The Makefile verifies the tagged source archive, pnpm bootstrap and upstream Electron Linux x64 ZIP against `.copr/sources.sha256`. It fetches the locked npm dependencies in the SRPM stage with lifecycle scripts disabled. The SRPM contains the trimmed source tree, a compressed npm dependency snapshot and the verified Electron ZIP. All three chroots can build the binary RPM without network access.

Copr can schedule the SRPM stage on a different architecture from the binary chroots. The Makefile runs pnpm through Node.js on the source builder and targets Linux x86_64 for native npm dependencies and the RPM spec.

The RPM uses Fedora's esbuild on all targets and Fedora's Vite toolchain on Rawhide. It ships the compiled app, the eight built-in extensions, and the production npm dependencies. The launcher runs `/usr/lib64/podman-desktop/electron`, which loads `resources/app` next to it. Chromium uses the user namespace sandbox. The RPM installs no setuid helper or global Electron executable.

## Updating Electron

This Copr build uses a prebuilt runtime. Electron security fixes require a new Podman Desktop RPM. Keep `electron_version` in the spec in sync with `devDependencies.electron` in the upstream tag. For a version change, verify the Linux x64 ZIP against Electron's release `SHASUMS256.txt` and update `.copr/sources.sha256`. The Makefile reads the version from the verified source archive and fails if the ZIP checksum is missing or incorrect.

The Fedora Rawhide Podman Desktop SRPM served as the reference for the RPM layout and Electron compatibility fix.

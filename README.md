# Podman Desktop for Fedora Copr

Podman Desktop 1.31.0 for the `fedora-44-x86_64`, `fedora-45-x86_64`, and `fedora-rawhide-x86_64` Copr chroots.

## Copr SCM settings

| Field | Value |
| --- | --- |
| Clone URL | `https://github.com/fedora-rpms/podman-desktop.git` |
| Committish | `main` |
| Spec file | `podman-desktop.spec` |
| SRPM build method | `make srpm` (`make_srpm`) |

Fedora 44 and 45 need the [gordonmessmer/nodejs-electron](https://copr.fedorainfracloud.org/coprs/gordonmessmer/nodejs-electron/) Copr for `nodejs-electron >= 44.12.0` at install time. Rawhide provides Electron in the Fedora repositories. Podman and Node.js 24 come from Fedora.

On Fedora 44 or 45, enable the Electron repository alongside your Podman Desktop repository before installing the package.

```sh
sudo dnf copr enable gordonmessmer/nodejs-electron
sudo dnf install podman-desktop
```

## Source preparation

```sh
make -f .copr/Makefile srpm outdir="$PWD/srpms"
```

The Makefile verifies the tagged upstream archive and the pnpm bootstrap against `.copr/sources.sha256`. It fetches the locked npm dependencies in the SRPM stage with lifecycle scripts disabled. The generated SRPM carries a trimmed source tree and a compressed dependency snapshot so the same input can build in all three chroots without network access.

Copr can schedule the SRPM stage on a different architecture from the binary chroots. The Makefile runs pnpm through Node.js on the source builder and targets Linux x86_64 for native npm dependencies and the RPM spec.

The RPM uses Fedora's esbuild on all targets and Fedora's Vite toolchain on Rawhide. It ships the compiled app, the eight built-in extensions, and the production npm dependencies. The executable starts the app with the system Electron and uses the installed Podman.

The Fedora Rawhide Podman Desktop SRPM served as the reference for the RPM layout, launcher, and Electron compatibility fix.

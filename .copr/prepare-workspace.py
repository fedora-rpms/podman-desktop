#!/usr/bin/python3
"""Keep the upstream lockfile resolutions needed for the Linux RPM build."""

import argparse
import json
from pathlib import Path

import yaml


ROOT_BUILD_DEPS = {
    "@tailwindcss/typography",
    "@tsconfig/strictest",
    "cross-env",
    "dts-for-context-bridge",
    "electron",
    "fzstd",
    "get-tsconfig",
    "mustache",
    "typescript",
    "vite",
    "vitest",
}
WORKSPACES = ["packages/*", "extensions/*", "extensions/*/packages/*"]
UNUSED_OPTIONAL_DEPS = [
    "@esbuild/*",
    "@rspack/binding-*",
    "@swc/core-*",
    "@tailwindcss/oxide-wasm32-wasi",
    "cpu-features",
]


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("runtime", type=Path)
    args = parser.parse_args()

    manifest_path = args.source / "package.json"
    lock_path = args.source / "pnpm-lock.yaml"
    workspace_path = args.source / "pnpm-workspace.yaml"
    manifest = json.loads(manifest_path.read_text())
    workspace = yaml.safe_load(workspace_path.read_text())

    # pnpm 12 writes a separate document for the package-manager bootstrap.
    lock = list(yaml.safe_load_all(lock_path.read_text()))[-1]
    importers = lock["importers"]
    root = importers["."]
    workspace["packages"] = WORKSPACES
    # Copr can create the SRPM on any builder architecture. The bundled
    # optional native tools will run in the x86_64 binary build chroots.
    workspace["supportedArchitectures"] = {"os": ["linux"], "cpu": ["x64"], "libc": ["glibc"]}
    workspace["ignoredOptionalDependencies"] = UNUSED_OPTIONAL_DEPS
    lock["ignoredOptionalDependencies"] = UNUSED_OPTIONAL_DEPS
    paths = {"."}
    for pattern in WORKSPACES:
        paths.update(str(path.parent.relative_to(args.source))
                     for path in args.source.glob(pattern + "/package.json"))
    lock["importers"] = {key: value for key, value in importers.items() if key in paths}

    # The RPM uses the system Node.js to run upstream scripts and system
    # Electron to launch the built application. Fetching npm dependencies
    # never runs install hooks that download Electron or a test browser.
    del manifest["packageManager"]
    for hook in ("postinstall", "prepare"):
        manifest["scripts"].pop(hook, None)
    for name in manifest["scripts"]:
        if name.startswith("build"):
            manifest["scripts"][name] = manifest["scripts"][name].replace("pnpm run ", "npm run ")
    for dependencies in (manifest["devDependencies"], root["devDependencies"]):
        for name in dependencies.keys() - ROOT_BUILD_DEPS:
            del dependencies[name]

    # Podman is supplied by Fedora. The upstream download script only adds
    # installers for other platforms and air-gapped Podman machine images.
    extension_path = args.source / "extensions/podman/packages/extension/package.json"
    extension = json.loads(extension_path.read_text())
    build = extension["scripts"]["build"]
    if " && tsx ./scripts/download.ts" not in build:
        raise ValueError("Check the upstream Podman extension build script for installer downloads")
    extension["scripts"]["build"] = build.replace(" && tsx ./scripts/download.ts", "")
    write_json(extension_path, extension)

    write_json(manifest_path, manifest)
    workspace_path.write_text(yaml.safe_dump(workspace, sort_keys=False))
    lock_path.write_text(yaml.safe_dump(lock, sort_keys=False))

    # Resolve only the app's runtime closure for installation in the RPM.
    # Use the same lockfile resolutions as the workspace build.
    args.runtime.mkdir()
    runtime_manifest = {key: manifest[key] for key in (
        "name", "productName", "version", "license", "type", "main", "dependencies"
    )}
    write_json(args.runtime / "package.json", runtime_manifest)
    lock["importers"] = {".": {"dependencies": root["dependencies"]}}
    (args.runtime / "pnpm-lock.yaml").write_text(yaml.safe_dump(lock, sort_keys=False))
    workspace["packages"] = []
    (args.runtime / "pnpm-workspace.yaml").write_text(yaml.safe_dump(workspace, sort_keys=False))


if __name__ == "__main__":
    main()

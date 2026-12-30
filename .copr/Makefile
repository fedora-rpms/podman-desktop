SHELL := /bin/bash
.SHELLFLAGS := -eu -o pipefail -c
.ONESHELL:

packaging_dir := $(abspath $(dir $(lastword $(MAKEFILE_LIST)))/..)
spec ?= $(packaging_dir)/podman-desktop.spec
outdir ?= $(CURDIR)
# pnpm 10's JS launcher runs on Copr's source builders regardless of CPU.
pnpm_version := 10.33.0

.PHONY: srpm
srpm:
	specfile="$(or $(strip $(spec)),$(packaging_dir)/podman-desktop.spec)"
	if [[ -d "$$specfile" ]]; then
	    specfile="$$specfile/podman-desktop.spec"
	fi
	specfile=$$(realpath -e -- "$$specfile")

	for tool in rpmbuild rpmspec curl python3 tar gzip zstd; do
	    if ! command -v "$$tool" >/dev/null; then
	        dnf -y install rpm-build /usr/bin/curl python3 python3-pyyaml tar gzip zstd
	        break
	    fi
	done
	if ! python3 -c 'import yaml' >/dev/null 2>&1; then
	    dnf -y install python3-pyyaml
	fi
	node24=$$(command -v node-24 || true)
	if [[ -z "$$node24" ]] && ! node -e 'process.exit(process.versions.node.startsWith("24.") ? 0 : 1)' 2>/dev/null; then
	    dnf -y install nodejs24-bin
	    node24=$$(command -v node-24)
	fi

	mkdir -p -- "$(outdir)"
	output=$$(realpath -e -- "$(outdir)")
	work=$$(mktemp -d "$$output/.podman-desktop-srpm.XXXXXX")
	trap 'rm -rf -- "$$work"' EXIT
	mkdir -- "$$work/SOURCES" "$$work/downloads" "$$work/bin"
	if [[ -n "$$node24" ]]; then
	    ln -s -- "$$node24" "$$work/bin/node"
	fi
	export PATH="$$work/bin:$$PATH"
	sources="$$work/SOURCES"
	version=$$(rpmspec --target x86_64 -q --srpm --qf '%{VERSION}' "$$specfile")
	nvr="podman-desktop-$$version"
	fetch() {
	    curl --fail --location --silent --show-error --retry 4 \
	        --connect-timeout 20 --output "$$work/downloads/$$2" "$$1"
	    (cd "$$work/downloads" && awk -v file="$$2" '$$2 == file' \
	        "$(packaging_dir)/.copr/sources.sha256" | sha256sum --strict -c -)
	}
	fetch "https://codeload.github.com/podman-desktop/podman-desktop/tar.gz/refs/tags/v$$version" \
	    "$$nvr-upstream.tar.gz"
	if ! command -v pnpm >/dev/null || [[ $$(cd "$$work" && pnpm --version) != "$(pnpm_version)" ]]; then
	    fetch "https://registry.npmjs.org/pnpm/-/pnpm-$(pnpm_version).tgz" \
	        "pnpm-$(pnpm_version).tgz"
	    mkdir -- "$$work/pnpm"
	    tar -xf "$$work/downloads/pnpm-$(pnpm_version).tgz" -C "$$work/pnpm" --strip-components=1
	    ln -s -- ../pnpm/bin/pnpm.cjs "$$work/bin/pnpm"
	fi

	tar --exclude="$$nvr/website" --exclude="$$nvr/website-argos" \
	    --exclude="$$nvr/storybook" --exclude="$$nvr/tests" --exclude="$$nvr/.github" \
	    -xf "$$work/downloads/$$nvr-upstream.tar.gz" -C "$$work"
	# Use the app's pinned runtime even when Copr prepares the SRPM on another CPU.
	electron_version=$$(node -p 'require(process.argv[1]).devDependencies.electron' "$$work/$$nvr/package.json")
	[[ "$$electron_version" =~ ^[0-9]+[.][0-9]+[.][0-9]+$$ ]]
	electron_zip="electron-v$$electron_version-linux-x64.zip"
	fetch "https://github.com/electron/electron/releases/download/v$$electron_version/$$electron_zip" "$$electron_zip"
	mv -- "$$work/downloads/$$electron_zip" "$$sources/"

	python3 "$(packaging_dir)/.copr/prepare-workspace.py" "$$work/$$nvr" "$$work/runtime"
	repack() {
	    LC_ALL=C tar --sort=name --mtime=@0 --owner=0 --group=0 --numeric-owner \
	        -I 'zstd -T2 -12' "$$@"
	}
	repack -cf "$$sources/$$nvr.tar.zst" -C "$$work" "$$nvr"

	export CI=true ELECTRON_SKIP_BINARY_DOWNLOAD=1 PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1
	export XDG_CACHE_HOME="$$work/cache"
	(cd "$$work/$$nvr" && pnpm install --frozen-lockfile --ignore-scripts \
	    --store-dir="$$work/store" --reporter=append-only)
	# Reuse the lockfile and packages already checked by the online install.
	(cd "$$work/runtime" && pnpm install --offline --frozen-lockfile \
	    --prod --ignore-scripts --store-dir="$$work/store" --reporter=append-only)

	cd "$$work/$$nvr"
	mkdir .rpm-runtime
	mv -- "$$work/runtime/package.json" "$$work/runtime/node_modules" .rpm-runtime/
	# Keep the pnpm workspace links and bins, but drop the store metadata and
	# optional foreign-platform binaries carried inside otherwise useful packages.
	rm -rf -- node_modules/@electron-internal/extract-zip node_modules/monaco-editor/dev
	for tree in node_modules .rpm-runtime/node_modules; do
	    rm -rf -- "$$tree/.pnpm" "$$tree/.modules.yaml"
	    find "$$tree" -type f \( -name '*.bare' -o -name '*.exe' -o -name '*.pdb' \) -delete
	done
	find .rpm-runtime/node_modules -type f -name '*.node' -delete
	rm -rf -- .rpm-runtime/node_modules/.bin
	{
	    printf '%s\0' node_modules .rpm-runtime
	    find packages extensions -type d -name node_modules -prune -print0 | LC_ALL=C sort -z
	} | repack -cf "$$sources/$$nvr-npm.tar.zst" --exclude='*.map' --null -T -

	install -m 0644 -- "$(packaging_dir)/podman-desktop.desktop" \
	    "$(packaging_dir)/.copr/stage-app.sh" "$(packaging_dir)/.copr/bundle-licenses.mjs" "$$sources/"
	rpmbuild --target x86_64 -bs --nodeps --define "_topdir $$work" --define "_sourcedir $$sources" \
	    --define "_srcrpmdir $$work/SRPMS" --define '_source_payload w1.zstdio' "$$specfile"
	mv -- "$$work"/SRPMS/*.src.rpm "$$output/"

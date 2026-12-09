#!/bin/bash
set -euo pipefail

app=$1
install -d -- "$app" "$app/packages/main/src"
cp -a -- .rpm-runtime/package.json .rpm-runtime/node_modules "$app/"
cp -a -- packages/main/src/assets "$app/packages/main/src/"

for dist in packages/*/dist; do
    install -d -- "$app/${dist%/dist}"
    cp -a -- "$dist" "$app/$dist"
done

for extension in extensions/*/builtin/*.cdix extensions/*/packages/extension/builtin/*.cdix; do
    install -d -- "$app/${extension%/*}"
    cp -a -- "$extension" "$app/$extension"
    # The built-in extension contains a compiled entry point. Its build
    # scripts and workspace links are only needed in the source tree.
    rm -rf -- "$app/$extension/"{node_modules,scripts,src,tests,types}
done

find "$app" -type f -name '*.map' -delete
find "$app/packages" "$app/extensions" -type f \( -name '*.js' -o -name '*.cjs' \) \
    -exec sed -i '/^\/\/[#@] sourceMappingURL=/d' '{}' +

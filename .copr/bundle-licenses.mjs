import { copyFileSync, existsSync, globSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve, sep } from 'node:path';

const output = process.argv[2];
const packages = new Map();

function addPackage(directory) {
  const manifest = join(directory, 'package.json');
  if (!existsSync(manifest)) return;
  const { name, version, license } = JSON.parse(readFileSync(manifest, 'utf8'));
  if (!name || !version) return;
  packages.set(`${name}@${version}`, { name, version, license, directory });
}

for (const manifest of globSync('.rpm-runtime/node_modules/**/package.json')) {
  if (/node_modules\/(?:@[^/]+\/)?[^/]+\/package\.json$/.test(manifest)) addPackage(dirname(manifest));
}

// Vite's source maps identify npm packages compiled into the app and each
// extension. Collect their notices before the install step drops the maps.
for (const dist of globSync(['packages/*/dist', 'extensions/*/dist', 'extensions/*/packages/extension/dist'])) {
  for (const relativePath of globSync(['**/*.map', '**/*.cjs', '**/*.js'], { cwd: dist })) {
    const file = join(dist, relativePath);
    let map = readFileSync(file, 'utf8');
    if (!file.endsWith('.map')) {
      const inline = map.match(/^\/\/# sourceMappingURL=data:application\/json[^,]*,([A-Za-z0-9+/=]+)$/m);
      if (!inline) continue;
      map = Buffer.from(inline[1], 'base64').toString('utf8');
    }
    for (const source of JSON.parse(map).sources) {
      const path = resolve(dirname(file), source).split(sep);
      const index = path.lastIndexOf('node_modules');
      if (index < 0 || !path[index + 1]) continue;
      const afterPackage = index + (path[index + 1].startsWith('@') ? 3 : 2);
      addPackage(path.slice(0, afterPackage).join(sep));
    }
  }
}

// Fonts can be copied as assets instead of appearing in JavaScript maps.
addPackage('node_modules/@fortawesome/fontawesome-free');
addPackage('node_modules/monaco-editor');

mkdirSync(output, { recursive: true });
const manifest = [];
for (const key of [...packages.keys()].sort()) {
  const { name, version, license, directory } = packages.get(key);
  const target = join(output, `${name.replaceAll('/', '_')}-${version}`);
  for (const file of readdirSync(directory, { withFileTypes: true })) {
    if (!file.isFile() || !/^(licen[cs]e|copying|notice|copyright|third[-_. ]?party)/i.test(file.name)) continue;
    mkdirSync(target, { recursive: true });
    copyFileSync(join(directory, file.name), join(target, file.name));
  }
  manifest.push(`${name}\t${version}\t${license ?? 'See package license'}`);
}
writeFileSync(join(output, 'packages.tsv'), `${manifest.join('\n')}\n`);

// Fingerprint of the web module's source, stored next to the build.
//
//   node scripts/sourceHash.mjs --write   after a build: records the hash in dist/
//   node scripts/sourceHash.mjs --check   fails (exit 1) if dist/ was built from other source
//
// The pre-commit hook runs --check so app/web/dist is never committed stale.
import { createHash } from 'node:crypto'
import { existsSync, readdirSync, readFileSync, statSync, writeFileSync } from 'node:fs'
import { join, relative } from 'node:path'
import { fileURLToPath } from 'node:url'

const WEB_DIR = fileURLToPath(new URL('..', import.meta.url))
const HASH_FILE = join(WEB_DIR, 'dist', 'sourceHash.txt')
const SOURCE_PATHS = [
  'src',
  'public',
  'index.html',
  'package.json',
  'package-lock.json',
  'vite.config.ts',
  'tsconfig.json',
  'tsconfig.app.json',
  'tsconfig.node.json',
]

function listFiles(path) {
  const full = join(WEB_DIR, path)
  if (!existsSync(full)) return []
  if (statSync(full).isFile()) return [path]
  return readdirSync(full).flatMap((name) => listFiles(join(path, name)))
}

function computeHash() {
  const hash = createHash('sha256')
  for (const file of SOURCE_PATHS.flatMap(listFiles).sort()) {
    hash.update(relative(WEB_DIR, join(WEB_DIR, file)).split('\\').join('/'))
    hash.update('\0')
    hash.update(readFileSync(join(WEB_DIR, file)))
    hash.update('\0')
  }
  return hash.digest('hex')
}

const mode = process.argv[2]
if (mode === '--write') {
  writeFileSync(HASH_FILE, computeHash() + '\n')
  console.log('Recorded web source hash in dist/sourceHash.txt')
} else if (mode === '--check') {
  const recorded = existsSync(HASH_FILE) ? readFileSync(HASH_FILE, 'utf8').trim() : ''
  if (recorded !== computeHash()) {
    console.error('app/web/dist is out of date with app/web/src. Run `npm run release` in app/web, then commit again.')
    process.exit(1)
  }
  console.log('app/web/dist matches the source')
} else {
  console.error('Usage: node scripts/sourceHash.mjs --write | --check')
  process.exit(2)
}

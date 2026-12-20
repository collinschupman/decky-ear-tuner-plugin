import { copyFile, mkdir, readdir, readFile, writeFile } from 'node:fs/promises'
import { fileURLToPath } from 'node:url'
import path from 'node:path'

const root = fileURLToPath(new URL('../', import.meta.url))
const source = path.join(root, 'shared', 'ear-tuner', 'src', 'ear_tuner')
const modules = [
  '__init__.py',
  'application_service.py',
  'backend_client.py',
  'control_credentials.py',
  'desktop_server.py',
  'service.py',
  'settings.py',
]
const available = await readdir(source)
if (modules.some((name) => !available.includes(name))) {
  throw new Error('Ear Tuner Python runtime sources are incomplete')
}

async function stage(directory, files) {
  const destination = path.join(root, directory)
  await mkdir(destination, { recursive: true })
  const marker = path.join(destination, '.ear-tuner-generated')
  let owned = []
  try {
    owned = JSON.parse(await readFile(marker, 'utf8'))
  } catch (error) {
    if (error.code !== 'ENOENT') throw error
  }
  if (!Array.isArray(owned) || owned.some((name) => typeof name !== 'string')) {
    throw new Error(`Invalid staging marker in ${directory}`)
  }
  const existing = await readdir(destination)
  for (const name of existing) {
    if (name === '__pycache__' && directory === 'py_modules/ear_tuner') continue
    if (name !== '.ear-tuner-generated' && !owned.includes(name)) {
      throw new Error(
        `Refusing to overwrite unowned staging file: ${directory}/${name}`,
      )
    }
    if (name !== '.ear-tuner-generated' && !files.has(name)) {
      throw new Error(
        `Obsolete staged file must be removed manually: ${directory}/${name}`,
      )
    }
  }
  for (const [name, original] of files) {
    await copyFile(path.resolve(root, original), path.join(destination, name))
  }
  await writeFile(marker, JSON.stringify([...files.keys()]) + '\n')
}

const backend =
  process.env.EAR_TUNER_BACKEND_BIN ??
  'shared/ear-tuner/native/build/decky_ear_tuner_backend'
if (
  !(await readFile(path.resolve(root, backend))).includes(
    'EarTunerUnixControlV1',
  )
) {
  throw new Error(
    'Native backend is stale; rebuild it with Unix control support before staging',
  )
}

await stage(
  'py_modules/ear_tuner',
  new Map(
    modules.map((name) => [name, `shared/ear-tuner/src/ear_tuner/${name}`]),
  ),
)
await stage(
  'bin',
  new Map([
    ['service.sh', 'service.sh'],
    ['backend_process.py', 'backend_process.py'],
    ['decky_ear_tuner_backend', backend],
  ]),
)
const apiLicense = await readFile(
  path.join(root, 'node_modules/@decky/api/LICENSE'),
)
const uiLicense = await readFile(
  path.join(root, 'node_modules/@decky/ui/LICENSE'),
)
if (!apiLicense.equals(uiLicense)) {
  throw new Error(
    'Decky API and UI licenses differ; package each license separately',
  )
}
await mkdir(path.join(root, 'dist/licenses'), { recursive: true })
await copyFile(
  path.join(root, 'docs/THIRD_PARTY_NOTICES.md'),
  path.join(root, 'dist/THIRD_PARTY_NOTICES.md'),
)
await writeFile(path.join(root, 'dist/licenses/LGPL-2.1.txt'), apiLicense)

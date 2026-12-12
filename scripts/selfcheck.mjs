// Loads the DSH entry against a stub `skills` service and checks what gets registered.
import { existsSync } from 'node:fs'
import { join } from 'node:path'
import * as plugin from '../index.js'

const seen = []
const ctx = {
  effect: (fn) => fn(),
  skills: { register: (def) => { seen.push(def); return () => {} } },
}
plugin.apply(ctx)
const fail = (m) => { console.error('FAIL', m); process.exit(1) }
const resources = {
  'insight-charts': ['scripts/insight_charts.py', 'references/recipes.md', 'examples/trend_events.json',
    'examples/zh_flywheel.json', 'examples/zh_ecosystem.json'],
  'insight-flywheels': ['scripts/render.py', 'scripts/operating.py', 'scripts/ecosystem.py',
    'references/model.md', 'assets/ecosystem-reference.png'],
}
if (seen.length !== Object.keys(resources).length) fail('unexpected skill count')
for (const [name, files] of Object.entries(resources)) {
  const s = seen.find(skill => skill.name === name)
  if (!s || s.source !== 'bundled') fail('missing bundled skill ' + name)
  if (!s.description || s.description.length < 80) fail(name + ': missing description')
  if (!s.content || s.content.startsWith('---')) fail(name + ': invalid body')
  for (const f of ['SKILL.md', ...files]) {
    if (!existsSync(join(s.resourceBase.path, f))) fail('missing ' + name + '/' + f)
  }
  console.log('ok:', name)
}

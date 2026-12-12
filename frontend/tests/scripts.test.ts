import { execFileSync } from 'node:child_process'
import { readFileSync, statSync } from 'node:fs'
import { join } from 'node:path'
import { cwd } from 'node:process'
import { describe, expect, it } from 'vitest'

const scriptsDir = join(cwd(), '..', 'scripts')
const linuxScript = join(scriptsDir, 'run.linux.sh')
const windowsScript = join(scriptsDir, 'run.win.bat')

let bashAvailable = true
try {
  execFileSync('bash', ['--version'], { stdio: 'ignore' })
} catch {
  bashAvailable = false
}

describe('run scripts', () => {
  it.skipIf(!bashAvailable)('keeps run.linux.sh valid for bash', () => {
    expect(() => execFileSync('bash', ['-n', linuxScript])).not.toThrow()
  })

  it('keeps run.linux.sh executable and wired to Vite', () => {
    expect(statSync(linuxScript).mode & 0o111).not.toBe(0)
    const content = readFileSync(linuxScript, 'utf8')
    expect(content).toContain('npm install')
    expect(content).toContain('exec npm run dev -- --host "$HOST" --port "$PORT"')
    expect(content).toContain('SPR_HOST')
    expect(content).toContain('SPR_PORT')
  })

  it('keeps run.win.bat wired to the same Vite command', () => {
    const content = readFileSync(windowsScript, 'utf8')
    expect(content).toContain('frontend')
    expect(content).toContain('call npm install')
    expect(content).toContain(
      'call npm run dev -- --host "%SPR_HOST%" --port "%SPR_PORT%"',
    )
    expect(content).toContain('SPR_HOST')
    expect(content).toContain('SPR_PORT')
  })
})

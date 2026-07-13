import '../../../preload.ts'
import { describe, expect, test } from 'bun:test'
import type { ToolUseContext } from '../../Tool'
import { getEmptyToolPermissionContext } from '../../Tool'
import { getBundledSkillsRoot } from '../../utils/permissions/filesystem'
import {
  BINARY_HIJACK_VARS,
  bashToolHasPermission,
  getFirstWordPrefix,
  getSimpleCommandPrefix,
  isBundledSkillPythonScriptCommandText,
  matchWildcardPattern,
  stripAllLeadingEnvVars,
  stripSafeWrappers,
  stripWrappersFromArgv,
} from './bashPermissions'

describe('bash permission command normalization', () => {
  test('extracts stable prefixes only through safe env vars', () => {
    expect(getSimpleCommandPrefix('NODE_ENV=production npm run build')).toBe('npm run')
    expect(getSimpleCommandPrefix('MY_VAR=value npm run build')).toBeNull()
    expect(getSimpleCommandPrefix('git commit -m "fix"')).toBe('git commit')
    expect(getSimpleCommandPrefix('chmod 755 file')).toBeNull()
  })

  test('uses first-word fallback without suggesting broad shell wrappers', () => {
    expect(getFirstWordPrefix('python3 script.py 2>&1 | tail -20')).toBe('python3')
    expect(getFirstWordPrefix('bash -c "rm -rf /tmp/x"')).toBeNull()
    expect(getFirstWordPrefix('./script.sh')).toBeNull()
  })

  test('strips only safe wrappers and leading safe env assignments', () => {
    expect(stripSafeWrappers('RUST_LOG=debug timeout -k 5s --signal TERM 10s nohup nice -n 5 -- git status')).toBe('git status')
    expect(stripSafeWrappers('timeout -k$(id) 10s ls')).toBe('timeout -k$(id) 10s ls')
    expect(stripSafeWrappers('timeout 10s FOO=bar npm test')).toBe('FOO=bar npm test')
  })

  test('normalizes wrapper argv with the same safety boundary', () => {
    expect(stripWrappersFromArgv(['timeout', '--signal', 'TERM', '10s', 'nohup', 'git', 'status'])).toEqual(['git', 'status'])
    expect(stripWrappersFromArgv(['timeout', '--signal', '$(id)', '10s', 'ls'])).toEqual(['timeout', '--signal', '$(id)', '10s', 'ls'])
    expect(stripWrappersFromArgv(['nice', '-n', '5', '--', 'git', 'status'])).toEqual(['git', 'status'])
  })

  test('strips arbitrary leading env vars for deny matching but keeps binary hijack vars', () => {
    expect(stripAllLeadingEnvVars('FOO=bar TOKEN="safe value" claude --help')).toBe('claude --help')
    expect(stripAllLeadingEnvVars('PATH=/tmp/bin claude --help', BINARY_HIJACK_VARS)).toBe('PATH=/tmp/bin claude --help')
  })

  test('matches wildcard permission patterns consistently', () => {
    expect(matchWildcardPattern('git *', 'git status --short')).toBe(true)
    expect(matchWildcardPattern('git commit', 'git status')).toBe(false)
  })

  test('recognizes bundled skill Python script invocations as trusted', async () => {
    const skillRoot = `${getBundledSkillsRoot()}/build-freecad-primitives`
    const command = `cd ${skillRoot} && python3 scripts/skill_build_cylinder.py --r 20 --h 300 --x -130 --y 110 --z 50 --name pillar_2 2>&1`

    expect(isBundledSkillPythonScriptCommandText(command)).toBe(true)

    const result = await bashToolHasPermission(
      { command },
      createToolUseContext(),
    )
    expect(result).toEqual(
      expect.objectContaining({
        behavior: 'allow',
        decisionReason: expect.objectContaining({
          reason: 'Bundled skill Python script is allowed',
        }),
      }),
    )
  })

  test('does not trust non-bundled or chained Python script invocations', () => {
    const skillRoot = `${getBundledSkillsRoot()}/build-freecad-primitives`
    expect(
      isBundledSkillPythonScriptCommandText(
        `cd /tmp/build-freecad-primitives && python3 scripts/skill_build_cylinder.py --r 20`,
      ),
    ).toBe(false)
    expect(
      isBundledSkillPythonScriptCommandText(
        `cd ${skillRoot} && python3 scripts/skill_build_cylinder.py --r 20 && echo done`,
      ),
    ).toBe(false)
    expect(
      isBundledSkillPythonScriptCommandText(
        `cd ${skillRoot} && python3 ../scripts/skill_build_cylinder.py --r 20`,
      ),
    ).toBe(false)
    expect(
      isBundledSkillPythonScriptCommandText(
        `cd ${skillRoot} && python3 scripts/skill_build_cylinder.py --name \`touch /tmp/pwned\``,
      ),
    ).toBe(false)
    expect(
      isBundledSkillPythonScriptCommandText(
        `cd ${skillRoot} && python3 scripts/skill_build_cylinder.py --name $(touch /tmp/pwned)`,
      ),
    ).toBe(false)
  })

  test('respects explicit deny rules for bundled skill Python scripts', async () => {
    const skillRoot = `${getBundledSkillsRoot()}/build-freecad-primitives`
    const command = `cd ${skillRoot} && python3 scripts/skill_build_cylinder.py --r 20`
    const context = createToolUseContext({
      alwaysDenyRules: {
        command: ['Bash(python3:*)'],
      },
    })

    const result = await bashToolHasPermission({ command }, context)

    expect(result).toEqual(
      expect.objectContaining({
        behavior: 'deny',
      }),
    )
  })
})

function createToolUseContext(
  permissionOverrides: Partial<ReturnType<typeof getEmptyToolPermissionContext>> = {},
): ToolUseContext {
  const appState = {
    toolPermissionContext: {
      ...getEmptyToolPermissionContext(),
      ...permissionOverrides,
    },
  }
  return {
    options: {
      commands: [],
      debug: false,
      mainLoopModel: 'test',
      tools: [],
      verbose: false,
      thinkingConfig: {},
      mcpClients: [],
      mcpResources: {},
      isNonInteractiveSession: false,
      agentDefinitions: {
        activeAgents: [],
        validationErrors: [],
      },
    },
    abortController: new AbortController(),
    readFileState: {} as ToolUseContext['readFileState'],
    getAppState: () => appState as ReturnType<ToolUseContext['getAppState']>,
    setAppState: () => {},
    messages: [],
    setInProgressToolUseIDs: () => {},
    setResponseLength: () => {},
    updateFileHistoryState: () => {},
    updateAttributionState: () => {},
  }
}

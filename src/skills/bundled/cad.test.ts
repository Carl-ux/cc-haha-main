import '../../../preload.ts'
import { afterEach, describe, expect, it } from 'bun:test'
import { mkdtempSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import {
  clearBundledSkills,
  getBundledSkills,
} from '../bundledSkills.js'
import { registerCadSkills } from './cad.js'
import { getCadBundledSkill } from './cad/index.js'

const PRIMITIVE_VALIDATOR =
  'src/skills/bundled/cad/build-freecad-primitives/scripts/validate_primitive_plan.py'

describe('bundled CAD skills', () => {
  afterEach(() => {
    clearBundledSkills()
  })

  it('registers every CAD package as a user-invocable bundled skill', async () => {
    registerCadSkills()

    const skills = getBundledSkills()
    expect(skills).toHaveLength(15)
    expect(skills.map((skill) => skill.name)).toEqual([
      'parse-cad',
      'filter-json-holes',
      'annotate-horizontal-lines',
      'annotate-vertical-lines',
      'annotate-line-pair',
      'annotate-arcs',
      'annotate-tolerances',
      'json-annotations-to-dxf',
      'merge-dxf',
      'rebuild-cad',
      'image-to-cad-text',
      'build-freecad-primitives',
      'build-linear-manifold',
      'build-mold-machine',
      'build-j26003',
    ])
    expect(skills).toEqual(
      expect.arrayContaining([
        expect.objectContaining({
          name: 'parse-cad',
          source: 'bundled',
          userInvocable: true,
          skillRoot: expect.stringContaining('parse-cad'),
        }),
      ]),
    )

    for (const name of [
      'rebuild-cad',
      'image-to-cad-text',
      'build-freecad-primitives',
      'build-linear-manifold',
      'build-mold-machine',
      'build-j26003',
    ]) {
      const generationSkill = skills.find((skill) => skill.name === name)
      expect(generationSkill).toEqual(
        expect.objectContaining({
          source: 'bundled',
          userInvocable: true,
          skillRoot: expect.stringContaining(name),
        }),
      )
    }

    const rebuildCad = skills.find((skill) => skill.name === 'rebuild-cad')
    expect(rebuildCad).toEqual(
      expect.objectContaining({
        source: 'bundled',
        userInvocable: true,
        skillRoot: expect.stringContaining('rebuild-cad'),
        whenToUse: expect.stringMatching(/rebuild|create|generate|FreeCAD/i),
      }),
    )
    if (rebuildCad?.type !== 'prompt') {
      throw new Error('rebuild-cad was not registered as a prompt skill')
    }
    const rebuildPrompt = await rebuildCad.getPromptForCommand(
      '生成一个带孔和倒角的零件',
      {} as Parameters<typeof rebuildCad.getPromptForCommand>[1],
    )
    expect(rebuildPrompt[0]).toEqual(
      expect.objectContaining({
        type: 'text',
        text: expect.stringContaining('Layer 1: Basic geometry operations'),
      }),
    )
    expect(rebuildPrompt[0]).toEqual(
      expect.objectContaining({
        text: expect.stringContaining('Layer 2: Feature machining operations'),
      }),
    )
    expect(rebuildPrompt[0]).toEqual(
      expect.objectContaining({
        text: expect.stringContaining('Layer 3: Assembly operations'),
      }),
    )
    expect(rebuildPrompt[0]).toEqual(
      expect.objectContaining({
        text: expect.stringContaining('Layer 4: Specialized part-family generation'),
      }),
    )
    expect(rebuildPrompt[0]).toEqual(
      expect.objectContaining({
        text: expect.stringContaining('one complete Layer 1-4 plan'),
      }),
    )
    expect(rebuildPrompt[0]).toEqual(
      expect.objectContaining({
        text: expect.stringContaining('Do not ask step-by-step'),
      }),
    )
    expect(rebuildPrompt[0]).toEqual(
      expect.objectContaining({
        text: expect.stringContaining('ask exactly one execution-confirmation question'),
      }),
    )
    expect(rebuildPrompt[0]).toEqual(
      expect.objectContaining({
        text: expect.stringContaining('Generic mechanical archetype'),
      }),
    )
    expect(rebuildPrompt[0]).toEqual(
      expect.objectContaining({
        text: expect.stringContaining('No Floating Parts Rule'),
      }),
    )
    expect(rebuildPrompt[0]).toEqual(
      expect.objectContaining({
        text: expect.stringContaining('Assembly tree'),
      }),
    )
    expect(rebuildPrompt[0]).toEqual(
      expect.objectContaining({
        text: expect.stringContaining('Coordinate table'),
      }),
    )
    expect(rebuildPrompt[0]).toEqual(
      expect.objectContaining({
        text: expect.stringContaining('Contact/attachment relationships'),
      }),
    )
    expect(rebuildPrompt[0]).toEqual(
      expect.objectContaining({
        text: expect.stringContaining('Acceptance checks'),
      }),
    )
    expect(rebuildPrompt[0]).toEqual(
      expect.objectContaining({
        text: expect.stringContaining('Do not run FreeCAD scripts'),
      }),
    )
    expect(rebuildPrompt[0]).toEqual(
      expect.objectContaining({
        text: expect.stringContaining('User Request'),
      }),
    )

    const parseCad = skills.find((skill) => skill.name === 'parse-cad')
    expect(parseCad?.type).toBe('prompt')
    if (parseCad?.type !== 'prompt') {
      throw new Error('parse-cad was not registered as a prompt skill')
    }

    const prompt = await parseCad.getPromptForCommand(
      '',
      {} as Parameters<typeof parseCad.getPromptForCommand>[1],
    )
    expect(prompt[0]).toEqual(
      expect.objectContaining({
        type: 'text',
        text: expect.stringContaining(
          'Resolve every relative `scripts/...` and `references/...` path',
        ),
      }),
    )

    const primitivesSkill = skills.find((skill) => skill.name === 'build-freecad-primitives')
    if (primitivesSkill?.type !== 'prompt') {
      throw new Error('build-freecad-primitives was not registered as a prompt skill')
    }
    const primitivesPrompt = await primitivesSkill.getPromptForCommand(
      '',
      {} as Parameters<typeof primitivesSkill.getPromptForCommand>[1],
    )
    expect(primitivesPrompt[0]).toEqual(
      expect.objectContaining({
        text: expect.stringContaining('Do not read `scripts/*.py` by default'),
      }),
    )
    expect(primitivesPrompt[0]).toEqual(
      expect.objectContaining({
        text: expect.stringContaining('primitive-command-reference.md'),
      }),
    )
    expect(primitivesPrompt[0]).toEqual(
      expect.objectContaining({
        text: expect.stringContaining('primitive-command-manifest.json'),
      }),
    )
  })

  it('bundles Phyclaw generation scripts and FreeCAD bridge references', () => {
    const rebuildCad = getCadBundledSkill('rebuild-cad')
    expect(rebuildCad?.files).toEqual(
      expect.objectContaining({
        'agents/openai.yaml': expect.stringContaining('one complete Layer 1-4 reconstruction plan'),
        'references/layered-reconstruction.md':
          expect.stringContaining('Do not ask step-by-step'),
      }),
    )

    const primitives = getCadBundledSkill('build-freecad-primitives')
    expect(primitives?.files).toEqual(
      expect.objectContaining({
        'references/freecad_socket_server.FCMacro': expect.stringContaining(
          'FreeCAD socket server',
        ),
        'references/mechanical-archetypes.md':
          expect.stringContaining('Generic Mechanical Archetypes'),
        'references/assembly-constraints.md':
          expect.stringContaining('No Floating Parts'),
        'references/primitive-command-manifest.json':
          expect.stringContaining('"scripts/skill_build_box.py"'),
        'references/primitive-command-reference.md':
          expect.stringContaining('Do not read `scripts/*.py` by default'),
        'references/primitive-recipes.md':
          expect.stringContaining('tablet press'),
        'scripts/validate_primitive_plan.py':
          expect.stringContaining('Validate a build-freecad-primitives JSON command plan'),
        'scripts/skill_build_box.py': expect.stringContaining(
          'build_box_script',
        ),
        'scripts/skill_boolean_cut.py': expect.stringContaining(
          'build_boolean_cut_script',
        ),
        'scripts/skill_build_true_gear.py': expect.stringContaining(
          'build_true_gear_script',
        ),
        'scripts/skill_build_spring.py': expect.stringContaining(
          'build_spring_script',
        ),
        'scripts/skill_build_b_compartment_cavity.py':
          expect.stringContaining('build_b_compartment_cavity_script'),
      }),
    )

    const manifold = getCadBundledSkill('build-linear-manifold')
    expect(manifold?.files).toEqual(
      expect.objectContaining({
        'scripts/skill_build_raised_linear_manifold_assembly.py':
          expect.stringContaining('build_script'),
        'references/manifest.json': expect.stringContaining(
          'linear_manifold',
        ),
      }),
    )

    const imageToCadText = getCadBundledSkill('image-to-cad-text')
    expect(imageToCadText?.files).toEqual(
      expect.objectContaining({
        'scripts/quick_image_to_cad_text.py': expect.stringContaining(
          'Quick image -> CAD text validation sidecar',
        ),
        'references/usage.md': expect.stringContaining('next_step_input_text'),
        'references/mock-mold-machine-output.json':
          expect.stringContaining('分层模具机'),
        'references/mock-j26003-output.json':
          expect.stringContaining('J26003下方模芯'),
      }),
    )

    const moldMachine = getCadBundledSkill('build-mold-machine')
    expect(moldMachine?.files).toEqual(
      expect.objectContaining({
        'scripts/skill_build_mold_machine_assembly.py':
          expect.stringContaining('Build a coordinated mold-machine assembly'),
        'references/manifest.json': expect.stringContaining('mold_machine'),
      }),
    )

    const j26003 = getCadBundledSkill('build-j26003')
    expect(j26003?.files).toEqual(
      expect.objectContaining({
        'scripts/skill_build_j26003_approximation.py':
          expect.stringContaining('default_model_params'),
        'scripts/skill_freecad_import_step_reference.py':
          expect.stringContaining('STEP_PATH'),
      }),
    )
  })

  it('defines manifest parameters for key primitive scripts', () => {
    const primitives = getCadBundledSkill('build-freecad-primitives')
    const manifest = JSON.parse(
      primitives?.files['references/primitive-command-manifest.json'] ?? '{}',
    ) as PrimitiveCommandManifest

    for (const [script, argNames] of Object.entries({
      'scripts/skill_build_box.py': ['L', 'W', 'H', 'x', 'y', 'z', 'name'],
      'scripts/skill_build_cylinder.py': ['r', 'h', 'x', 'y', 'z', 'name'],
      'scripts/skill_build_truncated_cone.py': ['r1', 'r2', 'h', 'x', 'y', 'z', 'name'],
      'scripts/skill_build_washer.py': ['r_outer', 'r_inner', 'h', 'x', 'y', 'z', 'name'],
      'scripts/skill_boolean_cut.py': ['base', 'tool', 'name'],
      'scripts/skill_make_fillet.py': ['part', 'radius', 'strategy', 'name'],
      'scripts/skill_make_chamfer.py': ['part', 'radius', 'strategy', 'name'],
      'scripts/skill_assemble_part.py': ['name', 'x', 'y', 'z', 'rz', 'mode'],
    })) {
      expect(manifest.commands[script]).toBeDefined()
      expect(manifest.commands[script].args.map((arg) => arg.name)).toEqual(
        expect.arrayContaining(argNames),
      )
    }
  })

  it('validates primitive command plans before FreeCAD execution', () => {
    const validPlan = {
      commands: [
        {
          script: 'scripts/skill_build_box.py',
          args: { L: 220, W: 160, H: 18, z: 0, name: 'base_plate' },
        },
        {
          script: 'scripts/skill_build_cylinder.py',
          args: { r: 8, h: 150, x: -70, y: 0, z: 18, name: 'left_column' },
        },
        {
          script: 'scripts/skill_build_cylinder.py',
          args: { r: 8, h: 150, x: 70, y: 0, z: 18, name: 'right_column' },
        },
        {
          script: 'scripts/skill_build_box.py',
          args: { L: 160, W: 24, H: 18, x: 0, y: 0, z: 150, name: 'top_crosshead' },
        },
        {
          script: 'scripts/skill_build_cylinder.py',
          args: { r: 9, h: 65, x: 0, y: 0, z: 85, name: 'ram_punch' },
        },
        {
          script: 'scripts/skill_build_cylinder.py',
          args: { r: 18, h: 10, x: 0, y: 0, z: 18, name: 'lower_die' },
        },
        {
          script: 'scripts/skill_build_truncated_cone.py',
          args: { r1: 26, r2: 8, h: 48, x: 0, y: -38, z: 98, name: 'hopper' },
        },
        {
          script: 'scripts/skill_make_chamfer.py',
          args: { part: 'base_plate', radius: 1.5, strategy: 'top', name: 'base_plate_chamfered' },
        },
      ],
    }
    const valid = runPrimitiveValidator(validPlan)

    expect(valid.exitCode).toBe(0)
    expect(valid.stdout).toContain('python3 scripts/skill_build_box.py')
    expect(valid.stdout).toContain('--name base_plate')
    expect(valid.stdout).toContain('scripts/skill_make_chamfer.py')

    expect(runPrimitiveValidator({
      commands: [{ script: 'scripts/skill_build_box.py', args: { L: 80, W: 40 } }],
    }).stderr).toContain('missing required arg: H')

    expect(runPrimitiveValidator({
      commands: [{ script: 'scripts/skill_build_cylinder.py', args: { r: 4, h: 20, bad: 1 } }],
    }).stderr).toContain('unknown args: bad')

    expect(runPrimitiveValidator({
      existing_objects: ['base_plate'],
      commands: [
        {
          script: 'scripts/skill_make_chamfer.py',
          args: { part: 'base_plate', radius: 1, strategy: 'side', name: 'bad_chamfer' },
        },
      ],
    }).stderr).toContain('strategy must be one of')

    expect(runPrimitiveValidator({
      commands: [
        {
          script: 'scripts/skill_boolean_cut.py',
          args: { base: 'missing_base', tool: 'missing_tool', name: 'cut_result' },
        },
      ],
    }).stderr).toContain('references unknown object via base: missing_base')
  })

  it('keeps the primitive command manifest aligned with argparse options', () => {
    const primitives = getCadBundledSkill('build-freecad-primitives')
    const manifest = JSON.parse(
      primitives?.files['references/primitive-command-manifest.json'] ?? '{}',
    ) as PrimitiveCommandManifest
    const errors: string[] = []

    for (const [filePath, source] of Object.entries(primitives?.files ?? {})) {
      if (!filePath.startsWith('scripts/skill_') || !filePath.endsWith('.py')) {
        continue
      }
      const manifestCommand = manifest.commands[filePath]
      if (!manifestCommand) {
        errors.push(`${filePath} is missing from primitive-command-manifest.json`)
        continue
      }
      const manifestArgs = new Set(manifestCommand.args.map((arg) => arg.name))
      for (const option of extractArgparseOptions(source)) {
        if (!manifestArgs.has(option)) {
          errors.push(`${filePath} argparse option --${option} is missing from manifest`)
        }
      }
    }

    expect(errors).toEqual([])
  })
})

type PrimitiveCommandManifest = {
  commands: Record<string, { args: Array<{ name: string }> }>
}

function runPrimitiveValidator(plan: unknown): {
  exitCode: number
  stdout: string
  stderr: string
} {
  const tempDir = mkdtempSync(join(tmpdir(), 'primitive-plan-'))
  try {
    const planPath = join(tempDir, 'plan.json')
    writeFileSync(planPath, JSON.stringify(plan), 'utf8')
    const result = Bun.spawnSync(
      ['python3', PRIMITIVE_VALIDATOR, '--plan', planPath],
      {
        cwd: process.cwd(),
        stdout: 'pipe',
        stderr: 'pipe',
      },
    )
    return {
      exitCode: result.exitCode,
      stdout: new TextDecoder().decode(result.stdout),
      stderr: new TextDecoder().decode(result.stderr),
    }
  } finally {
    rmSync(tempDir, { recursive: true, force: true })
  }
}

function extractArgparseOptions(source: string): string[] {
  return Array.from(
    source.matchAll(/parser\.add_argument\(\s*["']--([^"']+)/g),
    (match) => match[1],
  )
}

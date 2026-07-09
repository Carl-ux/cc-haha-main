import '../../../preload.ts'
import { afterEach, describe, expect, it } from 'bun:test'
import {
  clearBundledSkills,
  getBundledSkills,
} from '../bundledSkills.js'
import { registerCadSkills } from './cad.js'

describe('bundled CAD skills', () => {
  afterEach(() => {
    clearBundledSkills()
  })

  it('registers every CAD package as a user-invocable bundled skill', async () => {
    registerCadSkills()

    const skills = getBundledSkills()
    expect(skills).toHaveLength(9)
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
  })
})

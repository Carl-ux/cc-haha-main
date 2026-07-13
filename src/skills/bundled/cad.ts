import { parseFrontmatter } from '../../utils/frontmatterParser.js'
import { registerBundledSkill } from '../bundledSkills.js'
import { CAD_BUNDLED_SKILLS } from './cad/index.js'

const RESOURCE_PATH_GUIDANCE =
  'Resolve every relative `scripts/...` and `references/...` path against the skill base directory shown above, not against the user workspace.'

export function registerCadSkills(): void {
  for (const skill of CAD_BUNDLED_SKILLS) {
    const { frontmatter, content } = parseFrontmatter(skill.skillMd)
    const description =
      typeof frontmatter.description === 'string'
        ? frontmatter.description
        : skill.displayName

    registerBundledSkill({
      name: skill.name,
      description,
      whenToUse:
        typeof frontmatter.when_to_use === 'string'
          ? frontmatter.when_to_use
          : undefined,
      userInvocable: true,
      files: skill.files,
      async getPromptForCommand(args) {
        const parts = [RESOURCE_PATH_GUIDANCE, content.trimStart()]
        if (args) {
          parts.push(`## User Request\n\n${args}`)
        }
        return [{ type: 'text', text: parts.join('\n\n') }]
      },
    })
  }
}

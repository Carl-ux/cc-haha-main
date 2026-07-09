import annotateArcsSkill from './annotate-arcs/SKILL.md' with { type: 'text' }
import annotateArcsAgent from './annotate-arcs/agents/openai.yaml' with { type: 'text' }
import annotateArcsUsage from './annotate-arcs/references/usage.md' with { type: 'text' }
import annotateArcsScript from './annotate-arcs/scripts/annotate_arcs.py' with { type: 'text' }
import annotateArcsVerticalScript from './annotate-arcs/scripts/annotate_vertical_lines.py' with { type: 'text' }
import annotateHorizontalLinesSkill from './annotate-horizontal-lines/SKILL.md' with { type: 'text' }
import annotateHorizontalLinesAgent from './annotate-horizontal-lines/agents/openai.yaml' with { type: 'text' }
import annotateHorizontalLinesUsage from './annotate-horizontal-lines/references/usage.md' with { type: 'text' }
import annotateHorizontalLinesScript from './annotate-horizontal-lines/scripts/annotate_horizontal_lines.py' with { type: 'text' }
import annotateHorizontalLinesVerticalScript from './annotate-horizontal-lines/scripts/annotate_vertical_lines.py' with { type: 'text' }
import annotateLinePairSkill from './annotate-line-pair/SKILL.md' with { type: 'text' }
import annotateLinePairAgent from './annotate-line-pair/agents/openai.yaml' with { type: 'text' }
import annotateLinePairUsage from './annotate-line-pair/references/usage.md' with { type: 'text' }
import annotateLinePairScript from './annotate-line-pair/scripts/annotate_line_pair.py' with { type: 'text' }
import annotateLinePairRenderer from './annotate-line-pair/scripts/json2dxf.py' with { type: 'text' }
import annotateLinePairParser from './annotate-line-pair/scripts/parse_cad.py' with { type: 'text' }
import annotateTolerancesSkill from './annotate-tolerances/SKILL.md' with { type: 'text' }
import annotateTolerancesAgent from './annotate-tolerances/agents/openai.yaml' with { type: 'text' }
import annotateTolerancesUsage from './annotate-tolerances/references/usage.md' with { type: 'text' }
import annotateTolerancesScript from './annotate-tolerances/scripts/annotate_tolerances.py' with { type: 'text' }
import annotateVerticalLinesSkill from './annotate-vertical-lines/SKILL.md' with { type: 'text' }
import annotateVerticalLinesAgent from './annotate-vertical-lines/agents/openai.yaml' with { type: 'text' }
import annotateVerticalLinesUsage from './annotate-vertical-lines/references/usage.md' with { type: 'text' }
import annotateVerticalLinesScript from './annotate-vertical-lines/scripts/annotate_vertical_lines.py' with { type: 'text' }
import filterJsonHolesSkill from './filter-json-holes/SKILL.md' with { type: 'text' }
import filterJsonHolesAgent from './filter-json-holes/agents/openai.yaml' with { type: 'text' }
import filterJsonHolesUsage from './filter-json-holes/references/usage.md' with { type: 'text' }
import filterJsonHolesScript from './filter-json-holes/scripts/filter_json_holes.py' with { type: 'text' }
import jsonAnnotationsToDxfSkill from './json-annotations-to-dxf/SKILL.md' with { type: 'text' }
import jsonAnnotationsToDxfAgent from './json-annotations-to-dxf/agents/openai.yaml' with { type: 'text' }
import jsonAnnotationsToDxfUsage from './json-annotations-to-dxf/references/usage.md' with { type: 'text' }
import jsonAnnotationsToDxfScript from './json-annotations-to-dxf/scripts/json2dxf.py' with { type: 'text' }
import mergeDxfSkill from './merge-dxf/SKILL.md' with { type: 'text' }
import mergeDxfAgent from './merge-dxf/agents/openai.yaml' with { type: 'text' }
import mergeDxfUsage from './merge-dxf/references/usage.md' with { type: 'text' }
import mergeDxfScript from './merge-dxf/scripts/merge_dxf.py' with { type: 'text' }
import parseCadSkill from './parse-cad/SKILL.md' with { type: 'text' }
import parseCadAgent from './parse-cad/agents/openai.yaml' with { type: 'text' }
import parseCadUsage from './parse-cad/references/usage.md' with { type: 'text' }
import parseCadScript from './parse-cad/scripts/parse_cad.py' with { type: 'text' }

export type BundledSkillPackage = {
  name: string
  displayName: string
  skillMd: string
  files: Record<string, string>
}

export const CAD_BUNDLED_SKILLS: BundledSkillPackage[] = [
  {
    name: 'parse-cad',
    displayName: 'Parse CAD',
    skillMd: parseCadSkill,
    files: {
      'agents/openai.yaml': parseCadAgent,
      'references/usage.md': parseCadUsage,
      'scripts/parse_cad.py': parseCadScript,
    },
  },
  {
    name: 'filter-json-holes',
    displayName: 'Filter JSON Holes',
    skillMd: filterJsonHolesSkill,
    files: {
      'agents/openai.yaml': filterJsonHolesAgent,
      'references/usage.md': filterJsonHolesUsage,
      'scripts/filter_json_holes.py': filterJsonHolesScript,
    },
  },
  {
    name: 'annotate-horizontal-lines',
    displayName: 'Annotate Horizontal Lines',
    skillMd: annotateHorizontalLinesSkill,
    files: {
      'agents/openai.yaml': annotateHorizontalLinesAgent,
      'references/usage.md': annotateHorizontalLinesUsage,
      'scripts/annotate_horizontal_lines.py': annotateHorizontalLinesScript,
      'scripts/annotate_vertical_lines.py': annotateHorizontalLinesVerticalScript,
    },
  },
  {
    name: 'annotate-vertical-lines',
    displayName: 'Annotate Vertical Lines',
    skillMd: annotateVerticalLinesSkill,
    files: {
      'agents/openai.yaml': annotateVerticalLinesAgent,
      'references/usage.md': annotateVerticalLinesUsage,
      'scripts/annotate_vertical_lines.py': annotateVerticalLinesScript,
    },
  },
  {
    name: 'annotate-line-pair',
    displayName: 'Annotate Line Pair',
    skillMd: annotateLinePairSkill,
    files: {
      'agents/openai.yaml': annotateLinePairAgent,
      'references/usage.md': annotateLinePairUsage,
      'scripts/annotate_line_pair.py': annotateLinePairScript,
      'scripts/json2dxf.py': annotateLinePairRenderer,
      'scripts/parse_cad.py': annotateLinePairParser,
    },
  },
  {
    name: 'annotate-arcs',
    displayName: 'Annotate Arcs',
    skillMd: annotateArcsSkill,
    files: {
      'agents/openai.yaml': annotateArcsAgent,
      'references/usage.md': annotateArcsUsage,
      'scripts/annotate_arcs.py': annotateArcsScript,
      'scripts/annotate_vertical_lines.py': annotateArcsVerticalScript,
    },
  },
  {
    name: 'annotate-tolerances',
    displayName: 'Annotate Tolerances',
    skillMd: annotateTolerancesSkill,
    files: {
      'agents/openai.yaml': annotateTolerancesAgent,
      'references/usage.md': annotateTolerancesUsage,
      'scripts/annotate_tolerances.py': annotateTolerancesScript,
    },
  },
  {
    name: 'json-annotations-to-dxf',
    displayName: 'JSON Annotations to DXF',
    skillMd: jsonAnnotationsToDxfSkill,
    files: {
      'agents/openai.yaml': jsonAnnotationsToDxfAgent,
      'references/usage.md': jsonAnnotationsToDxfUsage,
      'scripts/json2dxf.py': jsonAnnotationsToDxfScript,
    },
  },
  {
    name: 'merge-dxf',
    displayName: 'Merge DXF',
    skillMd: mergeDxfSkill,
    files: {
      'agents/openai.yaml': mergeDxfAgent,
      'references/usage.md': mergeDxfUsage,
      'scripts/merge_dxf.py': mergeDxfScript,
    },
  },
]

export function getCadBundledSkill(name: string): BundledSkillPackage | undefined {
  return CAD_BUNDLED_SKILLS.find((skill) => skill.name === name)
}

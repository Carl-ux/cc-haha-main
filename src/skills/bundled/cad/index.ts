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
import buildFreecadPrimitivesSkill from './build-freecad-primitives/SKILL.md' with { type: 'text' }
import buildFreecadPrimitivesAgent from './build-freecad-primitives/agents/openai.yaml' with { type: 'text' }
import buildFreecadPrimitivesSocketMacro from './build-freecad-primitives/references/freecad_socket_server.FCMacro' with { type: 'text' }
import buildFreecadPrimitivesFreeformSurfaceSkills from './build-freecad-primitives/references/freeform-surface-skills.md' with { type: 'text' }
import buildFreecadPrimitivesAssemblyConstraints from './build-freecad-primitives/references/assembly-constraints.md' with { type: 'text' }
import buildFreecadPrimitivesMechanicalArchetypes from './build-freecad-primitives/references/mechanical-archetypes.md' with { type: 'text' }
import buildFreecadPrimitivesPrimitiveCommandManifest from './build-freecad-primitives/references/primitive-command-manifest.json' with { type: 'text' }
import buildFreecadPrimitivesPrimitiveCommandReference from './build-freecad-primitives/references/primitive-command-reference.md' with { type: 'text' }
import buildFreecadPrimitivesPrimitiveRecipes from './build-freecad-primitives/references/primitive-recipes.md' with { type: 'text' }
import buildFreecadPrimitivesUsage from './build-freecad-primitives/references/usage.md' with { type: 'text' }
import buildFreecadPrimitivesFreecadSkillUtils from './build-freecad-primitives/scripts/freecad_skill_utils.py' with { type: 'text' }
import buildFreecadPrimitivesAssemblePartScript from './build-freecad-primitives/scripts/skill_assemble_part.py' with { type: 'text' }
import buildFreecadPrimitivesBooleanCutScript from './build-freecad-primitives/scripts/skill_boolean_cut.py' with { type: 'text' }
import buildFreecadPrimitivesBuildBCompartmentCavityScript from './build-freecad-primitives/scripts/skill_build_b_compartment_cavity.py' with { type: 'text' }
import buildFreecadPrimitivesBuildBCompartmentCoreScript from './build-freecad-primitives/scripts/skill_build_b_compartment_core.py' with { type: 'text' }
import buildFreecadPrimitivesBuildBExhaustGroovesScript from './build-freecad-primitives/scripts/skill_build_b_exhaust_grooves.py' with { type: 'text' }
import buildFreecadPrimitivesBuildBoxScript from './build-freecad-primitives/scripts/skill_build_box.py' with { type: 'text' }
import buildFreecadPrimitivesBuildBsplineSurfaceGridScript from './build-freecad-primitives/scripts/skill_build_bspline_surface_grid.py' with { type: 'text' }
import buildFreecadPrimitivesBuildCylinderScript from './build-freecad-primitives/scripts/skill_build_cylinder.py' with { type: 'text' }
import buildFreecadPrimitivesBuildDividedPlateScript from './build-freecad-primitives/scripts/skill_build_divided_plate.py' with { type: 'text' }
import buildFreecadPrimitivesBuildDrilledPlateScript from './build-freecad-primitives/scripts/skill_build_drilled_plate.py' with { type: 'text' }
import buildFreecadPrimitivesBuildHexNutScript from './build-freecad-primitives/scripts/skill_build_hex_nut.py' with { type: 'text' }
import buildFreecadPrimitivesBuildHolePatternPlateScript from './build-freecad-primitives/scripts/skill_build_hole_pattern_plate.py' with { type: 'text' }
import buildFreecadPrimitivesBuildMoldPlateScript from './build-freecad-primitives/scripts/skill_build_mold_plate.py' with { type: 'text' }
import buildFreecadPrimitivesBuildOrientedBoxScript from './build-freecad-primitives/scripts/skill_build_oriented_box.py' with { type: 'text' }
import buildFreecadPrimitivesBuildOrientedCylinderScript from './build-freecad-primitives/scripts/skill_build_oriented_cylinder.py' with { type: 'text' }
import buildFreecadPrimitivesBuildRadialGroovesScript from './build-freecad-primitives/scripts/skill_build_radial_grooves.py' with { type: 'text' }
import buildFreecadPrimitivesBuildRingCutterScript from './build-freecad-primitives/scripts/skill_build_ring_cutter.py' with { type: 'text' }
import buildFreecadPrimitivesBuildSemanticLoftSurfaceScript from './build-freecad-primitives/scripts/skill_build_semantic_loft_surface.py' with { type: 'text' }
import buildFreecadPrimitivesBuildSemanticRibbonSurfaceScript from './build-freecad-primitives/scripts/skill_build_semantic_ribbon_surface.py' with { type: 'text' }
import buildFreecadPrimitivesBuildSemanticSurfaceScript from './build-freecad-primitives/scripts/skill_build_semantic_surface.py' with { type: 'text' }
import buildFreecadPrimitivesBuildSphereScript from './build-freecad-primitives/scripts/skill_build_sphere.py' with { type: 'text' }
import buildFreecadPrimitivesBuildSpringScript from './build-freecad-primitives/scripts/skill_build_spring.py' with { type: 'text' }
import buildFreecadPrimitivesBuildSplineCutterScript from './build-freecad-primitives/scripts/skill_build_spline_cutter.py' with { type: 'text' }
import buildFreecadPrimitivesBuildTruncatedConeScript from './build-freecad-primitives/scripts/skill_build_truncated_cone.py' with { type: 'text' }
import buildFreecadPrimitivesBuildTrueGearScript from './build-freecad-primitives/scripts/skill_build_true_gear.py' with { type: 'text' }
import buildFreecadPrimitivesBuildWasherScript from './build-freecad-primitives/scripts/skill_build_washer.py' with { type: 'text' }
import buildFreecadPrimitivesExtrudeBsplineScript from './build-freecad-primitives/scripts/skill_extrude_bspline.py' with { type: 'text' }
import buildFreecadPrimitivesFinalizeGearPairScript from './build-freecad-primitives/scripts/skill_finalize_gear_pair.py' with { type: 'text' }
import buildFreecadPrimitivesMakeChamferScript from './build-freecad-primitives/scripts/skill_make_chamfer.py' with { type: 'text' }
import buildFreecadPrimitivesMakeFilletScript from './build-freecad-primitives/scripts/skill_make_fillet.py' with { type: 'text' }
import buildFreecadPrimitivesValidatePrimitivePlanScript from './build-freecad-primitives/scripts/validate_primitive_plan.py' with { type: 'text' }
import buildJ26003Skill from './build-j26003/SKILL.md' with { type: 'text' }
import buildJ26003Agent from './build-j26003/agents/openai.yaml' with { type: 'text' }
import buildJ26003SocketMacro from './build-j26003/references/freecad_socket_server.FCMacro' with { type: 'text' }
import buildJ26003ParameterizedWorkflow from './build-j26003/references/J26003_PARAMETERIZED_SKILL_WORKFLOW.md' with { type: 'text' }
import buildJ26003NxCurveExportGuide from './build-j26003/references/NX_PRT_CURVE_EXPORT_FOR_SKILL_REBUILD.md' with { type: 'text' }
import buildJ26003Usage from './build-j26003/references/usage.md' with { type: 'text' }
import buildJ26003ApproximationScript from './build-j26003/scripts/skill_build_j26003_approximation.py' with { type: 'text' }
import buildJ26003ImportStepReferenceScript from './build-j26003/scripts/skill_freecad_import_step_reference.py' with { type: 'text' }
import buildJ26003ReplayOperationScript from './build-j26003/scripts/skill_freecad_replay_operation.py' with { type: 'text' }
import buildLinearManifoldSkill from './build-linear-manifold/SKILL.md' with { type: 'text' }
import buildLinearManifoldAgent from './build-linear-manifold/agents/openai.yaml' with { type: 'text' }
import buildLinearManifoldSocketMacro from './build-linear-manifold/references/freecad_socket_server.FCMacro' with { type: 'text' }
import buildLinearManifoldManifest from './build-linear-manifold/references/manifest.json' with { type: 'text' }
import buildLinearManifoldUsage from './build-linear-manifold/references/usage.md' with { type: 'text' }
import buildLinearManifoldFreecadUtils from './build-linear-manifold/scripts/freecad_utils.py' with { type: 'text' }
import buildLinearManifoldAssemblyScript from './build-linear-manifold/scripts/skill_build_linear_manifold_assembly.py' with { type: 'text' }
import buildLinearManifoldRaisedAssemblyScript from './build-linear-manifold/scripts/skill_build_raised_linear_manifold_assembly.py' with { type: 'text' }
import buildMoldMachineSkill from './build-mold-machine/SKILL.md' with { type: 'text' }
import buildMoldMachineAgent from './build-mold-machine/agents/openai.yaml' with { type: 'text' }
import buildMoldMachineSocketMacro from './build-mold-machine/references/freecad_socket_server.FCMacro' with { type: 'text' }
import buildMoldMachineManifest from './build-mold-machine/references/manifest.json' with { type: 'text' }
import buildMoldMachineUsage from './build-mold-machine/references/usage.md' with { type: 'text' }
import buildMoldMachineFreecadUtils from './build-mold-machine/scripts/freecad_utils.py' with { type: 'text' }
import buildMoldMachineFrontNozzleRowScript from './build-mold-machine/scripts/skill_build_front_nozzle_row.py' with { type: 'text' }
import buildMoldMachineGuidePostSetScript from './build-mold-machine/scripts/skill_build_guide_post_set.py' with { type: 'text' }
import buildMoldMachineAssemblyScript from './build-mold-machine/scripts/skill_build_mold_machine_assembly.py' with { type: 'text' }
import buildMoldMachineStackScript from './build-mold-machine/scripts/skill_build_mold_machine_stack.py' with { type: 'text' }
import buildMoldMachineSideFastenerRowsScript from './build-mold-machine/scripts/skill_build_side_fastener_rows.py' with { type: 'text' }
import buildMoldMachineCutTopPlateHoleGridScript from './build-mold-machine/scripts/skill_cut_top_plate_hole_grid.py' with { type: 'text' }
import imageToCadTextSkill from './image-to-cad-text/SKILL.md' with { type: 'text' }
import imageToCadTextAgent from './image-to-cad-text/agents/openai.yaml' with { type: 'text' }
import imageToCadTextUsage from './image-to-cad-text/references/usage.md' with { type: 'text' }
import imageToCadTextVisionGuidedParamForm from './image-to-cad-text/references/vision-guided-param-form.md' with { type: 'text' }
import imageToCadTextMockGenericSheetOutput from './image-to-cad-text/references/mock-generic-sheet-output.json' with { type: 'text' }
import imageToCadTextMockJ26003Output from './image-to-cad-text/references/mock-j26003-output.json' with { type: 'text' }
import imageToCadTextMockMoldMachineOutput from './image-to-cad-text/references/mock-mold-machine-output.json' with { type: 'text' }
import imageToCadTextScript from './image-to-cad-text/scripts/quick_image_to_cad_text.py' with { type: 'text' }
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
import rebuildCadSkill from './rebuild-cad/SKILL.md' with { type: 'text' }
import rebuildCadAgent from './rebuild-cad/agents/openai.yaml' with { type: 'text' }
import rebuildCadLayeredReconstruction from './rebuild-cad/references/layered-reconstruction.md' with { type: 'text' }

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
  {
    name: 'rebuild-cad',
    displayName: 'Rebuild CAD',
    skillMd: rebuildCadSkill,
    files: {
      'agents/openai.yaml': rebuildCadAgent,
      'references/layered-reconstruction.md': rebuildCadLayeredReconstruction,
    },
  },
  {
    name: 'image-to-cad-text',
    displayName: 'Image to CAD Text',
    skillMd: imageToCadTextSkill,
    files: {
      'agents/openai.yaml': imageToCadTextAgent,
      'references/usage.md': imageToCadTextUsage,
      'references/vision-guided-param-form.md': imageToCadTextVisionGuidedParamForm,
      'references/mock-generic-sheet-output.json': imageToCadTextMockGenericSheetOutput,
      'references/mock-j26003-output.json': imageToCadTextMockJ26003Output,
      'references/mock-mold-machine-output.json': imageToCadTextMockMoldMachineOutput,
      'scripts/quick_image_to_cad_text.py': imageToCadTextScript,
    },
  },
  {
    name: 'build-freecad-primitives',
    displayName: 'Build FreeCAD Primitives',
    skillMd: buildFreecadPrimitivesSkill,
    files: {
      'agents/openai.yaml': buildFreecadPrimitivesAgent,
      'references/freecad_socket_server.FCMacro': buildFreecadPrimitivesSocketMacro,
      'references/freeform-surface-skills.md': buildFreecadPrimitivesFreeformSurfaceSkills,
      'references/assembly-constraints.md': buildFreecadPrimitivesAssemblyConstraints,
      'references/mechanical-archetypes.md': buildFreecadPrimitivesMechanicalArchetypes,
      'references/primitive-command-manifest.json': buildFreecadPrimitivesPrimitiveCommandManifest,
      'references/primitive-command-reference.md': buildFreecadPrimitivesPrimitiveCommandReference,
      'references/primitive-recipes.md': buildFreecadPrimitivesPrimitiveRecipes,
      'references/usage.md': buildFreecadPrimitivesUsage,
      'scripts/freecad_skill_utils.py': buildFreecadPrimitivesFreecadSkillUtils,
      'scripts/skill_assemble_part.py': buildFreecadPrimitivesAssemblePartScript,
      'scripts/skill_boolean_cut.py': buildFreecadPrimitivesBooleanCutScript,
      'scripts/skill_build_b_compartment_cavity.py': buildFreecadPrimitivesBuildBCompartmentCavityScript,
      'scripts/skill_build_b_compartment_core.py': buildFreecadPrimitivesBuildBCompartmentCoreScript,
      'scripts/skill_build_b_exhaust_grooves.py': buildFreecadPrimitivesBuildBExhaustGroovesScript,
      'scripts/skill_build_box.py': buildFreecadPrimitivesBuildBoxScript,
      'scripts/skill_build_bspline_surface_grid.py': buildFreecadPrimitivesBuildBsplineSurfaceGridScript,
      'scripts/skill_build_cylinder.py': buildFreecadPrimitivesBuildCylinderScript,
      'scripts/skill_build_divided_plate.py': buildFreecadPrimitivesBuildDividedPlateScript,
      'scripts/skill_build_drilled_plate.py': buildFreecadPrimitivesBuildDrilledPlateScript,
      'scripts/skill_build_hex_nut.py': buildFreecadPrimitivesBuildHexNutScript,
      'scripts/skill_build_hole_pattern_plate.py': buildFreecadPrimitivesBuildHolePatternPlateScript,
      'scripts/skill_build_mold_plate.py': buildFreecadPrimitivesBuildMoldPlateScript,
      'scripts/skill_build_oriented_box.py': buildFreecadPrimitivesBuildOrientedBoxScript,
      'scripts/skill_build_oriented_cylinder.py': buildFreecadPrimitivesBuildOrientedCylinderScript,
      'scripts/skill_build_radial_grooves.py': buildFreecadPrimitivesBuildRadialGroovesScript,
      'scripts/skill_build_ring_cutter.py': buildFreecadPrimitivesBuildRingCutterScript,
      'scripts/skill_build_semantic_loft_surface.py': buildFreecadPrimitivesBuildSemanticLoftSurfaceScript,
      'scripts/skill_build_semantic_ribbon_surface.py': buildFreecadPrimitivesBuildSemanticRibbonSurfaceScript,
      'scripts/skill_build_semantic_surface.py': buildFreecadPrimitivesBuildSemanticSurfaceScript,
      'scripts/skill_build_sphere.py': buildFreecadPrimitivesBuildSphereScript,
      'scripts/skill_build_spring.py': buildFreecadPrimitivesBuildSpringScript,
      'scripts/skill_build_spline_cutter.py': buildFreecadPrimitivesBuildSplineCutterScript,
      'scripts/skill_build_truncated_cone.py': buildFreecadPrimitivesBuildTruncatedConeScript,
      'scripts/skill_build_true_gear.py': buildFreecadPrimitivesBuildTrueGearScript,
      'scripts/skill_build_washer.py': buildFreecadPrimitivesBuildWasherScript,
      'scripts/skill_extrude_bspline.py': buildFreecadPrimitivesExtrudeBsplineScript,
      'scripts/skill_finalize_gear_pair.py': buildFreecadPrimitivesFinalizeGearPairScript,
      'scripts/skill_make_chamfer.py': buildFreecadPrimitivesMakeChamferScript,
      'scripts/skill_make_fillet.py': buildFreecadPrimitivesMakeFilletScript,
      'scripts/validate_primitive_plan.py': buildFreecadPrimitivesValidatePrimitivePlanScript,
    },
  },
  {
    name: 'build-linear-manifold',
    displayName: 'Build Linear Manifold',
    skillMd: buildLinearManifoldSkill,
    files: {
      'agents/openai.yaml': buildLinearManifoldAgent,
      'references/freecad_socket_server.FCMacro': buildLinearManifoldSocketMacro,
      'references/manifest.json': buildLinearManifoldManifest,
      'references/usage.md': buildLinearManifoldUsage,
      'scripts/freecad_utils.py': buildLinearManifoldFreecadUtils,
      'scripts/skill_build_linear_manifold_assembly.py': buildLinearManifoldAssemblyScript,
      'scripts/skill_build_raised_linear_manifold_assembly.py': buildLinearManifoldRaisedAssemblyScript,
    },
  },
  {
    name: 'build-mold-machine',
    displayName: 'Build Mold Machine',
    skillMd: buildMoldMachineSkill,
    files: {
      'agents/openai.yaml': buildMoldMachineAgent,
      'references/freecad_socket_server.FCMacro': buildMoldMachineSocketMacro,
      'references/manifest.json': buildMoldMachineManifest,
      'references/usage.md': buildMoldMachineUsage,
      'scripts/freecad_utils.py': buildMoldMachineFreecadUtils,
      'scripts/skill_build_front_nozzle_row.py': buildMoldMachineFrontNozzleRowScript,
      'scripts/skill_build_guide_post_set.py': buildMoldMachineGuidePostSetScript,
      'scripts/skill_build_mold_machine_assembly.py': buildMoldMachineAssemblyScript,
      'scripts/skill_build_mold_machine_stack.py': buildMoldMachineStackScript,
      'scripts/skill_build_side_fastener_rows.py': buildMoldMachineSideFastenerRowsScript,
      'scripts/skill_cut_top_plate_hole_grid.py': buildMoldMachineCutTopPlateHoleGridScript,
    },
  },
  {
    name: 'build-j26003',
    displayName: 'Build J26003',
    skillMd: buildJ26003Skill,
    files: {
      'agents/openai.yaml': buildJ26003Agent,
      'references/freecad_socket_server.FCMacro': buildJ26003SocketMacro,
      'references/J26003_PARAMETERIZED_SKILL_WORKFLOW.md': buildJ26003ParameterizedWorkflow,
      'references/NX_PRT_CURVE_EXPORT_FOR_SKILL_REBUILD.md': buildJ26003NxCurveExportGuide,
      'references/usage.md': buildJ26003Usage,
      'scripts/skill_build_j26003_approximation.py': buildJ26003ApproximationScript,
      'scripts/skill_freecad_import_step_reference.py': buildJ26003ImportStepReferenceScript,
      'scripts/skill_freecad_replay_operation.py': buildJ26003ReplayOperationScript,
    },
  },
]

export function getCadBundledSkill(name: string): BundledSkillPackage | undefined {
  return CAD_BUNDLED_SKILLS.find((skill) => skill.name === name)
}

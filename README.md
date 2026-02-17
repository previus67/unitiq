# Block Logic Package v3 — How to use with Claude Code

## Primary files
- overview.md — business overview + rules
- schemas/template_schema_v1.json — editable template schema
- libraries/block_templates_micro.json — micro-templates to prove feasibility
- examples/example_scenario_box_12_9x55_two_bays.json — scenario using 2 bays + mate wall + portal rules
- archetypes/archetypes_starter.json — archetypes referencing micro-templates
- libraries/wall_types.json — wall metadata (for reporting + later “overall footprint”)
- scoring/scoring_v1.json — scoring + hard fail rules

## Updated Claude prompt (copy/paste)

Implement a prototype interior block layout engine using the attached JSON specs.

Load:
- schemas/template_schema_v1.json
- libraries/block_templates_micro.json
- libraries/wall_types.json
- archetypes/archetypes_starter.json
- scoring/scoring_v1.json
- examples/example_scenario_box_12_9x55_two_bays.json

Core rules:
1) Blocks are clear interior rectangles (no wall thickness included in placement).
2) Unit is composed of bays (zones). For this scenario there are 2 bays separated by a mate wall.
3) Blocks must be placed entirely within a bay (no spanning) for base models.
4) Connectivity between bays is ONLY through explicit portal(s) cut into the mate wall.
   - preferred max portal width 8ft
   - absolute max portal width 15ft
   - max 1 portal per mate wall for prototype
5) Packout is an edge segment along the corridor/demising wall. Enforce wet-block proximity using plumbing ports:
   - bathroom + laundry must be within 8ft (prefer adjacency)
   - kitchen must be within 16ft
6) Bedrooms require an egress_candidate edge aligned to the scenario’s exterior_edges.
7) Validate circulation:
   - min clear path width >= 3'-0"
   - door zone keepouts must not collide with required circulation paths

Algorithm requirements:
A) Validate templates against schema; render each template to SVG (template preview).
B) For archetype ONEBR_STD_MICRO:
   - place required templates into bays without overlap
   - choose portal location on mate wall (if needed) to ensure connectivity
C) Build adjacency graph and generate wall segments from boundaries:
   - one wall per shared boundary segment
   - no interior wall on unit perimeter
   - mate wall exists by default; portal creates a gap
D) Score layouts using scoring/scoring_v1.json and output the top 3:
   - SVG drawing of bay rectangles, blocks, mate wall, portal, packout edge, doors
   - JSON layout export
   - score breakdown + constraint diagnostics

Start with deterministic placement to verify constraints, then expand to search.


# MoDEL Interior Block Logic (Block System) — Overview

## Problem we’re solving
Traditional unit design often becomes “leftover-space architecture”: rooms are shaped by whatever space remains inside a module. In modular manufacturing, this creates high variability, unstable MEP routing, more field questions, rework, and QC risk.

## Solution
Build an **interior block system** (a “typeset drawer” / LEGO kit-of-parts) where units are assembled from a curated set of **Unit Blocks**:
- Bathrooms, Kitchens, Laundry, Bedrooms, Living, Closets, Circulation
- Each block has a few approved sizes (economy / standard / luxury)

Critical design rule:
> **Rooms do not own walls. Boundaries do.**  
Blocks are defined by **clear interior footprint (finished face-to-finished face)**. Walls are generated later from adjacency boundaries, which prevents double-counting.

## New reality constraint: Bays + Mate Walls
A unit is not always one open Slot. For modular units, **bay count** is part of the platform:

- Studio = **1 bay**
- 1BR = **2 bays**
- 3BR = **3 bays**
- (Plus models are out of scope for now.)

Bays are separated by a **Mate Wall**. Connectivity between bays is only allowed through explicit **Portals** (openings) cut into the mate wall.

Portal rules (prototype defaults):
- Preferred max portal width: **8 ft**
- Absolute max without support column: **15 ft**
- Start with **max 1 portal per mate wall** to keep search manageable.

This means circulation between bays is constrained and must align with door locations.

## Why it works
- **Constrained flexibility:** fewer block variants → fewer permutations → higher reliability
- **Repeatability:** standardized room sizes stabilize framing + MEP + estimating
- **Programmability:** layout becomes a constraint/graph problem, not drafting
- **Factory-fit:** wet blocks cluster near packout, routing is predictable
- **Reduced dead space:** discrete blocks + circulation checks avoid unusable leftover areas
- **Mate-wall realism:** portals become explicit, measurable, buildable decisions

## Key definitions
### Bay Zone
A rectangular interior region where blocks can be placed. Blocks must fit entirely within a bay for base models.

### Mate Wall
A special boundary between bays. It exists by default and is not “free” to open—openings must be explicit portals.

### Portal
An opening segment on a mate wall that allows circulation between bays. Portals are constrained by width and count.

### Packout edge
Packout is represented as an **EDGE segment** along the hallway/demising wall (typically the corridor-facing bay).
Wet blocks must be adjacent to or within a max distance of this edge, measured from **block plumbing ports** (not centroid).

## Business rules (core)
1. **Blocks are clear interior footprints.** No wall thickness in block geometry.
2. **Generate walls from boundaries after placement.**
   - Shared boundary between two blocks → create exactly **one** interior wall segment.
   - Boundary on the unit perimeter → use the existing module/demising/exterior wall (do not add another interior wall).
3. **Bays + mate walls**
   - Place blocks inside bays only (no spanning for base models).
   - Between bays, mate wall exists by default.
   - Add portals to permit circulation:
     - prefer <= 8 ft, max <= 15 ft
     - max 1 portal per mate wall (prototype)
4. **Plumbing proximity to packout**
   - Blocks requiring plumbing (bath, kitchen, laundry) must satisfy:
     - `distance(plumbing_port, packout_edge) <= threshold`
   - Suggested defaults:
     - Bathroom, Laundry: max 8 ft (prefer adjacency)
     - Kitchen: max 16 ft
5. **Circulation**
   - Minimum clear path width: 3'-0"
   - Target: 3'-6"
   - Door swings must not reduce required path width below minimum.
6. **Egress**
   - Bedrooms require an egress edge candidate (window side). Door should not be on egress-preferred edge.

## What’s in this package
Files:
- `overview.md` (this document)
- `schemas/template_schema_v1.json` — canonical schema (editable templates)
- `libraries/wall_types.json` — wall types + thickness + finish loss per side
- `libraries/block_templates_micro.json` — micro-templates (bath/kitchen/laundry/bed/living)
- `libraries/block_catalog_reference.json` — reference size catalog (optional, broader list)
- `archetypes/archetypes_starter.json` — starter archetypes
- `scoring/scoring_v1.json` — scoring + hard fail rules
- `examples/example_scenario_box_12_9x55_two_bays.json` — UPDATED scenario with 2 bays + mate wall + portal rules

## How to use with Claude Code (recommended workflow)
### Step 1 — Implement schema loaders + validators
Give Claude:
- `schemas/template_schema_v1.json`
- `libraries/block_templates_micro.json`

Tell Claude to:
- Parse templates
- Validate door zones and ports are within edge lengths
- Provide a simple renderer (SVG) for each template (this becomes the seed of a future Block Editor)

### Step 2 — Implement bay placement + mate-wall portals
Give Claude:
- `examples/example_scenario_box_12_9x55_two_bays.json`
- `archetypes/archetypes_starter.json`

Tell Claude to:
- Place blocks within the specified bays (rectangles) with no overlap
- Treat mate wall as a boundary between bays
- Add at most one portal segment in the mate wall to permit bay-to-bay circulation
- Validate portal constraints (<=8 ft preferred, <=15 ft max)

### Step 3 — Implement packout + boundary wall generation
Add:
- `libraries/wall_types.json`

Tell Claude to:
- Enforce plumbing proximity using ports to packout edge
- Build adjacency graph and generate wall segments from boundaries:
  - one wall per shared boundary
  - none on unit perimeter
  - mate wall exists by default; portal creates a gap in mate wall

### Step 4 — Scoring + output
Add:
- `scoring/scoring_v1.json`

Tell Claude to:
- Hard-fail invalid layouts
- Score valid layouts (livability/efficiency/cost)
- Output top N layouts with diagnostics + SVG render

---

## Copy/paste prompt for Claude Code
See `README.md` for the consolidated prompt.

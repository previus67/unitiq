# Documentation Index - Block Logic v4

## Overview

This directory contains design documentation for the modular housing interior layout engine. The engine is being developed in parallel with a box/slot construction system, with integration planned for the future.

---

## Key Documents

### Architecture & Design

**`BAY_TO_SLOT_MAPPING.md`** - **START HERE**
- Complete architecture documentation explaining how the layout engine maps to physical construction
- Bay-based coordinate system vs. slot/box construction reality
- Integration points and data structures for future hookup
- Examples of different unit configurations
- Terminology reference

**`SPATIAL_LOGIC.md`**
- Design philosophy: circulation-first approach
- Modular unit circulation anatomy (entry, hallways, portal)
- Room placement rules by category (wet cluster, bedrooms, living)
- Space allocation algorithm (5-step process)
- Validation checklist and common pitfalls

**`ISSUES_TO_FIX.md`**
- Analysis of v3 problems (43% wasted space, no circulation, inaccessible rooms)
- Critical issues that v4 must address
- Data structures needed for proper implementation
- Phase-by-phase fix plan

### Implementation Guidance

**`CLAUDE_CODE_LAYOUT_GUIDANCE.md`**
- Critical principles: "ZONES, NOT BOXES"
- Templates are minimums, not absolutes
- Fixture-driven sizing approach
- Real-world measurements from Loop and Boardwalk projects
- Anti-patterns to avoid

**`REVISED_IMPLEMENTATION.md`** (if exists)
- Detailed implementation roadmap
- Phase-by-phase build instructions
- Code examples and patterns

---

## Quick Reference

### Physical Construction Terms

| Term | Definition | Location in Layout |
|------|------------|-------------------|
| **Box** | Modular unit 12.75'×50-70' | Not directly modeled |
| **Slot** | Living space portion of box | Mapped to one Bay |
| **Mate Wall** | Structural wall where boxes join | Boundary between bays (x=12.75') |
| **Packout Wall** | MEP interface wall | North edge of bays (y=0) |
| **Portal** | Opening through mate wall | Connects BAY_A to BAY_B |
| **Corridor** | Building hallway (5' wide) | Outside layout bounds |

### Layout Engine Terms

| Term | Definition | Maps To (Physical) |
|------|------------|--------------------|
| **Bay** | Abstract rectangular planning region | One Slot |
| **Zone** | Generic term for bay or room | Varies |
| **Block** | Placed room (kitchen, bedroom, etc.) | Interior spaces |
| **Circulation Path** | Traffic area (hallway, entry) | Internal flow |
| **Entry Vestibule** | Landing inside unit door | Entry from corridor |

---

## Code Documentation

### Inline Comments

The main implementation file `blocks_engine_v4.py` contains extensive inline documentation:

**Module header** (lines 1-60)
- Bay-to-slot mapping architecture notes
- Coordinate system explanation
- Physical construction context
- Integration points

**Key methods with detailed comments:**
- `place_blocks_circulation_first()` - Main orchestration (phases, bay/slot mapping)
- `allocate_all_circulation()` - Circulation strategy (packout wall, mate wall)
- `place_wet_blocks_flexible()` - Wet cluster logic (plumbing, MEP interface)
- `allocate_entry_vestibule()` - Entry door (corridor connection)
- `place_portal()` - Mate wall opening (box join point)

**Dataclasses:**
- `Portal` - Comprehensive explanation of mate wall portals

### Comments Focus Areas

1. **Packout Wall** - MEP interface, plumbing constraints, north edge (y=0)
2. **Mate Wall** - Box join point, structural constraints, portal placement
3. **Entry Door** - Connection from building corridor into unit
4. **Circulation-First** - Why allocate traffic areas before placing rooms
5. **Parametric Sizing** - Templates define minimums, actual sizes adapt

---

## Integration Roadmap

### Current State (Independent Systems)

```
┌─────────────────────┐         ┌─────────────────────┐
│  BOX/SLOT SYSTEM    │         │  LAYOUT ENGINE      │
│  (Parallel Dev)     │         │  (This Code)        │
│                     │         │                     │
│  - Box geometry     │         │  - Bay coordinates  │
│  - Slot assignment  │         │  - Room placement   │
│  - Window locations │         │  - Circulation      │
│  - Entry position   │         │  - MEP optimization │
└─────────────────────┘         └─────────────────────┘
```

### Future Integration

```
┌─────────────────────┐
│  BOX/SLOT SYSTEM    │
│                     │
│  Provides:          │
│  - Slot IDs         │───────┐
│  - Dimensions       │       │
│  - Windows          │       ↓
│  - Entry location   │   ┌─────────────────────┐
└─────────────────────┘   │  LAYOUT ENGINE      │
                          │                     │
                          │  Generates:         │
                          │  - Room layout      │
                          │  - MEP requirements │
                          │  - Portal specs     │
                          │  - Window needs     │
                          └─────────────────────┘
```

**Integration Data Flow:**
- Input: Slot assignments → Layout engine
- Output: MEP requirements, portal specs → Box system
- Validation: Both systems verify feasibility

See `BAY_TO_SLOT_MAPPING.md` section "Integration Points (Future)" for detailed data structures.

---

## Usage Examples

### 1BR Unit (Current Implementation)

**Physical construction:**
- 2 adjacent slots required
- Box 1 SLOT A-1 + Box 2 SLOT A-2
- Mate wall where boxes join
- Portal through mate wall

**Layout engine:**
- BAY_A (12.75×25) = Kitchen + Living
- BAY_B (12.75×25) = Bedroom + Bathroom + Laundry
- Portal at x=12.75 connecting bays
- Entry on north edge (packout wall) into BAY_B

**Key constraints:**
- Wet blocks (kitchen, bathroom, laundry) near y=0 (packout)
- Bedroom needs egress to exterior (south or east wall)
- 3' minimum circulation width throughout
- 8' preferred portal width (max 15', min 3')

---

## Design Principles Summary

1. **Circulation First** - Allocate movement paths before placing rooms
2. **Wet Blocks Drive Layout** - Plumbing proximity to packout wall is primary constraint
3. **Templates = Minimums** - Actual rooms expand parametrically to fill space
4. **Orientation Agnostic** - Use logical relationships, not hardcoded directions
5. **Fixture-Driven Sizing** - Calculate room sizes from fixtures + clearances
6. **Multi-Level Validation** - Layout, construction, and code compliance

---

## Getting Started

**If you're new to this codebase:**

1. Read `BAY_TO_SLOT_MAPPING.md` for architecture overview
2. Read `SPATIAL_LOGIC.md` for design strategy
3. Review inline comments in `blocks_engine_v4.py`
4. Run the code: `python blocks_engine_v4.py`
5. View outputs: `layout_v4.json` and `layout_v4.svg`

**If you're integrating the box/slot system:**

1. Start with `BAY_TO_SLOT_MAPPING.md` section "Integration Points"
2. Review proposed data structures for slot assignments
3. Identify which system provides which constraints
4. Plan validation strategy (both systems must verify feasibility)

**If you're extending to new archetypes:**

1. Study `SPATIAL_LOGIC.md` section "Design Patterns for Common Archetypes"
2. Review `CLAUDE_CODE_LAYOUT_GUIDANCE.md` for sizing guidelines
3. Add archetype definition to `archetypes_starter.json`
4. Test with different bay configurations

---

## Files in This Directory

```
docs/
├── README_DOCS.md                    ← This file
├── BAY_TO_SLOT_MAPPING.md           ← Architecture (START HERE)
├── SPATIAL_LOGIC.md                 ← Design strategy
├── ISSUES_TO_FIX.md                 ← v3 problem analysis
├── CLAUDE_CODE_LAYOUT_GUIDANCE.md   ← Implementation principles
└── REVISED_IMPLEMENTATION.md        ← Phase-by-phase build plan (if exists)
```

---

## Related Files

### Configuration Data
- `examples/example_scenario_box_12_9x55_two_bays.json` - Current test scenario (1BR)
- `archetypes/archetypes_starter.json` - Unit type definitions
- `libraries/block_templates_micro.json` - Room templates (minimums)
- `rules/mate_wall_rules.json` - Portal constraints

### Code
- `blocks_engine_v4.py` - Main implementation (extensively commented)

### Outputs
- `layout_v4.json` - Generated layout data
- `layout_v4.svg` - Visual rendering

---

## Questions?

**Architecture questions** → `BAY_TO_SLOT_MAPPING.md`
**Design strategy** → `SPATIAL_LOGIC.md`
**Implementation details** → Inline comments in `blocks_engine_v4.py`
**v3 vs v4 changes** → `ISSUES_TO_FIX.md`
**Sizing guidelines** → `CLAUDE_CODE_LAYOUT_GUIDANCE.md`

---

*Last updated: 2026-02-17*
*Version: v4 (circulation-first implementation)*

# CURSOR PROMPT - Block Logic v4 Implementation

## Project Context

You are implementing an interior block layout engine for modular housing units. The engine validates room templates, generates buildable layouts with proper circulation, and scores them on livability, efficiency, and cost.

**Current State**: v3 has working template validation and constraint checking, but generates unbuildable layouts (no circulation, can't access rooms, 43% wasted space).

**Your Goal**: Implement v4 with circulation-first design to create actually buildable layouts.

---

## What You Have

### Working Components (Don't rebuild these)
- ✅ Template schema and validation
- ✅ Block templates (bathroom, kitchen, laundry, bedrooms, living)
- ✅ Constraint checking framework (packout distance, egress, collisions)
- ✅ Scoring system structure (livability, efficiency, cost)
- ✅ SVG rendering framework

### What's Broken (Your focus)
- ❌ No entry vestibule allocation
- ❌ No hallway/circulation paths
- ❌ No portal between bays
- ❌ Fixed template sizes (not parametric)
- ❌ Can't reach bedroom (or most rooms)
- ❌ 43% wasted space

---

## Implementation Roadmap

Build in this exact order. Each phase is testable before moving to the next.

### PHASE 1: Circulation Allocation (Do this first) 🎯
**Goal**: Allocate all circulation space BEFORE placing any rooms.

**What to implement**:
1. `allocate_entry_vestibule()` - 3'×3' space inside entry door
2. `allocate_bay_a_hallway()` - 3' wide hallway from entry through BAY_A
3. `place_portal()` - 8' wide opening in mate wall between bays
4. `allocate_bay_b_hallway()` - 3' wide hallway from portal to bedroom

**Test**: Render just circulation paths. Verify:
- Entry vestibule ≥ 3' × 3'
- All hallways ≥ 3' wide
- Portal placed in mate wall
- No overlaps with bay boundaries

**See**: `docs/SPATIAL_LOGIC.md` for circulation design patterns
**See**: `docs/REVISED_IMPLEMENTATION.md` Phase 1 for code examples

---

### PHASE 2: Wet Cluster Placement
**Goal**: Place bathroom and laundry near packout, accessible from hallway.

**What to implement**:
1. `place_bathroom()` - With rotation logic to orient plumbing port toward packout
2. `place_laundry()` - Adjacent to bathroom, door to hallway
3. Validate plumbing distances ≤8' from packout

**Test**: Render wet cluster + circulation. Verify:
- Both rooms placed
- Doors accessible from hallway
- Plumbing ports ≤8' from packout
- No overlaps with circulation

---

### PHASE 3: Kitchen Placement
**Goal**: Place kitchen, ≤16' from packout, connected to living.

**What to implement**:
1. `place_kitchen()` - In remaining BAY_A space
2. May be open to living (no door required)

**Test**: Verify kitchen plumbing ≤16' from packout, accessible from circulation.

---

### PHASE 4: Bedroom Placement (Parametric)
**Goal**: Place bedroom in BAY_B with egress, fill available width.

**What to implement**:
1. `place_bedroom()` - Align egress edge to exterior
2. **Parametric width**: Expand to fill `bay.w - hallway.w` (not fixed 12')
3. Door accessible from BAY_B hallway

**Test**: Verify bedroom width = 12.75' - 3.0' = 9.75' (fills available space)

---

### PHASE 5: Living Space Fill
**Goal**: Living expands to consume ALL remaining space in BAY_A.

**What to implement**:
1. `calculate_remaining_space()` - Subtract placed blocks and circulation from BAY_A
2. `expand_living()` - Living fills the remaining polygon

**Test**: Verify unused space <15% (target <10%)

---

### PHASE 6: Circulation Validation
**Goal**: Prove you can walk from entry to every room.

**What to implement**:
1. `build_circulation_graph()` - Graph of entry → hallways → portal → rooms
2. `validate_circulation()` - Check all required rooms reachable from entry
3. Path width validation (all ≥3')

**Test**: Verify all rooms reachable, all paths ≥3' wide

---

### PHASE 7: Enhanced Visualization
**Goal**: Show circulation flows in SVG.

**What to add to SVG**:
1. Hallway paths (dashed blue outlines)
2. Portal (opening in mate wall)
3. Door swings (arcs showing clearance)
4. Flow arrows (entry → through unit)
5. Entry door marked clearly

---

### PHASE 8: Scoring Update
**Goal**: Score the buildable layout.

**What to update**:
1. Efficiency score accounts for circulation as necessary space (not "wasted")
2. Unused space metric: `(total - rooms - circulation) / total`

---

## Key Design Principles

### 1. Circulation-First
```python
# WRONG (v3 approach):
place_bathroom()
place_kitchen()
place_bedroom()
# Hope they connect somehow

# RIGHT (v4 approach):
allocate_entry_vestibule()
allocate_hallways()
place_portal()
# Now place rooms adjacent to circulation
place_bathroom(accessible_from=hallway)
place_bedroom(accessible_from=hallway)
```

### 2. Parametric Sizing
```python
# WRONG:
bedroom_w = template['clear_footprint_ft']['w']  # Always 12.0

# RIGHT:
min_w = template['clear_footprint_ft']['w']  # 12.0 minimum
available_w = bay.w - hallway.w  # 12.75 - 3.0 = 9.75
bedroom_w = max(min_w, available_w)  # Use available space
```

### 3. Room Access
```python
# Every room must have a door accessible from circulation
def door_accessible_from_hallway(block: PlacedBlock, hallway: Rect) -> bool:
    door_zone = block.door_zones[0]
    door_edge = get_door_edge(block, door_zone)
    
    # Check if door edge is adjacent to or facing hallway
    return edge_adjacent_to(door_edge, hallway)
```

---

## File Structure

```
Block_Logic_v4/
├── blocks_engine_v4.py          ← Your main implementation file
├── docs/
│   ├── ISSUES_TO_FIX.md        ← What was broken in v3
│   ├── SPATIAL_LOGIC.md        ← Circulation design patterns
│   └── REVISED_IMPLEMENTATION.md ← Phase-by-phase code examples
├── schemas/, libraries/, archetypes/, etc.  ← Keep all JSON files as-is
```

---

## Testing Approach

After each phase:
1. Run the engine
2. Generate SVG
3. Visually inspect:
   - Can you walk from entry to every room?
   - Are hallways ≥3' wide?
   - Is space well-utilized?
4. Check constraint validation results
5. Only move to next phase when current phase works

---

## Common Pitfalls to Avoid

### ❌ Placing rooms before circulation
You'll block natural flow paths. Always allocate hallways first.

### ❌ Using fixed template dimensions
Templates define minimums, actual placement should expand parametrically.

### ❌ Forgetting door orientation
Doors must face circulation paths, not walls.

### ❌ Portal as afterthought
Portal is part of circulation allocation (Phase 1), not an optional feature.

---

## Success Criteria

Your layout is buildable when:

✅ **Entry**: Has 3'×3' vestibule inside entry door
✅ **Circulation**: All hallways ≥3' wide, portal connects bays
✅ **Access**: Every room reachable from entry via hallways
✅ **Egress**: Bedroom aligned to exterior edge
✅ **Plumbing**: All wet rooms within distance limits from packout
✅ **Efficiency**: Unused space <15%
✅ **Validation**: Circulation graph shows all paths exist

---

## What to Focus On

**High Priority** (Must have for buildable layout):
1. Circulation allocation (Phase 1)
2. Room placement with hallway access (Phases 2-4)
3. Space-filling for living (Phase 5)

**Medium Priority** (Important for quality):
4. Circulation validation (Phase 6)
5. Parametric bedroom sizing (Phase 4)

**Lower Priority** (Nice to have):
6. Enhanced visualization (Phase 7)
7. Scoring refinement (Phase 8)

---

## Questions to Ask Yourself

As you implement each phase:

1. **Can I walk from the entry door to this room?**
2. **Is this hallway wide enough (≥3')?**
3. **Does this door open into the room or block circulation?**
4. **Is this plumbing port close enough to the packout edge?**
5. **Am I wasting space with fixed template sizes?**

---

## Resources

- **Spatial Logic**: `docs/SPATIAL_LOGIC.md` - How circulation works
- **Code Examples**: `docs/REVISED_IMPLEMENTATION.md` - Function signatures and logic
- **Issues Reference**: `docs/ISSUES_TO_FIX.md` - What was wrong in v3

---

## Starting Point

Open `blocks_engine_v4.py` and look for `# TODO` comments. They mark exactly where to implement each phase.

Start with Phase 1 (circulation allocation) and work your way down. Test after each phase.

Good luck! 🚀

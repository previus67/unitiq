# Spatial Logic - Modular Unit Interior Design Strategy

## Design Philosophy: Circulation-First

**Core Principle**: You can't place rooms until you know how people move through the space.

**Wrong Approach** (v3):
1. Place bathroom → place laundry → place kitchen → place bedroom → place living
2. Hope they connect somehow

**Right Approach** (v4):
1. Allocate circulation paths (entry, hallways, portal)
2. Place rooms adjacent to circulation
3. Expand parametric rooms into remaining space
4. Validate all required connections exist

---

## Modular Unit Circulation Anatomy

### Two-Bay Unit (like ONEBR_STD_MICRO)

```
CORRIDOR (Outside Unit)
    |
    | [Entry Door 3' wide]
    ↓
┌─────────────────────────────────┐
│ BAY_A (12.75' × 25')            │  MATE WALL  │ BAY_B (12.75' × 25')
│                                 │             │
│  Entry Landing (3'×3')          │             │
│        ↓                        │             │
│  Hallway Spine (3' wide) ───────┼─[Portal]────┼──→ Hallway (3' wide)
│        │                        │     8'      │         │
│   ┌────┼────┐                   │             │         │
│   │    │    │                   │             │         ↓
│  Bath  │   Kitchen              │             │     Bedroom
│  Laun  │   Living               │             │   (egress to exterior)
│        │   (fills remaining)    │             │
└─────────────────────────────────┘             └──────────────────────┘
```

---

## Circulation Hierarchy

### Level 1: Entry Vestibule
- **Location**: Inside entry door from corridor
- **Size**: Minimum 3' × 3' (allows door swing + turn)
- **Function**: Transition from corridor into unit
- **Connects to**: Main hallway in BAY_A

### Level 2: Primary Hallway (BAY_A)
- **Location**: Runs perpendicular from entry, along one edge
- **Width**: 3' minimum, 3.5' ideal
- **Function**: Access to all BAY_A rooms + portal
- **Serves**: 
  - Bathroom door
  - Laundry door
  - Kitchen (may be open connection)
  - Living (open connection)
  - Portal to BAY_B

### Level 3: Portal
- **Location**: Opening in mate wall between bays
- **Width**: 8' preferred (open feel), 15' max, 3' minimum
- **Function**: Visual and physical connection between bays
- **Design consideration**: Wider = more open plan, narrower = more wall for structure/privacy

### Level 4: Secondary Hallway (BAY_B)
- **Location**: From portal to bedroom(s)
- **Width**: 3' minimum
- **Function**: Access to bedrooms
- **May include**: Closet access, additional bedroom doors (2BR/3BR)

---

## Room Placement Rules by Category

### Wet Cluster (Bathroom + Laundry)
**Priority**: Packout proximity (plumbing cost)

**Placement Strategy**:
1. Identify packout edge (usually corridor-side demising wall)
2. Place bathroom first, plumbing port ≤8' from packout
3. Place laundry adjacent to bathroom (share wet wall if possible)
4. Both must be accessible from hallway (door on hallway-facing edge)

**Orientation**:
- Wet wall (plumbing port edge) faces packout
- Door edge faces hallway
- May require rotation to achieve this

### Kitchen
**Priority**: Plumbing proximity (≤16' from packout), connection to living

**Placement Strategy**:
1. Place along hallway or open to living space
2. Wet wall toward packout direction
3. May be open-plan (no door) to living area
4. Work triangle consideration: sink, fridge, range

**Parametric Expansion**:
- Kitchen can expand in length to fill space
- Width usually fixed by cabinets/appliances

### Living Space
**Priority**: Fill remaining space, connection to kitchen/entry

**Placement Strategy**:
1. Place LAST (after all fixed-size rooms)
2. Occupies all remaining space in BAY_A
3. May be irregular polygon (L-shaped, etc.)
4. Open connections to kitchen and entry hallway

**Parametric Expansion**:
- Fully flexible - expands to consume unused area
- Template provides minimum size only

### Bedrooms
**Priority**: Egress window requirement, privacy from entry

**Placement Strategy**:
1. Must align one edge to exterior wall (egress)
2. Access from hallway (door swing into bedroom)
3. Place in BAY_B for separation from living/kitchen noise
4. Primary bedroom typically larger, may include en-suite (future)

**Parametric Expansion**:
- Width should consume full bay width (12.75')
- Length can vary based on available space

---

## Dimensional Constraints

### Minimum Circulation Widths
- **Hallway**: 3'-0" clear (code minimum)
- **Ideal hallway**: 3'-6" (more comfortable)
- **Entry vestibule**: 3' × 3' minimum
- **Portal**: 3' minimum, 8' preferred, 15' absolute max

### Door Clearances
- **Swing zone**: 2'-9" radius from hinge (for 32" door)
- **Landing**: 3' × 3' minimum on pull side (if enclosed room)
- **Corridor code**: 36" min in front of door

### Room Minimums (from templates)
- Bathroom: 5' × 8' (40 sf)
- Laundry: 3' × 3.5' (10.5 sf)
- Kitchen: 10' × 10' (100 sf, can be smaller if efficient)
- Primary bedroom: 12' × 14' (168 sf)
- Living: 12' × 15' (180 sf minimum)

---

## Space Allocation Algorithm

### Step 1: Reserve Circulation (Non-Negotiable)
```python
# Entry vestibule
entry_vestibule = Rect(x_start, y_start, 3.0, 3.0)

# BAY_A hallway (3' wide, runs length of accessible rooms)
bay_a_hallway = Rect(x, y, 3.0, hallway_length)

# Portal (8' wide preferred)
portal = Rect(mate_wall_x - 4.0, portal_y, 8.0, 0.0)  # thickness = 0, it's an opening

# BAY_B hallway (3' wide, from portal to bedroom)
bay_b_hallway = Rect(x, y, 3.0, hallway_length)
```

### Step 2: Place Fixed Wet Cluster
```python
# Bathroom: fixed size, plumbing port to packout
bathroom_rect = place_near_packout(template, packout_edge)

# Laundry: fixed size, adjacent to bathroom
laundry_rect = place_adjacent(template, bathroom_rect, shared_wet_wall=True)
```

### Step 3: Place Kitchen
```python
# Kitchen: semi-flexible, maintains work zone but can expand
kitchen_rect = place_along_hallway_or_living(template, available_space)
```

### Step 4: Place Bedroom(s)
```python
# Bedroom: parametric width (fill bay), length may vary
bedroom_rect = place_with_egress(template, bay_b_bounds, exterior_edge)
# Expand width to fill bay
bedroom_rect.w = bay_b_bounds.w - hallway_width
```

### Step 5: Fill with Living
```python
# Living: completely parametric, fills all remaining BAY_A space
remaining_space = calculate_remaining_polygon(bay_a_bounds, placed_blocks)
living_rect = expand_to_fill(living_template, remaining_space)
```

---

## Validation Checklist

### Circulation Validation
- [ ] Entry vestibule >= 3' × 3'
- [ ] All hallways >= 3' wide
- [ ] Portal width: 3' ≤ w ≤ 15'
- [ ] Can walk from entry to every room
- [ ] Can walk from entry through portal to BAY_B

### Room Access Validation
- [ ] Every enclosed room has a door
- [ ] Every door is accessible from circulation path
- [ ] Door swing doesn't block circulation path
- [ ] Door has required landing space

### Constraint Validation
- [ ] Plumbing ports: bathroom ≤8', laundry ≤8', kitchen ≤16' from packout
- [ ] Bedrooms have egress edge aligned to exterior
- [ ] No block collisions
- [ ] All blocks contained in bays

### Space Utilization
- [ ] Unused space <15% (target <10%)
- [ ] Living space fills remaining area
- [ ] Parametric rooms expanded to available bounds

---

## Common Pitfalls

### ❌ Placing Rooms Before Circulation
**Problem**: Rooms block natural circulation paths
**Solution**: Always allocate hallways first

### ❌ Using Fixed Template Sizes
**Problem**: Leaves awkward gaps, wastes space
**Solution**: Templates define minimums, actual placement expands parametrically

### ❌ Forgetting Entry Vestibule
**Problem**: Door opens directly into hallway with no landing
**Solution**: Always reserve 3'×3' inside entry door

### ❌ Portal as Afterthought
**Problem**: Bedrooms become inaccessible
**Solution**: Portal is part of circulation allocation (Step 1)

### ❌ Door Swings Blocking Paths
**Problem**: Can't walk down hallway when door is open
**Solution**: Orient doors to swing into rooms, not into circulation

---

## Design Patterns for Common Archetypes

### Studio (1 Bay)
```
Entry → Hallway → [Bathroom, Laundry, Kitchen doors]
                → Living (fills remaining)
```

### 1BR (2 Bays)
```
Entry → BAY_A Hallway → [Bath, Laundry, Kitchen]
                      → Portal → BAY_B Hallway → Bedroom
```

### 2BR (2 Bays or 3 Bays)
```
Option 1 (2 bays):
Entry → BAY_A Hallway → [Bath, Laundry, Kitchen]
                      → Portal → BAY_B Hallway → [Primary BR, Secondary BR]

Option 2 (3 bays):
BAY_A: Living + Kitchen
BAY_B: Primary BR + Bath
BAY_C: Secondary BR + Laundry
```

---

## Next Steps

With this spatial logic understood, see `REVISED_IMPLEMENTATION.md` for how to code it.

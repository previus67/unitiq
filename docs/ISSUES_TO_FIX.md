# Issues to Fix - Block Logic v3 Analysis

## Critical Problems with v3 Deterministic Layout

### 1. Missing Entry Door ❌

**Issue**: Scenario defines entry door on BAY_A East edge (corridor side), but layout never:
- Places an entry vestibule/landing
- Validates door clearance
- Shows entry in visualization

**Data Available**:
```json
"entry": {
  "zone_id": "BAY_A",
  "edge": "E",
  "door_zone": {
    "start_ft": 2.0,
    "end_ft": 5.0
  },
  "door_clear_width_in": 36
}
```

**What's Needed**:
- Entry landing/vestibule space (min 3'×3' inside unit)
- Door swing clearance
- Connection to circulation spine

---

### 2. No Mate Wall Portal ❌

**Issue**: BAY_A and BAY_B are separated by mate wall, but there's no opening to pass between them.

**Current State**: Bedroom in BAY_B is completely inaccessible.

**Rules Available** (mate_wall_rules.json):
- Preferred max width: 8 ft
- Absolute max width: 15 ft
- Max 1 portal per mate wall

**What's Needed**:
- Portal placement algorithm
- Portal must connect required circulation paths
- Portal width optimization (wider = more open, narrower = more wall for structure)

---

### 3. Fixed Template Sizing (Not Parametric) ❌

**Issue**: Templates have fixed dimensions that don't adapt to bay size.

**Example**:
- Bay width: 12.75' (12' 9")
- Bedroom template: 12' × 14'
- Result: 9" gap wasted

**Current Approach**:
```python
bed_w, bed_l = bedroom['clear_footprint_ft']['w'], bedroom['clear_footprint_ft']['l']
# Uses 12.0 × 14.0 exactly
```

**What's Needed**:
- Bedroom should expand to 12.75' × 14' (consume full width)
- Living should expand to fill remaining space in BAY_A
- Templates define **minimum** sizes, actual placement optimizes space usage

---

### 4. Living Space Doesn't Fill Available Area ❌

**Issue**: Living room placed at 12' × 3.5', but should fill all remaining space in BAY_A.

**Current State**:
- Total BAY_A area: 12.75' × 25' = 318.75 sf
- Placed blocks: 123 sf
- **Unused: 195.75 sf (61% wasted in BAY_A alone)**

**What Should Happen**:
Living space should be L-shaped or irregular polygon filling:
- Space below bathroom/laundry
- Space left of kitchen
- Everything not occupied by wet cluster

---

### 5. No Circulation/Hallway Space ❌

**Issue**: No dedicated circulation paths to access rooms.

**Missing Elements**:
- Entry vestibule (from corridor door)
- Hallway in BAY_A (to bathroom, laundry, kitchen doors)
- Hallway in BAY_B (from portal to bedroom door)
- Portal transition space

**What's Needed**:
- Circulation spine strategy:
  - Entry → hallway → portal → hallway → bedroom
  - Entry → hallway → bathroom/laundry/kitchen
- Minimum 3' clear width throughout
- Door swing clearances don't block circulation

---

### 6. No Flow Visualization or Path Validation ❌

**Issue**: Can't verify you can actually walk through the unit.

**What's Missing**:
- Circulation graph showing connections
- Path width validation (min 3')
- Door swing conflict detection
- Visual flow arrows in SVG

**Required Paths**:
1. Entry door → Portal (to access BAY_B)
2. Entry door → Bathroom door
3. Entry door → Laundry door
4. Entry door → Kitchen (open connection)
5. Entry door → Living (open connection)
6. Portal → Bedroom door

**Validation Needed**:
- All paths >= 3' clear width
- No door swings blocking required paths
- All required rooms reachable from entry

---

## Summary: Why v3 Layout is Unbuildable

1. **Can't enter unit** - no entry vestibule
2. **Can't reach bedroom** - no portal, no hallway in BAY_B
3. **Can't access wet rooms** - no hallway space, doors would open into walls
4. **61% space waste** - fixed templates don't fill available area
5. **No circulation validation** - might meet constraints but be impossible to walk through

---

## What v4 Must Fix

### Phase 1: Circulation-First Strategy
1. Allocate entry vestibule (3'×3' min)
2. Allocate hallway spine in BAY_A (3' wide)
3. Place portal in mate wall (8' wide preferred)
4. Allocate hallway in BAY_B (3' wide to bedroom)

### Phase 2: Room Placement
5. Place wet cluster (bath, laundry) near packout, adjacent to hallway
6. Place kitchen adjacent to hallway or open to living
7. Place bedroom in BAY_B, accessible from hallway, egress edge to exterior

### Phase 3: Space-Filling
8. Expand parametric rooms to consume remaining space:
   - Bedroom fills BAY_B width (12.75')
   - Living fills remaining BAY_A area
   - Kitchen expands if space available

### Phase 4: Validation
9. Generate circulation graph
10. Validate all required paths exist and meet 3' minimum
11. Check door swings don't block circulation
12. Render flow arrows in visualization

---

## Data Structures Needed

### Circulation Path
```python
@dataclass
class CirculationPath:
    path_id: str
    from_zone: str  # "entry", "bay_a_hall", "portal", "bay_b_hall"
    to_zone: str
    width_ft: float
    rect: Rect  # Corridor rectangle
    connects: List[str]  # Block IDs this path provides access to
```

### Portal
```python
@dataclass
class Portal:
    portal_id: str
    mate_wall_id: str
    position_ft: float  # Along mate wall
    width_ft: float
    connects: Tuple[str, str]  # (bay_id_1, bay_id_2)
```

### Room Placement with Flexibility
```python
@dataclass
class PlacedBlock:
    # ... existing fields ...
    min_size: Tuple[float, float]  # From template
    actual_size: Tuple[float, float]  # After parametric expansion
    is_parametric: bool  # Can this expand to fill space?
```

---

## Next Steps

See `SPATIAL_LOGIC.md` for the design strategy.
See `REVISED_IMPLEMENTATION.md` for the phase-by-phase build plan.

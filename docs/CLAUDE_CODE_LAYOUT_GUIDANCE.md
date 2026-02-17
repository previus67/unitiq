# KEY INSIGHTS: Dynamic Modular Unit Layout (from Loop & Boardwalk Examples)

## Core Principle: ZONES, NOT BOXES

**Wrong approach:** "Place a 5'×8' bathroom at coordinates (x, y)"

**Right approach:** "Allocate a wet zone along the packout edge, sized to fit bathroom fixtures with code-required clearances"

---

## 1. CIRCULATION HIERARCHY (Build in This Order)

### A. Entry Zone
```
Entry door location (from scenario) 
  → 3'×3' minimum vestibule INSIDE unit
  → Opens to primary hallway
  
Example from Loop ST: Entry at corridor edge → vestibule → turns into hallway
```

### B. Primary Hallway (Main Spine)
```
Width: 3'-0" minimum, 3'-3" to 3'-6" ideal
Length: Extends from entry toward:
  - Wet cluster (bath/laundry)
  - Kitchen access
  - Portal to bedroom zone (if 1BR/2BR)
  
Pattern: Hallway runs ALONG one edge, not down the center
Example: Boardwalk 1BS shows hallway along left edge serving all rooms
```

### C. Secondary Circulation (for 1BR+)
```
Portal between bays:
  - Width: 4' to 8' (wider = more open feel)
  - Connects primary hallway to bedroom zone
  
Bedroom zone hallway:
  - 3' wide minimum
  - Provides access to bedroom door(s)
  - May be very short (just door clearance) if only 1 bedroom
```

---

## 2. WET CLUSTER STRATEGY

### Packout Wall Principle
```
ALL plumbing fixtures must be within max distance from packout edge:
  - Bathroom: ≤8' 
  - Laundry: ≤8'
  - Kitchen: ≤16'

The "packout edge" is the demising wall where plumbing chase runs vertically.
```

### Wet Wall Stacking
```
Ideal layout (from Boardwalk 1BSP_A):

[PACKOUT EDGE]
    |
    |-- Bathroom (wet wall on packout side)
    |-- Laundry/Utility (wet wall shared with bathroom)
    |-- Kitchen (wet wall within 16' of packout)
    
All plumbing ports on SAME wall = single vertical chase = cost savings
```

### Bathroom Sizing Logic
```
NOT "5' × 8' box" but rather:

Required fixtures:
  - Toilet: 30" wide × 21" front clearance
  - Vanity: 24-36" wide
  - Tub/shower: 60"×30" or 36"×36" shower

Calculate minimum rectangle that contains these + code clearances
Result: Typically 5'-0" to 6'-5" wide × 7'-6" to 8'-0" deep

Key: Bathroom width is FLEXIBLE based on bay width
Example: Boardwalk 1BSP_A bathroom is wider (6'-0"+) because unit is wider
```

---

## 3. PARAMETRIC ROOM SIZING

### Studio Units
```
Wet cluster (fixed size):
  - Bathroom: ~40 sf
  - Kitchenette: ~50-80 sf (linear along wall)
  
Living/Sleeping (FILLS REMAINDER):
  - Minimum: 150 sf
  - Actual: Whatever space is left after wet cluster + circulation
  
Loop ST example: 
  - Total ~300 sf unit
  - Wet cluster + circulation = ~120 sf
  - Living area gets remaining ~180 sf (irregular shape is OK)
```

### 1BR Units
```
Wet cluster (fixed size):
  - Bathroom: ~40 sf
  - Laundry: ~12 sf (stacked W/D)
  - Kitchen: ~100 sf

Bedroom (PARAMETRIC):
  - Template minimum: 12' × 14' = 168 sf
  - Actual: Expands to fill bay width
  - Example: If bay is 12.75' wide and hallway is 3', bedroom gets 9.75' width
  - Length: Template length OR available length, whichever fits
  
Living (FILLS REMAINDER):
  - Gets ALL leftover space in main bay
  - May be irregular (L-shaped, etc.)
  - Minimum from template: 180 sf
  - Actual: Often 200-250 sf
```

### 2BR Units
```
Bedroom sizing:
  - Primary: 12' × 14' minimum → expands parametrically
  - Secondary: 10' × 12' minimum → expands parametrically
  - Both get exterior wall for egress windows
  
Space allocation priority:
  1. Wet cluster (fixed)
  2. Circulation (fixed)
  3. Bedrooms (parametric, must meet minimums)
  4. Living/kitchen (fills remainder)
```

---

## 4. DOOR PLACEMENT RULES

### Door-to-Hallway Relationship
```
Every enclosed room needs:
  - Door opening TO hallway
  - Door swing INTO room (not into hallway)
  - 32" clear width minimum (36" for ADA)
  - Landing space on pull side (if applicable)

Boardwalk pattern: Doors placed offset from corners
  - NOT at 0' or at room width
  - Typically 2'-0" to 3'-0" from one edge
  - Allows furniture placement inside room
```

### Door Swing Clearances
```
From ADA examples:
  - Swing radius: ~2.75' from hinge
  - Must not block:
    * Hallway circulation path
    * Access to other doors
    * Required clearances (toilet, etc.)
```

---

## 5. DIMENSION FLEXIBILITY RULES

### What Stays Fixed
```
- Hallway width: 3'-0" minimum (code)
- Door clear width: 32" minimum (36" ADA)
- Fixture clearances: Per code (toilet, shower, etc.)
- Wet cluster plumbing port locations: Near packout
```

### What Flexes
```
- Room widths: Template gives minimum, actual fills available space
- Room lengths: Template gives minimum, actual may be longer/shorter
- Living area shape: Can be rectangular, L-shaped, irregular
- Kitchen configuration: Linear vs L-shaped based on space
```

### Calculation Pattern
```python
# Example: Bedroom width calculation
bay_width = 12.75  # From scenario
hallway_width = 3.0  # Circulation allocation

available_width = bay_width - hallway_width  # 9.75'
template_min_width = 12.0  # From template

# Bedroom uses available width (even if less than template)
# because template is IDEAL, not REQUIRED
bedroom_width = available_width  # 9.75'

# OR for premium units, expand bedroom:
bedroom_width = bay_width - hallway_width  # Fill available space
```

---

## 6. SPACE-FILLING ALGORITHM

### The "Remaining Space" Problem
```
After placing:
  1. Circulation (hallways, entry, portal)
  2. Wet cluster (bathroom, laundry, kitchen)
  3. Bedroom(s) (if applicable)

Living space must fill ALL remaining area in main bay.

Algorithm:
  1. Get bay bounding box
  2. Subtract all placed block rectangles
  3. Subtract all circulation rectangles
  4. Remaining polygon = living space
  5. If irregular, use bounding box as approximation
  6. Check: remaining area ≥ template minimum
```

### Example from Loop ST
```
Bay: 12.75' × 25' = 318.75 sf

Placed:
  - Entry vestibule: 3×3 = 9 sf
  - Hallway: 3×8 = 24 sf
  - Bathroom: 5×8 = 40 sf
  - Kitchenette: 4×11 = 44 sf
  
Total used: 117 sf
Remaining: 318.75 - 117 = 201.75 sf → Living area

Living area shape: Irregular (fills corners and gaps)
Living area minimum from template: 150 sf
Actual: 201.75 sf ✓
```

---

## 7. FIXTURE-DRIVEN SIZING

### Instead of "5×8 bathroom", think:
```
Required fixtures in bathroom:
  - Toilet zone: 30" wide, centerline 18" from wall
  - Vanity: 24-36" wide
  - Tub: 60" long (or 36"×36" shower)
  
Layout algorithm:
  1. Place toilet (requires 30" width × 48" depth)
  2. Place tub along wet wall (60" length)
  3. Place vanity on remaining wall (24-36" width)
  4. Calculate bounding box + clearances
  5. Result: ~5-6' wide × 7.5-8' deep
  
Width is FLEXIBLE (5' to 6.5') depending on:
  - Vanity size selected
  - Available space in bay
  - Whether stacked W/D is adjacent
```

### Kitchen Sizing
```
NOT "10×10 kitchen" but:

Required elements:
  - Sink base: 36" wide (along wet wall)
  - Range: 30" wide
  - Refrigerator: 36" wide
  - Counter run: 6-8' total
  - Work triangle: Sink-stove-fridge ≤25' perimeter

Calculate from available wall length:
  - Linear kitchen: One wall, 8-12' length
  - L-shaped: Two walls, 6-8' each
  - Depth: 24" base + 36" aisle = 5' minimum

Result varies by unit:
  - Studio: Linear, 8' = ~80 sf
  - 1BR: L-shaped, 10×10 = ~100 sf
  - 1BR Premium: Full kitchen, 12×12 = ~144 sf
```

---

## 8. EGRESS WINDOW REQUIREMENTS

### Bedroom Placement Logic
```
From scenarios: Bedrooms require egress window on exterior wall

Placement algorithm:
  1. Identify which bay edges are exterior (not mate wall, not corridor)
  2. Bedroom must have one edge aligned to exterior
  3. Egress-candidate edges from template: typically N, S (long walls)
  4. Place bedroom so template egress edge aligns with bay exterior edge

Boardwalk 1BS example:
  - Bedroom in BAY_B
  - BAY_B east edge = exterior
  - Bedroom placed with east edge at bay east edge
  - Result: Egress window possible on exterior wall
```

---

## 9. ACTUAL MEASUREMENTS FROM EXAMPLES

### Loop Project (Micro Units)
```
Studio (ST): 
  - Box: 12.75' × 25'
  - Bathroom: 5' × 8'
  - Kitchenette: ~4' × 11' (linear)
  - Living/bed: Remaining ~200 sf

1BR (1BS):
  - Box: 12.75' × 28.67'  
  - Hallway: 3' wide
  - Bathroom: 5' × 8'
  - Laundry: 3' × 3.5' (stacked)
  - Kitchen: 10' × 10' (L-shaped)
  - Bedroom: 12' × 14'
  - Living: Fills remainder
```

### Boardwalk Project (Premium Units)
```
1BR Standard (1BS):
  - Box: 12.75' × 28.67'
  - Hallway: 3.2' wide
  - Wet cluster: ~120 sf total
  - Bedroom: ~12' × 11.8'
  - Living: ~190 sf

1BR Premiere (1BSP):
  - Box: 12.75' × 62.33' (LONG unit)
  - Hallway: 3.5' wide
  - Full bathroom: 6' × 8'
  - Utility room: Separate from bathroom
  - Full kitchen: 12' × 9' (L-shaped)
  - ADA features: Wider doors, turning radius
  - Bedroom: 14' × 11.8'
  - Living: ~400 sf

Key insight: Same width (12.75'), variable length
All use similar circulation width (3-3.5')
Longer units = more generous rooms, not just more rooms
```

---

## 10. DECISION TREE FOR PLACEMENT

```
START → Allocate circulation first

IF studio:
  → Place wet cluster (bath + kitchenette) along packout edge
  → Fill remainder with living/sleeping area
  
IF 1BR:
  → Divide into two bays (portal between)
  → BAY_A: Wet cluster + living + hallway
  → BAY_B: Bedroom + short hallway from portal
  → Bedroom expands to fill BAY_B width
  → Living expands to fill BAY_A remainder

IF 2BR:
  → Similar to 1BR but:
  → BAY_B gets both bedrooms
  → Bedrooms stack or side-by-side based on available space
  → Each bedroom gets exterior wall access (egress)
```

---

## 11. KEY METRICS TO VALIDATE

After generating layout, check:

```python
# Circulation
assert all_hallways >= 3.0  # Minimum width
assert entry_vestibule >= (3.0 * 3.0)  # Minimum area

# Plumbing
assert bathroom_port_to_packout <= 8.0  # Feet
assert laundry_port_to_packout <= 8.0
assert kitchen_port_to_packout <= 16.0

# Egress
for bedroom in bedrooms:
    assert bedroom.has_edge_on_exterior()  # Window possible

# Space efficiency
total_area = sum(all_bays)
used_area = sum(rooms) + sum(circulation)
waste = (total_area - used_area) / total_area
assert waste < 0.15  # Target <15% waste

# Room minimums
assert bathroom >= 40  # sf
assert bedroom >= 120  # sf (even if template says 168)
assert living >= template_minimum  # From archetype
```

---

## 12. PSEUDOCODE EXAMPLE

```python
def layout_1BR(scenario, templates):
    """
    Generate 1BR layout using circulation-first approach
    """
    
    # Get bays
    bay_a = scenario.bays['BAY_A']  # 12.75 × 25
    bay_b = scenario.bays['BAY_B']  # 12.75 × 25
    
    # PHASE 1: Allocate circulation
    entry = allocate_entry_vestibule(
        bay=bay_a,
        door_location=scenario.entry,
        size=(3, 3)
    )
    
    hallway_a = allocate_hallway(
        bay=bay_a,
        from_point=entry,
        width=3.0,
        length=calculate_needed_length(bay_a)
    )
    
    portal = place_portal(
        mate_wall=scenario.mate_wall,
        width=8.0,
        align_with=hallway_a
    )
    
    hallway_b = allocate_hallway(
        bay=bay_b,
        from_point=portal,
        width=3.0,
        length=10  # To bedroom door
    )
    
    circulation = [entry, hallway_a, portal, hallway_b]
    
    # PHASE 2: Place wet cluster in BAY_A
    bathroom = place_bathroom_flexible(
        bay=bay_a,
        packout_edge='E',
        hallway=hallway_a,
        reserved=circulation,
        template=templates['bathroom']
    )
    # Returns: Rect with width 5-6.5', length 7.5-8'
    # Wet wall on packout edge
    # Door facing hallway
    
    laundry = place_laundry_adjacent(
        bathroom=bathroom,
        hallway=hallway_a,
        template=templates['laundry']
    )
    # Returns: 3'×3.5' adjacent to bathroom
    
    kitchen = place_kitchen_flexible(
        bay=bay_a,
        hallway=hallway_a,
        reserved=circulation + [bathroom, laundry],
        template=templates['kitchen']
    )
    # Returns: L-shaped kitchen, wet wall toward packout
    
    # PHASE 3: Place bedroom in BAY_B (parametric)
    template_bedroom = templates['bedroom_primary']
    
    available_width = bay_b.width - hallway_b.width
    # 12.75 - 3.0 = 9.75'
    
    bedroom = place_bedroom_parametric(
        bay=bay_b,
        hallway=hallway_b,
        exterior_edge='E',  # For egress
        template=template_bedroom,
        actual_width=available_width  # Override template
    )
    # Returns: 9.75' × 14' bedroom (width expanded parametrically)
    
    # PHASE 4: Living fills remainder of BAY_A
    placed_in_a = [bathroom, laundry, kitchen]
    circulation_in_a = [entry, hallway_a]
    
    remaining_space = calculate_remaining(
        bay=bay_a,
        placed=placed_in_a,
        circulation=circulation_in_a
    )
    
    living = expand_living_to_fill(
        remaining_space=remaining_space,
        template=templates['living']
    )
    # Returns: Irregular polygon filling all remaining area
    
    # PHASE 5: Validate
    validate_constraints(
        placed=[bathroom, laundry, kitchen, bedroom, living],
        circulation=circulation,
        scenario=scenario
    )
    
    return {
        'blocks': [bathroom, laundry, kitchen, bedroom, living],
        'circulation': circulation,
        'portal': portal
    }
```

---

## SUMMARY: Core Paradigm Shift

| Old Way (v3) | New Way (v4) |
|---|---|
| "Place 5×8 bathroom at (7.8, 0)" | "Allocate bathroom zone: wet wall to packout, door to hallway, size to fit fixtures" |
| "Living is 12×15" | "Living fills all remaining space in bay" |
| "Bedroom is 12×14" | "Bedroom: min 12×14, actual width fills available bay width" |
| Place rooms, hope they connect | Allocate circulation, then place rooms adjacent |
| Fixed template dimensions | Templates define minimums and fixture requirements |

---

## CRITICAL IMPLEMENTATION NOTES

### For Claude Code:

1. **Start with circulation allocation** - Don't place a single room until entry, hallways, and portal are allocated
2. **Templates are minimums, not absolutes** - A bedroom template of 12×14 means "at least 168 sf with preferred proportions", not "must be exactly 12×14"
3. **Plumbing drives layout** - Wet rooms cluster near packout edge, this is non-negotiable for cost reasons
4. **Doors must reach hallways** - Every room placement must verify door can open to circulation
5. **Living space is the release valve** - It expands/contracts to consume remaining space and keep waste <15%
6. **Validate buildability** - Can you actually walk from entry to every room? Are all plumbing distances met? Does bedroom have egress?

### Common Pitfalls to Avoid:

- ❌ Placing bathroom at fixed coordinates without checking hallway access
- ❌ Using template dimensions as fixed sizes instead of minimums
- ❌ Forgetting to allocate circulation before placing rooms
- ❌ Leaving large unused spaces because living room is fixed size
- ❌ Placing bedroom without verifying exterior wall alignment for egress
- ❌ Not checking that door swings don't block hallway circulation

### Success Criteria:

✅ Entry vestibule ≥3'×3' inside unit
✅ All hallways ≥3' wide with no obstructions
✅ Portal connects bays (4-8' wide)
✅ All wet rooms within distance limits from packout
✅ Bedroom(s) aligned to exterior wall(s)
✅ All rooms accessible from entry via circulation paths
✅ Living space fills remaining area (waste <15%)
✅ No collisions between rooms or with circulation
✅ All rooms meet template minimums (even if not exact dimensions)

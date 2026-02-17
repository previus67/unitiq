# Bay to Slot Mapping - Architecture Documentation

## Overview

This document explains the relationship between the **layout engine's bay system** (current implementation) and the **physical slot/box construction system** (parallel development). These are currently separate concerns that will be integrated in the future.

---

## Physical Construction Reality: Boxes and Slots

### Box Geometry

A **box** is a modular construction unit with these characteristics:
- **Width**: 12.75' (can also be 13.75' or 14.75')
- **Length**: 50-70' (varies by design)
- **Structure**: `[SLOT (north) | HALLWAY (5') | SLOT (south)]`

When boxes are placed side-by-side in a building:
- Hallways align to form a continuous corridor
- Slots become potential living units or parts of multi-slot units

### Slot Definition

A **slot** is the portion of a box available for living space:
- **Width**: Same as box width (12.75', 13.75', or 14.75')
- **Depth**: Variable, typically 22-30' from packout wall to exterior
- **Sides**:
  - North-side slot: Above the hallway
  - South-side slot: Below the hallway

### Multi-Slot Units

Larger units require multiple adjacent slots:
- **Studio**: 1 slot
- **1BR**: 2 slots (requires 2 boxes)
- **2BR**: 2-3 slots (requires 2-3 boxes)
- **3BR**: 3-4 slots (requires 3-4 boxes)

**Critical constraint**: All slots in a unit must be on the SAME SIDE of the corridor (all north or all south).

---

## Layout Engine: Bay System

### What is a Bay?

In the layout engine, a **bay** is an abstract rectangular region for interior space planning:
- Defined by `(x, y, width, height)` coordinates
- Contains blocks (rooms) and circulation paths
- Connected to other bays via mate walls with portals

### Current Implementation (2-Bay Unit)

```python
# From example_scenario_box_12_9x55_two_bays.json
"zones": [
  {
    "zone_id": "BAY_A",
    "rect": {"x": 0.0, "y": 0.0, "w": 12.75, "h": 25.0}
  },
  {
    "zone_id": "BAY_B",
    "rect": {"x": 12.75, "y": 0.0, "w": 12.75, "h": 25.0}
  }
]
```

**Coordinate System**:
- Origin (0,0) at northwest corner
- X-axis runs EAST (left to right in visualizations)
- Y-axis runs SOUTH (top to bottom in visualizations)
- Total footprint: 25.5' wide × 25' deep

---

## Mapping: Bay ↔ Slot

### One Bay = One Slot

In the current implementation:
- **BAY_A** represents **Slot A-1** (from Box 1, north side)
- **BAY_B** represents **Slot A-2** (from Box 2, north side)
- Together they form a **1BR unit** spanning 2 adjacent boxes

### Mate Wall = Box Join

The boundary between BAY_A and BAY_B (vertical line at x=12.75') represents:
- Physical construction: Where Box 1 and Box 2 meet
- Structural element: Load-bearing wall between modules
- Design constraint: Portal through this wall connects the unit

### Packout Wall = Slot-to-Corridor Interface

The north edge of both bays (y=0.0) represents:
- Packout wall: Demising wall between slot and corridor
- MEP zone: Contains plumbing, electrical, HVAC chases
- Entry point: Where unit door connects to building hallway

### Exterior Walls

The remaining edges represent:
- **BAY_A west edge** (x=0.0): Exterior wall (windows possible)
- **BAY_A south edge** (y=25.0): Exterior wall (windows possible)
- **BAY_B east edge** (x=25.5): Exterior wall (windows possible)
- **BAY_B south edge** (y=25.0): Exterior wall (windows possible)

---

## Example: 1BR Unit Layout

### Physical Construction (Box View)

```
       BOX 1 (12.75' × 50')              BOX 2 (12.75' × 50')
┌──────────────────────────────┐  ┌──────────────────────────────┐
│   SLOT A-1                   │  │   SLOT A-2                   │
│   (BAY_A in layout)          │  │   (BAY_B in layout)          │
│   Kitchen + Living           │  │   Bedroom + Bathroom         │
│                              │  │                              │
│   12.75' × 25' usable        │  │   12.75' × 25' usable        │
├══════════════════════════════┤  ├══════════════════════════════┤
│   HALLWAY (5' wide)          │══│   HALLWAY (5' wide)          │ ← Building corridor
├──────────────────────────────┤  ├──────────────────────────────┤
│   SLOT B-1                   │  │   SLOT B-2                   │
│   (Different unit)           │  │   (Different unit)           │
└──────────────────────────────┘  └──────────────────────────────┘
             ↑                              ↑
         Mate wall                      Mate wall
     (BOX 1 edge)                   (BOX 2 edge)
```

### Layout Engine View (Bay View)

```
Layout coordinate system: 25.5' × 25' footprint

        0.0                12.75              25.5
         ├──────────────────┼──────────────────┤
    0.0  ┌──────────────────┬──────────────────┐
         │                  │                  │
         │     BAY_A        │     BAY_B        │
         │                  │                  │
         │  Kitchen (NW)    │  Bathroom (NE)   │
         │  Living (SW)     │  Bedroom (SE)    │
         │                  │  Laundry         │
         │                  │  Closet          │
         │                  │                  │
   25.0  └──────────────────┴──────────────────┘
                            ↑
                       Mate wall
                    (with 8' portal)
```

---

## Key Relationships

### 1. Packout Wall Constraints

**Physical reality**: Plumbing runs in packout wall chase

**Layout engine**: Wet blocks must be within X' of packout edge

```python
"packout_distances": {
  "kitchen": 0.0,    # Kitchen against north wall
  "bathroom": 0.0,   # Bathroom against north wall
  "laundry": 6.0     # Laundry 6' from north wall (acceptable)
}
```

### 2. Mate Wall Portal

**Physical reality**: Opening cut through structural wall between boxes

**Layout engine**: Portal connects BAY_A circulation to BAY_B circulation

```python
"portal": {
  "position_ft": 12.0,        # 12' from north edge
  "width_ft": 8.0,            # 8' wide opening
  "connects": ["BAY_A", "BAY_B"]
}
```

### 3. Entry Door Position

**Physical reality**: Door in packout wall, opens from corridor into unit

**Layout engine**: Entry on north edge of assigned bay

```python
"entry": {
  "zone_id": "BAY_B",         # Unit entry is in BAY_B
  "edge": "N",                # North edge (packout wall)
  "door_zone": {
    "start_ft": 15.0,         # 15' from west edge of BAY_B
    "end_ft": 18.0            # 3' door width
  }
}
```

---

## Integration Points (Future)

When connecting the layout engine to the box/slot system, the following data will flow between systems:

### From Box System → Layout Engine

1. **Slot assignment**: Which slots (by box ID + side) are allocated to this unit
2. **Slot dimensions**: Actual width (12.75/13.75/14.75) and depth per slot
3. **Window allocation**: Which exterior walls have windows (affects room placement)
4. **Entry position**: Where along packout wall the door should be placed
5. **Orientation**: Whether slots are north-side or south-side (affects "up" direction)

### From Layout Engine → Box System

1. **MEP requirements**: Plumbing connection points at packout wall
2. **Portal specifications**: Exact position and width of mate wall opening
3. **Structural loads**: Room functions that affect floor loading
4. **Window needs**: Which walls need windows (bedroom egress, living daylight)
5. **Space utilization**: Efficiency metrics for design validation

### Data Structure (Future Integration)

```python
# Input to layout engine from slot system
{
  "unit_id": "1BR-A",
  "slot_assignment": [
    {
      "slot_id": "BOX_1_SLOT_A",
      "rect": {"x": 0.0, "y": 0.0, "w": 12.75, "h": 25.0},
      "packout_edge": "N",
      "exterior_edges": ["W", "S"],
      "windows": {"W": [10, 20], "S": [5, 15]}  # Window positions
    },
    {
      "slot_id": "BOX_2_SLOT_A",
      "rect": {"x": 12.75, "y": 0.0, "w": 12.75, "h": 25.0},
      "packout_edge": "N",
      "exterior_edges": ["E", "S"],
      "windows": {"E": [10, 20], "S": [5, 15]}
    }
  ],
  "entry_assignment": {
    "slot_id": "BOX_2_SLOT_A",
    "position_ft": 15.0
  }
}
```

---

## Current Abstraction Boundaries

### What the Layout Engine Controls

✅ Interior space planning (room placement)
✅ Circulation paths within unit
✅ Portal position and size through mate walls
✅ MEP connection point optimization
✅ Space utilization efficiency

### What the Slot/Box System Controls

✅ Physical module dimensions
✅ Slot-to-unit assignment
✅ Building-level circulation (corridor)
✅ Structural integrity of mate walls
✅ Window placement on exterior walls

---

## Design Principles for Integration

### 1. Layout Engine is Orientation-Agnostic

The layout engine should work with **logical space concepts** not hardcoded directions:
- "Packout edge" (not "north")
- "Entry vector" (direction you walk into unit)
- "Mate wall" (shared boundary between slots)
- "Exterior edges" (walls with windows/egress)

### 2. Templates Define Minimums, Not Absolutes

Room templates specify minimum acceptable dimensions. Actual placement should:
- Expand parametric rooms to fill available space
- Adapt to slot width variations (12.75' vs 13.75' vs 14.75')
- Maintain proportions while optimizing space use

### 3. Wet Blocks Drive Initial Placement

Plumbing proximity to packout wall is the primary constraint:
1. Place wet blocks first (kitchen, bathroom, laundry)
2. Allocate circulation to access them
3. Fill remaining space with flexible rooms (bedroom, living)

### 4. Validation is Multi-Level

- **Layout level**: Circulation, collisions, minimums
- **Construction level**: Structural feasibility, MEP routing
- **Code compliance**: Egress, accessibility, fire safety

---

## Example Scenarios

### Scenario 1: North-Side 1BR Unit

```python
# Current implementation
slot_assignment = [
  ("BOX_1", "NORTH_SLOT"),  # BAY_A
  ("BOX_2", "NORTH_SLOT")   # BAY_B
]
packout_edge = "N"  # Corridor is above unit
exterior_edges = ["W", "S", "E"]
```

### Scenario 2: South-Side 1BR Unit (Future)

```python
# Mirror of current implementation
slot_assignment = [
  ("BOX_1", "SOUTH_SLOT"),  # BAY_A (mirrored)
  ("BOX_2", "SOUTH_SLOT")   # BAY_B (mirrored)
]
packout_edge = "S"  # Corridor is below unit
exterior_edges = ["W", "N", "E"]
```

Layout logic should be identical, just with transformed coordinates.

### Scenario 3: 2BR Unit with 3 Slots (Future)

```python
slot_assignment = [
  ("BOX_1", "NORTH_SLOT"),  # Kitchen + Living
  ("BOX_2", "NORTH_SLOT"),  # Primary Bedroom + Bath
  ("BOX_3", "NORTH_SLOT")   # Secondary Bedroom + Laundry
]
```

Requires 2 mate walls with 2 portals, more complex circulation.

---

## Terminology Reference

| Term | Layout Engine | Physical Construction |
|------|---------------|----------------------|
| **Bay** | Abstract rectangular planning region | Corresponds to one slot |
| **Slot** | Not directly modeled (uses bays) | Portion of box for living space |
| **Box** | Not modeled | Physical modular unit (12.75'×50-70') |
| **Mate Wall** | Boundary between bays | Structural wall where boxes join |
| **Packout Wall** | Edge with MEP constraints | Demising wall with MEP chase |
| **Portal** | Opening connecting bays | Cutout in mate wall |
| **Corridor** | Outside layout bounds | Building hallway (5' wide) |
| **Entry** | Door on packout edge | Door from corridor into unit |

---

## Next Steps for Integration

1. **Add slot metadata to scenario schema**
   - Include box IDs, slot side (north/south)
   - Pass through from box system

2. **Implement orientation transforms**
   - Convert between physical orientation and logical space
   - Support north-side and south-side layouts

3. **Window-aware room placement**
   - Prefer bedrooms on multi-window walls
   - Place living areas with natural light

4. **Multi-slot circulation planning**
   - Handle 3+ bay units with multiple portals
   - Optimize portal placement for flow

5. **Structural validation**
   - Check portal doesn't compromise mate wall integrity
   - Validate loadings for floor system

---

## Summary

The layout engine currently uses a **bay-based coordinate system** that abstracts away the physical box/slot construction details. This is intentional and appropriate:

- Bays map 1:1 to slots in the physical construction
- Mate walls between bays correspond to box join points
- Packout walls contain MEP infrastructure
- The abstraction allows layout logic to be orientation-agnostic

When the two systems are integrated, the slot/box system will provide slot assignments and constraints, and the layout engine will generate optimized interior arrangements that respect both design and construction requirements.

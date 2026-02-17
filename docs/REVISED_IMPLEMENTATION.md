# Revised Implementation - Block Logic v4

## Implementation Phases

Build in this order to ensure each phase is testable before moving on.

---

## PHASE 1: Circulation Allocation (Foundation)

**Goal**: Allocate all circulation space before placing any rooms.

### 1.1: Entry Vestibule
```python
def allocate_entry_vestibule(scenario: Dict, bay: Rect) -> Rect:
    """
    Allocate 3'×3' space inside entry door.
    Entry door is on corridor edge (typically E edge of BAY_A).
    """
    entry = scenario['entry']
    door_zone_center = (entry['door_zone']['start_ft'] + 
                       entry['door_zone']['end_ft']) / 2
    
    # Place vestibule just inside the door
    # If door is on E edge, vestibule is at x = bay.x2 - 3.0
    if entry['edge'] == 'E':
        vestibule = Rect(
            x = bay.x2 - 3.0,
            y = door_zone_center - 1.5,  # Center on door
            w = 3.0,
            h = 3.0
        )
    
    return vestibule
```

### 1.2: Primary Hallway (BAY_A)
```python
def allocate_bay_a_hallway(bay: Rect, vestibule: Rect) -> Rect:
    """
    3' wide hallway from vestibule, running perpendicular.
    Hallway should serve: wet cluster, kitchen, and lead to portal.
    """
    # Hallway runs from vestibule toward opposite side of bay
    # Typically runs most of the bay length to reach portal location
    
    hallway = Rect(
        x = vestibule.x - 3.0,  # West of vestibule
        y = 0,  # Start at bay edge
        w = 3.0,
        h = bay.h  # Full length to reach portal
    )
    
    return hallway
```

### 1.3: Portal Placement
```python
def place_portal(mate_wall_boundary: Dict, 
                 bay_a_hallway: Rect,
                 bay_b: Rect) -> Portal:
    """
    Portal connects BAY_A hallway to BAY_B.
    Preferred width: 8'
    Must align with hallway circulation.
    """
    # Portal should be at y-position that connects hallways
    # Centered approximately where hallway would naturally extend
    
    portal_y_center = bay_a_hallway.y + bay_a_hallway.h / 2
    portal_width = 8.0  # Preferred
    
    portal = Portal(
        portal_id = "PORTAL_AB",
        mate_wall_id = mate_wall_boundary['id'],
        position_ft = portal_y_center - portal_width / 2,
        width_ft = portal_width,
        connects = (bay_a_hallway.bay_id, bay_b.bay_id)
    )
    
    return portal
```

### 1.4: Secondary Hallway (BAY_B)
```python
def allocate_bay_b_hallway(bay: Rect, portal: Portal) -> Rect:
    """
    3' wide hallway from portal to bedroom(s).
    """
    hallway = Rect(
        x = bay.x,  # Start at bay edge (mate wall)
        y = portal.position_ft,  # Align with portal
        w = 3.0,
        h = portal.width_ft  # Match portal width initially
    )
    
    # May extend further if multiple bedrooms need access
    
    return hallway
```

**CHECKPOINT 1**: Render circulation paths and validate:
- Entry vestibule ≥ 3' × 3'
- All hallways ≥ 3' wide
- Portal 3' ≤ width ≤ 15'
- No circulation overlaps with bay boundaries

---

## PHASE 2: Wet Cluster Placement (High Priority)

**Goal**: Place bathroom and laundry near packout, accessible from hallway.

### 2.1: Bathroom Placement
```python
def place_bathroom(template: Dict, 
                   bay: Rect,
                   packout_edge: str,
                   hallway: Rect,
                   reserved_spaces: List[Rect]) -> PlacedBlock:
    """
    Bathroom must:
    1. Have plumbing port ≤8' from packout edge
    2. Have door accessible from hallway
    3. Not overlap with reserved circulation
    """
    
    # Strategy: Place in corner nearest packout
    # Orient so wet wall faces packout, door faces hallway
    
    # Try rotations to find best fit
    for rotation in [0, 90, 180, 270]:
        rotated_template = apply_rotation(template, rotation)
        
        # Find plumbing port edge after rotation
        port_edge = get_port_edge(rotated_template, 'plumbing')
        
        # Check if this orientation puts port edge toward packout
        if port_edge_faces_packout(port_edge, packout_edge):
            # Try to place in corner
            rect = fit_in_corner(rotated_template, bay, packout_edge)
            
            # Validate
            if (not overlaps_reserved(rect, reserved_spaces) and
                port_distance_to_packout(rect, port_edge) <= 8.0 and
                door_accessible_from_hallway(rect, hallway)):
                
                return PlacedBlock(
                    template_id = template['id'],
                    rect = rect,
                    rotation = rotation,
                    ...
                )
    
    raise LayoutError("Cannot place bathroom meeting constraints")
```

### 2.2: Laundry Placement
```python
def place_laundry(template: Dict,
                  bathroom: PlacedBlock,
                  packout_edge: str,
                  hallway: Rect) -> PlacedBlock:
    """
    Laundry should:
    1. Be adjacent to bathroom (share wet wall if possible)
    2. Have plumbing port ≤8' from packout
    3. Be accessible from hallway
    """
    
    # Try to place adjacent to bathroom along wet wall
    for adjacency in ['N', 'S', 'E', 'W']:
        rect = place_adjacent_to(template, bathroom.rect, adjacency)
        
        # Check constraints
        if (port_distance_to_packout(rect) <= 8.0 and
            door_accessible_from_hallway(rect, hallway) and
            not overlaps_anything(rect)):
            
            return PlacedBlock(...)
    
    # Fallback: place near packout independently
    return place_near_packout(template, packout_edge, hallway)
```

**CHECKPOINT 2**: Validate wet cluster:
- Both bathroom and laundry placed
- Plumbing ports ≤8' from packout
- Both doors accessible from hallway
- No overlap with circulation or each other

---

## PHASE 3: Kitchen Placement

**Goal**: Place kitchen near wet cluster or open to living, ≤16' from packout.

### 3.1: Kitchen Placement Strategy
```python
def place_kitchen(template: Dict,
                  bay: Rect,
                  hallway: Rect,
                  reserved_spaces: List[Rect]) -> PlacedBlock:
    """
    Kitchen priorities:
    1. Plumbing port ≤16' from packout (flexible)
    2. Connection to living area (may be open)
    3. Accessible from hallway
    4. Work triangle efficiency
    """
    
    # Strategy: Find largest contiguous space in BAY_A
    # not occupied by wet cluster or circulation
    
    available_space = subtract_reserved(bay, reserved_spaces)
    
    # Try to place kitchen in available space
    # May be along hallway or in corner
    
    for candidate_location in generate_candidate_locations(available_space):
        rect = fit_template(template, candidate_location)
        
        if (port_distance_to_packout(rect) <= 16.0 and
            accessible_or_open(rect, hallway) and
            meets_size_minimums(rect, template)):
            
            return PlacedBlock(...)
```

**CHECKPOINT 3**: Validate kitchen:
- Kitchen placed in BAY_A
- Plumbing port ≤16' from packout
- Accessible from circulation
- No overlaps

---

## PHASE 4: Bedroom Placement (BAY_B)

**Goal**: Place bedroom with egress window, accessible from BAY_B hallway.

### 4.1: Bedroom Placement with Egress
```python
def place_bedroom(template: Dict,
                  bay: Rect,
                  hallway: Rect,
                  exterior_edge: str) -> PlacedBlock:
    """
    Bedroom must:
    1. Align one edge to exterior for egress window
    2. Be accessible from hallway
    3. Fill available space parametrically
    """
    
    # Determine which edge is exterior (from scenario egress config)
    # Bedroom must align to this edge
    
    if exterior_edge == 'E':
        # Bedroom on east side of BAY_B
        # Expand width to fill bay minus hallway
        
        rect = Rect(
            x = bay.x + hallway.w,  # After hallway
            y = bay.y,
            w = bay.w - hallway.w,  # PARAMETRIC: Fill remaining width
            h = min(template['clear_footprint_ft']['l'], bay.h)
        )
        
        # Check if door can access hallway
        if door_can_reach_hallway(rect, hallway):
            return PlacedBlock(
                template_id = template['id'],
                rect = rect,
                is_parametric = True,
                actual_size = (rect.w, rect.h),
                min_size = (template['clear_footprint_ft']['w'],
                           template['clear_footprint_ft']['l'])
            )
```

**CHECKPOINT 4**: Validate bedroom:
- Egress edge aligned to exterior
- Door accessible from hallway
- Parametrically expanded to fill space
- Meets minimum size requirements

---

## PHASE 5: Living Space Expansion (Fill Remaining)

**Goal**: Expand living to consume all unused space in BAY_A.

### 5.1: Calculate Remaining Space
```python
def calculate_remaining_space(bay: Rect,
                              placed_blocks: List[PlacedBlock],
                              circulation: List[Rect]) -> Polygon:
    """
    Subtract all placed blocks and circulation from bay.
    Result may be irregular polygon.
    """
    
    # Start with full bay as polygon
    remaining = Polygon(bay.vertices)
    
    # Subtract each placed block
    for block in placed_blocks:
        remaining = remaining.subtract(Polygon(block.rect.vertices))
    
    # Subtract circulation paths
    for circ in circulation:
        remaining = remaining.subtract(Polygon(circ.vertices))
    
    return remaining
```

### 5.2: Expand Living to Fill
```python
def expand_living(template: Dict,
                  remaining_space: Polygon,
                  hallway: Rect) -> PlacedBlock:
    """
    Living space fills whatever is left.
    May be irregular shape.
    Must be open/connected to entry and kitchen.
    """
    
    # Simplified approach: Find bounding box of remaining space
    bbox = remaining_space.bounding_box()
    
    # Ensure living meets minimum size
    if bbox.area < template['minimum_area']:
        raise LayoutError("Insufficient space for living area")
    
    # Living uses full bounding box
    # (In production, you might use the actual polygon)
    
    return PlacedBlock(
        template_id = template['id'],
        rect = bbox,
        is_parametric = True,
        actual_size = (bbox.w, bbox.h),
        category = 'living'
    )
```

**CHECKPOINT 5**: Validate space utilization:
- Living space fills remaining area
- Unused space <15%
- Living meets minimum size requirements
- Open to kitchen and entry

---

## PHASE 6: Circulation Path Validation

**Goal**: Prove you can walk from entry to every room.

### 6.1: Build Circulation Graph
```python
def build_circulation_graph(placed_blocks: List[PlacedBlock],
                           circulation_paths: List[Rect],
                           portal: Portal) -> Graph:
    """
    Graph where:
    - Nodes: Entry, hallways, portal, room doors
    - Edges: Connections (can walk from A to B)
    """
    
    graph = Graph()
    
    # Add nodes
    graph.add_node("entry")
    graph.add_node("bay_a_hallway")
    graph.add_node("portal")
    graph.add_node("bay_b_hallway")
    
    for block in placed_blocks:
        if has_door(block):
            graph.add_node(f"{block.category}_door")
    
    # Add edges (connections)
    graph.add_edge("entry", "bay_a_hallway")
    graph.add_edge("bay_a_hallway", "portal")
    graph.add_edge("portal", "bay_b_hallway")
    
    # Connect room doors to hallways
    for block in placed_blocks:
        if door_accessible_from(block, "bay_a_hallway"):
            graph.add_edge("bay_a_hallway", f"{block.category}_door")
        if door_accessible_from(block, "bay_b_hallway"):
            graph.add_edge("bay_b_hallway", f"{block.category}_door")
    
    return graph
```

### 6.2: Validate Required Paths
```python
def validate_circulation(graph: Graph, archetype: Dict) -> List[str]:
    """
    Check that all required rooms are reachable from entry.
    """
    errors = []
    
    required_rooms = [req['category'] 
                     for req in archetype['required_templates']]
    
    for room in required_rooms:
        door_node = f"{room}_door"
        
        if not graph.has_path("entry", door_node):
            errors.append(f"Cannot reach {room} from entry")
    
    # Check path widths
    for path in circulation_paths:
        if path.w < 3.0:
            errors.append(f"Path too narrow: {path.w:.1f}' < 3.0'")
    
    return errors
```

**CHECKPOINT 6**: Validate circulation:
- All required rooms reachable from entry
- All paths ≥3' wide
- No door swings blocking paths
- Portal provides bay-to-bay connection

---

## PHASE 7: Visualization Enhancements

**Goal**: Render layout with circulation flows visible.

### 7.1: Add Flow Arrows to SVG
```python
def render_circulation_svg(circulation_paths: List[Rect],
                          portal: Portal) -> str:
    """
    Add visual flow indicators to SVG.
    """
    svg_parts = []
    
    # Draw hallway rectangles with dashed outline
    for path in circulation_paths:
        svg_parts.append(
            f'<rect x="{path.x}" y="{path.y}" '
            f'width="{path.w}" height="{path.h}" '
            f'fill="none" stroke="#00aaff" stroke-width="2" '
            f'stroke-dasharray="5,5" opacity="0.6"/>'
        )
    
    # Draw portal as wide opening
    svg_parts.append(
        f'<rect x="{portal.x}" y="{portal.y}" '
        f'width="0.5" height="{portal.width}" '
        f'fill="#00aaff" opacity="0.3"/>'
    )
    
    # Draw flow arrows from entry through unit
    # Entry → Hallway
    # Hallway → Portal
    # Portal → Bedroom
    
    return '\n'.join(svg_parts)
```

### 7.2: Door Swing Visualization
```python
def render_door_swings(placed_blocks: List[PlacedBlock]) -> str:
    """
    Show door swing arcs to visualize clearance.
    """
    svg_parts = []
    
    for block in placed_blocks:
        for door_zone in block.door_zones:
            # Draw 2.75' radius arc showing swing
            arc_svg = draw_door_arc(
                door_zone, 
                radius=2.75,
                color="#ff9900",
                opacity=0.3
            )
            svg_parts.append(arc_svg)
    
    return '\n'.join(svg_parts)
```

**CHECKPOINT 7**: Enhanced visualization:
- Hallways shown with dashed blue outlines
- Portal shown as opening in mate wall
- Door swings shown as arcs
- Flow arrows indicate circulation path
- Entry door clearly marked

---

## PHASE 8: Scoring Integration

**Goal**: Calculate scores on buildable layout.

### 8.1: Update Scoring Metrics
```python
def calculate_efficiency_score(placed_blocks: List[PlacedBlock],
                               circulation_paths: List[Rect],
                               bay_total_area: float) -> float:
    """
    Efficiency now accounts for:
    - Room area (productive space)
    - Circulation area (necessary but not productive)
    - Unused area (wasted)
    """
    
    room_area = sum(b.rect.area for b in placed_blocks)
    circulation_area = sum(c.area for c in circulation_paths)
    unused_area = bay_total_area - room_area - circulation_area
    
    unused_ratio = unused_area / bay_total_area
    
    # Target: <5% unused (very good), <10% (acceptable)
    if unused_ratio < 0.05:
        score = 100
    elif unused_ratio < 0.10:
        score = 100 - (unused_ratio - 0.05) * 1000
    else:
        score = max(0, 50 - (unused_ratio - 0.10) * 500)
    
    return score
```

---

## Testing Strategy

### Unit Tests
1. Test each phase independently
2. Mock data for circulation allocation
3. Validate constraint checking logic

### Integration Tests
1. Full layout generation for ONEBR_STD_MICRO
2. Verify all checkpoints pass
3. Visual inspection of SVG output

### Regression Tests
1. Load example_scenario_box_12_9x55_two_bays.json
2. Generate layout
3. Compare against expected results:
   - Unused space <15%
   - All circulation paths ≥3'
   - All rooms reachable
   - All constraints satisfied

---

## Success Criteria

Layout is **buildable** when:

✅ Entry door has 3'×3' vestibule inside
✅ All rooms accessible via ≥3' hallways
✅ Portal connects BAY_A to BAY_B
✅ Bedroom has egress window on exterior edge
✅ All plumbing within distance limits
✅ Unused space <15%
✅ No door swings block circulation
✅ All required templates placed
✅ Circulation graph validates all paths exist

---

## Next Steps After v4

Once you have a buildable deterministic layout:

1. **Add search/optimization** - Generate multiple candidates, score them
2. **Wall generation** - Build adjacency graph, generate wall segments
3. **Advanced features**:
   - Closets (reach-in, walk-in)
   - Multiple bathroom options (3/4 bath, powder room)
   - En-suite bedroom configurations
   - Furniture clearances
4. **Additional archetypes**:
   - Studio
   - 2BR
   - 3BR

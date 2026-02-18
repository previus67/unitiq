#!/usr/bin/env python3
"""
Blocks Interior Layout Engine - v4
Circulation-first design for buildable modular unit layouts

========================================
BAY-TO-SLOT MAPPING (ARCHITECTURE NOTES)
========================================

This layout engine uses a BAY-BASED COORDINATE SYSTEM that abstracts away
the physical box/slot construction details. This is intentional for modularity.

PHYSICAL CONSTRUCTION SYSTEM (parallel development):
- BOXES: Modular units 12.75' wide × 50-70' long
- Structure: [SLOT (north) | HALLWAY (5') | SLOT (south)]
- When boxes are placed side-by-side, hallways form continuous corridor
- Multi-unit buildings: Multiple boxes aligned, slots become units

LAYOUT ENGINE (this code):
- BAYS: Abstract rectangular planning regions for interior space
- One BAY = One SLOT in physical construction
- Bay boundaries map to physical edges:
  * Mate wall (between bays) = Box join point (structural wall)
  * Packout wall = Slot-to-corridor interface (contains MEP chases)
  * Exterior walls = Building perimeter (windows, egress)

EXAMPLE: 1BR Unit (2 slots required)
  Physical: [BOX 1: SLOT A-1] + [BOX 2: SLOT A-2] (2 adjacent boxes)
  Layout:   [BAY_A: 12.75×25] + [BAY_B: 12.75×25] (2 bays in coordinate system)

  Mate wall at x=12.75' = where Box 1 and Box 2 physically join
  Packout wall at y=0.0 = demising wall between slot and corridor (north edge)
  Portal through mate wall connects the two bays/slots

COORDINATE SYSTEM:
- Origin (0,0) at northwest corner
- X-axis runs EAST (left to right in visualizations)
- Y-axis runs SOUTH (top to bottom in visualizations)
- Total 2-bay footprint: 25.5' wide × 25' deep

INTEGRATION POINT (future):
When connecting to the box/slot system, that system will provide:
- Slot assignments (which slots from which boxes)
- Slot dimensions and orientation
- Window locations on exterior walls
- Entry door position along packout wall

See docs/BAY_TO_SLOT_MAPPING.md for complete documentation.
"""

import json
import math
from dataclasses import dataclass
from typing import List, Dict, Tuple, Optional, Set
from pathlib import Path


@dataclass
class Point:
    x: float
    y: float
    
    def distance_to(self, other: 'Point') -> float:
        return math.sqrt((self.x - other.x)**2 + (self.y - other.y)**2)


@dataclass
class Rect:
    x: float
    y: float
    w: float
    h: float
    
    @property
    def x2(self) -> float:
        return self.x + self.w
    
    @property
    def y2(self) -> float:
        return self.y + self.h
    
    @property
    def center(self) -> Point:
        return Point(self.x + self.w/2, self.y + self.h/2)
    
    @property
    def area(self) -> float:
        return self.w * self.h
    
    def contains_point(self, p: Point) -> bool:
        return self.x <= p.x <= self.x2 and self.y <= p.y <= self.y2
    
    def intersects(self, other: 'Rect') -> bool:
        return not (self.x2 <= other.x or other.x2 <= self.x or
                   self.y2 <= other.y or other.y2 <= self.y)


@dataclass
class Portal:
    """
    Portal: Opening through mate wall connecting two bays (slots).

    In physical construction, this is a cutout in the structural wall
    where two boxes join together. For a 1BR unit, this portal allows
    movement between the two slots (BAY_A and BAY_B) that form the unit.

    Constraints:
    - Preferred width: 8' (creates open feel)
    - Maximum width: 15' (structural limit)
    - Minimum width: 3' (accessibility)
    - Maximum 1 portal per mate wall
    """
    portal_id: str
    mate_wall_id: str
    position_ft: float  # Y-position along mate wall (distance from north edge)
    width_ft: float
    connects: Tuple[str, str]  # (bay_id_1, bay_id_2) - the two slots being connected


@dataclass
class PlacedBlock:
    template_id: str
    category: str
    rect: Rect
    rotation: int  # 0, 90, 180, 270
    mirror: str  # 'none', 'x', 'y', 'both'
    bay_id: str
    ports: List[Point]  # Absolute positions of plumbing ports
    door_zones: List[Dict]  # Transformed door zones
    is_parametric: bool = False  # Can this block expand to fill space?
    min_size: Tuple[float, float] = (0, 0)  # Template minimum size
    actual_size: Tuple[float, float] = (0, 0)  # Actual placed size
    

class BlocksEngine:
    def __init__(self):
        self.templates = []
        self.wall_types = []
        self.archetypes = {}
        self.scoring_config = {}
        self.mate_wall_rules = {}
        self.scenario = {}
        
    def load_data(self, data_dir: Path, scenario_file: str = None):
        """
        Load all JSON configuration files.

        Args:
            data_dir: Root directory containing libraries, archetypes, etc.
            scenario_file: Optional scenario file name (e.g. "1BR_STD_2BAY_Entry-L.json")
                          If not provided, defaults to example_scenario_box_12_9x55_two_bays.json
        """
        with open(data_dir / 'libraries' / 'block_templates_micro.json') as f:
            self.templates = json.load(f)
        with open(data_dir / 'libraries' / 'wall_types.json') as f:
            self.wall_types = json.load(f)
        with open(data_dir / 'archetypes' / 'archetypes_starter.json') as f:
            arch_data = json.load(f)
            self.archetypes = {a['id']: a for a in arch_data['archetypes']}
        with open(data_dir / 'scoring' / 'scoring_v1.json') as f:
            self.scoring_config = json.load(f)
        with open(data_dir / 'rules' / 'mate_wall_rules.json') as f:
            self.mate_wall_rules = json.load(f)

        # Load scenario - use provided file or default
        if scenario_file:
            scenario_path = data_dir / 'examples' / scenario_file
        else:
            scenario_path = data_dir / 'examples' / 'example_scenario_box_12_9x55_two_bays.json'

        with open(scenario_path) as f:
            self.scenario = json.load(f)
    
    # =========================================================================
    # PHASE 1: CIRCULATION ALLOCATION (FIRST - before placing ANY rooms)
    # =========================================================================

    def allocate_all_circulation(self, scenario: Dict, bay_a: Rect, bay_b: Rect,
                                 bedroom: PlacedBlock = None) -> Tuple[Rect, Rect, Rect, Portal]:
        """
        Allocate ALL circulation before placing any rooms (per guidance doc).

        CIRCULATION-FIRST STRATEGY:
        Phase 1: Reserve all circulation space
        Phase 2: Place rooms adjacent to circulation
        Phase 3: Expand parametric rooms into remaining space

        This prevents the common mistake of placing rooms first and then
        realizing there's no way to walk between them.

        CIRCULATION ELEMENTS:
        1. Entry vestibule: Landing inside unit door (3'×3' minimum)
           - Door opens from building corridor (outside packout wall)
           - Into one of the bays (BAY_A or BAY_B depending on layout)

        2. Bay hallways: Internal circulation "traffic areas" (3' wide)
           - Not formal hallways, more like circulation zones
           - Run along mate wall edges to keep wet blocks against packout
           - Connect entry to all rooms and to portal

        3. Portal: Opening through mate wall connecting bays
           - Where Box 1 and Box 2 join in physical construction
           - 8' preferred width (open plan feel)
           - Allows movement between the two slots forming the unit

        PACKOUT WALL CONCEPT:
        - North edge (y=0) in current scenario
        - Demising wall between slot and building corridor
        - Contains MEP chases for plumbing, electrical, HVAC
        - Wet blocks (kitchen, bathroom, laundry) must be near this wall

        Returns: (entry_vestibule, bay_a_hallway, bay_b_hallway, portal)
        """
        # Entry vestibule - inside unit door from building corridor
        entry_zone_id = scenario['entry']['zone_id']
        entry_bay = bay_a if entry_zone_id == 'BAY_A' else bay_b
        entry_vestibule = self.allocate_entry_vestibule(scenario, entry_bay)

        # BAY_A internal circulation - along mate wall (east edge), 3' wide
        # Runs full depth of bay to provide access to all rooms
        hallway_width = 3.0
        bay_a_hallway = Rect(
            x=bay_a.x2 - hallway_width,  # Along east edge (mate wall side)
            y=bay_a.y,
            w=hallway_width,
            h=bay_a.h
        )

        # BAY_B internal circulation - along mate wall (west edge), 3' wide
        # Mirrors BAY_A hallway on opposite side of mate wall
        bay_b_hallway = Rect(
            x=bay_b.x,  # Along west edge (mate wall side)
            y=bay_b.y,
            w=hallway_width,
            h=bay_b.h
        )

        # Portal - opening through mate wall (where Box 1 and Box 2 join)
        # Positioned to align with bedroom if it exists, for direct access
        mate_wall = next(b for b in scenario['boundaries'] if b['type'] == 'mate_wall')
        portal = self.place_portal(mate_wall, entry_vestibule, bedroom)

        return entry_vestibule, bay_a_hallway, bay_b_hallway, portal

    # =========================================================================
    # PHASE 2: WET CLUSTER PLACEMENT (fixture-driven, flexible sizing)
    # =========================================================================

    def place_wet_blocks_flexible(self, templates_needed: Dict,
                                   bay_a: Rect, bay_b: Rect,
                                   bay_a_hallway: Rect, bay_b_hallway: Rect,
                                   packout_edge: str,
                                   entry_bay_id: str = "BAY_B") -> Tuple[PlacedBlock, PlacedBlock]:
        """
        Place kitchen and bathroom with FLEXIBLE sizing based on available space.

        WHY WET BLOCKS GO FIRST:
        Plumbing is expensive to run horizontally. In modular construction,
        the PACKOUT WALL contains MEP chases that connect to building systems.
        Wet blocks (kitchen, bathroom, laundry) MUST be positioned close to
        this wall to minimize plumbing runs.

        PACKOUT WALL = SLOT-TO-CORRIDOR INTERFACE:
        - Physical: Demising wall between living slot and building hallway
        - MEP: Contains vertical chases for water supply, waste, electrical
        - Layout: North edge (y=0) in current scenario
        - Constraint: Plumbing fixtures must be within 8-16' of packout

        PLACEMENT STRATEGY (entry-bay-aware):
        Entry-R (entry in BAY_B):
          - Kitchen: BAY_A northwest corner
          - Bathroom: BAY_B northeast corner (near entry)

        Entry-L (entry in BAY_A):
          - Kitchen: BAY_A northwest corner (near entry)
          - Bathroom: BAY_A east side (near entry)

        PARAMETRIC SIZING:
        - Kitchen WIDTH is flexible: Adapts to (bay_width - hallway_width)
          * Bay: 12.75', Hallway: 3.0' → Kitchen: 9.75' (not template's 10')
        - Bathroom SIZE varies by unit type: 5×8 (studio) vs 9×6 (1BR+)
        - Templates define IDEAL sizes, actual placement adapts to constraints

        Args:
            entry_bay_id: "BAY_A" (Entry-L) or "BAY_B" (Entry-R)

        Returns: (kitchen_block, bathroom_block)
        """
        placed_blocks = []

        # KITCHEN - placed in OPPOSITE bay from entry (mirror flip logic)
        # Entry-R (entry in BAY_B) → Kitchen in BAY_A
        # Entry-L (entry in BAY_A) → Kitchen in BAY_B
        kitchen_bay_id = 'BAY_A' if entry_bay_id == 'BAY_B' else 'BAY_B'
        kitchen_bay = bay_a if kitchen_bay_id == 'BAY_A' else bay_b
        kitchen_hallway = bay_a_hallway if kitchen_bay_id == 'BAY_A' else bay_b_hallway

        kitchen_template = templates_needed['kitchen']
        kitchen_template_w = kitchen_template['clear_footprint_ft']['w']  # 10' (ideal)
        kitchen_l = kitchen_template['clear_footprint_ft']['l']  # 10'

        # Calculate kitchen width to leave 3' hallway
        available_width = kitchen_bay.w - kitchen_hallway.w
        kitchen_w = min(available_width, kitchen_template_w)

        # Place kitchen in correct corner based on entry side (mirror flip)
        # Entry-R: Kitchen at WEST edge of BAY_A (before hallway)
        # Entry-L: Kitchen at EAST edge of BAY_B (after hallway)
        if entry_bay_id == 'BAY_B':
            # Entry-R: Kitchen at WEST edge (before hallway)
            kitchen_x = kitchen_bay.x
        else:
            # Entry-L: Kitchen at EAST edge (after hallway, pushed right)
            kitchen_x = kitchen_bay.x + kitchen_hallway.w

        kitchen_rect = Rect(x=kitchen_x, y=0.0, w=kitchen_w, h=kitchen_l)

        # Calculate plumbing port position (originally E edge, now N after rotation)
        kitchen_port = Point(kitchen_x + kitchen_l / 2.0, 0.0)  # At packout wall

        kitchen_block = PlacedBlock(
            template_id=kitchen_template['id'],
            category='kitchen',
            rect=kitchen_rect,
            rotation=90,  # Rotated to place plumbing on North
            mirror='none',
            bay_id=kitchen_bay_id,
            ports=[kitchen_port],
            door_zones=[],  # Kitchen can be open to living
            is_parametric=True,  # WIDTH IS PARAMETRIC
            min_size=(kitchen_template_w, kitchen_l),  # Template ideal: 10×10
            actual_size=(kitchen_w, kitchen_l)  # Actual flexible: 9.75×10
        )
        placed_blocks.append(kitchen_block)

        # BATHROOM - placement depends on entry location
        bathroom_template = templates_needed['bathroom']

        # Determine bathroom size based on unit type (from archetype)
        # Studios get compact 5'×8' (40 sf), 1BR+ get larger 9'×6' (54 sf)
        unit_type = self.scenario.get('archetype_id', '')
        if 'STUDIO' in unit_type.upper():
            bath_w = 5.0
            bath_l = 8.0
        else:
            # 1BR, 2BR, etc. get larger bathroom
            bath_w = 9.0
            bath_l = 6.0

        # Bathroom goes in SAME bay as entry (opposite of kitchen - mirrored)
        # Entry-R (entry in BAY_B) → Bathroom in BAY_B at EAST edge
        # Entry-L (entry in BAY_A) → Bathroom in BAY_A at WEST edge
        bathroom_bay_id = entry_bay_id
        bathroom_bay = bay_a if bathroom_bay_id == 'BAY_A' else bay_b

        # Place bathroom based on which bay
        if entry_bay_id == 'BAY_B':
            # Entry-R: Bathroom at EAST edge
            bath_x = bathroom_bay.x2 - bath_w
        else:
            # Entry-L: Bathroom at WEST edge
            bath_x = bathroom_bay.x
        bath_y = 0.0
        actual_bath_w = bath_w  # 9.0'
        actual_bath_h = bath_l  # 6.0'

        # Bathroom rect with flexible sizing
        bathroom_rect = Rect(x=bath_x, y=bath_y, w=actual_bath_w, h=actual_bath_h)

        # Plumbing port on North edge (packout) for both layouts
        bath_port = Point(bath_x + actual_bath_w / 2.0, 0.0)

        # Bathroom door positioning
        # Entry-R: South edge, centered
        # Entry-L: South edge, at EAST end (southeast corner)
        if entry_bay_id == 'BAY_B':
            bath_door_edge = 'S'
            bath_door_start = 1.5
            bath_door_end = 3.5
        else:
            bath_door_edge = 'S'
            # Position at east end of south edge (southeast corner)
            bath_door_start = actual_bath_w - 2.5  # Near east end (9.0 - 2.5 = 6.5)
            bath_door_end = actual_bath_w - 0.5    # (9.0 - 0.5 = 8.5)

        bath_mirror = 'none'

        # Calculate hinge side (SAME side as nearest perpendicular wall)
        # Door swings TOWARD nearest wall, so hinge is on SAME side as that wall
        # For South edge door: check if door is closer to west or east wall
        door_center = (bath_door_start + bath_door_end) / 2.0
        if bath_door_edge == 'S':
            dist_to_west = door_center - 0
            dist_to_east = actual_bath_w - door_center
            # If west wall is closer, hinge on LEFT (west side, so door ends up parallel to west wall)
            bath_hinge = 'left' if dist_to_west < dist_to_east else 'right'
        else:  # East edge
            # For East edge door: check if door is closer to north or south wall
            dist_to_north = door_center - 0
            dist_to_south = actual_bath_h - door_center
            # If north wall is closer, hinge on TOP (north side, so door ends up parallel to north wall)
            bath_hinge = 'top' if dist_to_north < dist_to_south else 'bottom'

        bathroom_block = PlacedBlock(
            template_id=bathroom_template['id'],
            category='bathroom',
            rect=bathroom_rect,
            rotation=90,  # Rotated to place plumbing on North
            mirror=bath_mirror,
            bay_id=bathroom_bay_id,
            ports=[bath_port],
            door_zones=[{
                'edge': bath_door_edge,
                'zone_start_ft': bath_door_start,
                'zone_end_ft': bath_door_end,
                'swing': 'inward',
                'hinge': bath_hinge  # Hinge toward nearest wall
            }],
            is_parametric=True,  # Size varies by unit type
            min_size=(bathroom_template['clear_footprint_ft']['w'],
                     bathroom_template['clear_footprint_ft']['l']),  # Template: 5×8
            actual_size=(actual_bath_w, actual_bath_h)  # Use actual dimensions (may be swapped)
        )
        placed_blocks.append(bathroom_block)

        return kitchen_block, bathroom_block

    def place_laundry(self, template: Dict, bathroom: PlacedBlock,
                     packout_edge: str, bay: Rect, entry_bay_id: str) -> PlacedBlock:
        """
        Place laundry near bathroom, close to packout for plumbing.

        Strategy:
        - Place adjacent to bathroom (south of it)
        - Entry-L: Against demising wall (mate wall)
        - Entry-R: Right-aligned with bathroom
        - Keep plumbing port near packout (≤8')

        Returns: PlacedBlock with laundry positioned
        """
        laundry_w = template['clear_footprint_ft']['w']  # 3'
        laundry_l = template['clear_footprint_ft']['l']  # 3.5'

        # Place south of bathroom (below it)
        laundry_y = bathroom.rect.y2  # Just below bathroom

        # Align with bathroom edge (mirrors bathroom position)
        if entry_bay_id == 'BAY_B':
            # Entry-R: Right-align with bathroom (at east edge)
            laundry_x = bathroom.rect.x2 - laundry_w
        else:
            # Entry-L: Left-align with bathroom (at west edge)
            laundry_x = bathroom.rect.x

        laundry_rect = Rect(
            x=laundry_x,
            y=laundry_y,
            w=laundry_w,
            h=laundry_l
        )

        # Calculate plumbing port position
        # Template has plumbing on E edge, need to rotate so it faces North (packout)
        # After 90° rotation, E becomes N
        laundry_port = Point(laundry_x + laundry_w / 2.0, laundry_y)

        # Laundry door edge
        # Entry-R: West edge (toward circulation)
        # Entry-L: East edge (toward circulation)
        laundry_door_edge = 'W' if entry_bay_id == 'BAY_B' else 'E'

        # Calculate hinge side (SAME side as nearest perpendicular wall)
        laundry_door_center = (0.25 + 2.75) / 2.0
        if laundry_door_edge == 'W':
            # West edge: check north vs south wall
            dist_to_north = laundry_door_center - 0
            dist_to_south = laundry_l - laundry_door_center
            # If north wall is closer, hinge on TOP (north side, so door ends up parallel to north wall)
            laundry_hinge = 'top' if dist_to_north < dist_to_south else 'bottom'
        else:  # East edge
            # East edge: check north vs south wall
            dist_to_north = laundry_door_center - 0
            dist_to_south = laundry_l - laundry_door_center
            # If north wall is closer, hinge on TOP (north side, so door ends up parallel to north wall)
            laundry_hinge = 'top' if dist_to_north < dist_to_south else 'bottom'

        laundry_block = PlacedBlock(
            template_id=template['id'],
            category='laundry',
            rect=laundry_rect,
            rotation=90,  # Rotate so plumbing faces packout direction
            mirror='none',
            bay_id=bathroom.bay_id,  # Follow bathroom to correct bay
            ports=[laundry_port],
            door_zones=[{
                'edge': laundry_door_edge,  # W for Entry-R, E for Entry-L
                'zone_start_ft': 0.25,
                'zone_end_ft': 2.75,
                'swing': 'outward',  # ALWAYS opens outward (washer/dryer inside)
                'hinge': laundry_hinge  # Hinge toward nearest wall
            }],
            is_parametric=False,
            min_size=(laundry_w, laundry_l),
            actual_size=(laundry_w, laundry_l)
        )

        return laundry_block

    def place_closet(self, bedroom: PlacedBlock, bay: Rect) -> PlacedBlock:
        """
        Place reach-in closet inside bedroom.

        Strategy:
        - Entry-R: Closet at EAST edge of BAY_B
        - Entry-L: Closet at WEST edge of BAY_A
        - Standard width 2' × length varies

        Returns: PlacedBlock with closet positioned
        """
        closet_width = 2.0  # Standard closet depth (running along wall)
        closet_length = 6.0  # Reasonable length for walk-in section

        # Closet position mirrors bathroom position
        if bedroom.bay_id == 'BAY_B':
            # Entry-R: Closet at EAST edge
            closet_x = min(bedroom.rect.x2 - closet_width, bay.x2 - closet_width)
        else:
            # Entry-L: Closet at WEST edge
            closet_x = bay.x
        closet_y = bedroom.rect.y  # Start at bedroom north edge

        closet_rect = Rect(
            x=closet_x,
            y=closet_y,
            w=closet_width,
            h=closet_length
        )

        closet_block = PlacedBlock(
            template_id='CLOSET_REACH_IN',  # Custom ID
            category='closet',
            rect=closet_rect,
            rotation=0,
            mirror='none',
            bay_id=bedroom.bay_id,  # Same bay as bedroom (mirrored)
            ports=[],
            door_zones=[],  # Closet has sliding/folding doors, not a swinging door zone
            is_parametric=False,
            min_size=(closet_width, closet_length),
            actual_size=(closet_width, closet_length)
        )

        return closet_block

    # =========================================================================
    # PHASE 2: ENTRY + PORTAL
    # =========================================================================

    def allocate_entry_vestibule(self, scenario: Dict, bay: Rect) -> Rect:
        """
        Allocate 3'×3' entry vestibule inside entry door.

        ENTRY DOOR LOCATION:
        The entry door is the unit's connection to the building corridor.
        It's located on the PACKOUT WALL (slot-to-corridor interface).

        Physical construction:
        - Building corridor runs along north side of boxes
        - Each unit has one entry door through its packout wall
        - Door opens FROM corridor INTO unit (into one of the bays)

        Current scenario:
        - Entry on NORTH edge (y=0) = packout wall
        - Entry in BAY_B (15-18' from west edge)
        - Door opens southward into unit

        Entry vestibule provides:
        - Landing space inside door (code requirement)
        - Transition zone from corridor to unit interior
        - Minimum 3'×3' to allow door swing + person standing

        Entry door is defined in scenario['entry']:
        - zone_id: which bay the door enters (BAY_A or BAY_B)
        - edge: which edge (N=packout/corridor, S=exterior, E/W=sides)
        - door_zone: start_ft and end_ft along that edge

        Returns: Rect representing the vestibule space inside the unit
        """
        entry = scenario['entry']
        edge = entry['edge']
        door_start = entry['door_zone']['start_ft']
        door_end = entry['door_zone']['end_ft']

        # Calculate door center
        door_center = (door_start + door_end) / 2.0

        # Vestibule is 3' × 3'
        vestibule_size = 3.0

        # Position vestibule based on entry edge
        if edge == 'N':
            # Entry on North edge (corridor/packout wall at top, y=0)
            # Vestibule extends inward (southward) from the entry
            vestibule_x = door_center - vestibule_size / 2.0
            vestibule_y = bay.y  # Start at North edge (y=0)

            # Ensure vestibule doesn't extend outside bay bounds
            vestibule_x = max(bay.x, min(vestibule_x, bay.x2 - vestibule_size))

        elif edge == 'S':
            # Entry on South edge (bottom, exterior side)
            vestibule_x = door_center - vestibule_size / 2.0
            vestibule_y = bay.y2 - vestibule_size
            vestibule_x = max(bay.x, min(vestibule_x, bay.x2 - vestibule_size))

        elif edge == 'E':
            # Entry on East edge (right side)
            vestibule_x = bay.x2 - vestibule_size
            vestibule_y = door_center - vestibule_size / 2.0
            vestibule_y = max(bay.y, min(vestibule_y, bay.y2 - vestibule_size))

        elif edge == 'W':
            # Entry on West edge (left side)
            vestibule_x = bay.x
            vestibule_y = door_center - vestibule_size / 2.0
            vestibule_y = max(bay.y, min(vestibule_y, bay.y2 - vestibule_size))

        return Rect(vestibule_x, vestibule_y, vestibule_size, vestibule_size)
    
    def allocate_bay_a_hallway(self, bay: Rect, vestibule: Rect) -> Rect:
        """
        Allocate 3' wide primary hallway in BAY_A.

        Hallway should:
        - Run along the corridor/packout wall (North edge)
        - Be 3' wide (extends southward from y=0)
        - Span the full width of the bay (x-direction)
        - Provide access to all rooms in BAY_A

        Returns: Rect representing the hallway
        """
        hallway_width = 3.0

        # Hallway runs horizontally along the North edge (corridor/packout wall)
        hallway_x = bay.x  # Start at bay west edge
        hallway_y = bay.y  # At North edge (y=0)
        hallway_w = bay.w  # Extend full width of bay
        hallway_h = hallway_width  # 3' wide (extends southward)

        return Rect(hallway_x, hallway_y, hallway_w, hallway_h)
    
    def place_portal(self, mate_wall_boundary: Dict,
                     entry_vestibule: Rect, bedroom: PlacedBlock = None) -> Portal:
        """
        Place portal in mate wall connecting BAY_A to BAY_B.

        MATE WALL = BOX JOIN POINT:
        In physical construction, the mate wall is where two modular boxes
        physically connect. For a 1BR unit requiring 2 slots:
        - Box 1 contains SLOT A-1 (becomes BAY_A in layout)
        - Box 2 contains SLOT A-2 (becomes BAY_B in layout)
        - Mate wall is at x=12.75' where the boxes join
        - Portal is the opening cut through this structural wall

        PORTAL PURPOSE:
        - Allows movement between the two slots forming the unit
        - Creates visual connection for open-plan feel
        - Balance: wider = more open, narrower = more structural wall

        PORTAL CONSTRAINTS (from mate_wall_rules.json):
        - Preferred width: 8' (good openness without compromising structure)
        - Absolute maximum: 15' (structural integrity limit)
        - Minimum: 3' (accessibility requirement)
        - Maximum 1 portal per mate wall (structural constraint)

        PORTAL POSITIONING:
        - Start 2' below packout wall (y=2.0) for structural integrity
        - 8' portal opening (y=2.0 to y=10.0)
        - Maintains solid mate wall section at corridor edge
        - Position is Y-coordinate along mate wall (distance from north edge)

        Returns: Portal object with position and width
        """
        # Use preferred width of 8' for good openness and flow
        portal_width = 8.0

        # Get mate wall line geometry
        line = mate_wall_boundary['line_ft']
        mate_wall_start_y = line['y1']
        mate_wall_end_y = line['y2']

        # Position portal 2' below packout wall for structural section
        # This creates: 2' solid wall | 8' portal | bedroom below
        portal_position = mate_wall_start_y + 2.0  # Always at y=2.0

        # Ensure portal fits within mate wall bounds
        portal_position = max(mate_wall_start_y,
                             min(portal_position, mate_wall_end_y - portal_width))

        # Create portal connecting the two bays
        between_zones = mate_wall_boundary['between_zones']

        return Portal(
            portal_id='PORTAL_AB',
            mate_wall_id=mate_wall_boundary['id'],
            position_ft=portal_position,
            width_ft=portal_width,
            connects=(between_zones[0], between_zones[1])
        )
    
    def allocate_bay_b_hallway(self, bay: Rect, portal: Portal) -> Rect:
        """
        Allocate 3' wide hallway in BAY_B from portal to bedroom.

        Hallway should:
        - Run along the corridor/packout wall (North edge)
        - Be 3' wide (extends southward from y=0)
        - Span the full width of the bay (x-direction)
        - Provide access to bedroom door

        Returns: Rect representing the hallway
        """
        hallway_width = 3.0

        # Hallway runs horizontally along the North edge (corridor/packout wall)
        hallway_x = bay.x  # Start at bay west edge (mate wall)
        hallway_y = bay.y  # At North edge (y=0)
        hallway_w = bay.w  # Extend full width of bay
        hallway_h = hallway_width  # 3' wide (extends southward)

        return Rect(hallway_x, hallway_y, hallway_w, hallway_h)
    
    # =========================================================================
    # PHASE 3: BEDROOM PLACEMENT (PARAMETRIC)
    # =========================================================================
    
    def place_bedroom(self, template: Dict, bay: Rect,
                     exterior_edge: str, bathroom: PlacedBlock,
                     laundry: PlacedBlock = None) -> PlacedBlock:
        """
        Place bedroom in BAY_B with parametric sizing to fill available space.

        Constraints:
        - One edge must align to exterior (for egress window)
        - PARAMETRIC: Expand to fill available space below bathroom
        - Door on west side (accessible from circulation)

        Strategy:
        - Place below bathroom (south of it)
        - Fill full bay width (parametric)
        - Align East edge to exterior for egress

        Returns: PlacedBlock with is_parametric=True, actual_size set
        """
        # Template minimums
        template_w = template['clear_footprint_ft']['w']  # 12'
        template_l = template['clear_footprint_ft']['l']  # 14'

        # Calculate available space
        # Bedroom starts at y=10.0 (after 2' solid mate wall + 8' portal)
        # This ensures portal opening is above bedroom, with structural wall at top
        bedroom_y_start = 10.0  # After 2' wall (y=0-2) + 8' portal (y=2-10)

        bedroom_y_end = bay.y2  # To end of bay (y=25)
        bedroom_length = bedroom_y_end - bedroom_y_start

        # Bedroom fills available bay width (parametric)
        # Width is from bay start to bay end, respecting boundary
        bedroom_width = bay.x2 - bay.x  # Actual available width in bay

        # Position: x from bay start to bay end, y below bathroom
        bedroom_rect = Rect(
            x=bay.x,  # Start at bay edge
            y=bedroom_y_start,  # Below bathroom (y=10)
            w=bedroom_width,  # Parametric width (12.75')
            h=bedroom_length  # Parametric length (15')
        )

        # Bedroom door positioning
        # Entry-R: North edge, centered
        # Entry-L: North edge, at EAST end (northeast corner)
        if bathroom.bay_id == 'BAY_B':
            door_edge = 'N'
            door_start = 2.0
            door_end = 4.5
        else:
            door_edge = 'N'
            # Position at east end of north edge (northeast corner)
            door_start = bedroom_width - 3.0  # Near east end (12.75 - 3.0 = 9.75)
            door_end = bedroom_width - 0.5    # (12.75 - 0.5 = 12.25)

        # Calculate hinge side (SAME side as nearest perpendicular wall)
        # For North edge door: check if door is closer to west or east wall
        door_center = (door_start + door_end) / 2.0
        dist_to_west = door_center - 0
        dist_to_east = bedroom_width - door_center
        # If west wall is closer, hinge on LEFT (west side, so door ends up parallel to west wall)
        bedroom_hinge = 'left' if dist_to_west < dist_to_east else 'right'

        door_zone = {
            'edge': door_edge,
            'zone_start_ft': door_start,
            'zone_end_ft': door_end,
            'swing': 'inward',
            'hinge': bedroom_hinge  # Hinge toward nearest wall
        }

        bedroom_mirror = 'none'

        bedroom_block = PlacedBlock(
            template_id=template['id'],
            category='bedroom_primary',
            rect=bedroom_rect,
            rotation=0,  # No rotation needed
            mirror=bedroom_mirror,  # Mirror for Entry-L
            bay_id=bathroom.bay_id,  # Same bay as bathroom (mirrored)
            ports=[],  # No plumbing
            door_zones=[door_zone],
            is_parametric=True,  # Expanded beyond template minimums
            min_size=(template_w, template_l),  # Original minimums
            actual_size=(bedroom_width, bedroom_length)  # Actual parametric size
        )

        return bedroom_block
    
    # =========================================================================
    # PHASE 4: LIVING SPACE FILL
    # =========================================================================
    
    def calculate_remaining_space(self, bay: Rect, bay_id: str,
                                  placed_blocks: List[PlacedBlock]) -> float:
        """
        Calculate area remaining in bay after blocks are placed.

        Returns: Area in square feet available for living space
        """
        bay_area = bay.area

        # Subtract area of placed blocks in this bay
        used_area = sum(block.rect.area for block in placed_blocks if block.bay_id == bay_id)

        remaining = bay_area - used_area
        return remaining

    def expand_living(self, template: Dict, bay: Rect,
                     kitchen: PlacedBlock, placed_blocks: List[PlacedBlock]) -> PlacedBlock:
        """
        Expand living space to fill all remaining area in BAY_A.

        Living should:
        - Fill everything not occupied by kitchen/bathroom/laundry
        - Be open to kitchen (no doors)
        - Parametric sizing

        Strategy:
        - Place below all other blocks in kitchen's bay
        - Extends from max(y2) of bay blocks to end of bay
        - Full bay width

        Returns: PlacedBlock with living filling remaining space
        """
        # Template minimums
        template_w = template['clear_footprint_ft']['w']  # 12'
        template_l = template['clear_footprint_ft']['l']  # 15'

        # Find the maximum y2 value of all blocks in this bay to avoid collisions
        # Living goes in same bay as kitchen (mirrored layout)
        bay_blocks = [b for b in placed_blocks if b.bay_id == kitchen.bay_id]
        if bay_blocks:
            living_y_start = max(b.rect.y2 for b in bay_blocks)
        else:
            living_y_start = kitchen.rect.y2  # Fallback to below kitchen

        living_y_end = bay.y2  # To end of bay (y=25)
        living_length = living_y_end - living_y_start

        # Living fills full bay width
        living_width = bay.w  # 12.75'

        living_rect = Rect(
            x=bay.x,  # Start at bay west edge
            y=living_y_start,  # Below all blocks in this bay
            w=living_width,  # Parametric width (12.75')
            h=living_length  # Parametric length (15')
        )

        living_block = PlacedBlock(
            template_id=template['id'],
            category='living',
            rect=living_rect,
            rotation=0,
            mirror='none',
            bay_id=kitchen.bay_id,  # Same bay as kitchen (mirrored)
            ports=[],  # No plumbing
            door_zones=[],  # Open to kitchen, no doors
            is_parametric=True,  # Expanded beyond template minimums
            min_size=(template_w, template_l),  # Original minimums
            actual_size=(living_width, living_length)  # Actual parametric size
        )

        return living_block
    
    # =========================================================================
    # PHASE 5: HALLWAY CALCULATION (LAST!)
    # =========================================================================

    def calculate_hallways(self, placed_blocks: List[PlacedBlock],
                          entry_vestibule: Rect, portal: Portal,
                          bay_a: Rect, bay_b: Rect) -> List[Rect]:
        """
        Calculate hallway paths connecting entry to all rooms.

        Strategy:
        - Hallways run along mate wall in both bays
        - Connect entry to all room doors
        - Portal provides passage between bays

        Returns: List of hallway Rects
        """
        hallways = []

        # Find kitchen and bathroom to determine available space
        kitchen = next((b for b in placed_blocks if b.category == 'kitchen'), None)
        bathroom = next((b for b in placed_blocks if b.category == 'bathroom'), None)

        # BAY_B Hallway - along mate wall from entry to bedroom
        # Runs from mate wall (x=12.75) eastward
        bay_b_hall_width = 3.0
        bay_b_hall_x = bay_b.x  # Start at mate wall (12.75)
        bay_b_hall_y = entry_vestibule.y2  # Below entry vestibule (y=3)
        bay_b_hall_h = bay_b.y2 - bay_b_hall_y  # To end of bay (y=25)

        bay_b_hallway = Rect(
            x=bay_b_hall_x,
            y=bay_b_hall_y,
            w=bay_b_hall_width,
            h=bay_b_hall_h
        )
        hallways.append(bay_b_hallway)

        # BAY_A Hallway - along mate wall from portal to rooms
        # Space between kitchen east edge and mate wall
        if kitchen:
            bay_a_hall_x = kitchen.rect.x2  # East of kitchen (x=10)
            bay_a_hall_w = bay_a.x2 - bay_a_hall_x  # To mate wall (12.75 - 10 = 2.75')
        else:
            bay_a_hall_x = bay_a.x2 - 3.0
            bay_a_hall_w = 3.0

        bay_a_hallway = Rect(
            x=bay_a_hall_x,
            y=bay_a.y,  # From north edge
            w=bay_a_hall_w,
            h=bay_a.h  # Full length
        )
        hallways.append(bay_a_hallway)

        return hallways

    # =========================================================================
    # PHASE 6: CIRCULATION VALIDATION
    # =========================================================================
    
    def build_circulation_graph(self, placed_blocks: List[PlacedBlock],
                               circulation_paths: List[Rect],
                               portal: Portal) -> Dict:
        """
        Build graph showing how spaces connect.

        Returns: Graph dictionary with nodes and edges
        """
        nodes = ['entry']
        edges = []

        # Identify circulation zones
        bay_b_hall = next((c for c in circulation_paths if c.x >= 12.75 and c != circulation_paths[0]), None)
        bay_a_hall = next((c for c in circulation_paths if c.x < 12.75 and c != circulation_paths[0]), None)
        entry_vestibule = circulation_paths[0] if circulation_paths else None

        # Entry connects to hallway in its bay
        if entry_vestibule and entry_vestibule.x >= 12.75:
            # Entry in BAY_B
            nodes.append('bay_b_hall')
            edges.append(('entry', 'bay_b_hall'))
        else:
            # Entry in BAY_A
            nodes.append('bay_a_hall')
            edges.append(('entry', 'bay_a_hall'))

        # Portal connects the bays
        if portal:
            nodes.append('portal')
            edges.append(('bay_b_hall', 'portal'))
            edges.append(('portal', 'bay_a_hall'))

        # Rooms accessible from hallways
        for block in placed_blocks:
            node_name = block.category

            if block.bay_id == 'BAY_A':
                # Rooms in BAY_A accessible from BAY_A hallway
                if 'bay_a_hall' not in nodes:
                    nodes.append('bay_a_hall')
                nodes.append(node_name)
                edges.append(('bay_a_hall', node_name))

            elif block.bay_id == 'BAY_B':
                # Rooms in BAY_B accessible from BAY_B hallway
                if 'bay_b_hall' not in nodes:
                    nodes.append('bay_b_hall')
                nodes.append(node_name)
                edges.append(('bay_b_hall', node_name))

        return {
            'nodes': nodes,
            'edges': edges
        }

    def validate_circulation(self, graph: Dict, archetype: Dict,
                           circulation_paths: List[Rect]) -> List[str]:
        """
        Validate that all required rooms are reachable from entry.

        Returns: List of error messages (empty if all OK)
        """
        errors = []

        # Build adjacency list for path finding
        adjacency = {}
        for node in graph['nodes']:
            adjacency[node] = []

        for edge in graph['edges']:
            # Add both directions (bidirectional)
            adjacency[edge[0]].append(edge[1])
            adjacency[edge[1]].append(edge[0])

        # BFS to find reachable rooms from entry
        def is_reachable(start: str, target: str) -> bool:
            if start not in adjacency or target not in adjacency:
                return False

            visited = set()
            queue = [start]
            visited.add(start)

            while queue:
                current = queue.pop(0)
                if current == target:
                    return True

                for neighbor in adjacency.get(current, []):
                    if neighbor not in visited:
                        visited.add(neighbor)
                        queue.append(neighbor)

            return False

        # Check each required room is reachable
        for req in archetype['required_templates']:
            category = req['category']
            if not is_reachable('entry', category):
                errors.append(f"{category} not reachable from entry")

        # Check hallway widths
        for i, circ in enumerate(circulation_paths):
            if circ.w < 3.0:
                errors.append(f"Circulation path {i+1}: width {circ.w:.2f}' < 3.0' minimum (may be acceptable for kitchen adjacency)")

        return errors
    
    # =========================================================================
    # LAYOUT GENERATION (Orchestrates all phases)
    # =========================================================================
    
    def place_blocks_circulation_first(self) -> Tuple[List[PlacedBlock],
                                                      List[Rect],
                                                      Portal,
                                                      List[str]]:
        """
        Main layout generation using circulation-first strategy.

        DESIGN PHILOSOPHY:
        "You can't place rooms until you know how people move through the space."

        This method orchestrates the entire layout process in six phases,
        following the circulation-first principle that prevents unbuildable
        layouts where rooms block access to other rooms.

        PHASES:
        1. Allocate ALL circulation (entry, hallways, portal) - FIRST
        2. Place wet cluster (kitchen, bathroom, laundry) near packout wall
        3. Place bedroom(s) with egress to exterior wall
        4. Fill remaining space with living area (parametric expansion)
        5. Validate all constraints (plumbing, egress, circulation, collisions)
        6. Generate outputs (JSON, SVG visualization)

        BAY/SLOT MAPPING:
        This method works with BAYS (abstract planning regions) that map 1:1
        to SLOTS in the physical modular construction system:

        - BAY_A (12.75×25) = Slot A-1 from Box 1 (north side of box hallway)
        - BAY_B (12.75×25) = Slot A-2 from Box 2 (north side of box hallway)
        - Mate wall (x=12.75) = Where Box 1 and Box 2 physically join
        - Packout wall (y=0) = Demising wall between slot and building corridor

        For a 1BR unit, these 2 adjacent slots are connected by a portal
        through the mate wall, forming one continuous living space spanning
        two modular boxes.

        INPUT:
        Reads from self.scenario (loaded from example_scenario_*.json):
        - zones: Bay geometries (rect definitions)
        - packout: MEP interface walls (plumbing constraint)
        - entry: Unit door location (from building corridor)
        - boundaries: Mate walls (box join points)

        OUTPUT:
        Returns: (placed_blocks, circulation_paths, portal, diagnostics)
        - placed_blocks: All rooms with positions, sizes, rotations
        - circulation_paths: Traffic areas (hallways, entry vestibule)
        - portal: Opening through mate wall connecting bays
        - diagnostics: Human-readable status messages
        """
        archetype_id = self.scenario['archetype_id']
        archetype = self.archetypes[archetype_id]

        diagnostics = []
        diagnostics.append(f"Archetype: {archetype_id}")

        # Get bay geometries
        bays = {zone['id']: Rect(
            zone['rect_ft']['x'],
            zone['rect_ft']['y'],
            zone['rect_ft']['w'],
            zone['rect_ft']['l']
        ) for zone in self.scenario['zones']}

        bay_a = bays['BAY_A']
        bay_b = bays['BAY_B']

        # DETECT ENTRY BAY to determine room placement strategy
        entry_bay_id = self.scenario['entry']['zone_id']
        flow_direction = self.scenario.get('flow', 'Entry-R')  # Entry-R or Entry-L
        diagnostics.append(f"Flow direction: {flow_direction} (Entry in {entry_bay_id})")

        # Get packout configuration (now an array)
        packouts = self.scenario.get('packout', [])
        if isinstance(packouts, dict):
            # Handle old format (single packout)
            packouts = [packouts]

        # Get entry bay packout (for wet cluster placement in Phase 2)
        entry_bay_packout = next((p for p in packouts if p['zone_id'] == entry_bay_id), None)
        packout_edge = entry_bay_packout['edge'] if entry_bay_packout else 'N'
        
        # Get templates needed
        templates_needed = {}
        for req in archetype['required_templates']:
            category = req['category']
            template_id = req['template_ids'][0]
            template = next(t for t in self.templates if t['id'] == template_id)
            templates_needed[category] = template
        
        placed_blocks = []
        circulation_paths = []
        portal = None

        # =====================================================================
        # PHASE 1: ALL CIRCULATION (FIRST - per guidance doc!)
        # =====================================================================
        diagnostics.append("\n=== PHASE 1: Circulation Allocation (ALL of it, before any rooms) ===")

        try:
            # Allocate ALL circulation before placing any rooms
            entry_vestibule, bay_a_hallway, bay_b_hallway, portal = self.allocate_all_circulation(
                self.scenario, bay_a, bay_b, bedroom=None
            )

            circulation_paths.extend([entry_vestibule, bay_a_hallway, bay_b_hallway])

            diagnostics.append(f"✓ Entry vestibule: {entry_vestibule.w:.1f}'×{entry_vestibule.h:.1f}' @ ({entry_vestibule.x:.1f}, {entry_vestibule.y:.1f})")
            diagnostics.append(f"✓ BAY_A hallway: {bay_a_hallway.w:.1f}' wide × {bay_a_hallway.h:.1f}' long")
            diagnostics.append(f"✓ BAY_B hallway: {bay_b_hallway.w:.1f}' wide × {bay_b_hallway.h:.1f}' long")
            diagnostics.append(f"✓ Portal: {portal.width_ft:.1f}' wide @ y={portal.position_ft:.1f}")
            diagnostics.append(f"   → ALL circulation allocated BEFORE placing rooms")

        except Exception as e:
            diagnostics.append(f"❌ Phase 1 error: {str(e)}")
            import traceback
            diagnostics.append(traceback.format_exc())
            return placed_blocks, circulation_paths, None, diagnostics

        # =====================================================================
        # PHASE 2: WET CLUSTER (fixture-driven, flexible sizing)
        # =====================================================================
        diagnostics.append("\n=== PHASE 2: Wet Cluster (Kitchen, Bathroom, Laundry) ===")

        try:
            # Determine which bays to use based on entry location
            if entry_bay_id == "BAY_A":
                # Entry-L: wet blocks in BAY_A (entry bay), bedroom in BAY_B (far bay)
                wet_bay = bay_a
                bedroom_bay = bay_b
                wet_hallway = bay_a_hallway
            else:
                # Entry-R: kitchen in BAY_A, bathroom/bedroom in BAY_B (entry bay)
                wet_bay = bay_a
                bedroom_bay = bay_b
                wet_hallway = bay_a_hallway

            # Place wet blocks with FLEXIBLE sizing
            kitchen, bathroom = self.place_wet_blocks_flexible(
                templates_needed, bay_a, bay_b, bay_a_hallway, bay_b_hallway, packout_edge, entry_bay_id
            )
            placed_blocks.extend([kitchen, bathroom])

            diagnostics.append(f"✓ Kitchen: {kitchen.rect.w:.1f}'×{kitchen.rect.h:.1f}' in {kitchen.bay_id} @ ({kitchen.rect.x:.1f}, {kitchen.rect.y:.1f}) - PARAMETRIC width")
            if kitchen.is_parametric:
                diagnostics.append(f"   Template: {kitchen.min_size[0]:.1f}'×{kitchen.min_size[1]:.1f}' → Actual: {kitchen.actual_size[0]:.1f}'×{kitchen.actual_size[1]:.1f}'")
            diagnostics.append(f"✓ Bathroom: {bathroom.rect.w:.1f}'×{bathroom.rect.h:.1f}' in {bathroom.bay_id} @ ({bathroom.rect.x:.1f}, {bathroom.rect.y:.1f}) - NE corner")

            # Laundry - adjacent to bathroom
            bathroom_bay = bay_a if bathroom.bay_id == 'BAY_A' else bay_b
            laundry = self.place_laundry(
                templates_needed['laundry'],
                bathroom,
                packout_edge,
                bathroom_bay,
                entry_bay_id
            )
            placed_blocks.append(laundry)
            diagnostics.append(f"✓ Laundry: {laundry.rect.w:.1f}'×{laundry.rect.h:.1f}' in {laundry.bay_id} @ ({laundry.rect.x:.1f}, {laundry.rect.y:.1f}) - adjacent to bathroom")

        except Exception as e:
            diagnostics.append(f"❌ Phase 2 error: {str(e)}")
            import traceback
            diagnostics.append(traceback.format_exc())
            return placed_blocks, circulation_paths, portal, diagnostics

        # =====================================================================
        # PHASE 3: BEDROOM + CLOSET (parametric)
        # =====================================================================
        diagnostics.append("\n=== PHASE 3: Bedroom + Closet ===")

        try:
            # Bedroom - below laundry, parametric sizing
            # Bedroom goes in SAME bay as bathroom/laundry (mirrored)
            bedroom_bay = bay_a if bathroom.bay_id == 'BAY_A' else bay_b
            exterior_edge = self.scenario['egress']['exterior_edges'][0]
            bedroom = self.place_bedroom(
                templates_needed['bedroom_primary'],
                bedroom_bay,
                exterior_edge,
                bathroom,
                laundry  # Pass laundry so bedroom starts below it
            )
            placed_blocks.append(bedroom)
            diagnostics.append(f"✓ Bedroom: {bedroom.actual_size[0]:.1f}'×{bedroom.actual_size[1]:.1f}' (parametric, fills space below laundry)")
            diagnostics.append(f"   Template minimum: {bedroom.min_size[0]:.1f}'×{bedroom.min_size[1]:.1f}'")
            diagnostics.append(f"   Egress edge: {exterior_edge} (exterior wall)")

            # Closet - inside bedroom
            closet = self.place_closet(bedroom, bedroom_bay)
            placed_blocks.append(closet)
            diagnostics.append(f"✓ Closet: {closet.rect.w:.1f}'×{closet.rect.h:.1f}' inside bedroom @ ({closet.rect.x:.1f}, {closet.rect.y:.1f})")

        except Exception as e:
            diagnostics.append(f"❌ Phase 3 error: {str(e)}")
            import traceback
            diagnostics.append(traceback.format_exc())

        # =====================================================================
        # PHASE 4: LIVING SPACE FILL
        # =====================================================================
        diagnostics.append("\n=== PHASE 4: Living Space Fill ===")

        try:
            # Living goes in SAME bay as kitchen (opposite of bedroom - mirrored)
            living_bay = bay_a if kitchen.bay_id == 'BAY_A' else bay_b
            living = self.expand_living(
                templates_needed['living'],
                living_bay,
                kitchen,  # Pass kitchen for reference
                placed_blocks  # Pass all blocks to find actual start position
            )
            placed_blocks.append(living)

            # Calculate space efficiency
            remaining_space = self.calculate_remaining_space(living_bay, kitchen.bay_id, placed_blocks)
            living_bay_utilization = ((living_bay.area - remaining_space) / living_bay.area) * 100

            diagnostics.append(f"✓ Living: {living.actual_size[0]:.1f}'×{living.actual_size[1]:.1f}' (parametric, fills space below kitchen)")
            diagnostics.append(f"   Template minimum: {living.min_size[0]:.1f}'×{living.min_size[1]:.1f}'")
            diagnostics.append(f"   {kitchen.bay_id} utilization: {living_bay_utilization:.1f}% (remaining: {remaining_space:.1f} sf)")

        except Exception as e:
            diagnostics.append(f"❌ Phase 4 error: {str(e)}")
            import traceback
            diagnostics.append(traceback.format_exc())

        # =====================================================================
        # PHASE 5: CIRCULATION VALIDATION
        # =====================================================================
        diagnostics.append("\n=== PHASE 5: Circulation Validation ===")

        try:
            graph = self.build_circulation_graph(placed_blocks, circulation_paths, portal)
            errors = self.validate_circulation(graph, archetype, circulation_paths)

            diagnostics.append(f"Circulation graph: {len(graph['nodes'])} nodes, {len(graph['edges'])} connections")
            diagnostics.append(f"Nodes: {', '.join(graph['nodes'])}")

            if errors:
                diagnostics.append("\nCirculation issues:")
                for err in errors:
                    diagnostics.append(f"  ⚠️  {err}")
            else:
                diagnostics.append("\n✓ All rooms reachable from entry")
                diagnostics.append("✓ All required circulation paths validated")

        except Exception as e:
            diagnostics.append(f"❌ Phase 6 error: {str(e)}")
            import traceback
            diagnostics.append(traceback.format_exc())
        
        return placed_blocks, circulation_paths, portal, diagnostics
    
    # =========================================================================
    # VALIDATION (Keep from v3 - still works)
    # =========================================================================
    
    def validate_constraints(self, placed_blocks: List[PlacedBlock]) -> Dict[str, any]:
        """Validate all constraints for the placed blocks"""
        results = {
            'packout_distances': {},
            'egress_check': {},
            'collision_check': True,
            'bay_containment': True,
            'errors': []
        }
        
        if not placed_blocks:
            results['errors'].append("No blocks placed yet")
            return results
        
        # Get packout configuration (now an array with entries for each bay)
        packouts = self.scenario.get('packout', [])
        if isinstance(packouts, dict):
            # Handle old format (single packout)
            packouts = [packouts]
        
        # Check plumbing distances to packout
        for block in placed_blocks:
            if block.ports:
                # Find the packout for this block's bay
                block_packout = next((p for p in packouts if p['zone_id'] == block.bay_id), None)
                if not block_packout:
                    continue

                bay = next(z for z in self.scenario['zones'] if z['id'] == block.bay_id)
                bay_rect = Rect(bay['rect_ft']['x'], bay['rect_ft']['y'],
                              bay['rect_ft']['w'], bay['rect_ft']['l'])

                # Get packout edge position
                packout_edge = block_packout['edge']
                if packout_edge == 'N':
                    packout_line_y = bay_rect.y
                elif packout_edge == 'S':
                    packout_line_y = bay_rect.y2
                elif packout_edge == 'E':
                    packout_line_x = bay_rect.x2
                elif packout_edge == 'W':
                    packout_line_x = bay_rect.x

                for port in block.ports:
                    # Calculate distance based on packout edge
                    if packout_edge in ['N', 'S']:
                        dist = abs(port.y - packout_line_y)
                    else:
                        dist = abs(port.x - packout_line_x)

                    results['packout_distances'][block.category] = dist

                    # Get max allowed from template
                    template = next(t for t in self.templates if t['id'] == block.template_id)
                    max_dist = template['constraints']['packout']['max_distance_ft']

                    if dist > max_dist:
                        results['errors'].append(
                            f"{block.category}: plumbing port {dist:.1f}ft from packout (max: {max_dist}ft)"
                        )
        
        # Check egress for bedrooms
        for block in placed_blocks:
            if 'bedroom' in block.category:
                template = next(t for t in self.templates if t['id'] == block.template_id)
                if template['constraints']['egress_window_required']:
                    # Find the bay this bedroom is in
                    bay = next(z for z in self.scenario['zones'] if z['id'] == block.bay_id)
                    bay_rect = Rect(bay['rect_ft']['x'], bay['rect_ft']['y'],
                                   bay['rect_ft']['w'], bay['rect_ft']['l'])

                    # Get exterior edges from scenario
                    egress_config = self.scenario.get('egress', {})
                    exterior_edges = egress_config.get('exterior_edges', [])

                    # Check if bedroom aligns to any exterior edge
                    egress_aligned = False
                    for edge in exterior_edges:
                        if edge == 'E' and abs(block.rect.x2 - bay_rect.x2) < 0.1:
                            egress_aligned = True
                        elif edge == 'W' and abs(block.rect.x - bay_rect.x) < 0.1:
                            egress_aligned = True
                        elif edge == 'N' and abs(block.rect.y - bay_rect.y) < 0.1:
                            egress_aligned = True
                        elif edge == 'S' and abs(block.rect.y2 - bay_rect.y2) < 0.1:
                            egress_aligned = True

                    if egress_aligned:
                        results['egress_check'][block.category] = 'PASS'
                    else:
                        results['egress_check'][block.category] = 'FAIL'
                        results['errors'].append(
                            f"{block.category}: egress edge not aligned to exterior"
                        )
        
        # Check collisions
        for i, b1 in enumerate(placed_blocks):
            for b2 in placed_blocks[i+1:]:
                if b1.rect.intersects(b2.rect):
                    # Allow closet inside bedroom (closets are interior features)
                    if (b1.category == 'closet' and 'bedroom' in b2.category) or \
                       (b2.category == 'closet' and 'bedroom' in b1.category):
                        continue  # This is acceptable

                    results['collision_check'] = False
                    results['errors'].append(
                        f"Collision: {b1.category} and {b2.category}"
                    )
        
        # Check bay containment
        for block in placed_blocks:
            bay = next(z for z in self.scenario['zones'] if z['id'] == block.bay_id)
            bay_rect = Rect(bay['rect_ft']['x'], bay['rect_ft']['y'],
                          bay['rect_ft']['w'], bay['rect_ft']['l'])
            
            if not (block.rect.x >= bay_rect.x and block.rect.x2 <= bay_rect.x2 and
                   block.rect.y >= bay_rect.y and block.rect.y2 <= bay_rect.y2):
                results['bay_containment'] = False
                results['errors'].append(
                    f"{block.category}: extends outside {block.bay_id}"
                )
        
        return results
    
    # =========================================================================
    # VISUALIZATION
    # =========================================================================
    
    def render_layout_svg(self, placed_blocks: List[PlacedBlock],
                          circulation_paths: List[Rect],
                          portal: Optional[Portal],
                          validation: Dict) -> str:
        """
        Render enhanced layout visualization with:
        1. Rooms vs Areas distinction (solid walls vs dashed borders)
        2. Door swing indicators
        3. Circulation flow paths with arrows (no "HALL" labels)
        """

        all_zones = self.scenario['zones']
        max_x = max(z['rect_ft']['x'] + z['rect_ft']['w'] for z in all_zones)
        max_y = max(z['rect_ft']['y'] + z['rect_ft']['l'] for z in all_zones)

        scale = 12
        margin_side = 40
        margin_top = 70  # Extra space at top for title and corridor
        validation_height = 250
        svg_w = int(max_x * scale + 2 * margin_side)
        svg_h = int(max_y * scale + margin_top + margin_side + validation_height)

        svg = []
        svg.append(f'<svg width="{svg_w}" height="{svg_h}" xmlns="http://www.w3.org/2000/svg">')

        # Title at the very top
        svg.append(f'<text x="{svg_w/2}" y="20" text-anchor="middle" font-size="14" font-weight="bold">'
                  f'{self.scenario["scenario_id"]} - v4</text>')

        # Corridor label below title
        svg.append(f'<rect x="{margin_side}" y="30" width="{max_x * scale}" height="20" '
                  f'fill="#ffeb99" stroke="#cc9900" stroke-width="1"/>')
        svg.append(f'<text x="{svg_w/2}" y="43" text-anchor="middle" font-size="11" '
                  f'font-weight="bold" fill="#996600">CORRIDOR (Packout/Entry)</text>')

        # Draw bays (lighter, as background)
        for zone in self.scenario['zones']:
            rect = zone['rect_ft']
            x = margin_side + rect['x'] * scale
            y = margin_top + rect['y'] * scale
            w = rect['w'] * scale
            h = rect['l'] * scale

            color = '#f8f8f8' if zone['id'] == 'BAY_A' else '#f8f8f8'
            svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" '
                      f'fill="{color}" stroke="none"/>')
            # Position bay labels lower (y+50) to avoid overlap with corridor box
            svg.append(f'<text x="{x+10}" y="{y+50}" font-size="11" font-weight="bold" fill="#999">'
                      f'{zone["id"]}</text>')

        # Draw thick demising walls (perimeter - not part of unit interior)
        # These are structural walls that define the unit boundary
        unit_x = margin_side
        unit_y = margin_top
        unit_w = max_x * scale
        unit_h = max_y * scale

        # North wall (packout wall - along corridor)
        svg.append(f'<line x1="{unit_x}" y1="{unit_y}" x2="{unit_x+unit_w}" y2="{unit_y}" '
                  f'stroke="#444" stroke-width="8"/>')

        # South wall (exterior)
        svg.append(f'<line x1="{unit_x}" y1="{unit_y+unit_h}" x2="{unit_x+unit_w}" y2="{unit_y+unit_h}" '
                  f'stroke="#444" stroke-width="8"/>')

        # West wall (exterior - BAY_A)
        svg.append(f'<line x1="{unit_x}" y1="{unit_y}" x2="{unit_x}" y2="{unit_y+unit_h}" '
                  f'stroke="#444" stroke-width="8"/>')

        # East wall (exterior - BAY_B)
        svg.append(f'<line x1="{unit_x+unit_w}" y1="{unit_y}" x2="{unit_x+unit_w}" y2="{unit_y+unit_h}" '
                  f'stroke="#444" stroke-width="8"/>')

        # Draw mate wall (structural wall between boxes - thicker and solid)
        for boundary in self.scenario['boundaries']:
            if boundary['type'] == 'mate_wall':
                line = boundary['line_ft']
                x1 = margin_side + line['x1'] * scale
                y1 = margin_top + line['y1'] * scale
                x2 = margin_side + line['x2'] * scale
                y2 = margin_top + line['y2'] * scale

                # Draw full mate wall as thick solid line
                svg.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
                          f'stroke="#444" stroke-width="8"/>')

        # Draw circulation flow paths (semi-transparent overlay, no labels)
        for circ_path in circulation_paths:
            x = margin_side + circ_path.x * scale
            y = margin_top + circ_path.y * scale
            w = circ_path.w * scale
            h = circ_path.h * scale

            # Shaded flow path (subtle)
            svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" '
                      f'fill="#d4e6f1" stroke="none" opacity="0.4"/>')

        # Draw portal opening (cutout in thick mate wall)
        if portal:
            # Portal is an opening in the mate wall
            px = margin_side + 12.75 * scale  # Mate wall x position
            py = margin_top + portal.position_ft * scale
            pw = portal.width_ft * scale

            # Portal opening - draw as white/light cutout in the thick wall
            svg.append(f'<rect x="{px-4}" y="{py}" width="8" height="{pw}" '
                      f'fill="#f8f8f8" stroke="#7fb3d5" stroke-width="2"/>')

            # Flow arrow through portal
            arrow_y = py + pw/2
            svg.append(f'<line x1="{px-20}" y1="{arrow_y}" x2="{px+20}" y2="{arrow_y}" '
                      f'stroke="#2874a6" stroke-width="2" marker-end="url(#arrowhead)"/>')

            svg.append(f'<text x="{px+25}" y="{arrow_y+4}" font-size="9" fill="#2874a6">'
                      f'Portal {portal.width_ft}\'</text>')

        # Define arrowhead marker for flow arrows
        svg.insert(1, '<defs><marker id="arrowhead" markerWidth="10" markerHeight="7" '
                      'refX="9" refY="3.5" orient="auto">'
                      '<polygon points="0 0, 10 3.5, 0 7" fill="#2874a6" />'
                      '</marker></defs>')

        # Category definitions: ROOMS have solid walls, AREAS have dashed borders
        ROOMS = {'bathroom', 'laundry', 'bedroom_primary', 'closet'}
        AREAS = {'kitchen', 'living'}

        # Draw placed blocks with differentiated styling
        colors = {
            'bathroom': '#ff99cc',
            'kitchen': '#ffcc99',
            'laundry': '#99ccff',
            'bedroom_primary': '#ccffcc',
            'living': '#ffffcc',
            'closet': '#e6ccff'
        }

        for block in placed_blocks:
            x = margin_side + block.rect.x * scale
            y = margin_top + block.rect.y * scale
            w = block.rect.w * scale
            h = block.rect.h * scale

            color = colors.get(block.category, '#dddddd')

            # Differentiate rooms vs areas
            if block.category in ROOMS:
                # ROOMS: Solid thick walls
                svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" '
                          f'fill="{color}" stroke="#333" stroke-width="3"/>')
            else:
                # AREAS: Dashed borders (open concept)
                svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" '
                          f'fill="{color}" stroke="#666" stroke-width="1.5" '
                          f'stroke-dasharray="6,3" opacity="0.8"/>')

            label = block.category.replace('_', ' ').title()
            svg.append(f'<text x="{x+w/2}" y="{y+h/2}" text-anchor="middle" '
                      f'font-size="10" font-weight="bold">{label}</text>')

            # Show actual vs minimum size if parametric
            if block.is_parametric:
                svg.append(f'<text x="{x+w/2}" y="{y+h/2+12}" text-anchor="middle" '
                          f'font-size="9" fill="#666">{block.actual_size[0]:.1f}\'×{block.actual_size[1]:.1f}\' (P)</text>')
            else:
                svg.append(f'<text x="{x+w/2}" y="{y+h/2+12}" text-anchor="middle" '
                          f'font-size="9">{block.rect.w:.1f}\'×{block.rect.h:.1f}\'</text>')

            # Draw doors with swing arcs (only for rooms with door_zones)
            if block.door_zones and block.category in ROOMS:
                for door in block.door_zones:
                    edge = door.get('edge', '')
                    zone_start = door.get('zone_start_ft', 0)
                    zone_end = door.get('zone_end_ft', 0)
                    swing = door.get('swing', 'inward')  # 'inward' or 'outward'
                    hinge = door.get('hinge', 'left')  # 'left'/'right' for N/S, 'top'/'bottom' for E/W
                    door_width_ft = zone_end - zone_start
                    door_center = (zone_start + zone_end) / 2.0

                    # Calculate door position based on edge
                    if edge == 'N':
                        # Door on north edge (top)
                        door_x = x + zone_start * scale
                        door_y = y
                        gap_w = door_width_ft * scale
                        # Door gap
                        svg.append(f'<line x1="{door_x}" y1="{door_y}" x2="{door_x+gap_w}" y2="{door_y}" '
                                  f'stroke="{color}" stroke-width="3"/>')

                        # Door swing visualization - 90 degree arc around hinge
                        arc_r = door_width_ft * scale
                        if hinge == 'left':
                            # Hinge on left side of opening
                            hinge_x = door_x
                            hinge_y = door_y
                            free_x = door_x + gap_w
                            free_y = door_y

                            if swing == 'outward':
                                # 90° rotation outward (north): free edge goes from right of hinge to above hinge
                                end_x = hinge_x
                                end_y = hinge_y - gap_w
                                svg.append(f'<path d="M {free_x},{free_y} A {arc_r},{arc_r} 0 0 0 {end_x},{end_y}" '
                                          f'stroke="#333" stroke-width="1.5" fill="none" stroke-dasharray="4,2"/>')
                            else:
                                # 90° rotation inward (south): free edge goes from right of hinge to below hinge
                                end_x = hinge_x
                                end_y = hinge_y + gap_w
                                svg.append(f'<path d="M {free_x},{free_y} A {arc_r},{arc_r} 0 0 1 {end_x},{end_y}" '
                                          f'stroke="#333" stroke-width="1.5" fill="none" stroke-dasharray="4,2"/>')

                            # Door in open position
                            svg.append(f'<line x1="{hinge_x}" y1="{hinge_y}" x2="{end_x}" y2="{end_y}" '
                                      f'stroke="#333" stroke-width="1" opacity="0.6"/>')
                            svg.append(f'<circle cx="{hinge_x}" cy="{hinge_y}" r="3" fill="#333"/>')

                        else:  # hinge == 'right'
                            # Hinge on right side of opening
                            hinge_x = door_x + gap_w
                            hinge_y = door_y
                            free_x = door_x
                            free_y = door_y

                            if swing == 'outward':
                                # 90° rotation outward (north): free edge goes from left of hinge to above hinge
                                end_x = hinge_x
                                end_y = hinge_y - gap_w
                                svg.append(f'<path d="M {free_x},{free_y} A {arc_r},{arc_r} 0 0 1 {end_x},{end_y}" '
                                          f'stroke="#333" stroke-width="1.5" fill="none" stroke-dasharray="4,2"/>')
                            else:
                                # 90° rotation inward (south): free edge goes from left of hinge to below hinge
                                end_x = hinge_x
                                end_y = hinge_y + gap_w
                                svg.append(f'<path d="M {free_x},{free_y} A {arc_r},{arc_r} 0 0 0 {end_x},{end_y}" '
                                          f'stroke="#333" stroke-width="1.5" fill="none" stroke-dasharray="4,2"/>')

                            # Door in open position
                            svg.append(f'<line x1="{hinge_x}" y1="{hinge_y}" x2="{end_x}" y2="{end_y}" '
                                      f'stroke="#333" stroke-width="1" opacity="0.6"/>')
                            svg.append(f'<circle cx="{hinge_x}" cy="{hinge_y}" r="3" fill="#333"/>')

                    elif edge == 'S':
                        # Door on south edge (bottom)
                        door_x = x + zone_start * scale
                        door_y = y + h
                        gap_w = door_width_ft * scale
                        svg.append(f'<line x1="{door_x}" y1="{door_y}" x2="{door_x+gap_w}" y2="{door_y}" '
                                  f'stroke="{color}" stroke-width="3"/>')

                        # Door swing visualization - 90 degree arc around hinge
                        arc_r = door_width_ft * scale
                        if hinge == 'left':
                            # Hinge on left side of opening
                            hinge_x = door_x
                            hinge_y = door_y
                            free_x = door_x + gap_w
                            free_y = door_y

                            if swing == 'outward':
                                # 90° rotation outward (south): free edge goes from right of hinge to below hinge
                                end_x = hinge_x
                                end_y = hinge_y + gap_w
                                svg.append(f'<path d="M {free_x},{free_y} A {arc_r},{arc_r} 0 0 1 {end_x},{end_y}" '
                                          f'stroke="#333" stroke-width="1.5" fill="none" stroke-dasharray="4,2"/>')
                            else:
                                # 90° rotation inward (north): free edge goes from right of hinge to above hinge
                                end_x = hinge_x
                                end_y = hinge_y - gap_w
                                svg.append(f'<path d="M {free_x},{free_y} A {arc_r},{arc_r} 0 0 0 {end_x},{end_y}" '
                                          f'stroke="#333" stroke-width="1.5" fill="none" stroke-dasharray="4,2"/>')

                            # Door in open position
                            svg.append(f'<line x1="{hinge_x}" y1="{hinge_y}" x2="{end_x}" y2="{end_y}" '
                                      f'stroke="#333" stroke-width="1" opacity="0.6"/>')
                            svg.append(f'<circle cx="{hinge_x}" cy="{hinge_y}" r="3" fill="#333"/>')

                        else:  # hinge == 'right'
                            # Hinge on right side of opening
                            hinge_x = door_x + gap_w
                            hinge_y = door_y
                            free_x = door_x
                            free_y = door_y

                            if swing == 'outward':
                                # 90° rotation outward (south): free edge goes from left of hinge to below hinge
                                end_x = hinge_x
                                end_y = hinge_y + gap_w
                                svg.append(f'<path d="M {free_x},{free_y} A {arc_r},{arc_r} 0 0 0 {end_x},{end_y}" '
                                          f'stroke="#333" stroke-width="1.5" fill="none" stroke-dasharray="4,2"/>')
                            else:
                                # 90° rotation inward (north): free edge goes from left of hinge to above hinge
                                end_x = hinge_x
                                end_y = hinge_y - gap_w
                                svg.append(f'<path d="M {free_x},{free_y} A {arc_r},{arc_r} 0 0 1 {end_x},{end_y}" '
                                          f'stroke="#333" stroke-width="1.5" fill="none" stroke-dasharray="4,2"/>')

                            # Door in open position
                            svg.append(f'<line x1="{hinge_x}" y1="{hinge_y}" x2="{end_x}" y2="{end_y}" '
                                      f'stroke="#333" stroke-width="1" opacity="0.6"/>')
                            svg.append(f'<circle cx="{hinge_x}" cy="{hinge_y}" r="3" fill="#333"/>')

                    elif edge == 'E':
                        # Door on east edge (right)
                        door_x = x + w
                        door_y = y + zone_start * scale
                        gap_h = door_width_ft * scale
                        svg.append(f'<line x1="{door_x}" y1="{door_y}" x2="{door_x}" y2="{door_y+gap_h}" '
                                  f'stroke="{color}" stroke-width="3"/>')

                        # Door swing visualization - 90 degree arc around hinge
                        arc_r = door_width_ft * scale
                        if hinge == 'top':
                            # Hinge on top side of opening
                            hinge_x = door_x
                            hinge_y = door_y
                            free_x = door_x
                            free_y = door_y + gap_h

                            if swing == 'outward':
                                # 90° rotation outward (east): free edge goes from below hinge to right of hinge
                                end_x = hinge_x + gap_h
                                end_y = hinge_y
                                svg.append(f'<path d="M {free_x},{free_y} A {arc_r},{arc_r} 0 0 0 {end_x},{end_y}" '
                                          f'stroke="#333" stroke-width="1.5" fill="none" stroke-dasharray="4,2"/>')
                            else:
                                # 90° rotation inward (west): free edge goes from below hinge to left of hinge
                                end_x = hinge_x - gap_h
                                end_y = hinge_y
                                svg.append(f'<path d="M {free_x},{free_y} A {arc_r},{arc_r} 0 0 1 {end_x},{end_y}" '
                                          f'stroke="#333" stroke-width="1.5" fill="none" stroke-dasharray="4,2"/>')

                            # Door in open position
                            svg.append(f'<line x1="{hinge_x}" y1="{hinge_y}" x2="{end_x}" y2="{end_y}" '
                                      f'stroke="#333" stroke-width="1" opacity="0.6"/>')
                            svg.append(f'<circle cx="{hinge_x}" cy="{hinge_y}" r="3" fill="#333"/>')

                        else:  # hinge == 'bottom'
                            # Hinge on bottom side of opening
                            hinge_x = door_x
                            hinge_y = door_y + gap_h
                            free_x = door_x
                            free_y = door_y

                            if swing == 'outward':
                                # 90° rotation outward (east): free edge goes from above hinge to right of hinge
                                end_x = hinge_x + gap_h
                                end_y = hinge_y
                                svg.append(f'<path d="M {free_x},{free_y} A {arc_r},{arc_r} 0 0 1 {end_x},{end_y}" '
                                          f'stroke="#333" stroke-width="1.5" fill="none" stroke-dasharray="4,2"/>')
                            else:
                                # 90° rotation inward (west): free edge goes from above hinge to left of hinge
                                end_x = hinge_x - gap_h
                                end_y = hinge_y
                                svg.append(f'<path d="M {free_x},{free_y} A {arc_r},{arc_r} 0 0 0 {end_x},{end_y}" '
                                          f'stroke="#333" stroke-width="1.5" fill="none" stroke-dasharray="4,2"/>')

                            # Door in open position
                            svg.append(f'<line x1="{hinge_x}" y1="{hinge_y}" x2="{end_x}" y2="{end_y}" '
                                      f'stroke="#333" stroke-width="1" opacity="0.6"/>')
                            svg.append(f'<circle cx="{hinge_x}" cy="{hinge_y}" r="3" fill="#333"/>')

                    elif edge == 'W':
                        # Door on west edge (left)
                        door_x = x
                        door_y = y + zone_start * scale
                        gap_h = door_width_ft * scale
                        svg.append(f'<line x1="{door_x}" y1="{door_y}" x2="{door_x}" y2="{door_y+gap_h}" '
                                  f'stroke="{color}" stroke-width="3"/>')

                        # Door swing visualization - 90 degree arc around hinge
                        arc_r = door_width_ft * scale
                        if hinge == 'top':
                            # Hinge on top side of opening
                            hinge_x = door_x
                            hinge_y = door_y
                            free_x = door_x
                            free_y = door_y + gap_h

                            if swing == 'outward':
                                # 90° rotation outward (west): free edge goes from below hinge to left of hinge
                                end_x = hinge_x - gap_h
                                end_y = hinge_y
                                svg.append(f'<path d="M {free_x},{free_y} A {arc_r},{arc_r} 0 0 1 {end_x},{end_y}" '
                                          f'stroke="#333" stroke-width="1.5" fill="none" stroke-dasharray="4,2"/>')
                            else:
                                # 90° rotation inward (east): free edge goes from below hinge to right of hinge
                                end_x = hinge_x + gap_h
                                end_y = hinge_y
                                svg.append(f'<path d="M {free_x},{free_y} A {arc_r},{arc_r} 0 0 0 {end_x},{end_y}" '
                                          f'stroke="#333" stroke-width="1.5" fill="none" stroke-dasharray="4,2"/>')

                            # Door in open position
                            svg.append(f'<line x1="{hinge_x}" y1="{hinge_y}" x2="{end_x}" y2="{end_y}" '
                                      f'stroke="#333" stroke-width="1" opacity="0.6"/>')
                            svg.append(f'<circle cx="{hinge_x}" cy="{hinge_y}" r="3" fill="#333"/>')

                        else:  # hinge == 'bottom'
                            # Hinge on bottom side of opening
                            hinge_x = door_x
                            hinge_y = door_y + gap_h
                            free_x = door_x
                            free_y = door_y

                            if swing == 'outward':
                                # 90° rotation outward (west): free edge goes from above hinge to left of hinge
                                end_x = hinge_x - gap_h
                                end_y = hinge_y
                                svg.append(f'<path d="M {free_x},{free_y} A {arc_r},{arc_r} 0 0 0 {end_x},{end_y}" '
                                          f'stroke="#333" stroke-width="1.5" fill="none" stroke-dasharray="4,2"/>')
                            else:
                                # 90° rotation inward (east): free edge goes from above hinge to right of hinge
                                end_x = hinge_x + gap_h
                                end_y = hinge_y
                                svg.append(f'<path d="M {free_x},{free_y} A {arc_r},{arc_r} 0 0 1 {end_x},{end_y}" '
                                          f'stroke="#333" stroke-width="1.5" fill="none" stroke-dasharray="4,2"/>')

                            # Door in open position
                            svg.append(f'<line x1="{hinge_x}" y1="{hinge_y}" x2="{end_x}" y2="{end_y}" '
                                      f'stroke="#333" stroke-width="1" opacity="0.6"/>')
                            svg.append(f'<circle cx="{hinge_x}" cy="{hinge_y}" r="3" fill="#333"/>')

            # Draw plumbing ports
            for port in block.ports:
                px = margin_side + port.x * scale
                py = margin_top + port.y * scale
                svg.append(f'<circle cx="{px}" cy="{py}" r="4" fill="#0066cc" stroke="white"/>')

        # Draw entry door with prominent marker
        entry = self.scenario.get('entry')
        if entry:
            edge = entry['edge']
            door_start = entry['door_zone']['start_ft']
            door_end = entry['door_zone']['end_ft']

            if edge == 'N':
                # Door on North edge (top) - entry from corridor
                dx1 = margin_side + door_start * scale
                dx2 = margin_side + door_end * scale
                dy = margin_top
                door_mid = (dx1 + dx2) / 2

                # Entry door indicator (thicker, with marker)
                svg.append(f'<line x1="{dx1}" y1="{dy}" x2="{dx2}" y2="{dy}" '
                          f'stroke="#00aa00" stroke-width="8"/>')

                # Entry marker symbol (⊕)
                svg.append(f'<circle cx="{door_mid}" cy="{dy+20}" r="8" '
                          f'fill="none" stroke="#00aa00" stroke-width="2"/>')
                svg.append(f'<line x1="{door_mid}" y1="{dy+12}" x2="{door_mid}" y2="{dy+28}" '
                          f'stroke="#00aa00" stroke-width="2"/>')
                svg.append(f'<line x1="{door_mid-8}" y1="{dy+20}" x2="{door_mid+8}" y2="{dy+20}" '
                          f'stroke="#00aa00" stroke-width="2"/>')

                svg.append(f'<text x="{door_mid}" y="{dy-5}" text-anchor="middle" '
                          f'font-size="11" font-weight="bold" fill="#00aa00">ENTRY</text>')

                # Entry flow arrow (into unit)
                svg.append(f'<line x1="{door_mid}" y1="{dy+35}" x2="{door_mid}" y2="{dy+60}" '
                          f'stroke="#2874a6" stroke-width="2" marker-end="url(#arrowhead)"/>')

        # Validation results
        y_pos = max_y * scale + margin_top + 50
        svg.append(f'<text x="20" y="{y_pos}" font-size="14" font-weight="bold">Validation Results:</text>')
        y_pos += 20

        if placed_blocks:
            svg.append(f'<text x="20" y="{y_pos}" font-size="12" font-weight="bold">Plumbing Distances:</text>')
            y_pos += 15
            for category, dist in validation.get('packout_distances', {}).items():
                svg.append(f'<text x="30" y="{y_pos}" font-size="10">• {category}: {dist:.1f} ft</text>')
                y_pos += 12

            y_pos += 5
            if validation.get('egress_check'):
                svg.append(f'<text x="20" y="{y_pos}" font-size="12" font-weight="bold">Egress Check:</text>')
                y_pos += 15
                for category, result in validation['egress_check'].items():
                    color = 'green' if result == 'PASS' else 'red'
                    svg.append(f'<text x="30" y="{y_pos}" font-size="10" fill="{color}">• {category}: {result}</text>')
                    y_pos += 12

        y_pos += 10
        if validation.get('errors'):
            svg.append(f'<text x="20" y="{y_pos}" font-size="12" font-weight="bold" fill="red">Issues:</text>')
            y_pos += 15
            for error in validation['errors'][:8]:
                svg.append(f'<text x="30" y="{y_pos}" font-size="10" fill="red">• {error}</text>')
                y_pos += 12
        else:
            if placed_blocks:
                svg.append(f'<text x="20" y="{y_pos}" font-size="12" font-weight="bold" fill="green">✓ All constraints satisfied!</text>')

        svg.append('</svg>')
        return '\n'.join(svg)


def main():
    """
    Run Block Logic v4 implementation.

    This is the entry point for the interior layout engine that generates
    optimized room arrangements for modular housing units.

    PURPOSE:
    Automatically generate buildable interior layouts that:
    - Minimize wasted space (<15% target vs 43% in v3)
    - Ensure all rooms are accessible from entry
    - Respect MEP constraints (plumbing proximity to packout wall)
    - Meet code requirements (egress, circulation widths, door clearances)
    - Adapt to different bay configurations (1BR, 2BR, 3BR archetypes)

    MODULAR CONSTRUCTION CONTEXT:
    This layout engine is designed for modular construction where:
    - Living units are assembled from SLOTS (portions of modular boxes)
    - Each box is 12.75' wide × 50-70' long containing 2 slots + hallway
    - Larger units (1BR+) require multiple adjacent slots from multiple boxes
    - Boxes are joined at MATE WALLS (structural join points)
    - PACKOUT WALLS provide MEP interface to building systems

    The engine currently works independently from the box/slot assignment
    system (parallel development). When integrated, the slot system will
    provide slot assignments and constraints, and this engine will generate
    optimized interior arrangements.

    See docs/BAY_TO_SLOT_MAPPING.md for complete architecture documentation.
    """
    import sys

    # Parse command-line arguments
    scenario_file = None
    if len(sys.argv) > 1:
        scenario_file = sys.argv[1]

    engine = BlocksEngine()
    # Use project root directory
    project_root = Path(__file__).parent
    engine.load_data(project_root, scenario_file=scenario_file)
    
    print("="*70)
    print("BLOCK LOGIC V4 - CIRCULATION-FIRST LAYOUT ENGINE")
    print("="*70)
    print()
    
    # Generate layout using new circulation-first approach
    placed_blocks, circulation_paths, portal, diagnostics = engine.place_blocks_circulation_first()
    
    for diag in diagnostics:
        print(diag)
    print()
    
    if placed_blocks:
        print("Placed blocks:")
        for block in placed_blocks:
            size_info = f"({block.actual_size[0]:.1f}×{block.actual_size[1]:.1f} parametric)" if block.is_parametric else f"{block.rect.w:.1f}×{block.rect.h:.1f}"
            print(f"  • {block.category:20} @ ({block.rect.x:.1f}, {block.rect.y:.1f}) {size_info} in {block.bay_id}")
        print()
    
    # Validate
    validation = engine.validate_constraints(placed_blocks)
    
    if validation.get('packout_distances'):
        print("Plumbing distances from packout:")
        for category, dist in validation['packout_distances'].items():
            print(f"  {category:20} {dist:.1f} ft")
        print()
    
    if validation.get('egress_check'):
        print("Egress check:")
        for category, result in validation['egress_check'].items():
            print(f"  {category:20} {result}")
        print()
    
    if validation.get('errors'):
        print("⚠️  Constraint violations:")
        for error in validation['errors']:
            print(f"  - {error}")
    else:
        if placed_blocks:
            print("✓ All constraints satisfied!")
    print()
    
    # Render with scenario-specific filename
    svg_content = engine.render_layout_svg(placed_blocks, circulation_paths, portal, validation)
    output_dir = Path(__file__).parent
    scenario_id = engine.scenario['scenario_id']
    svg_path = output_dir / f'{scenario_id}.svg'
    with open(svg_path, 'w') as f:
        f.write(svg_content)
    print(f"✓ Layout rendered to {svg_path}")

    # Export JSON with scenario-specific filename
    layout_json = {
        'scenario_id': scenario_id,
        'archetype_id': engine.scenario['archetype_id'],
        'version': 'v4',
        'circulation_paths': [
            {'x': c.x, 'y': c.y, 'w': c.w, 'h': c.h}
            for c in circulation_paths
        ],
        'portal': {
            'position_ft': portal.position_ft,
            'width_ft': portal.width_ft,
            'connects': portal.connects
        } if portal else None,
        'blocks': [
            {
                'template_id': b.template_id,
                'category': b.category,
                'bay_id': b.bay_id,
                'rect': {'x': b.rect.x, 'y': b.rect.y, 'w': b.rect.w, 'h': b.rect.h},
                'is_parametric': b.is_parametric,
                'min_size': b.min_size,
                'actual_size': b.actual_size,
                'rotation': b.rotation
            }
            for b in placed_blocks
        ],
        'validation': validation
    }

    json_path = output_dir / f'{scenario_id}.json'
    with open(json_path, 'w') as f:
        json.dump(layout_json, f, indent=2)
    print(f"✓ Layout exported to {json_path}")
    print()
    print("="*70)
    print("NEXT STEPS:")
    print("1. Implement Phase 1 (circulation allocation)")
    print("2. Implement Phase 2 (wet cluster placement)")
    print("3. Work through Phases 3-6 in order")
    print("See CURSOR_PROMPT.md for detailed guidance")
    print("="*70)


if __name__ == '__main__':
    main()

# Block Logic Package v3 → v4 Update Instructions

## WHAT TO DO

### KEEP (No changes - these are fine)
```
schemas/template_schema_v1.json
libraries/block_templates_micro.json
libraries/wall_types.json
archetypes/archetypes_starter.json
scoring/scoring_v1.json
rules/mate_wall_rules.json
examples/example_scenario_box_12_9x55_two_bays.json
```

### REPLACE (Delete old, use new version)
```
blocks_engine.py  →  DELETE old version, use blocks_engine_v4.py
```

### ADD (New files for v4)
```
docs/ISSUES_TO_FIX.md
docs/SPATIAL_LOGIC.md
docs/REVISED_IMPLEMENTATION.md
CURSOR_PROMPT.md  (root level - this is what you paste into Cursor)
```

### DELETE (Not needed)
```
None - keep everything from v3 for reference
```

---

## DIRECTORY STRUCTURE (After update)

```
Block_Logic_v4/
├── CURSOR_PROMPT.md              ← NEW: Paste this into Cursor
├── blocks_engine_v4.py           ← REPLACED: New version
│
├── docs/                         ← NEW FOLDER
│   ├── ISSUES_TO_FIX.md         ← NEW: What was broken in v3
│   ├── SPATIAL_LOGIC.md         ← NEW: How circulation works
│   └── REVISED_IMPLEMENTATION.md ← NEW: Phase-by-phase build guide
│
├── schemas/
│   └── template_schema_v1.json   (keep)
│
├── libraries/
│   ├── block_templates_micro.json (keep)
│   └── wall_types.json            (keep)
│
├── archetypes/
│   └── archetypes_starter.json    (keep)
│
├── scoring/
│   └── scoring_v1.json            (keep)
│
├── rules/
│   └── mate_wall_rules.json       (keep)
│
└── examples/
    └── example_scenario_box_12_9x55_two_bays.json (keep)
```

---

## STEP-BY-STEP UPDATE PROCESS

1. Create `docs/` folder
2. Add 3 new markdown files to `docs/`
3. Add `CURSOR_PROMPT.md` to root
4. Replace `blocks_engine.py` with `blocks_engine_v4.py`
5. You're done - ready for Cursor

---

## WHAT CHANGED IN V4

**Core Issue**: v3 had valid constraint checking but no circulation strategy

**V4 Fixes**:
- Circulation-first design (entry → bays → rooms)
- Parametric space-filling (no fixed template sizes)
- Portal placement between bays
- Hallway/corridor allocation
- Flow path validation

**Files you'll work with in Cursor**:
- Primary: `blocks_engine_v4.py`
- Reference: All JSON files (unchanged)
- Guidance: 3 docs in `docs/` folder

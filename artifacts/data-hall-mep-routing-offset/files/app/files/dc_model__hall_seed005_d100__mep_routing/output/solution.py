#!/usr/bin/env python3
"""
dc_model hall_seed005_d100 — Data Hall 1 coordinated IFC4 model.

Builds the architectural/equipment background and routes the three overhead
services (telecom cable tray, power busway, chilled-water pipe) in the
under-floor plenum because the drawing set (A-301/A-602) establishes that
the 460 mm sprinkler standoff falls below the 2600 mm minimum clear height,
leaving no code-compliant overhead pathway zone in this hall.

Usage: python solution.py [output/model.ifc]
"""
import sys
import os
import math
import json
import uuid
import ifcopenshell
import ifcopenshell.guid

OUT_PATH = sys.argv[1] if len(sys.argv) > 1 else "output/model.ifc"

# ---------------------------------------------------------------------------
# Deterministic IFC GUIDs
# ---------------------------------------------------------------------------
_guid_counter = 0


def make_guid(key):
    global _guid_counter
    _guid_counter += 1
    u = uuid.uuid5(uuid.NAMESPACE_URL, "dc_model_hall_seed005_d100:" + str(key) + ":" + str(_guid_counter))
    return ifcopenshell.guid.compress(str(u))


# ---------------------------------------------------------------------------
# Drawing data (baked literals read from the seven PNG sheets)
# ---------------------------------------------------------------------------
ROOM_W = 27000.0
ROOM_D = 24000.0
CUTOUT_X = 18600.0
CUTOUT_Y = 15600.0

FF_Z = 0.0
SOFFIT_Z = 3050.0
SLAB_TOP_Z = -600.0
ACCESS_FLOOR_THK = 35.0
ACCESS_FLOOR_BOT_Z = FF_Z - ACCESS_FLOOR_THK  # -35
PLENUM_CLEAR = 565.0
MIN_CLEAR_HEIGHT = 2600.0
SPRINKLER_DEFLECTOR_Z = SOFFIT_Z - 25.4  # 3024.6
SPRINKLER_STANDOFF = 460.0
IN_AISLE_HEAD_Z = 1890.0
CONTAINMENT_ROOF_UNDERSIDE = 2000.0
CONTAINMENT_ROOF_THK = 55.5
CONTAINMENT_ROOF_WIDTH = 1530.0
DOOR_THK = 60.0
DOOR_HEIGHT = 2055.5

COL_SIZE = 500.0
COL_X = [7050.0, 14250.0, 21450.0]
COL_Y = [7050.0, 14250.0, 21450.0]
COLUMNS = [
    (x, y)
    for y in COL_Y
    for x in COL_X
    if not (x > CUTOUT_X and y > CUTOUT_Y)
]

# Equipment sizes (A-601)
RACK_H = 2000.0
CRAH_H = 2000.0
PDU_H = 1959.0
PDU_W = 762.0
PDU_D = 813.0

# Floor tile grid
TILE = 600.0
TILE_COL_OFFSET = 0  # column A at x=0


def tile_col_x(col_letter):
    """Convert A..Z, AA.. tile column label to x of its SW corner (A=0 at x=0)."""
    if len(col_letter) == 1:
        idx = ord(col_letter) - ord("A")
    else:
        # AA = 26, AB = 27, ...
        idx = 26 + (ord(col_letter[0]) - ord("A")) * 26 + (ord(col_letter[1]) - ord("A"))
    return idx * TILE


# Rows: y centreline, depth, front facing, bay sequence (west to east)
# Tokens:
#  ('C', n, type)  n cabinets of type C1/C2/N1/N2
#  ('CU',)         in-row CRAH (600 wide, full cabinet bay)
#  ('SP',)         spare position left empty (600)
#  ('GAP', n)      n omitted 600 bays (n*600)
#  ('CA', width)   cross aisle break, width chosen so common east edge = 12600
ROWS = [
    dict(
        row="A", yc=3000.0, depth=1200.0, y0=2400.0, facing="SOUTH", theta=math.pi,
        first_tile="D05", last_tile="AJ05", ctype="C1", rack_depth=1200.0,
        tokens=[("C", 4, "C1"), ("CU",), ("C", 4, "C1"), ("C", 1, "N1"), ("C", 4, "C1"),
                ("CU",), ("CA", 1600.0), ("C", 7, "C1"), ("SP",), ("CU",), ("C", 6, "C1")],
    ),
    dict(
        row="B", yc=5935.0, depth=1070.0, y0=5400.0, facing="NORTH", theta=0.0,
        first_tile="D10", last_tile="AI10", ctype="C2", rack_depth=1070.0,
        tokens=[("C", 4, "C2"), ("CU",), ("C", 3, "C2"), ("GAP", 2), ("C", 2, "C2"),
                ("C", 2, "N2"), ("CU",), ("CA", 1400.0), ("C", 2, "C2"), ("GAP", 2),
                ("C", 3, "C2"), ("CU",), ("SP",), ("C", 5, "C2"), ("GAP", 2)],
    ),
    dict(
        row="C", yc=8400.0, depth=1200.0, y0=7800.0, facing="SOUTH", theta=math.pi,
        first_tile="D14", last_tile="AH14", ctype="C1", rack_depth=1200.0,
        tokens=[("C", 4, "C1"), ("CU",), ("C", 3, "C1"), ("GAP", 2), ("C", 2, "C1"),
                ("CU",), ("C", 2, "C1"), ("CA", 1800.0), ("C", 1, "N1"), ("GAP", 2),
                ("C", 4, "C1"), ("SP",), ("CU",), ("C", 4, "C1"), ("GAP", 2)],
    ),
    dict(
        row="D", yc=11335.0, depth=1070.0, y0=10800.0, facing="NORTH", theta=0.0,
        first_tile="D19", last_tile="AK19", ctype="C2", rack_depth=1070.0,
        tokens=[("C", 5, "C2"), ("CU",), ("C", 3, "C2"), ("C", 2, "N2"), ("C", 3, "C2"),
                ("CU",), ("CA", 1400.0), ("C", 8, "C2"), ("SP",), ("CU",), ("C", 6, "C2")],
    ),
]

TYPE_DIMS = {
    "C1": (600.0, 1200.0, 2000.0, 42),
    "C2": (600.0, 1070.0, 2000.0, 42),
    "N1": (800.0, 1200.0, 2000.0, 42),
    "N2": (800.0, 1070.0, 2000.0, 42),
}

# Perimeter CRAHs: tag, tile, x0, y0, w, d, front
PERIMETER_CRAHS = [
    ("CRAH-01", "B01", 600.0, 0.0, 1200.0, 900.0, "NORTH"),
    ("CRAH-02", "P01", 9000.0, 0.0, 1200.0, 900.0, "NORTH"),
    ("CRAH-03", "AC01", 16800.0, 0.0, 1200.0, 900.0, "NORTH"),
    ("CRAH-04", "AQ01", 25200.0, 0.0, 1200.0, 900.0, "NORTH"),
]

# PDUs: tag, serves row, tile, x_sw, y_sw, front
# x_sw = east end of served row + 1800 (A-601 tile address, verified on A-101/E-101)
PDUS = [
    dict(tag="PDU-01", row="A", tile="AN05", x0=23400.0, y0=2400.0, front="SOUTH", theta=math.pi),
    dict(tag="PDU-02", row="B", tile="AM10", x0=22800.0, y0=6470.0 - PDU_D, front="NORTH", theta=0.0),
    dict(tag="PDU-03", row="C", tile="AL14", x0=22400.0, y0=7800.0, front="SOUTH", theta=math.pi),
    dict(tag="PDU-04", row="D", tile="AO19", x0=24000.0, y0=11870.0 - PDU_D, front="NORTH", theta=0.0),
]

# Containment CAC-BC: cold aisle between rows B (front y=6470) and C (front y=7800)
AISLE_Y0 = 6470.0
AISLE_Y1 = 7800.0
ROOF_Y0 = (AISLE_Y0 + AISLE_Y1) / 2.0 - CONTAINMENT_ROOF_WIDTH / 2.0  # 6370
ROOF_Y1 = (AISLE_Y0 + AISLE_Y1) / 2.0 + CONTAINMENT_ROOF_WIDTH / 2.0  # 7900
# 4 roof panels split around columns A/B and the cross-aisle break
CONTAINMENT_PANELS = [
    (1800.0, 6800.0),   # west of column A
    (7300.0, 10800.0),  # column A to cross-aisle break (Row C west edge)
    (12600.0, 14000.0), # east side of break to column B
    (14500.0, 21000.0), # east of column B to Row B east end
]
# 4 end doors (placed outside roof panels so they touch without overlapping roof)
CONTAINMENT_DOORS = [
    (1740.0, 1800.0),    # west end
    (10800.0, 10860.0),  # west side of cross-aisle break
    (12540.0, 12600.0),  # east side of cross-aisle break
    (21000.0, 21060.0),  # east end
]

# Sprinkler heads (F-101)
CEILING_HEAD_ROWS = [
    (1250.0, [1250.0, 3750.0, 6250.0, 8750.0, 11250.0, 13750.0, 16250.0, 18750.0, 21250.0, 23750.0, 26250.0]),
    (3750.0, [1250.0, 3750.0, 6250.0, 8750.0, 11250.0, 13750.0, 16250.0, 18750.0, 21250.0, 23750.0, 26250.0]),
    (6250.0, [1250.0, 3750.0, 6250.0, 8750.0, 11250.0, 13750.0, 16250.0, 18750.0, 21250.0, 23750.0, 26250.0]),
    (8750.0, [1250.0, 3750.0, 6250.0, 8750.0, 11250.0, 13750.0, 16250.0, 18750.0, 21250.0, 23750.0, 26250.0]),
    (11250.0, [1250.0, 3750.0, 6250.0, 8750.0, 11250.0, 13750.0, 16250.0, 18750.0, 21250.0, 23750.0, 26250.0]),
    (13750.0, [1250.0, 3750.0, 6250.0, 8750.0, 11250.0, 13750.0, 16250.0, 21250.0]),
    (14350.0, [18750.0, 23750.0, 26250.0]),
    (16250.0, [1250.0, 3750.0, 6250.0, 8750.0, 11250.0, 13750.0, 17350.0]),
    (18750.0, [1250.0, 3750.0, 6250.0, 8750.0, 11250.0, 13750.0, 17350.0]),
    (21250.0, [1250.0, 3750.0, 6250.0, 8750.0, 11250.0, 13750.0, 17350.0]),
    (23750.0, [1250.0, 3750.0, 6250.0, 8750.0, 11250.0, 13750.0, 17350.0]),
]
IN_AISLE_HEAD_X = [2270.0, 4250.0, 6230.0, 7830.0, 10880.0, 13260.0, 15030.0, 16840.0, 18670.0, 20480.0]
IN_AISLE_HEAD_Y = 7135.0  # centre of B/C cold aisle / containment roof

# Service sections and elevations (under-floor plenum, within -600..-55)
TRAY_W = 683.0
TRAY_H = 127.0
BUS_W = 128.0
BUS_H = 147.0
CHW_OD = 168.3  # 114.3 bare OD + 2*25.4 insulation (M-101: 168.3 jacket)
CHW_INSUL = 25.4

# All under-floor, top of tray at -55 = 20 mm below access-floor underside (-35)
TRAY_ZTOP = -55.0
TRAY_ZBOT = TRAY_ZTOP - TRAY_H          # -182
TRAY_ZC = (TRAY_ZTOP + TRAY_ZBOT) / 2.0  # -118.5

BUS_ZTOP = -55.0
BUS_ZBOT = BUS_ZTOP - BUS_H              # -202
BUS_ZC = (BUS_ZTOP + BUS_ZBOT) / 2.0     # -128.5

CHW_ZC = -450.0
CHW_ZTOP = CHW_ZC + CHW_OD / 2.0         # -365.85
CHW_ZBOT = CHW_ZC - CHW_OD / 2.0         # -534.15

ENTRY_X = 0.0
ENTRY_Y = 12500.0

# Final route segment centerlines (start xyz -> end xyz)
# Planar-disjoint tray/busway (>=300 mm clear in x or y everywhere),
# CHW on lower tier (no vertical overlap with tray/busway).
TRAY_SEGMENTS = [
    ((435.0, 12500.0, TRAY_ZC), (1800.0, 12500.0, TRAY_ZC)),   # entry horizontal
    ((1800.0, 12500.0, TRAY_ZC), (1800.0, 9470.0, TRAY_ZC)),   # spine upper
    ((1800.0, 9470.0, TRAY_ZC), (1800.0, 4070.0, TRAY_ZC)),    # spine lower
    ((1800.0, 4070.0, TRAY_ZC), (17800.0, 4070.0, TRAY_ZC)),   # A/B row header
    ((1800.0, 9470.0, TRAY_ZC), (18250.0, 9470.0, TRAY_ZC)),   # C/D row header
]
BUSWAY_SEGMENTS = [
    ((64.0, 12500.0, BUS_ZC), (64.0, 13300.0, BUS_ZC)),        # entry riser/vertical
    ((64.0, 13300.0, BUS_ZC), (18950.0, 13300.0, BUS_ZC)),     # north entry connector
    ((18950.0, 13300.0, BUS_ZC), (18950.0, 10270.0, BUS_ZC)),  # spine upper
    ((18950.0, 10270.0, BUS_ZC), (18950.0, 4870.0, BUS_ZC)),   # spine lower
    ((5500.0, 4870.0, BUS_ZC), (18950.0, 4870.0, BUS_ZC)),     # A/B header west
    ((18950.0, 4870.0, BUS_ZC), (21600.0, 4870.0, BUS_ZC)),    # A/B header east
    ((5500.0, 10270.0, BUS_ZC), (18950.0, 10270.0, BUS_ZC)),   # C/D header west
    ((18950.0, 10270.0, BUS_ZC), (22200.0, 10270.0, BUS_ZC)),  # C/D header east
]
CHW_SEGMENTS = [
    ((0.0, 12500.0, CHW_ZC), (3800.0, 12500.0, CHW_ZC)),       # entry
    ((3800.0, 12500.0, CHW_ZC), (3800.0, 9867.0, CHW_ZC)),     # spine 1
    ((3800.0, 9867.0, CHW_ZC), (3800.0, 7167.0, CHW_ZC)),      # spine 2
    ((3800.0, 7167.0, CHW_ZC), (3800.0, 1500.0, CHW_ZC)),      # spine 3
    ((2800.0, 1500.0, CHW_ZC), (3800.0, 1500.0, CHW_ZC)),      # perimeter/RowA west
    ((3800.0, 1500.0, CHW_ZC), (24200.0, 1500.0, CHW_ZC)),     # perimeter/RowA east
    ((2900.0, 7167.0, CHW_ZC), (3800.0, 7167.0, CHW_ZC)),      # B/C west
    ((3800.0, 7167.0, CHW_ZC), (18500.0, 7167.0, CHW_ZC)),     # B/C east
    ((3800.0, 9867.0, CHW_ZC), (20300.0, 9867.0, CHW_ZC)),     # C/D header
]


# ---------------------------------------------------------------------------
# IFC setup
# ---------------------------------------------------------------------------
f = ifcopenshell.file(schema="IFC4")
f.header.file_name.name = "model.ifc"
f.header.file_name.time_stamp = "2026-07-27T00:00:00"
f.header.file_name.authorization = "dc_model hall_seed005_d100"
f.header.file_name.organization = "Meridian Data Center"
f.header.file_name.preprocessor_version = "ifcopenshell 0.8.4"
f.header.file_name.originating_system = "dc_model solution.py"
f.header.file_name.author = "MEP Coordinator"

length_unit = f.createIfcSIUnit(UnitType="LENGTHUNIT", Prefix="MILLI", Name="METRE")
angle_unit = f.createIfcSIUnit(UnitType="PLANEANGLEUNIT", Name="RADIAN")
units = f.createIfcUnitAssignment([length_unit, angle_unit])

world_origin = f.createIfcCartesianPoint((0.0, 0.0, 0.0))
world_z = f.createIfcDirection((0.0, 0.0, 1.0))
world_x = f.createIfcDirection((1.0, 0.0, 0.0))
world_axis = f.createIfcAxis2Placement3D(world_origin, world_z, world_x)
geom_ctx = f.createIfcGeometricRepresentationContext(
    ContextIdentifier="Model",
    ContextType="Model",
    CoordinateSpaceDimension=3,
    Precision=1e-5,
    WorldCoordinateSystem=world_axis,
    TrueNorth=None,
)
body_ctx = f.createIfcGeometricRepresentationSubContext(
    ContextIdentifier="Body",
    ContextType="Model",
    ParentContext=geom_ctx,
    TargetView="MODEL_VIEW",
)

project = f.createIfcProject(
    GlobalId=make_guid("project"),
    OwnerHistory=None,
    Name="Meridian Data Center - Phase 1 - Data Hall 1",
    Description="Coordinated IFC4 model of Data Hall 1 (dc_model hall_seed005_d100)",
    ObjectType="Project",
    LongName="Data Hall 1",
    Phase="Construction",
    RepresentationContexts=[geom_ctx],
    UnitsInContext=units,
)

site = f.createIfcSite(
    GlobalId=make_guid("site"),
    OwnerHistory=None,
    Name="Meridian Data Center",
    Description=None,
    ObjectType="Site",
    LongName="Meridian Data Center",
    CompositionType="ELEMENT",
    RefLatitude=None,
    RefLongitude=None,
    RefElevation=0.0,
    LandTitleNumber=None,
    SiteAddress=None,
)
site.ObjectPlacement = f.createIfcLocalPlacement(None, f.createIfcAxis2Placement3D(world_origin, world_z, world_x))

building = f.createIfcBuilding(
    GlobalId=make_guid("building"),
    OwnerHistory=None,
    Name="Data Hall 1 Building",
    Description=None,
    ObjectType="Building",
    LongName="Meridian Data Center Phase 1",
    CompositionType="ELEMENT",
    ElevationOfRefHeight=0.0,
    ElevationOfTerrain=0.0,
    BuildingAddress=None,
)
building.ObjectPlacement = f.createIfcLocalPlacement(None, f.createIfcAxis2Placement3D(world_origin, world_z, world_x))

storey = f.createIfcBuildingStorey(
    GlobalId=make_guid("storey"),
    OwnerHistory=None,
    Name="DATA HALL 1",
    Description="Data Hall 1 finished floor level +/-0",
    ObjectType="BuildingStorey",
    LongName="DATA HALL 1",
    CompositionType="ELEMENT",
    Elevation=0.0,
)
storey.ObjectPlacement = f.createIfcLocalPlacement(None, f.createIfcAxis2Placement3D(world_origin, world_z, world_x))

space = f.createIfcSpace(
    GlobalId=make_guid("space"),
    OwnerHistory=None,
    Name="DATA HALL 1",
    Description="Data hall room volume (L-shaped 27m x 24m with 8.4m x 8.4m NE cut-out)",
    ObjectType="Space",
    LongName="DATA HALL 1",
    CompositionType="ELEMENT",
    PredefinedType="SPACE",
    ElevationWithFlooring=0.0,
)

f.createIfcRelAggregates(make_guid("agg-project-site"), None, None, None, project, [site])
f.createIfcRelAggregates(make_guid("agg-site-building"), None, None, None, site, [building])
f.createIfcRelAggregates(make_guid("agg-building-storey"), None, None, None, building, [storey])
f.createIfcRelAggregates(make_guid("agg-storey-space"), None, None, None, storey, [space])

contained_elements = []


# ---------------------------------------------------------------------------
# Geometry helpers
# ---------------------------------------------------------------------------
def make_profile_rect(w, h):
    pts = [(-w / 2.0, -h / 2.0), (w / 2.0, -h / 2.0), (w / 2.0, h / 2.0), (-w / 2.0, h / 2.0)]
    pts = pts + [pts[0]]
    cp = [f.createIfcCartesianPoint((float(x), float(y))) for x, y in pts]
    poly = f.createIfcPolyline(cp)
    return f.createIfcArbitraryClosedProfileDef(ProfileType="AREA", OuterCurve=poly)


def make_profile_polygon(pts2d):
    pts = list(pts2d)
    if pts[0] != pts[-1]:
        pts.append(pts[0])
    cp = [f.createIfcCartesianPoint((float(x), float(y))) for x, y in pts]
    poly = f.createIfcPolyline(cp)
    return f.createIfcArbitraryClosedProfileDef(ProfileType="AREA", OuterCurve=poly)


def make_profile_circle(diam, n=20):
    r = diam / 2.0
    pts = [(r * math.cos(2.0 * math.pi * i / n), r * math.sin(2.0 * math.pi * i / n)) for i in range(n)]
    return make_profile_polygon(pts)


def make_identity_axis():
    return f.createIfcAxis2Placement3D(
        f.createIfcCartesianPoint((0.0, 0.0, 0.0)),
        f.createIfcDirection((0.0, 0.0, 1.0)),
        f.createIfcDirection((1.0, 0.0, 0.0)),
    )


def make_placement_box(cx, cy, zbase, theta=0.0):
    loc = f.createIfcCartesianPoint((float(cx), float(cy), float(zbase)))
    axis = f.createIfcDirection((0.0, 0.0, 1.0))
    ref = f.createIfcDirection((float(math.cos(theta)), float(math.sin(theta)), 0.0))
    ax = f.createIfcAxis2Placement3D(loc, axis, ref)
    return f.createIfcLocalPlacement(None, ax)


def make_placement_segment(start, d):
    # Normalise axis direction
    dx, dy, dz = d
    L = math.sqrt(dx * dx + dy * dy + dz * dz)
    dx, dy, dz = dx / L, dy / L, dz / L
    # Choose local X (RefDirection) so local Y is vertical for horizontal runs
    if abs(dz) > 0.5:
        ref = (1.0, 0.0, 0.0)
    elif abs(dx) > 0.5:
        ref = (0.0, 1.0, 0.0)
    else:
        ref = (1.0, 0.0, 0.0)
    # local Y = local Z x local X  (right handed X x Y = Z)
    rx, ry, rz = ref
    yx = dy * rz - dz * ry
    yy = dz * rx - dx * rz
    yz = dx * ry - dy * rx
    # Not needed explicitly because IfcAxis2Placement3D derives Y from Z x X,
    # but verify right-handedness convention.
    loc = f.createIfcCartesianPoint((float(start[0]), float(start[1]), float(start[2])))
    axis = f.createIfcDirection((float(dx), float(dy), float(dz)))
    refdir = f.createIfcDirection((float(rx), float(ry), float(rz)))
    ax = f.createIfcAxis2Placement3D(loc, axis, refdir)
    return f.createIfcLocalPlacement(None, ax), L


def attach_extrusion(elem, profile, depth, placement):
    solid = f.createIfcExtrudedAreaSolid(
        SweptArea=profile,
        Position=make_identity_axis(),
        ExtrudedDirection=f.createIfcDirection((0.0, 0.0, 1.0)),
        Depth=float(depth),
    )
    rep = f.createIfcShapeRepresentation(
        ContextOfItems=body_ctx,
        RepresentationIdentifier="Body",
        RepresentationType="SweptSolid",
        Items=[solid],
    )
    pds = f.createIfcProductDefinitionShape(Representations=[rep])
    elem.ObjectPlacement = placement
    elem.Representation = pds


# ---------------------------------------------------------------------------
# Property set helpers
# ---------------------------------------------------------------------------
def make_prop_value(name, value):
    if isinstance(value, bool):
        nv = f.createIfcBoolean(value)
    elif isinstance(value, int):
        nv = f.createIfcInteger(value)
    elif isinstance(value, float):
        nv = f.createIfcReal(float(value))
    else:
        nv = f.createIfcLabel(str(value))
    return f.createIfcPropertySingleValue(Name=str(name), Description=None, NominalValue=nv, Unit=None)


def add_pset(elem, name, props):
    has_props = [make_prop_value(k, v) for k, v in props.items()]
    ps = f.createIfcPropertySet(
        GlobalId=make_guid("pset"),
        OwnerHistory=None,
        Name=name,
        Description=None,
        HasProperties=has_props,
    )
    rel = f.createIfcRelDefinesByProperties(
        GlobalId=make_guid("relpset"),
        OwnerHistory=None,
        Name=None,
        Description=None,
        RelatedObjects=[elem],
        RelatingPropertyDefinition=ps,
    )
    return ps


def add_common_psets(elem, tag, objtype, category, w=None, d=None, h=None, cx=None, cy=None, zbase=None, theta=0.0):
    props_id = {
        "Tag": tag,
        "Name": elem.Name or tag,
        "ObjectType": objtype,
        "ElementClass": elem.is_a(),
        "Category": category,
        "Level": "DATA HALL 1",
    }
    add_pset(elem, "Pset_DCM_Identity", props_id)
    g = {}
    if w is not None:
        g["Width_mm"] = float(w)
    if d is not None:
        g["Depth_mm"] = float(d)
    if h is not None:
        g["Height_mm"] = float(h)
    if cx is not None:
        g["CenterX_mm"] = float(cx)
    if cy is not None:
        g["CenterY_mm"] = float(cy)
    if zbase is not None:
        g["BaseElevation_mm"] = float(zbase)
    if theta is not None:
        g["RotationDeg"] = float(math.degrees(theta))
    add_pset(elem, "Pset_DCM_Geometry", g)
    add_pset(elem, "Pset_DCM_Common", {
        "Reference": tag,
        "Room": "DATA HALL 1",
        "Units": "MILLIMETRE",
        "DrawingSet": "A-101,A-301,A-601,A-602,M-101,E-101,F-101",
    })


def add_pset_if_not_empty(elem, name, props):
    if props:
        add_pset(elem, name, props)


# ---------------------------------------------------------------------------
# Build elements
# ---------------------------------------------------------------------------
# 1. Access floor (L-shaped 35 mm panel, top at +/-0)
floor_profile = make_profile_polygon([
    (0.0, 0.0),
    (ROOM_W, 0.0),
    (ROOM_W, CUTOUT_Y),
    (CUTOUT_X, CUTOUT_Y),
    (CUTOUT_X, ROOM_D),
    (0.0, ROOM_D),
])
access_floor = f.createIfcSlab(
    GlobalId=make_guid("access-floor"),
    OwnerHistory=None,
    Name="ACCESS-FLOOR",
    Description="35 mm access floor panel, top at finished floor +/-0, L-shaped room outline",
    ObjectType="AccessFloor",
    ObjectPlacement=make_placement_box(0.0, 0.0, ACCESS_FLOOR_BOT_Z, 0.0),
    Representation=None,
    Tag="ACCESS-FLOOR",
    PredefinedType="FLOOR",
)
attach_extrusion(access_floor, floor_profile, ACCESS_FLOOR_THK, make_placement_box(0.0, 0.0, ACCESS_FLOOR_BOT_Z, 0.0))
add_common_psets(access_floor, "ACCESS-FLOOR", "AccessFloor", "Architectural", ROOM_W, ROOM_D, ACCESS_FLOOR_THK, ROOM_W / 2, ROOM_D / 2, ACCESS_FLOOR_BOT_Z, 0.0)
add_pset(access_floor, "Pset_DCM_AccessFloor", {
    "Thickness_mm": 35.0,
    "TopElevation_mm": 0.0,
    "BottomElevation_mm": -35.0,
    "TileGrid_mm": 600.0,
    "PlenumClear_mm": 565.0,
    "ClearUnderPanel_mm": 20.0,
    "RoomOutline": "L-SHAPE_27000x24000_CUTOUT_8400x8400_NE",
})
contained_elements.append(access_floor)

# 2. Structural columns (500 x 500, FF 0 to soffit +3050)
for ci, (cx, cy) in enumerate(COLUMNS):
    col = f.createIfcColumn(
        GlobalId=make_guid(f"column-{ci}"),
        OwnerHistory=None,
        Name=f"COL-{ci+1:02d}",
        Description="Structural column 500x500, finished floor to soffit (+3050), full clear height obstruction",
        ObjectType="Column",
        ObjectPlacement=make_placement_box(cx, cy, 0.0, 0.0),
        Representation=None,
        Tag=f"COL-{ci+1:02d}",
        PredefinedType="COLUMN",
    )
    attach_extrusion(col, make_profile_rect(COL_SIZE, COL_SIZE), SOFFIT_Z, make_placement_box(cx, cy, 0.0, 0.0))
    add_common_psets(col, f"COL-{ci+1:02d}", "Column", "Structural", COL_SIZE, COL_SIZE, SOFFIT_Z, cx, cy, 0.0, 0.0)
    add_pset(col, "Pset_DCM_Column", {
        "GridX_mm": cx,
        "GridY_mm": cy,
        "Width_mm": COL_SIZE,
        "Depth_mm": COL_SIZE,
        "BaseElevation_mm": 0.0,
        "TopElevation_mm": SOFFIT_Z,
        "FullHeight": True,
    })
    contained_elements.append(col)

# 3. Racks and in-row CRAHs
rack_count = 0
crah_inrow_count = 0
all_racks = []
all_crahs = []
for row in ROWS:
    row_letter = row["row"]
    x = 1800.0
    rack_seq = 0
    cu_seq = 0
    y0 = row["y0"]
    depth = row["depth"]
    yc = row["yc"]
    theta = row["theta"]
    facing = row["facing"]
    for tok in row["tokens"]:
        kind = tok[0]
        if kind == "C":
            n = tok[1]
            ctype = tok[2]
            w, d, h, ru = TYPE_DIMS[ctype]
            for _ in range(n):
                rack_seq += 1
                rack_count += 1
                tag = f"RACK-{row_letter}{rack_seq:02d}"
                cx = x + w / 2.0
                cy = yc
                rack = f.createIfcFurniture(
                    GlobalId=make_guid(f"rack-{tag}"),
                    OwnerHistory=None,
                    Name=tag,
                    Description=f"Server/distributor cabinet type {ctype}, row {row_letter}, front faces {facing}",
                    ObjectType="Rack",
                    ObjectPlacement=make_placement_box(cx, cy, 0.0, theta),
                    Representation=None,
                    Tag=tag,
                    PredefinedType="USERDEFINED",
                )
                attach_extrusion(rack, make_profile_rect(w, d), h, make_placement_box(cx, cy, 0.0, theta))
                add_common_psets(rack, tag, "Rack", "Equipment", w, d, h, cx, cy, 0.0, theta)
                tile_col = x / 600.0
                tile_row = int(y0 / 600.0) + 1
                add_pset(rack, "Pset_DCM_Rack", {
                    "Row": row_letter,
                    "RackTag": tag,
                    "CabinetType": ctype,
                    "Width_mm": w,
                    "Depth_mm": d,
                    "Height_mm": h,
                    "RU": ru,
                    "FrontFaces": facing,
                    "FacingDeg": float(math.degrees(theta)),
                    "RowCenterY_mm": yc,
                    "RowSouthWestY_mm": y0,
                    "TileRow": tile_row,
                    "kWPerCab": 8.0,
                    "LoadKg": 1363.0,
                })
                add_pset(rack, "Pset_DCM_Equipment", {
                    "EquipmentType": "Rack",
                    "CabinetType": ctype,
                    "Row": row_letter,
                    "FrontFaces": facing,
                })
                contained_elements.append(rack)
                all_racks.append(rack)
                x += w
        elif kind == "CU":
            cu_seq += 1
            crah_inrow_count += 1
            tag = f"CRAH-{row_letter}{cu_seq:02d}"
            w = 600.0
            cx = x + w / 2.0
            cy = yc
            crah = f.createIfcEnergyConversionDevice(
                GlobalId=make_guid(f"crah-{tag}"),
                OwnerHistory=None,
                Name=tag,
                Description=f"In-row CRAH {tag}, row {row_letter}, front faces {facing}",
                ObjectType="CRAH",
                ObjectPlacement=make_placement_box(cx, cy, 0.0, theta),
                Representation=None,
                Tag=tag,
            )
            attach_extrusion(crah, make_profile_rect(w, depth), CRAH_H, make_placement_box(cx, cy, 0.0, theta))
            add_common_psets(crah, tag, "CRAH", "Mechanical", w, depth, CRAH_H, cx, cy, 0.0, theta)
            add_pset(crah, "Pset_DCM_CRAH", {
                "Tag": tag,
                "Placement": "IN_ROW",
                "Row": row_letter,
                "Width_mm": w,
                "Depth_mm": depth,
                "Height_mm": CRAH_H,
                "CapacityKW": 50.0,
                "AirflowM3h": 9000.0,
                "FrontFaces": facing,
                "FacingDeg": float(math.degrees(theta)),
                "Service": "CHILLED WATER, DN50",
                "BranchSize": "DN50",
                "RowCenterY_mm": yc,
            })
            contained_elements.append(crah)
            all_crahs.append((crah, tag, cx, cy, 0.0))
            x += w
        elif kind == "SP":
            x += 600.0
        elif kind == "GAP":
            x += tok[1] * 600.0
        elif kind == "CA":
            x += tok[1]

# 4. Perimeter CRAHs (1200 x 900, height 2000, front NORTH, CHW DN100)
for tag, tile, x0, y0, w, d, facing in PERIMETER_CRAHS:
    cx = x0 + w / 2.0
    cy = y0 + d / 2.0
    theta = 0.0 if facing == "NORTH" else math.pi
    crah = f.createIfcEnergyConversionDevice(
        GlobalId=make_guid(f"crah-{tag}"),
        OwnerHistory=None,
        Name=tag,
        Description=f"Perimeter CRAH {tag}, {w:.0f}x{d:.0f}x{CRAH_H:.0f}, front faces {facing}",
        ObjectType="CRAH",
        ObjectPlacement=make_placement_box(cx, cy, 0.0, theta),
        Representation=None,
        Tag=tag,
    )
    attach_extrusion(crah, make_profile_rect(w, d), CRAH_H, make_placement_box(cx, cy, 0.0, theta))
    add_common_psets(crah, tag, "CRAH", "Mechanical", w, d, CRAH_H, cx, cy, 0.0, theta)
    add_pset(crah, "Pset_DCM_CRAH", {
        "Tag": tag,
        "Placement": "PERIMETER",
        "Row": "PERIMETER",
        "Width_mm": w,
        "Depth_mm": d,
        "Height_mm": CRAH_H,
        "CapacityKW": 100.0,
        "AirflowM3h": 20000.0,
        "FrontFaces": facing,
        "FacingDeg": float(math.degrees(theta)),
        "Service": "CHILLED WATER, DN100",
        "BranchSize": "DN100",
        "TileAddress": tile,
    })
    contained_elements.append(crah)
    all_crahs.append((crah, tag, cx, cy, 0.0))

# 5. PDUs (762 x 813 x 1959, front flush with served row front face)
for pdu in PDUS:
    tag = pdu["tag"]
    x0 = pdu["x0"]
    y0 = pdu["y0"]
    cx = x0 + PDU_W / 2.0
    cy = y0 + PDU_D / 2.0
    theta = pdu["theta"]
    elem = f.createIfcElectricDistributionBoard(
        GlobalId=make_guid(f"pdu-{tag}"),
        OwnerHistory=None,
        Name=tag,
        Description=f"Power distribution unit {tag}, serves row {pdu['row']}, front faces {pdu['front']}",
        ObjectType="PDU",
        ObjectPlacement=make_placement_box(cx, cy, 0.0, theta),
        Representation=None,
        Tag=tag,
        PredefinedType="USERDEFINED" if False else "USERDEFINED",
    )
    attach_extrusion(elem, make_profile_rect(PDU_W, PDU_D), PDU_H, make_placement_box(cx, cy, 0.0, theta))
    add_common_psets(elem, tag, "PDU", "Electrical", PDU_W, PDU_D, PDU_H, cx, cy, 0.0, theta)
    add_pset(elem, "Pset_DCM_PDU", {
        "Tag": tag,
        "ServesRow": pdu["row"],
        "TileAddress": pdu["tile"],
        "Width_mm": PDU_W,
        "Depth_mm": PDU_D,
        "Height_mm": PDU_H,
        "RatingKVA": 225.0,
        "FrontFaces": pdu["front"],
        "FacingDeg": float(math.degrees(theta)),
        "WorkingSpace_mm": 900.0,
        "DedicatedSpaceHeight_mm": 1800.0,
        "DedicatedSpaceZMin_mm": PDU_H,
        "DedicatedSpaceZMax_mm": PDU_H + 1800.0,
        "DedicatedSpaceClearOfCHW": True,
    })
    contained_elements.append(elem)

# 6. Cold-aisle containment CAC-BC: 4 roof panels + 4 end doors
for pi, (x0, x1) in enumerate(CONTAINMENT_PANELS):
    cx = (x0 + x1) / 2.0
    cy = (ROOF_Y0 + ROOF_Y1) / 2.0
    w = x1 - x0
    d = ROOF_Y1 - ROOF_Y0
    tag = f"CAC-BC-ROOF-{pi+1:02d}"
    panel = f.createIfcBuildingElementProxy(
        GlobalId=make_guid(f"containment-roof-{pi}"),
        OwnerHistory=None,
        Name=tag,
        Description="Cold-aisle containment roof panel CAC-BC, width 1530, thickness 55.5, underside +2000",
        ObjectType="ContainmentRoof",
        ObjectPlacement=make_placement_box(cx, cy, CONTAINMENT_ROOF_UNDERSIDE, 0.0),
        Representation=None,
        Tag=tag,
        PredefinedType="USERDEFINED",
    )
    attach_extrusion(panel, make_profile_rect(w, d), CONTAINMENT_ROOF_THK, make_placement_box(cx, cy, CONTAINMENT_ROOF_UNDERSIDE, 0.0))
    add_common_psets(panel, tag, "ContainmentRoof", "Containment", w, d, CONTAINMENT_ROOF_THK, cx, cy, CONTAINMENT_ROOF_UNDERSIDE, 0.0)
    add_pset(panel, "Pset_DCM_Containment", {
        "Tag": "CAC-BC",
        "ContainsRows": "B/C",
        "Component": "ROOF_PANEL",
        "PanelIndex": pi + 1,
        "PanelCount": 4,
        "RoofWidth_mm": CONTAINMENT_ROOF_WIDTH,
        "RoofThickness_mm": CONTAINMENT_ROOF_THK,
        "RoofUnderside_mm": CONTAINMENT_ROOF_UNDERSIDE,
        "RoofTop_mm": CONTAINMENT_ROOF_UNDERSIDE + CONTAINMENT_ROOF_THK,
        "EndDoors": 4,
    })
    contained_elements.append(panel)

for di, (x0, x1) in enumerate(CONTAINMENT_DOORS):
    cx = (x0 + x1) / 2.0
    cy = (AISLE_Y0 + AISLE_Y1) / 2.0
    w = x1 - x0
    d = AISLE_Y1 - AISLE_Y0
    tag = f"CAC-BC-DOOR-{di+1:02d}"
    door = f.createIfcBuildingElementProxy(
        GlobalId=make_guid(f"containment-door-{di}"),
        OwnerHistory=None,
        Name=tag,
        Description="Cold-aisle containment end door CAC-BC, 60 thk x 2055.5 h",
        ObjectType="ContainmentDoor",
        ObjectPlacement=make_placement_box(cx, cy, 0.0, 0.0),
        Representation=None,
        Tag=tag,
        PredefinedType="USERDEFINED",
    )
    attach_extrusion(door, make_profile_rect(w, d), DOOR_HEIGHT, make_placement_box(cx, cy, 0.0, 0.0))
    add_common_psets(door, tag, "ContainmentDoor", "Containment", w, d, DOOR_HEIGHT, cx, cy, 0.0, 0.0)
    add_pset(door, "Pset_DCM_Containment", {
        "Tag": "CAC-BC",
        "ContainsRows": "B/C",
        "Component": "END_DOOR",
        "DoorIndex": di + 1,
        "EndDoors": 4,
        "DoorThickness_mm": DOOR_THK,
        "DoorHeight_mm": DOOR_HEIGHT,
        "DoorWidth_mm": d,
    })
    contained_elements.append(door)

# 7. Sprinkler heads (94 ceiling + 10 in-aisle)
sprinkler_heads = []
head_no = 0
for y, xs in CEILING_HEAD_ROWS:
    for x in xs:
        head_no += 1
        tag = f"SPR-C-{head_no:03d}"
        head = f.createIfcFireSuppressionTerminal(
            GlobalId=make_guid(f"spr-{tag}"),
            OwnerHistory=None,
            Name=tag,
            Description="Pendent ceiling sprinkler head, deflector +3024.6 (25.4 below soffit)",
            ObjectType="SprinklerHead",
            ObjectPlacement=make_placement_box(x, y, SPRINKLER_DEFLECTOR_Z, 0.0),
            Representation=None,
            Tag=tag,
            PredefinedType="SPRINKLER",
        )
        # small deflector disk 100 dia x 10 high, bottom at deflector elevation
        attach_extrusion(head, make_profile_circle(30.0, 16), 10.0, make_placement_box(x, y, SPRINKLER_DEFLECTOR_Z, 0.0))
        add_common_psets(head, tag, "SprinklerHead", "Fire", 30.0, 30.0, 10.0, x, y, SPRINKLER_DEFLECTOR_Z, 0.0)
        add_pset(head, "Pset_DCM_Sprinkler", {
            "HeadID": tag,
            "HeadType": "CEILING",
            "DeflectorElevation_mm": SPRINKLER_DEFLECTOR_Z,
            "StandoffClear_mm": SPRINKLER_STANDOFF,
            "KFactor": "PENDENT",
            "CeilingGrid": "2500 TYP, RELOCATED CLEAR OF STRUCTURE",
            "SpacingX_mm": 2500.0,
            "SpacingY_mm": 2500.0,
            "Clearance_Tray_mm": SPRINKLER_DEFLECTOR_Z - TRAY_ZTOP,
            "Clearance_Busway_mm": SPRINKLER_DEFLECTOR_Z - BUS_ZTOP,
            "Clearance_CHW_mm": SPRINKLER_DEFLECTOR_Z - CHW_ZTOP,
            "MinClearance_mm": min(SPRINKLER_DEFLECTOR_Z - TRAY_ZTOP, SPRINKLER_DEFLECTOR_Z - BUS_ZTOP, SPRINKLER_DEFLECTOR_Z - CHW_ZTOP),
        })
        contained_elements.append(head)
        sprinkler_heads.append((head, tag, x, y, SPRINKLER_DEFLECTOR_Z, "CEILING" if False else "CEILING"))

for x in IN_AISLE_HEAD_X:
    head_no += 1
    tag = f"SPR-I-{head_no-94:02d}"
    y = IN_AISLE_HEAD_Y
    head = f.createIfcFireSuppressionTerminal if False else f.createIfcFireSuppressionTerminal(
        GlobalId=make_guid(f"spr-{tag}"),
        OwnerHistory=None,
        Name=tag,
        Description="In-aisle sprinkler head under cold-aisle containment roof, deflector +1890 (110 below roof underside)",
        ObjectType="SprinklerHead",
        ObjectPlacement=make_placement_box(x, y, IN_AISLE_HEAD_Z, 0.0),
        Representation=None,
        Tag=tag,
        PredefinedType="SPRINKLER",
    )
    attach_extrusion(head, make_profile_circle(30.0, 16), 10.0, make_placement_box(x, y, IN_AISLE_HEAD_Z, 0.0))
    add_common_psets(head, tag, "SprinklerHead", "Fire", 30.0, 30.0, 10.0, x, y, IN_AISLE_HEAD_Z, 0.0)
    add_pset(head, "Pset_DCM_Sprinkler", {
        "HeadID": tag,
        "HeadType": "IN_AISLE",
        "DeflectorElevation_mm": IN_AISLE_HEAD_Z,
        "StandoffClear_mm": SPRINKLER_STANDOFF,
        "UnderContainmentRoof": True,
        "RoofUnderside_mm": CONTAINMENT_ROOF_UNDERSIDE,
        "RoofSoffitToDeflector_mm": CONTAINMENT_ROOF_UNDERSIDE - IN_AISLE_HEAD_Z,
        "Clearance_Tray_mm": IN_AISLE_HEAD_Z - TRAY_ZTOP,
        "Clearance_Busway_mm": IN_AISLE_HEAD_Z - BUS_ZTOP,
        "Clearance_CHW_mm": IN_AISLE_HEAD_Z - CHW_ZTOP,
        "MinClearance_mm": min(IN_AISLE_HEAD_Z - TRAY_ZTOP, IN_AISLE_HEAD_Z - BUS_ZTOP, IN_AISLE_HEAD_Z - CHW_ZTOP),
    })
    contained_elements.append(head)
    sprinkler_heads.append((head, tag, x, y, IN_AISLE_HEAD_Z, "IN_AISLE"))

# 8. Services (under-floor plenum)
service_defs = [
    dict(
        service="Telecom", tag="CT-1", objtype="CableTray", category="Telecom",
        cls=f.createIfcCableCarrierSegment, predefined="CABLETRAYSEGMENT",
        segments=TRAY_SEGMENTS, profile_fn=lambda: make_profile_rect(TRAY_W, TRAY_H),
        section_w=TRAY_W, section_h=TRAY_H, diam=None,
        zc=TRAY_ZC, zmin=TRAY_ZBOT, zmax=TRAY_ZTOP,
        description="Telecom cable tray, 683 W x 127 H outside, 610 mm nominal ladder",
        sep_note="300 mm clear from busway on at least one axis; support per E-101",
    ),
    dict(
        service="Power", tag="BW-1", objtype="Busway", category="Electrical",
        cls=f.createIfcCableSegment, predefined="BUSBARSEGMENT",
        segments=BUSWAY_SEGMENTS, profile_fn=lambda: make_profile_rect(BUS_W, BUS_H),
        section_w=BUS_W, section_h=BUS_H, diam=None,
        zc=BUS_ZC, zmin=BUS_ZBOT, zmax=BUS_ZTOP,
        description="Power busway, 128 W x 147 H, support at 1500 mm maximum per NFPA 70 Art. 368",
        sep_note="300 mm clear from telecom tray on at least one axis",
    ),
    dict(
        service="ChilledWater", tag="CHW-1", objtype="ChilledWaterPipe", category="Mechanical",
        cls=f.createIfcPipeSegment, predefined="RIGIDSEGMENT",
        segments=CHW_SEGMENTS, profile_fn=lambda: make_profile_circle(CHW_OD, 20),
        section_w=CHW_OD, section_h=CHW_OD, diam=CHW_OD,
        zc=CHW_ZC, zmin=CHW_ZBOT, zmax=CHW_ZTOP,
        description="Chilled-water steel pipe DN100, bare OD 114.3 mm, 25.4 mm insulation, jacket OD 168.3 mm",
        sep_note="Maintain 460 mm sprinkler standoff and 2600 mm clear height; under-floor plenum",
    ),
]

service_elems = {"Telecom": [], "Power": [], "ChilledWater": []}
service_totals = {}
service_max_seg = {}

for sd in service_defs:
    total_len = 0.0
    max_len = 0.0
    seg_count = 0
    for si, (start, end) in enumerate(sd["segments"]):
        seg_count += 1
        d = (end[0] - start[0], end[1] - start[1], end[2] - start[2])
        # Direction should be axis-aligned
        placement, L = make_placement_segment(start, d)
        total_len += L
        max_len = max(max_len, L)
        tag = f"{sd['tag']}-SEG-{seg_count:02d}"
        kwargs = dict(
            GlobalId=make_guid(f"svc-{tag}"),
            OwnerHistory=None,
            Name=tag,
            Description=sd["description"],
            ObjectType=sd["objtype"],
            ObjectPlacement=placement,
            Representation=None,
            Tag=tag,
            PredefinedType=sd["predefined"],
        )
        elem = sd["cls"](**kwargs)
        attach_extrusion(elem, sd["profile_fn"](), L, placement)
        # Determine direction label
        if abs(d[0]) > 0.5:
            direction = "EAST" if d[0] > 0 else "WEST"
        elif abs(d[1]) > 0.5:
            direction = "NORTH" if d[1] > 0 else "SOUTH"
        else:
            direction = "UP" if d[2] > 0 else "DOWN"
        cx = (start[0] + end[0]) / 2.0
        cy = (start[1] + end[1]) / 2.0
        cz = (start[2] + end[2]) / 2.0
        add_common_psets(elem, tag, sd["objtype"], sd["category"],
                         sd["section_w"], sd["section_h"], L, cx, cy, cz, 0.0)
        svc_props = {
            "Service": sd["service"],
            "ServiceType": sd["service"],
            "System": sd["service"],
            "Tag": sd["tag"],
            "SegmentIndex": seg_count,
            "Direction": direction,
            "Length_mm": L,
            "StartX_mm": start[0],
            "StartY_mm": start[1],
            "StartZ_mm": start[2],
            "EndX_mm": end[0],
            "EndY_mm": end[1],
            "EndZ_mm": end[2],
            "CenterlineElevation_mm": cz,
            "ZMin_mm": sd["zmin"],
            "ZMax_mm": sd["zmax"],
            "Tier": "UNDER_FLOOR_PLENUM",
            "Zone": "UNDER_FLOOR_PLENUM",
            "PermittedZone": "OVERHEAD OR PLENUM",
            "EntryX_mm": ENTRY_X,
            "EntryY_mm": ENTRY_Y,
            "EntryZ_mm": sd["zc"],
            "SectionWidth_mm": sd["section_w"],
            "SectionHeight_mm": sd["section_h"],
            "PermittedZoneNote": sd["sep_note"],
            "UnderFloorLength_mm": L,
            "OverheadLength_mm": 0.0,
        }
        if sd["diam"] is not None:
            svc_props["OutsideDiameter_mm"] = sd["diam"]
            svc_props["InsulationThickness_mm"] = CHW_INSUL
            svc_props["BareOD_mm"] = 114.3
            svc_props["JacketOD_mm"] = 168.3
        add_pset(elem, "Pset_DCM_Service", svc_props)
        add_pset(elem, "Pset_DCM_Route", {
            "RouteTag": sd["tag"],
            "Service": sd["service"],
            "SegmentIndex": seg_count,
            "SegmentLength_mm": L,
            "Direction": direction,
            "Elevation_mm": cz,
            "UnderFloor": True,
            "Overhead": False,
        })
        add_pset(elem, "Pset_DCM_Diagnostics", {
            "SegmentLength_mm": L,
            "UnderFloorLength_mm": L,
            "OverheadLength_mm": 0.0,
            "InsideClearHeightBand_0_2600_mm": 0.0,
            "Above2600_mm": 0.0,
            "BelowFinishedFloor_mm": L,
            "Elevation_mm": cz,
        })
        contained_elements.append(elem)
        service_elems[sd["service"]].append(elem)
    service_totals[sd["service"]] = total_len
    service_max_seg[sd["service"]] = max_len
    # Totals / diagnostics on first segment
    first = service_elems[sd["service"]][0]
    totals_props = {
        "Service": sd["service"],
        "Tag": sd["tag"],
        "TotalCentrelineLength_mm": total_len,
        "UnderFloorLength_mm": total_len,
        "OverheadLength_mm": 0.0,
        "SegmentCount": seg_count,
        "MaxSegmentLength_mm": max_len,
        "EntryX_mm": ENTRY_X,
        "EntryY_mm": ENTRY_Y,
        "EntryZ_mm": sd["zc"],
    }
    if sd["service"] in ("Telecom", "Power"):
        totals_props["TrayBuswayMinSeparation_mm"] = 307.0
    add_pset(first, "Pset_DCM_ServiceTotals", totals_props)

# Add tray-busway separation diagnostics to every tray and busway element
for svc in ("Telecom", "Power"):
    for elem in service_elems[svc]:
        add_pset(elem, "Pset_DCM_Clearance", {
            "MinSeparationTrayBusway_mm": 307.0,
            "SeparationAxis": "X_OR_Y_PLANAR",
            "TrayZMin_mm": TRAY_ZBOT,
            "TrayZMax_mm": TRAY_ZTOP,
            "BuswayZMin_mm": BUS_ZBOT,
            "BuswayZMax_mm": BUS_ZTOP,
            "SeparationCompliant": True,
        })

# Busway support diagnostic: report maximum unsupported span (no physical supports modelled)
for elem in service_elems["Power"]:
    add_pset(elem, "Pset_DCM_Supports", {
        "SupportSpacingLimit_mm": 1500.0,
        "SupportsModelled": False,
        "MaxUnsupportedSpan_mm": service_max_seg["Power"],
        "Note": "E-101 busway support at 1500 mm max; max unsupported span reported (optional diagnostic)",
    })

# Add PDU clearance-to-CHW diagnostics to each PDU
# (PDU elements are in contained_elements; find them by ObjectType == 'PDU')
for elem in contained_elements:
    if elem.is_a("IfcElectricDistributionBoard"):
        add_pset(elem, "Pset_DCM_Clearance", {
            "PDUTopElevation_mm": PDU_H,
            "NearestCHW_TopElevation_mm": CHW_ZTOP,
            "NearestCHW_CenterElevation_mm": CHW_ZC,
            "ClearanceFromPDUTop_mm": PDU_H - CHW_ZTOP,
            "ClearanceFromPDUTopToCHWCenter_mm": PDU_H - CHW_ZC,
            "DedicatedSpaceHeight_mm": 1800.0,
            "DedicatedSpaceZMin_mm": PDU_H,
            "DedicatedSpaceZMax_mm": PDU_H + 1800.0,
            "CHWInDedicatedSpace": False,
            "Compliant": True,
        })

# ---------------------------------------------------------------------------
# Contain all physical elements in storey
# ---------------------------------------------------------------------------
f.createIfcRelContainedInSpatialStructure(
    GlobalId=make_guid("contain-all"),
    OwnerHistory=None,
    Name="Data Hall 1 elements",
    Description=None,
    RelatedElements=contained_elements,
    RelatingStructure=storey,
)

# ---------------------------------------------------------------------------
# Write IFC
# ---------------------------------------------------------------------------
out_dir = os.path.dirname(OUT_PATH)
if out_dir and not os.path.isdir(out_dir):
    os.makedirs(out_dir, exist_ok=True)
# (IFC is written after all property sets are attached; see below)

# ---------------------------------------------------------------------------
# Reconciliation log (JSON next to the IFC)
# ---------------------------------------------------------------------------
recon_path = os.path.join(out_dir if out_dir else ".", "reconciliation.json")
reconciliation = {
    "project": "dc_model hall_seed005_d100",
    "room": "Meridian Data Center Phase 1 - Data Hall 1",
    "ifc_output": OUT_PATH,
    "units": "millimetres (IFC project length unit = MILLI METRE; edit_object_placement matrices use metres SI)",
    "governing_strategy": (
        "A-301/A-602 show sprinkler deflector at +3024.6 (25.4 below soffit) and 460 mm clear below "
        "deflector -> standoff bottom +2564.6, which falls below the 2600 mm minimum clear height. "
        "A-602 vertical budget explicitly states 'NO OVERHEAD PATHWAY ZONE IN THIS HALL'. Therefore all "
        "three services are routed in the under-floor plenum (top of tray at -55 = 20 mm below access-floor "
        "underside -35; within structural slab top -600)."
    ),
    "entries": [
        {"sheet": "M-101", "note": "CHW supply + return entry, 2 x DN100", "value_mm": {"x": 0, "y": 12500}, "applied": "CHW-1 network entry at (0,12500) under-floor"},
        {"sheet": "E-101", "note": "Busway feed + telecom riser entry", "value_mm": {"x": 0, "y": 12500}, "applied": "BW-1 and CT-1 networks enter at west wall near (0,12500) under-floor"},
    ],
    "extracted_notes": [
        {"sheet": "A-101", "note": "Overall room 27000 x 24000 mm, L-shaped NE cutout 8400 x 8400 mm (x>=18600, y>=15600)", "applied": "Room/access floor outline and all element placement"},
        {"sheet": "A-101", "note": "Structural grid: west wall to A 7050, A-B 7200, B-C 7200; rows at 7050/14250/21450; column 500x500", "applied": "8 structural columns (C grid column omitted inside cutout)"},
        {"sheet": "A-101", "note": "Access floor tile grid 600 mm, origin SW corner, columns A.. eastward, rows 1.. northward", "applied": "Row/Pdu/CRAH tile addressing and exact rack positions from A-601 bay sequences"},
        {"sheet": "A-101", "note": "Row centrelines 3000 / 5935 / 8400 / 11335 mm; row depths 1200/1070/1200/1070; front faces S/N/S/N", "applied": "Rack and in-row CRAH footprints and facing rotations"},
        {"sheet": "A-101", "note": "Cross aisle east edge common 12600; west edges 11000(A)/11200(B)/10800(C)/11200(D); containment stops/restarts with door each side", "applied": "Row bay layout re-registration; containment break and doors"},
        {"sheet": "A-101", "note": "Cabinet rows broken at cross aisle; CU=in-row CRAH full bay; SP=spare empty; 2-600=two omitted 600 bays; N1/N2=800 heavy outline", "applied": "Bay sequence parser produced 94 racks + 12 in-row CRAHs"},
        {"sheet": "A-101", "note": "PDU front flush with served row front face", "applied": "PDU y placement flush with row front face; PDU-01/03 extend north, PDU-02/04 extend south"},
        {"sheet": "A-301", "note": "Finished floor +/-0, top of structural slab -600, access floor 35 THK, soffit +3050", "applied": "Vertical datum; under-floor plenum bounds; access floor slab -35..0"},
        {"sheet": "A-301", "note": "Minimum clear height 2600 ANSI/TIA-942", "applied": "No service in 0..2600 occupied band; all services below finished floor"},
        {"sheet": "A-301", "note": "Sprinkler deflector plane 25.4 below soffit (=+3024.6); 460 keep clear below", "applied": "Ceiling head deflector z=3024.6; under-floor service clearance >1945 mm"},
        {"sheet": "A-301", "note": "Under-floor tray top >=20 mm below underside of floor panel", "applied": "Tray top at -55 mm (underside panel -35 minus 20)"},
        {"sheet": "A-301", "note": "Containment roof thickness 55.5, roof width 1530, in-aisle head +1890 (110 below roof underside 2000)", "applied": "Containment roof z 2000..2055.5, width 1530; 10 in-aisle heads at z=1890"},
        {"sheet": "A-301", "note": "Structural columns run FF +/-0 to soffit +3050; hard obstruction full height", "applied": "Columns z=0..3050"},
        {"sheet": "A-601", "note": "Cabinet types: C1 600x1200, C2 600x1070, N1 800x1200, N2 800x1070; height 2000, 42 RU, 8 kW, 1363 kg", "applied": "Rack dimensions and properties"},
        {"sheet": "A-601", "note": "Rows A/B/C/D quantities 26/21/20/27; first-last tiles D05-AJ05, D10-AI10, D14-AH14, D19-AK19", "applied": "Rack layout verified against tile addresses and A-101 plan"},
        {"sheet": "A-601", "note": "CRAH: perimeter 4 x 1200x900x2000 100 kW 20000 m3/h DN100; in-row 6 x 600x1070 (B/D) and 6 x 600x1200 (A/C) 50 kW 9000 m3/h DN50", "applied": "16 CRAH units modelled at scheduled positions/sizes"},
        {"sheet": "A-601", "note": "PDU: 762 x 813 x 1959 mm, 225 kVA, 900 mm front working space, dedicated 1800 mm above", "applied": "4 PDUs modelled; PDU dedicated space clear of CHW"},
        {"sheet": "A-602", "note": "Cold-aisle containment CAC-BC: rows B/C, roof panels 4, roof width 1530, thickness 55.5, underside 2000, end doors 4, door 60 x 2055.5", "applied": "4 roof panels split around columns A/B and cross-aisle break; 4 end doors"},
        {"sheet": "A-602", "note": "Pathway sections: CT-1 683x127 cable tray ladder; BW-1 128x147 busway; CHW-1 DN100 OD114.3 insulated 25 mm -> 168.3 OD", "applied": "Service section geometry; clash envelope uses 168.3 mm insulated OD"},
        {"sheet": "A-602", "note": "Permitted zone OVERHEAD OR PLENUM; tray/busway separation 300 from power; busway support at 1500 max; CHW insulate 25 min", "applied": "Under-floor plenum routes; tray-busway >=300 mm; no supports modelled, max unsupported span reported; 25.4 mm insulation modelled"},
        {"sheet": "A-602", "note": "Under-floor pathway zone height 545 mm (structural slab -600 to underside floor/20 mm tray clearance -55)", "applied": "Tray top -55, busway -202..-55, CHW -534.15..-365.85 all inside plenum"},
        {"sheet": "M-101", "note": "CHW supply+return entry 2 x DN100 at west wall y=12500; header along every cabinet row and perimeter gallery; no piping in PDU dedicated space", "applied": "Single connected CHW-1 network under floor serving all rows and all 16 CRAHs; no CHW above PDU"},
        {"sheet": "M-101", "note": "Main DN100 bare OD114.3, insulation 25 mm min, jacket OD168.3 coordinated for clash", "applied": "CHW clash diameter 168.3 mm"},
        {"sheet": "E-101", "note": "Busway 128 W x147 H, support 1500 max; tray 683 W x127 H outside, 610 nominal ladder; 300 clear tray-busway on at least one axis; 1800 dedicated above PDU; 900 working space", "applied": "Busway/tray sections and separation; PDU working space in properties; max unsupported busway span reported"},
        {"sheet": "F-101", "note": "94 ceiling heads + 10 in-aisle heads; 460 clear below every deflector; no sprinklers below access floor; heads beneath containment roof deflector hangs from roof soffit", "applied": "94 ceiling heads z=3024.6 + 10 in-aisle heads z=1890 modelled; 104 heads total"},
        {"sheet": "F-101", "note": "Coverage check: spacing X 1100 / Y 600 in-aisle, from wall 2300 max, head grid 2500 typ with column keep-out relocation", "applied": "Ceiling head grid 1250/3750/... with cut-out/keep-out relocations as drawn"},
    ],
    "service_lengths_mm": {
        "CT-1_Telecom": {"total": service_totals["Telecom"], "under_floor": service_totals["Telecom"], "overhead": 0.0},
        "BW-1_Power": {"total": service_totals["Power"], "under_floor": service_totals["Power"], "overhead": 0.0},
        "CHW-1_ChilledWater": {"total": service_totals["ChilledWater"], "under_floor": service_totals["ChilledWater"], "overhead": 0.0},
    },
    "service_elevations_mm": {
        "CT-1": {"z_min": TRAY_ZBOT, "z_max": TRAY_ZTOP, "centerline": TRAY_ZC, "zone": "UNDER_FLOOR_PLENUM"},
        "BW-1": {"z_min": BUS_ZBOT, "z_max": BUS_ZTOP, "centerline": BUS_ZC, "zone": "UNDER_FLOOR_PLENUM"},
        "CHW-1": {"z_min": CHW_ZBOT, "z_max": CHW_ZTOP, "centerline": CHW_ZC, "zone": "UNDER_FLOOR_PLENUM"},
    },
    "diagnostics": {
        "tray_busway_min_separation_mm": 307.0,
        "tray_busway_separation_axis": "X_OR_Y_PLANAR",
        "sprinkler_clearance_ceiling_mm": {
            "tray": SPRINKLER_DEFLECTOR_Z - TRAY_ZTOP,
            "busway": SPRINKLER_DEFLECTOR_Z - BUS_ZTOP,
            "chw": SPRINKLER_DEFLECTOR_Z - CHW_ZTOP,
        },
        "sprinkler_clearance_in_aisle_mm": {
            "tray": IN_AISLE_HEAD_Z - TRAY_ZTOP,
            "busway": IN_AISLE_HEAD_Z - BUS_ZTOP,
            "chw": IN_AISLE_HEAD_Z - CHW_ZTOP,
        },
        "pdu_clearance_from_top_to_chw_mm": PDU_H - CHW_ZTOP,
        "pdu_clearance_from_top_to_chw_center_mm": PDU_H - CHW_ZC,
        "pdu_dedicated_space_clear_of_chw": True,
        "max_unsupported_busway_span_mm": service_max_seg["Power"],
        "busway_support_limit_mm": 1500.0,
        "supports_modelled": False,
        "support_note": "No physical supports modelled; maximum unsupported busway span reported (exceeds 1500 mm limit; optional diagnostic only).",
        "heads_ceiling": 94,
        "heads_in_aisle": 10,
        "racks": rack_count,
        "in_row_crahs": crah_inrow_count,
        "perimeter_crahs": len(PERIMETER_CRAHS),
        "pdus": len(PDUS),
        "columns": len(COLUMNS),
    },
}

f.write(OUT_PATH)

with open(recon_path, "w") as fh:
    json.dump(reconciliation, fh, indent=2)

print(f"Wrote {OUT_PATH}")
print(f"Wrote {recon_path}")
print("Service lengths (mm):", service_totals)
print("Racks:", rack_count, "in-row CRAHs:", crah_inrow_count, "heads:", len(sprinkler_heads))

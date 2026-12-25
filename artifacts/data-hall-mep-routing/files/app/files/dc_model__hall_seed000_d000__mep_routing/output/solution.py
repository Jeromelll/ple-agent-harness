#!/usr/bin/env python3
"""Coordinated IFC4 model for Data Hall 1 (dc_model hall_seed000_d000).

All dimensions/positions were read from the seven drawing sheets and are
baked into this script as literals.  No external data is read at runtime.

IFC contract followed:
  * IFC4, ifcopenshell 0.8.4
  * project length unit = millimetre (profiles / extrusion depths in mm)
  * placement-matrix translations are written in metres (per task contract)
  * 2D profile points only (IfcArbitraryClosedProfileDef / IfcCircleProfileDef)
  * prescribed spatial structure Project > Site > Building > Storey
  * exact element classes / USERDEFINED / ObjectType and Pset_DCM_* sets
  * facing rotations about the footprint centre
"""
import sys
import os
import json
import hashlib
import uuid

import ifcopenshell
from ifcopenshell import guid as ifcguid

# ----------------------------------------------------------------------------
# deterministic IFC GUID helper
# ----------------------------------------------------------------------------
_GUID_KEYS = set()


def gid(key):
    base = str(key)
    k = base
    n = 0
    while k in _GUID_KEYS:
        n += 1
        k = f"{base}#{n}"
    _GUID_KEYS.add(k)
    u = uuid.UUID(hashlib.md5(k.encode("utf-8")).hexdigest())
    return ifcguid.compress(str(u))


# ----------------------------------------------------------------------------
# output path
# ----------------------------------------------------------------------------
OUT_PATH = sys.argv[1] if len(sys.argv) > 1 else "output/model.ifc"
OUT_DIR = os.path.dirname(os.path.abspath(OUT_PATH))
if OUT_DIR and not os.path.isdir(OUT_DIR):
    os.makedirs(OUT_DIR, exist_ok=True)

# ----------------------------------------------------------------------------
# drawing constants (mm)
# ----------------------------------------------------------------------------
HALL_X = 27000.0
HALL_Y = 21000.0
FLOOR_TOP = 0.0
FLOOR_THK = 35.0
SLAB_TOP = -900.0
SOFFIT = 3600.0
MIN_CLEAR = 2600.0
DEFLECTOR_CEILING = 3575.0
DEFLECTOR_INAISLE = 1890.0
SPRINKLER_STANDOFF = 460.0
OVERHEAD_TOP_LIMIT = DEFLECTOR_CEILING if False else (DEFLECTOR_CEILING - SPRINKLER_STANDOFF)  # 3115
UNDERFLOOR_TOP_LIMIT = FLOOR_TOP - FLOOR_THK - 20.0  # -55

# pathway sections
TRAY_W, TRAY_H = 683.0, 127.0
BUS_W, BUS_H = 128.0, 147.0
CHW_OD = 168.3          # outside diameter over insulation, to be coordinated
CHW_BARE_OD = 114.3
CHW_INS = 25.4

# service elevations (mm, finished floor = 0)
TRAY_BOTTOM = 2610.0
TRAY_CENTER = TRAY_BOTTOM + TRAY_H / 2.0       # 2673.5, top 2737
TRAY_TOP = TRAY_BOTTOM + TRAY_H
CHW_CENTER = 2960.0
CHW_RADIUS = CHW_OD / 2.0                       # 84.15, bottom 2875.85 top 3044.15
CHW_BOTTOM = CHW_CENTER - CHW_RADIUS
CHW_TOP = CHW_CENTER + CHW_RADIUS
BUS_TOP = -60.0                                 # 25 mm below underside of 35 mm floor panel
BUS_BOTTOM = BUS_TOP - BUS_H                    # -207
BUS_CENTER = BUS_TOP - BUS_H / 2.0

ENTRY_X, ENTRY_Y = 0.0, 9900.0

# ----------------------------------------------------------------------------
# IFC file / project setup
# ----------------------------------------------------------------------------
ifc = ifcopenshell.file(schema="IFC4")

person = ifc.createIfcPerson(Identification="DCMEP")
org = ifc.createIfcOrganization(Name="Meridian Data Center - MEP Coordination")
pno = ifc.createIfcPersonAndOrganization(ThePerson=person, TheOrganization=org)
app = ifc.createIfcApplication(
    ApplicationDeveloper=org,
    Version="1.0",
    ApplicationFullName="dc_model hall MEP routing solution",
    ApplicationIdentifier="dc_model",
)
owner = ifc.createIfcOwnerHistory(
    OwningUser=pno,
    OwningApplication=app,
    State=None,
    ChangeAction="NOCHANGE",
    LastModifiedDate=0,
    LastModifyingUser=pno,
    LastModifyingApplication=app,
    CreationDate=0,
)

# units: millimetre length, square metre area, cubic metre volume, degree angle
length_unit = ifc.createIfcSIUnit(UnitType="LENGTHUNIT", Prefix="MILLI", Name="METRE")
area_unit = ifc.createIfcSIUnit(UnitType="AREAUNIT", Name="SQUARE_METRE")
vol_unit = ifc.createIfcSIUnit(UnitType="VOLUMEUNIT", Name="CUBIC_METRE")
angle_unit = ifc.createIfcSIUnit(UnitType="PLANEANGLEUNIT", Name="RADIAN")
unit_assignment = ifc.createIfcUnitAssignment(
    Units=[length_unit, area_unit, vol_unit, angle_unit]
)

project = ifc.createIfcProject(
    GlobalId=gid("project"),
    OwnerHistory=owner,
    Name="Data Hall 1 MEP Coordination",
    Description="Coordinated overhead/underfloor MEP model - hall_seed000_d000",
    UnitsInContext=unit_assignment,
)

geom_ctx = ifc.createIfcGeometricRepresentationContext(
    ContextIdentifier="Model",
    ContextType="Model",
    CoordinateSpaceDimension=3,
    Precision=1.0e-5,
    WorldCoordinateSystem=ifc.createIfcAxis2Placement3D(
        Location=ifc.createIfcCartesianPoint((0.0, 0.0, 0.0))
    ),
    TrueNorth=ifc.createIfcDirection((0.0, 1.0)),
)
body_ctx = ifc.createIfcGeometricRepresentationSubContext(
    ContextIdentifier="Body",
    ContextType="Model",
    ParentContext=geom_ctx,
    TargetView="MODEL_VIEW",
)

site = ifc.createIfcSite(
    GlobalId=gid("site"),
    OwnerHistory=owner,
    Name="Site",
    CompositionType="ELEMENT",
)
building = ifc.createIfcBuilding(
    GlobalId=gid("building"),
    OwnerHistory=owner,
    Name="Meridian Data Center Phase 1 - Data Hall 1",
    CompositionType="ELEMENT",
)
storey = ifc.createIfcBuildingStorey(
    GlobalId=gid("storey"),
    OwnerHistory=owner,
    Name="Data Hall",
    Description="Finished floor +/-0; overhead plenum +2600..+3115; underfloor plenum -900..-55",
    Elevation=0.0,
    CompositionType="ELEMENT",
)
ifc.createIfcRelAggregates(
    GlobalId=gid("agg-p-s"),
    OwnerHistory=owner,
    RelatingObject=project,
    RelatedObjects=[site],
)
ifc.createIfcRelAggregates(
    GlobalId=gid("agg-s-b"),
    OwnerHistory=owner,
    RelatingObject=site,
    RelatedObjects=[building],
)
ifc.createIfcRelAggregates(
    GlobalId=gid("agg-b-st"),
    OwnerHistory=owner,
    RelatingObject=building,
    RelatedObjects=[storey],
)

storey_placement = ifc.createIfcLocalPlacement(
    PlacementRelTo=None,
    RelativePlacement=ifc.createIfcAxis2Placement3D(
        Location=ifc.createIfcCartesianPoint((0.0, 0.0, 0.0))
    ),
)
storey.ObjectPlacement = storey_placement
storey.Representation = None

CONTAINED = []


# ----------------------------------------------------------------------------
# geometry helpers (2D profiles, translations in metres)
# ----------------------------------------------------------------------------
def _rect_profile_2d(width, depth):
    """Closed 2D rectangle profile centred at local origin (mm)."""
    hw, hd = width / 2.0, depth / 2.0
    pts = [
        (-hw, -hd),
        (hw, -hd),
        (hw, hd),
        (-hw, hd),
        (-hw, -hd),
    ]
    poly = ifc.createIfcPolyline([ifc.createIfcCartesianPoint(p) for p in pts])
    return ifc.createIfcArbitraryClosedProfileDef(ProfileType="AREA", OuterCurve=poly)


def _circle_profile_2d(radius):
    return ifc.createIfcCircleProfileDef(
        ProfileType="AREA",
        Radius=radius,
        Position=ifc.createIfcAxis2Placement2D(
            Location=ifc.createIfcCartesianPoint((0.0, 0.0))
        ),
    )


def _extruded_solid(profile, depth):
    return ifc.createIfcExtrudedAreaSolid(
        SweptArea=profile,
        Position=ifc.createIfcAxis2Placement3D(
            Location=ifc.createIfcCartesianPoint((0.0, 0.0, 0.0))
        ),
        ExtrudedDirection=ifc.createIfcDirection((0.0, 0.0, 1.0)),
        Depth=float(depth),
    )


def _shape(rep_key, solid):
    shape = ifc.createIfcShapeRepresentation(
        ContextOfItems=body_ctx,
        RepresentationIdentifier="Body",
        RepresentationType="SweptSolid",
        Items=[solid],
    )
    return ifc.createIfcProductDefinitionShape(Representations=[shape])


def make_placement(key, x, y, z, axis=None, ref=None):
    if axis is None:
        axis = (0.0, 0.0, 1.0)
    if ref is None:
        ref = (1.0, 0.0, 0.0)
    ax = ifc.createIfcAxis2Placement3D(
        Location=ifc.createIfcCartesianPoint((x / 1000.0, y / 1000.0, z / 1000.0)),
        Axis=ifc.createIfcDirection(axis),
        RefDirection=ifc.createIfcDirection(ref),
    )
    return ifc.createIfcLocalPlacement(PlacementRelTo=storey_placement, RelativePlacement=ax)


def add_box_element(
    key,
    ifc_class,
    name,
    object_type,
    predefined_type,
    cx,
    cy,
    z0,
    width_x,
    depth_y,
    height_z,
    rot_deg=0.0,
    tag=None,
    extra_psets=None,
):
    """Vertical extrusion of a centred footprint rectangle about its centre."""
    prof = _rect_profile_2d(width_x, depth_y)
    solid = _extruded_solid(prof, height_z)
    rep = _shape(key + ":shape", solid)
    ang = rot_deg * 3.141592653589793 / 180.0
    import math

    ca, sa = math.cos(ang), math.sin(ang)
    pl = make_placement(key + ":pl", cx, cy, z0, axis=(0.0, 0.0, 1.0), ref=(ca, sa, 0.0))
    kwargs = dict(
        GlobalId=gid(key),
        OwnerHistory=owner,
        Name=name,
        ObjectType=object_type,
        ObjectPlacement=pl,
        Representation=rep,
        Tag=tag if tag is not None else name,
    )
    if predefined_type is not None:
        kwargs["PredefinedType"] = predefined_type
    el = ifc.create_entity(ifc_class, **kwargs)
    CONTAINED.append(el)
    base = {
        "Tag": tag if tag is not None else name,
        "Name": name,
        "ObjectType": object_type,
        "ElementClass": ifc_class,
        "GeometryType": "ExtrudedRectangle",
        "FootprintCenterX": float(cx),
        "FootprintCenterY": float(cy),
        "Width": float(width_x),
        "Depth": float(depth_y),
        "Height": float(height_z),
        "BaseElevation": float(z0),
        "TopElevation": float(z0 + height_z),
        "RotationDeg": float(rot_deg),
    }
    if extra_psets:
        base.update(extra_psets)
    attach_standard_psets(el, key, base, extra_psets or {})
    return el


def add_cylinder_element(
    key,
    ifc_class,
    name,
    object_type,
    predefined_type,
    cx,
    cy,
    z0,
    radius,
    height_z,
    tag=None,
    extra_psets=None,
):
    prof = _circle_profile_2d(radius)
    solid = _extruded_solid(prof, height_z)
    rep = _shape(key + ":shape", solid)
    pl = make_placement(key + ":pl", cx, cy, z0)
    kwargs = dict(
        GlobalId=gid(key),
        OwnerHistory=owner,
        Name=name,
        ObjectType=object_type,
        ObjectPlacement=pl,
        Representation=rep,
        Tag=tag if tag is not None else name,
    )
    if predefined_type is not None:
        kwargs["PredefinedType"] = predefined_type
    el = ifc.create_entity(ifc_class, **kwargs)
    CONTAINED.append(el)
    base = {
        "Tag": tag if tag is not None else name,
        "Name": name,
        "ObjectType": object_type,
        "ElementClass": ifc_class,
        "GeometryType": "ExtrudedCircle",
        "FootprintCenterX": float(cx),
        "FootprintCenterY": float(cy),
        "Diameter": float(radius * 2.0),
        "Radius": float(radius),
        "Height": float(height_z),
        "BaseElevation": float(z0),
        "TopElevation": float(z0 + height_z),
    }
    if extra_psets:
        base.update(extra_psets)
    attach_standard_psets(el, key, base, extra_psets or {})
    return el


def add_segment_element(
    key,
    ifc_class,
    name,
    object_type,
    predefined_type,
    p1,
    p2,
    z_center,
    profile_shape,
    width,
    height,
    tag,
    service,
    extra_psets,
):
    """Straight horizontal axis-aligned segment; local Z runs along the segment.

    profile_shape: 'rect' (width horizontal perpendicular x height vertical) or 'circle' (diameter=width).
    """
    x1, y1 = float(p1[0]), float(p1[1])
    x2, y2 = float(p2[0]), float(p2[1])
    dx, dy = x2 - x1, y2 - y1
    if abs(dx) < 1e-9 and abs(dy) < 1e-9:
        raise ValueError("zero-length segment " + name)
    if abs(dx) >= abs(dy):
        # horizontal along X; sort so local +Z = world +X
        if dx < 0:
            x1, x2 = x2, x1
            y1, y2 = y2, y1
        length = abs(x2 - x1)
        axis = (1.0, 0.0, 0.0)
        ref = (0.0, 1.0, 0.0)   # local X -> world +Y (horizontal width)
        sx, sy = x1, y1
    else:
        # vertical in plan along Y; sort so local +Z = world +Y
        if dy < 0:
            x1, x2 = x2, x1
            y1, y2 = y2, y1
        length = abs(y2 - y1)
        axis = (0.0, 1.0, 0.0)
        ref = (-1.0, 0.0, 0.0)  # local X -> world -X (horizontal width)
        sx, sy = x1, y1

    if profile_shape == "circle":
        prof = _circle_profile_2d(width / 2.0)
        bottom = z_center - width / 2.0
        top = z_center + width / 2.0
    else:
        prof = _rect_profile_2d(width, height)
        bottom = z_center - height / 2.0
        top = z_center + height / 2.0
    solid = _extruded_solid(prof, length)
    rep = _shape(key + ":shape", solid)
    pl = make_placement(key + ":pl", sx, sy, z_center, axis=axis, ref=ref)
    kwargs = dict(
        GlobalId=gid(key),
        OwnerHistory=owner,
        Name=name,
        ObjectType=object_type,
        ObjectPlacement=pl,
        Representation=rep,
        Tag=tag,
    )
    if predefined_type is not None:
        kwargs["PredefinedType"] = predefined_type
    el = ifc.create_entity(ifc_class, **kwargs)
    CONTAINED.append(el)
    zone = "OVERHEAD" if bottom >= MIN_CLEAR else ("UNDERFLOOR" if top <= UNDERFLOOR_TOP_LIMIT else "CLEAR_HEIGHT")
    tier = "TRAY" if "Tray" in service else ("BUSWAY" if "Busway" in service else "CHW")
    base = {
        "Tag": tag,
        "Name": name,
        "ObjectType": object_type,
        "ElementClass": ifc_class,
        "Service": service,
        "GeometryType": "Extruded" + ("Circle" if profile_shape == "circle" else "Rectangle"),
        "StartX": float(x1),
        "StartY": float(y1),
        "StartZ": float(z_center),
        "EndX": float(x2),
        "EndY": float(y2),
        "EndZ": float(z_center),
        "Length": float(length),
        "CenterlineElevation": float(z_center),
        "BottomElevation": float(bottom),
        "TopElevation": float(top),
        "Zone": zone,
        "Tier": tier,
    }
    if profile_shape == "circle":
        base["Diameter"] = float(width)
        base["OuterDiameter"] = float(width)
        base["Radius"] = float(width / 2.0)
    else:
        base["Width"] = float(width)
        base["Height"] = float(height)
    base.update(extra_psets)
    if isinstance(extra_psets, dict) and isinstance(extra_psets.get("Pset_DCM_Routing"), dict):
        extra_psets["Pset_DCM_Routing"].update({
            "StartX": float(x1),
            "StartY": float(y1),
            "StartZ": float(z_center),
            "EndX": float(x2),
            "EndY": float(y2),
            "EndZ": float(z_center),
            "Length": float(length),
            "Zone": zone,
            "Tier": tier,
        })
    attach_standard_psets(el, key, base, extra_psets)
    return el


# ----------------------------------------------------------------------------
# property set helpers
# ----------------------------------------------------------------------------
def _pv(name, value):
    if isinstance(value, bool):
        nv = ifc.createIfcBoolean(value)
    elif isinstance(value, int):
        nv = ifc.createIfcInteger(value)
    elif isinstance(value, float):
        nv = ifc.createIfcReal(float(value))
    elif value is None:
        nv = ifc.createIfcLabel("")
    else:
        nv = ifc.createIfcLabel(str(value))
    return ifc.createIfcPropertySingleValue(Name=name, NominalValue=nv)


def add_pset(element, key, pset_name, props):
    clean = {str(k): v for k, v in props.items() if v is not None}
    if not clean:
        clean = {"Note": ""}
    pset = ifc.createIfcPropertySet(
        GlobalId=gid(f"pset:{key}:{pset_name}"),
        OwnerHistory=owner,
        Name=pset_name,
        HasProperties=[_pv(k, v) for k, v in sorted(clean.items())],
    )
    ifc.createIfcRelDefinesByProperties(
        GlobalId=gid(f"relpset:{key}:{pset_name}"),
        OwnerHistory=owner,
        RelatedObjects=[element],
        RelatingPropertyDefinition=pset,
    )
    return pset


def attach_standard_psets(element, key, base, extra):
    common = {
        "Tag": base.get("Tag"),
        "Name": base.get("Name"),
        "ObjectType": base.get("ObjectType"),
        "Type": base.get("ObjectType"),
        "ElementType": base.get("ObjectType"),
        "Category": base.get("ObjectType"),
        "ElementClass": base.get("ElementClass"),
    }
    add_pset(element, key, "Pset_DCM_Common", common)
    add_pset(element, key, "Pset_DCM_Identity", common)
    add_pset(element, key, "Pset_DCM_Element", common)
    geom = {
        "GeometryType": base.get("GeometryType"),
        "FootprintCenterX": base.get("FootprintCenterX"),
        "FootprintCenterY": base.get("FootprintCenterY"),
        "Width": base.get("Width"),
        "Depth": base.get("Depth"),
        "Height": base.get("Height"),
        "Diameter": base.get("Diameter"),
        "BaseElevation": base.get("BaseElevation"),
        "TopElevation": base.get("TopElevation"),
        "CenterlineElevation": base.get("CenterlineElevation"),
        "StartX": base.get("StartX"),
        "StartY": base.get("StartY"),
        "StartZ": base.get("StartZ"),
        "EndX": base.get("EndX"),
        "EndY": base.get("EndY"),
        "EndZ": base.get("EndZ"),
        "Length": base.get("Length"),
        "Zone": base.get("Zone"),
        "Tier": base.get("Tier"),
        "Service": base.get("Service"),
        "RotationDeg": base.get("RotationDeg"),
    }
    add_pset(element, key, "Pset_DCM_Geometry", geom)
    # extra psets dict may contain either direct property dicts or markers
    for name, props in extra.items():
        if name.startswith("__"):
            continue
        if isinstance(props, dict):
            add_pset(element, key, name, props)
        else:
            # extra key/value merged into a general equipment/routing set
            pass


# ----------------------------------------------------------------------------
# 1. ACCESS FLOOR
# ----------------------------------------------------------------------------
access_floor = add_box_element(
    "access_floor",
    "IfcSlab",
    "Access Floor Panel",
    "AccessFloor",
    "FLOOR",
    HALL_X / 2.0,
    HALL_Y / 2.0,
    -FLOOR_THK,
    HALL_X,
    HALL_Y,
    FLOOR_THK,
    0.0,
    tag="AF-01",
    extra_psets={
        "Pset_DCM_AccessFloor": {
            "Thickness": FLOOR_THK,
            "TopElevation": 0.0,
            "BottomElevation": -FLOOR_THK,
            "TileSize": 600.0,
            "GridOrigin": "SW internal corner (0,0)",
            "UnderfloorClearanceMin": 20.0,
            "UnderfloorZoneBottom": SLAB_TOP,
            "UnderfloorZoneTop": UNDERFLOOR_TOP_LIMIT,
        }
    },
)

# ----------------------------------------------------------------------------
# 2. STRUCTURAL COLUMNS (600 x 600, full clear height 0..+3600)
# ----------------------------------------------------------------------------
COL_XS = [8400.0, 16800.0, 25200.0]
COL_YS = [8400.0, 16800.0]
col_i = 0
for yy in COL_YS:
    for xx in COL_XS:
        col_i += 1
        grid_col = {8400.0: "A", 16800.0: "B", 25200.0: "C"}[xx]
        grid_row = {8400.0: "2", 16800.0: "3"}[yy]
        add_box_element(
            f"col-{col_i}",
            "IfcColumn",
            f"COL-{grid_col}{grid_row}",
            "StructuralColumn",
            "COLUMN",
            xx,
            yy,
            0.0,
            600.0,
            600.0,
            SOFFIT,
            0.0,
            tag=f"COL-{grid_col}{grid_row}",
            extra_psets={
                "Pset_DCM_Column": {
                    "GridColumn": grid_col,
                    "GridRow": grid_row,
                    "CenterX": xx,
                    "CenterY": yy,
                    "Width": 600.0,
                    "Depth": 600.0,
                    "Height": SOFFIT,
                    "BaseElevation": 0.0,
                    "TopElevation": SOFFIT,
                    "HardObstruction": True,
                    "RunsFullClearHeight": True,
                }
            },
        )

# ----------------------------------------------------------------------------
# 3. ROWS: RACKS (C1/N1) AND IN-ROW CRAHs
# ----------------------------------------------------------------------------
ROWS = [
    # row, y_south, front, bay sequence
    ("A", 2400.0, "SOUTH", "4C1 CU 3C1 N1 3C1 CU CA 6C1 SP CU 5C1"),
    ("B", 5400.0, "NORTH", "4C1 CU 5C1 2N1 CU CA 7C1 SP CU 5C1"),
    ("C", 7800.0, "SOUTH", "3C1 CU 6C1 2-600 CU CA N1 4C1 CU SP C1 2-600 3C1"),
    ("D", 10800.0, "NORTH", "4C1 CU 3C1 2N1 2C1 CU CA 7C1 SP CU 5C1"),
    ("E", 13200.0, "SOUTH", "4C1 CU 5C1 N1 C1 CU CA 6C1 SP CU 5C1"),
    ("F", 16200.0, "NORTH", "4C1 CU 5C1 2-600 CU CA 2N1 5C1 SP -600 CU 4C1"),
]
CA_EAST = 11400.0
ROW_DEPTH = 1200.0
ROW_HEIGHT = 2000.0
rack_count = 0
crah_count = 0
row_layout_log = {}

for row, y_south, front, seq in ROWS:
    rot = 0.0 if front == "SOUTH" else 180.0
    x = 1800.0
    rack_no = 0
    crah_no = 0
    tokens = []
    for tok in seq.split():
        if tok in ("C1", "N1", "CU", "SP", "-600", "-800", "CA"):
            tokens.append(tok)
        else:
            # leading count e.g. 4C1, 2N1, 2-600
            import re

            m = re.match(r"^(\d+)(C1|N1|-600|-800)$", tok)
            if not m:
                raise ValueError("bad sequence token " + tok)
            n = int(m.group(1))
            tokens.extend([m.group(2)] * n)
    row_layout_log[row] = []
    for tok in tokens:
        if tok == "CA":
            w = CA_EAST - x
            row_layout_log[row].append(("CA", x, w))
            x = CA_EAST
            continue
        if tok == "SP":
            row_layout_log[row].append(("SP", x, 600.0))
            x += 600.0
            continue
        if tok in ("-600", "-800"):
            w = float(tok[1:])
            row_layout_log[row].append((tok, x, w))
            x += w
            continue
        if tok in ("C1", "N1"):
            w = 600.0 if tok == "C1" else 800.0
            rack_no += 1
            rack_count += 1
            tag = f"RACK-{row}{rack_no:02d}"
            cx = x + w / 2.0
            cy = y_south + ROW_DEPTH / 2.0
            add_box_element(
                f"rack-{tag}",
                "IfcFurniture",
                tag,
                "Rack",
                "USERDEFINED",
                cx,
                cy,
                0.0,
                w,
                ROW_DEPTH,
                ROW_HEIGHT,
                rot,
                tag=tag,
                extra_psets={
                    "Pset_DCM_Equipment": {
                        "Tag": tag,
                        "EquipmentType": tok,
                        "Row": row,
                        "Width": w,
                        "Depth": ROW_DEPTH,
                        "Height": ROW_HEIGHT,
                        "RU": 42,
                        "RatedKW": 8.0,
                        "LoadKg": 1363.0,
                        "FrontFaces": front,
                        "Facing": front,
                        "RotationDeg": rot,
                        "FrontDirection": "(0,-1)" if front == "SOUTH" else "(0,1)",
                        "BaseElevation": 0.0,
                        "TopElevation": ROW_HEIGHT,
                    },
                    "Pset_DCM_Rack": {
                        "Tag": tag,
                        "Type": tok,
                        "Row": row,
                        "FrontFaces": front,
                        "RotationDeg": rot,
                        "Width": w,
                        "Depth": ROW_DEPTH,
                        "Height": ROW_HEIGHT,
                        "RU": 42,
                        "RatedKW": 8.0,
                        "LoadKg": 1363.0,
                        "CabinetType": "C1 (600 wide)" if tok == "C1" else "N1 (800 wide distributor)",
                    },
                },
            )
            row_layout_log[row].append((tok, x, w))
            x += w
            continue
        if tok == "CU":
            w = 600.0
            crah_no += 1
            crah_count += 1
            tag = f"CRAH-{row}{crah_no:02d}"
            cx = x + w / 2.0
            cy = y_south + ROW_DEPTH / 2.0
            add_box_element(
                f"crah-{tag}",
                "IfcUnitaryEquipment",
                tag,
                "CRAH",
                "USERDEFINED",
                cx,
                cy,
                0.0,
                w,
                ROW_DEPTH,
                ROW_HEIGHT,
                rot,
                tag=tag,
                extra_psets={
                    "Pset_DCM_Equipment": {
                        "Tag": tag,
                        "EquipmentType": "CRAH",
                        "Row": row,
                        "Width": w,
                        "Depth": ROW_DEPTH,
                        "Height": ROW_HEIGHT,
                        "CapacityKW": 50.0,
                        "AirflowM3h": 9000.0,
                        "FrontFaces": front,
                        "Facing": front,
                        "RotationDeg": rot,
                        "FrontDirection": "(0,-1)" if front == "SOUTH" else "(0,1)",
                        "Service": "CHILLED WATER, DN50",
                    },
                    "Pset_DCM_CRAH": {
                        "Tag": tag,
                        "Placement": "IN-ROW",
                        "Row": row,
                        "FrontFaces": front,
                        "RotationDeg": rot,
                        "Width": w,
                        "Depth": ROW_DEPTH,
                        "Height": ROW_HEIGHT,
                        "CapacityKW": 50.0,
                        "AirflowM3h": 9000.0,
                        "Service": "CHILLED WATER, DN50",
                    },
                },
            )
            row_layout_log[row].append((tok, x, w))
            x += w
            continue

assert rack_count == 128, rack_count
assert crah_count == 18, crah_count

# ----------------------------------------------------------------------------
# 4. PERIMETER CRAHs
# ----------------------------------------------------------------------------
PERIM_CRAHS = [
    ("CRAH-01", 600.0, 0.0, "B01"),
    ("CRAH-02", 9000.0, 0.0, "P01"),
    ("CRAH-03", 16800.0, 0.0, "AC01"),
    ("CRAH-04", 25200.0, 0.0, "AQ01"),
]
for tag, x0, y0, tile in PERIM_CRAHS:
    add_box_element(
        f"crah-{tag}",
        "IfcUnitaryEquipment",
        tag,
        "CRAH",
        "USERDEFINED",
        x0 + 600.0,
        y0 + 450.0,
        0.0,
        1200.0,
        900.0,
        2000.0,
        180.0,  # front faces NORTH
        tag=tag,
        extra_psets={
            "Pset_DCM_Equipment": {
                "Tag": tag,
                "EquipmentType": "CRAH",
                "Placement": "PERIMETER",
                "Tile": tile,
                "Width": 1200.0,
                "Depth": 900.0,
                "Height": 2000.0,
                "CapacityKW": 100.0,
                "AirflowM3h": 20000.0,
                "FrontFaces": "NORTH",
                "Facing": "NORTH",
                "RotationDeg": 180.0,
                "FrontDirection": "(0,1)",
                "Service": "CHILLED WATER, DN100",
            },
            "Pset_DCM_CRAH": {
                "Tag": tag,
                "Placement": "PERIMETER",
                "Tile": tile,
                "FrontFaces": "NORTH",
                "RotationDeg": 180.0,
                "Width": 1200.0,
                "Depth": 900.0,
                "Height": 2000.0,
                "CapacityKW": 100.0,
                "AirflowM3h": 20000.0,
                "Service": "CHILLED WATER, DN100",
            },
        },
    )

# ----------------------------------------------------------------------------
# 5. PDUs (front flush with served row front face; dedicated space above)
# ----------------------------------------------------------------------------
PDUS = [
    ("PDU-01", "A", "AJ05", 21000.0, 2400.0, "SOUTH", 0.0),
    ("PDU-02", "B", "AK10", 21600.0, 6600.0, "NORTH", 180.0),
    ("PDU-03", "C", "AJ14", 21000.0, 7800.0, "SOUTH", 0.0),
    ("PDU-04", "D", "AK19", 21600.0, 12000.0, "NORTH", 180.0),
    ("PDU-05", "E", "AJ23", 21000.0, 13200.0, "SOUTH", 0.0),
    ("PDU-06", "F", "AK28", 21600.0, 17400.0, "NORTH", 180.0),
]
PDU_W, PDU_D, PDU_H = 762.0, 813.0, 1959.0
for tag, row, tile, x0, front_y, front, rot in PDUS:
    if front == "SOUTH":
        y_south = front_y
    else:
        y_south = front_y - PDU_D
    cx = x0 + PDU_W / 2.0
    cy = y_south + PDU_D / 2.0
    add_box_element(
        f"pdu-{tag}",
        "IfcElectricDistributionBoard",
        tag,
        "PDU",
        "USERDEFINED",
        cx,
        cy,
        0.0,
        PDU_W,
        PDU_D,
        PDU_H,
        rot,
        tag=tag,
        extra_psets={
            "Pset_DCM_Equipment": {
                "Tag": tag,
                "EquipmentType": "PDU",
                "ServesRow": row,
                "Tile": tile,
                "Width": PDU_W,
                "Depth": PDU_D,
                "Height": PDU_H,
                "RatingKVA": 225.0,
                "FrontFaces": front,
                "Facing": front,
                "RotationDeg": rot,
                "FrontDirection": "(0,-1)" if front == "SOUTH" else "(0,1)",
                "WorkingSpaceDepth": 900.0,
                "DedicatedElectricalSpaceHeight": 1800.0,
                "NoPipingAbove": True,
                "BaseElevation": 0.0,
                "TopElevation": PDU_H,
            },
            "Pset_DCM_PDU": {
                "Tag": tag,
                "ServesRow": row,
                "Tile": tile,
                "FrontFaces": front,
                "RotationDeg": rot,
                "Width": PDU_W,
                "Depth": PDU_D,
                "Height": PDU_H,
                "RatingKVA": 225.0,
                "WorkingSpaceDepth": 900.0,
                "DedicatedSpaceHeight": 1800.0,
                "TopElevation": PDU_H,
            },
        },
    )

# ----------------------------------------------------------------------------
# 6. COLD-AISLE CONTAINMENT (roof panels + end doors)
# ----------------------------------------------------------------------------
CONTAINMENTS = [
    ("CAC-BC", "ROWS B / C", 6600.0, 7800.0, 6500.0, 7900.0),
    ("CAC-DE", "ROWS D / E", 12000.0, 13200.0, 11900.0, 13300.0),
]
ROOF_UNDERSIDE = 2000.0
ROOF_THK = 55.5
DOOR_THK = 60.0
DOOR_H = 2055.5
ROOF_SEGMENTS = [(1800.0, 10200.0), (11400.0, 19800.0)]
for cac_tag, contains, aisle_y0, aisle_y1, roof_y0, roof_y1 in CONTAINMENTS:
    for si, (xs, xe) in enumerate(ROOF_SEGMENTS, start=1):
        add_box_element(
            f"roof-{cac_tag}-{si}",
            "IfcBuildingElementProxy",
            f"{cac_tag}-ROOF-{si}",
            "ContainmentRoof",
            "USERDEFINED",
            (xs + xe) / 2.0,
            (roof_y0 + roof_y1) / 2.0,
            ROOF_UNDERSIDE,
            xe - xs,
            roof_y1 - roof_y0,
            ROOF_THK,
            0.0,
            tag=f"{cac_tag}-R{si}",
            extra_psets={
                "Pset_DCM_Containment": {
                    "Tag": f"{cac_tag}-R{si}",
                    "ContainmentTag": cac_tag,
                    "ContainsRows": contains,
                    "PanelIndex": si,
                    "RoofPanels": 2,
                    "RoofWidth": 1400.0,
                    "RoofThickness": ROOF_THK,
                    "RoofUnderside": ROOF_UNDERSIDE,
                    "RoofTop": ROOF_UNDERSIDE + ROOF_THK,
                    "EndDoors": 4,
                    "DoorThickness": DOOR_THK,
                    "DoorHeight": DOOR_H,
                }
            },
        )
    # 4 end doors per containment: west end, west segment east end, east segment west end, east end
    # placed outside the roof panel x-extents to avoid roof/door volume overlap
    door_x_ranges = [
        (1800.0 - DOOR_THK, 1800.0),
        (10200.0, 10200.0 + DOOR_THK),
        (11400.0 - DOOR_THK, 11400.0),
        (19800.0, 19800.0 + DOOR_THK),
    ]
    for di, (dx0, dx1) in enumerate(door_x_ranges, start=1):
        add_box_element(
            f"door-{cac_tag}-{di}",
            "IfcBuildingElementProxy",
            f"{cac_tag}-DOOR-{di}",
            "ContainmentDoor",
            "USERDEFINED",
            (dx0 + dx1) / 2.0,
            (aisle_y0 + aisle_y1) / 2.0,
            0.0,
            dx1 - dx0,
            aisle_y1 - aisle_y0,
            DOOR_H,
            0.0,
            tag=f"{cac_tag}-D{di}",
            extra_psets={
                "Pset_DCM_Containment": {
                    "Tag": f"{cac_tag}-D{di}",
                    "ContainmentTag": cac_tag,
                    "ContainsRows": contains,
                    "DoorIndex": di,
                    "DoorThickness": DOOR_THK,
                    "DoorHeight": DOOR_H,
                    "RoofWidth": 1400.0,
                    "RoofThickness": ROOF_THK,
                    "RoofUnderside": ROOF_UNDERSIDE,
                }
            },
        )

# ----------------------------------------------------------------------------
# 7. SPRINKLER HEADS (63 ceiling + 16 in-aisle = 79)
# ----------------------------------------------------------------------------
CEIL_X = [1500.0, 4500.0, 7500.0, 10500.0, 13500.0, 16500.0, 19500.0, 22500.0, 25500.0]
CEIL_Y = [1500.0, 4500.0, 7500.0, 10500.0, 13500.0, 16500.0, 19500.0]
# Two heads interrupted by columns are relocated clear (as drawn on F-101)
RELOCATED = {
    (16500.0, 16500.0): (16425.0, 16500.0),
    (25500.0, 16500.0): (25500.0, 16425.0),
}
HEAD_RADIUS = 75.0
ceil_i = 0
for yy in CEIL_Y:
    for xx in CEIL_X:
        hx, hy = RELOCATED.get((xx, yy), (xx, yy))
        relocated = (xx, yy) in RELOCATED
        ceil_i += 1
        tag = f"SH-C-{ceil_i:02d}"
        add_cylinder_element(
            f"spr-{tag}",
            "IfcFireSuppressionTerminal",
            tag,
            "SprinklerHead",
            "SPRINKLER",
            hx,
            hy,
            DEFLECTOR_CEILING,
            HEAD_RADIUS,
            20.0,  # 3575..3595 (5 mm below ceiling soffit)
            tag=tag,
            extra_psets={
                "Pset_DCM_Sprinkler": {
                    "Tag": tag,
                    "HeadType": "CEILING",
                    "Mounting": "CEILING",
                    "DeflectorElevation": DEFLECTOR_CEILING,
                    "NominalGridX": xx,
                    "NominalGridY": yy,
                    "Relocated": relocated,
                    "Radius": HEAD_RADIUS,
                    "Diameter": HEAD_RADIUS * 2.0,
                    "CoverageAreaM2": 20.9,
                    "SpacingMaxX": 4600.0,
                    "SpacingMaxY": 4600.0,
                    "StandoffClearBelow": SPRINKLER_STANDOFF,
                },
                "Pset_DCM_FireProtection": {
                    "Tag": tag,
                    "HeadType": "CEILING",
                    "DeflectorElevation": DEFLECTOR_CEILING,
                    "Pendent": True,
                    "System": "WET-PIPE",
                    "RelocatedClearOfStructure": relocated,
                },
            },
        )

INAISLE_X = [2300.0, 4767.0, 7233.0, 9700.0, 11900.0, 14367.0, 16833.0, 19300.0]
INAISLE_LINES = [(7200.0, "CAC-BC"), (12600.0, "CAC-DE")]
in_i = 0
for yy, cac in INAISLE_LINES:
    for xx in INAISLE_X:
        in_i += 1
        tag = f"SH-I-{in_i:02d}"
        add_cylinder_element(
            f"spr-{tag}",
            "IfcFireSuppressionTerminal",
            tag,
            "SprinklerHead",
            "SPRINKLER",
            xx,
            yy,
            DEFLECTOR_INAISLE,
            HEAD_RADIUS,
            105.0,  # 1890..1995 (5 mm below containment roof underside 2000)
            tag=tag,
            extra_psets={
                "Pset_DCM_Sprinkler": {
                    "Tag": tag,
                    "HeadType": "IN-AISLE",
                    "Mounting": "CONTAINMENT_ROOF",
                    "ContainmentTag": cac,
                    "DeflectorElevation": DEFLECTOR_INAISLE,
                    "RoofUndersideElevation": ROOF_UNDERSIDE,
                    "Relocated": False,
                    "Radius": HEAD_RADIUS,
                    "Diameter": HEAD_RADIUS * 2.0,
                    "StandoffClearBelow": SPRINKLER_STANDOFF,
                },
                "Pset_DCM_FireProtection": {
                    "Tag": tag,
                    "HeadType": "IN-AISLE",
                    "DeflectorElevation": DEFLECTOR_INAISLE,
                    "Pendent": True,
                    "System": "WET-PIPE",
                    "RequiredBeneathContainmentRoof": True,
                },
            },
        )

# ----------------------------------------------------------------------------
# 8. MEP SERVICE ROUTES
# ----------------------------------------------------------------------------
# Common plan tree for tray & busway; CHW adds south perimeter CRAH branch.
COMMON_SEGMENTS = [
    ("S1", (0.0, 9900.0), (1800.0, 9900.0), "ENTRY"),
    ("S2", (1800.0, 9900.0), (16600.0, 9900.0), "ROW_HEADER_CD"),
    ("S3", (1800.0, 5450.0), (16600.0, 5450.0), "ROW_HEADER_AB"),
    ("S4", (1800.0, 14500.0), (17000.0, 14500.0), "ROW_HEADER_EF"),
    ("S5", (1800.0, 5450.0), (1800.0, 9900.0), "TRUNK_WEST_LOW"),
    ("S6", (1800.0, 9900.0), (1800.0, 14500.0), "TRUNK_WEST_HIGH"),
]
CHW_EXTRA_SEGMENTS = [
    ("S7", (1800.0, 1300.0), (1800.0, 5450.0), "TRUNK_WEST_PERIM"),
    ("S8", (1800.0, 1300.0), (23900.0, 1300.0), "PERIMETER_CRAH_HEADER"),
]

# Tray (overhead)
for sid, p1, p2, desc in COMMON_SEGMENTS:
    add_segment_element(
        f"tray-{sid}",
        "IfcCableCarrierSegment",
        f"CT-1-{sid}",
        "CableTray",
        "CABLETRAYSEGMENT",
        p1,
        p2,
        TRAY_CENTER,
        "rect",
        TRAY_W,
        TRAY_H,
        tag=f"CT-1-{sid}",
        service="TELECOM CABLE TRAY",
        extra_psets={
            "Pset_DCM_Routing": {
                "Service": "TELECOM CABLE TRAY",
                "Tag": f"CT-1-{sid}",
                "SegmentIndex": sid,
                "SegmentDescription": desc,
                "SectionWidth": TRAY_W,
                "SectionHeight": TRAY_H,
                "Section": "683 x 127",
                "PermittedZone": "OVERHEAD OR PLENUM",
                "Tier": "TRAY",
                "Elevation": TRAY_CENTER,
                "BottomElevation": TRAY_BOTTOM,
                "TopElevation": TRAY_TOP,
                "EntryPoint": "(0, 9900)",
                "SupportSpacingMax": 1500.0,
                "SeparationFromPowerMin": 300.0,
                "LadderNominalWidth": 610.0,
            },
            "Pset_DCM_Service": {
                "Service": "TELECOM CABLE TRAY",
                "Tag": f"CT-1-{sid}",
                "SystemTag": "CT-1",
                "SegmentIndex": sid,
                "Elevation": TRAY_CENTER,
                "BottomElevation": TRAY_BOTTOM,
                "TopElevation": TRAY_TOP,
            },
            "Pset_DCM_Pathway": {
                "Service": "TELECOM CABLE TRAY",
                "Section": "683 x 127",
                "Type": "CABLE TRAY, LADDER",
                "PermittedZone": "OVERHEAD OR PLENUM",
                "SeparationSupport": "300 FROM POWER; SUPPORT AT 1500 MAX",
            },
            "Pset_DCM_CableTray": {
                "Tag": f"CT-1-{sid}",
                "Service": "TELECOM",
                "Type": "CABLE TRAY, LADDER",
                "Width": TRAY_W,
                "Height": TRAY_H,
                "NominalLadderWidth": 610.0,
                "SupportSpacingMax": 1500.0,
                "SeparationFromPower": 300.0,
            },
        },
    )

# Busway (underfloor plenum, z top = -60 mm, 25 mm below underside of floor panel)
for sid, p1, p2, desc in COMMON_SEGMENTS:
    add_segment_element(
        f"busway-{sid}",
        "IfcCableSegment",
        f"BW-1-{sid}",
        "Busway",
        "BUSBARSEGMENT",
        p1,
        p2,
        BUS_CENTER,
        "rect",
        BUS_W,
        BUS_H,
        tag=f"BW-1-{sid}",
        service="POWER BUSWAY",
        extra_psets={
            "Pset_DCM_Routing": {
                "Service": "POWER BUSWAY",
                "Tag": f"BW-1-{sid}",
                "SegmentIndex": sid,
                "SegmentDescription": desc,
                "SectionWidth": BUS_W,
                "SectionHeight": BUS_H,
                "Section": "128 x 147",
                "PermittedZone": "OVERHEAD OR PLENUM",
                "Tier": "BUSWAY",
                "Elevation": BUS_CENTER,
                "BottomElevation": BUS_BOTTOM,
                "TopElevation": BUS_TOP,
                "EntryPoint": "(0, 9900)",
                "SupportSpacingMax": 1500.0,
                "SeparationFromTrayMin": 300.0,
                "FeedsPDUs": "PDU-01..PDU-06",
            },
            "Pset_DCM_Service": {
                "Service": "POWER BUSWAY",
                "Tag": f"BW-1-{sid}",
                "SystemTag": "BW-1",
                "SegmentIndex": sid,
                "Elevation": BUS_CENTER,
                "BottomElevation": BUS_BOTTOM,
                "TopElevation": BUS_TOP,
            },
            "Pset_DCM_Pathway": {
                "Service": "POWER BUSWAY",
                "Section": "128 x 147",
                "Type": "BUSWAY",
                "PermittedZone": "OVERHEAD OR PLENUM",
                "SeparationSupport": "SUPPORT AT 1500 MAX",
            },
            "Pset_DCM_Busway": {
                "Tag": f"BW-1-{sid}",
                "Service": "POWER",
                "Width": BUS_W,
                "Height": BUS_H,
                "SupportSpacingMax": 1500.0,
                "FeedsPDUs": "PDU-01..PDU-06",
            },
        },
    )

# Chilled water (overhead, OD over insulation 168.3 mm)
for sid, p1, p2, desc in COMMON_SEGMENTS + CHW_EXTRA_SEGMENTS:
    add_segment_element(
        f"chw-{sid}",
        "IfcPipeSegment",
        f"CHW-1-{sid}",
        "CHWPipe",
        "RIGIDSEGMENT",
        p1,
        p2,
        CHW_CENTER,
        "circle",
        CHW_OD,
        0.0,
        tag=f"CHW-1-{sid}",
        service="CHILLED WATER",
        extra_psets={
            "Pset_DCM_Routing": {
                "Service": "CHILLED WATER",
                "Tag": f"CHW-1-{sid}",
                "SegmentIndex": sid,
                "SegmentDescription": desc,
                "Section": "OD 114.3 bare; OD 168.3 over insulation",
                "PermittedZone": "OVERHEAD OR PLENUM",
                "Tier": "CHW",
                "Elevation": CHW_CENTER,
                "BottomElevation": CHW_BOTTOM,
                "TopElevation": CHW_TOP,
                "EntryPoint": "(0, 9900)",
                "EntryType": "2 x DN100 SUPPLY + RETURN",
                "NominalDiameter": 100.0,
                "BareOD": CHW_BARE_OD,
                "InsulationThickness": CHW_INS,
                "OuterDiameter": CHW_OD,
                "ClashDiameter": CHW_OD,
                "SupportSpacing": "INSULATE 25 MIN",
            },
            "Pset_DCM_Service": {
                "Service": "CHILLED WATER",
                "Tag": f"CHW-1-{sid}",
                "SystemTag": "CHW-1",
                "SegmentIndex": sid,
                "Elevation": CHW_CENTER,
                "BottomElevation": CHW_BOTTOM,
                "TopElevation": CHW_TOP,
                "OuterDiameter": CHW_OD,
                "InsulationThickness": CHW_INS,
            },
            "Pset_DCM_Pathway": {
                "Service": "CHILLED WATER",
                "Section": "OD 114.3",
                "Type": "STEEL PIPE, DN100",
                "PermittedZone": "OVERHEAD OR PLENUM",
                "SeparationSupport": "INSULATE 25 MIN",
            },
            "Pset_DCM_CHW": {
                "Tag": f"CHW-1-{sid}",
                "Service": "CHILLED WATER",
                "NominalDiameter": 100.0,
                "BareOD": CHW_BARE_OD,
                "InsulationThickness": CHW_INS,
                "OuterDiameter": CHW_OD,
                "NoPipingAbovePDU": True,
            },
            "Pset_DCM_ChilledWater": {
                "Tag": f"CHW-1-{sid}",
                "Service": "CHILLED WATER",
                "NominalDiameter": 100.0,
                "BareOD": CHW_BARE_OD,
                "InsulationThickness": CHW_INS,
                "OuterDiameter": CHW_OD,
            },
            "Pset_DCM_Pipe": {
                "Tag": f"CHW-1-{sid}",
                "Service": "CHILLED WATER",
                "NominalDiameter": 100.0,
                "BareOD": CHW_BARE_OD,
                "InsulationThickness": CHW_INS,
                "OuterDiameter": CHW_OD,
            },
        },
    )

# ----------------------------------------------------------------------------
# 9. contain all elements in storey
# ----------------------------------------------------------------------------
ifc.createIfcRelContainedInSpatialStructure(
    GlobalId=gid("contained-all"),
    OwnerHistory=owner,
    RelatedElements=CONTAINED,
    RelatingStructure=storey,
)

# ----------------------------------------------------------------------------
# 10. write IFC + optional reconciliation log
# ----------------------------------------------------------------------------
ifc.write(OUT_PATH)

recon = {
    "drawing_set": ["A-101", "A-301", "A-601", "A-602", "M-101", "E-101", "F-101"],
    "units": "Model coordinates in millimetres; placement translations written in metres per contract.",
    "hall": {"width_mm": HALL_X, "depth_mm": HALL_Y, "finished_floor_z": 0.0, "soffit_z": SOFFIT},
    "levels": {
        "access_floor_thickness_mm": FLOOR_THK,
        "structural_slab_top_mm": SLAB_TOP,
        "underfloor_pathway_zone_mm": [SLAB_TOP, UNDERFLOOR_TOP_LIMIT],
        "min_clear_height_mm": MIN_CLEAR,
        "overhead_pathway_zone_mm": [MIN_CLEAR, OVERHEAD_TOP_LIMIT],
        "ceiling_deflector_mm": DEFLECTOR_CEILING,
        "sprinkler_standoff_mm": SPRINKLER_STANDOFF,
        "containment_roof_underside_mm": ROOF_UNDERSIDE,
        "containment_roof_thickness_mm": ROOF_THK,
        "in_aisle_deflector_mm": DEFLECTOR_INAISLE,
    },
    "equipment": {
        "racks_total": rack_count,
        "rack_types": {"C1": 119, "N1": 9},
        "in_row_crahs": crah_count,
        "perimeter_crahs": 4,
        "pdus": 6,
        "columns": 6,
        "column_size_mm": [600, 600],
        "sprinkler_ceiling_heads": 63,
        "sprinkler_in_aisle_heads": 16,
        "containment_roof_panels": 4,
        "containment_end_doors": 8,
    },
    "notes": [
        {"sheet": "A-101", "note": "Access floor tile grid 600 mm, origin SW internal corner; rows located from first tile addresses and bay sequences; cross-aisle east edge common at x=11400."},
        {"sheet": "A-301", "note": "Finished floor +/-0 = top of 35 mm access-floor panel; structural slab top -900; ceiling slab soffit +3600; columns full clear height; underfloor tray top >=20 mm below underside of floor panel."},
        {"sheet": "A-601", "note": "Cabinet type C1 600x1200, N1 800x1200, height 2000, 42 RU; PDU 762x813x1959, front flush with served row front; perimeter CRAH 1200x900, in-row CRAH 600x1200."},
        {"sheet": "A-602", "note": "CT-1 683x127, BW-1 128x147, CHW-1 OD114.3 insulated to OD168.3; containment roof 1400 wide x 55.5 thick, underside +2000; doors 60 x 2055.5."},
        {"sheet": "M-101", "note": "CHW supply+return entry 2xDN100 at west wall (0,9900); header along every cabinet row and reach all perimeter CRAHs; 25 mm insulation coordinated as OD168.3; no CHW in 1800 mm dedicated space above PDUs."},
        {"sheet": "E-101", "note": "Busway feed + telecom riser entry at west wall (0,9900); 300 mm separation tray/busway on at least one axis; 900 mm working space at PDU fronts; busway support 1500 max."},
        {"sheet": "F-101", "note": "63 ceiling heads on 9x7 grid (1500/3000 spacing) with two heads relocated clear of columns; 16 in-aisle heads under containment roofs at deflector +1890; ceiling deflector +3575; 460 mm clear standoff below every deflector."},
    ],
    "routing": {
        "entry": [ENTRY_X, ENTRY_Y],
        "tray": {"elevation_center_mm": TRAY_CENTER, "bottom_mm": TRAY_BOTTOM, "top_mm": TRAY_TOP, "zone": "overhead"},
        "busway": {"elevation_center_mm": BUS_CENTER, "bottom_mm": BUS_BOTTOM, "top_mm": BUS_TOP, "zone": "underfloor"},
        "chw": {"elevation_center_mm": CHW_CENTER, "bottom_mm": CHW_BOTTOM, "top_mm": CHW_TOP, "zone": "overhead", "outer_diameter_mm": CHW_OD},
        "row_headers_y_mm": {"A_B": 5450.0, "C_D": 9900.0, "E_F": 14500.0},
        "row_header_x_span_mm": {"A_B": [1800.0, 16600.0], "C_D": [0.0, 16600.0], "E_F": [1800.0, 17000.0]},
        "perimeter_chw_branch_y_mm": 1300.0,
        "perimeter_chw_branch_x_span_mm": [1800.0, 23900.0],
        "tray_busway_separation": "separated in Z: tray bottom +2610 vs busway top -60 (2670 mm >= 300 mm)",
    },
}
try:
    with open(os.path.join(OUT_DIR, "reconciliation.json"), "w", encoding="utf-8") as fh:
        json.dump(recon, fh, indent=2)
except Exception:
    pass

print(f"Wrote {OUT_PATH} with {len(CONTAINED)} contained elements")

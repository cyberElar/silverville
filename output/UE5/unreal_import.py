"""Read-only GLB preflight by default. See UE5.md for explicit editor operations."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import struct


HERE = Path(__file__).resolve().parent
DEFAULT_ROOT = HERE / "Detail" if (HERE / "Detail/placements.json").is_file() else HERE.parents[1] / "output/UE5/Detail"
STAMP = "SilvervilleDetailSHA256"
# Directions of Blender east and north in UE, always retaining +Z up.
AXES = {
    "X-NegY": lambda x, y, z: (x, -y, z),
    "NegX-Y": lambda x, y, z: (-x, y, z),
    "Y-X": lambda x, y, z: (y, x, z),
    "NegY-NegX": lambda x, y, z: (-y, -x, z),
}
CITY = (171.2738037109375, 72.37439727783203, 0.14499999582767487)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def triple(values):
    require(isinstance(values, list) and len(values) == 3 and
            all(type(v) in (float, int) and math.isfinite(v) for v in values),
            f"Expected three finite coordinates, got {values!r}")
    return tuple(values)


def cm(point, axes):
    return tuple(v * 100.0 for v in AXES[axes](*point))


def bounds(points):
    columns = list(zip(*points))
    return tuple(map(min, columns)), tuple(map(max, columns))


def item(items, i):
    require(type(i) is int and 0 <= i < len(items), f"Invalid index {i!r}")
    return items[i]


def read_glb(path):
    """Check the standalone Detail profile. No external buffers or node offsets."""
    size = path.stat().st_size
    with path.open("rb") as stream:
        magic, version, total, n, kind = struct.unpack("<4sIII4s", stream.read(20))
        require((magic, version, total, kind) == (b"glTF", 2, size, b"JSON")
                and n % 4 == 0 and 0 < n <= size - 28, "Invalid GLB header")
        doc = json.loads(stream.read(n).decode("utf-8"))
        length, kind = struct.unpack("<I4s", stream.read(8))
        require(kind == b"BIN\0" and length % 4 == 0 and size == 28 + n + length,
                "Invalid GLB binary chunk")
        stream.seek(0)
        digest = hashlib.sha256()
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)

    buffer, = doc["buffers"]
    require(doc["asset"]["version"] == "2.0" and "uri" not in buffer
            and 0 <= length - buffer["byteLength"] <= 3
            and all("uri" not in image for image in doc.get("images", [])),
            "Expected a self-contained glTF 2.0 file")
    require(len(doc["nodes"]) == len(doc["meshes"]) == 1, "Use Tiles, not the combined scene")
    node, mesh = doc["nodes"][0], doc["meshes"][0]
    scene = item(doc["scenes"], doc.get("scene", 0))
    require(scene["nodes"] == [0] and node["mesh"] == 0 and not node.get("children")
            and not doc.get("animations") and not doc.get("skins")
            and all(node.get(k, default) == default for k, default in {
                "translation": [0, 0, 0], "rotation": [0, 0, 0, 1], "scale": [1, 1, 1],
                "matrix": [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1],
            }.items()), "Expected one static mesh at the tile origin")
    for view in doc["bufferViews"]:
        start = view.get("byteOffset", 0)
        require(view["buffer"] == 0 and 0 <= start < start + view["byteLength"]
                <= buffer["byteLength"], "Invalid buffer view")

    def accessor(index, kind, widths):
        acc = item(doc["accessors"], index)
        view = item(doc["bufferViews"], acc["bufferView"])
        width = widths[acc["componentType"]]
        offset = acc.get("byteOffset", 0)
        stride = view.get("byteStride", width)
        require(acc["type"] == kind and "sparse" not in acc and acc["count"] > 0
                and offset >= 0 and stride >= width
                and offset + stride * (acc["count"] - 1) + width <= view["byteLength"],
                f"Invalid accessor {index}")
        return acc

    corners = []
    triangles = 0
    for p in mesh["primitives"]:
        pos = accessor(p["attributes"]["POSITION"], "VEC3", {5126: 12})
        lo, hi = triple(pos["min"]), triple(pos["max"])
        require(all(a <= b for a, b in zip(lo, hi)), "Inverted POSITION bounds")
        corners.extend((x, -z, y) for x, y, z in (lo, hi))
        count = pos["count"]
        if "indices" in p:
            count = accessor(p["indices"], "SCALAR", {5121: 1, 5123: 2, 5125: 4})["count"]
        require(p.get("mode", 4) == 4 and count % 3 == 0, "Expected triangles")
        triangles += count // 3
    require(triangles > 0, "Empty mesh")
    return bounds(corners), triangles, digest.hexdigest()


def plan(root, dest):
    root = root.resolve(strict=True)
    manifest = json.loads((root / "placements.json").read_text(encoding="utf-8-sig"))
    for key, expected in (("schema", 1), ("units", "m"), ("originAxes", ["East", "North", "Up"]),
                          ("gltfAxes", ["East", "Up", "South"])):
        require(manifest.get(key, expected) == expected, f"Unexpected {key}: {manifest.get(key)}")
    assets = manifest["assets"]
    require(isinstance(assets, list) and assets, "No assets in placements.json")
    seen = set()
    tiles = []
    for entry in assets:
        name = entry["file"]
        try:
            require(isinstance(name, str) and "\\" not in name and ":" not in name
                    and name.lower().endswith(".glb") and not name.startswith("/")
                    and all(s not in ("", ".", "..") for s in name.split("/")),
                    "Expected a relative GLB path")
            path = (root / name).resolve(strict=True)
            require(path.is_relative_to(root) and path.is_file(), "File outside Detail")
            key = path.relative_to(root).as_posix().casefold()
            require(key not in seen, "Duplicate tile")
            seen.add(key)
            origin = triple(entry["origin"])
            box, triangles, digest = read_glb(path)
            require(entry.get('sha256', digest) == digest, 'GLB checksum mismatch')
            require(entry.get("triangles", triangles) == triangles, "Triangle count mismatch")
            tag = "SVD_" + hashlib.sha256(key.encode()).hexdigest()[:20]
            tiles.append(dict(name=name, path=path, origin=origin, box=box, tag=tag,
                              folder=f"{dest}/{tag}_{digest[:12]}", digest=digest,
                              triangles=triangles))
        except (ValueError, TypeError, KeyError, OSError, struct.error) as exc:
            raise ValueError(f"{name}: {exc}") from exc
    total = sum(tile["triangles"] for tile in tiles)
    require(manifest.get("triangles", total) == total, "Total triangle count mismatch")
    return tiles


def get_mesh(ue, library, tile, allow_import):
    folder = tile["folder"]
    # The registry can see unsaved objects before the directory exists on disk.
    paths = library.list_assets(folder)
    if paths or library.does_directory_exist(folder):
        meshes = [obj for obj in map(library.load_asset, paths)
                  if isinstance(obj, ue.StaticMesh)]
        require(len(meshes) == 1 and library.get_metadata_tag(meshes[0], STAMP) == tile["digest"],
                f"{folder}: unverified or incomplete folder, choose a new --dest")
        return meshes[0], matching_axes(tile["box"], meshes[0])
    require(allow_import, f"{folder}: run --import-assets first")
    task = ue.AssetImportTask()
    task.filename = str(tile["path"])
    task.destination_path = folder
    task.automated = True
    task.async_ = False
    task.save = False
    task.replace_existing = False
    task.replace_existing_settings = False
    ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    meshes = [obj for obj in task.get_objects() if isinstance(obj, ue.StaticMesh)]
    require(len(meshes) == 1 and meshes[0].get_path_name().startswith(folder + "/"),
            f"{folder}: expected one new local StaticMesh, check Interchange log")
    matches = matching_axes(tile["box"], meshes[0])
    library.set_metadata_tag(meshes[0], STAMP, tile["digest"])
    return meshes[0], matches


def matching_axes(box, mesh):
    actual = mesh.get_bounding_box()
    measured = [(v.x, v.y, v.z) for v in (actual.min, actual.max)]
    matches = set()
    for axes in AXES:
        expected = bounds(cm(p, axes) for p in box)
        if all(math.isclose(a, b, abs_tol=0.2, rel_tol=1e-5)
               for left, right in zip(expected, measured) for a, b in zip(left, right)):
            matches.add(axes)
    require(matches, f"Check units/pivot: Blender local m {box}, UE local cm {measured}")
    return matches


def place(ue, pending, axes):
    editor = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    existing = {str(tag).casefold() for actor in editor.get_all_level_actors()
                for tag in actor.get_editor_property("tags")}
    created = 0
    with ue.ScopedEditorTransaction("Place Silverville Detail"):
        for tile, mesh in pending:
            if tile["tag"].casefold() in existing:
                ue.log_warning(f"Keeping existing actor for {tile['name']}")
                continue
            location = ue.Vector(*cm(tile["origin"], axes))
            actor = editor.spawn_actor_from_class(ue.StaticMeshActor, location, ue.Rotator())
            require(actor is not None, f"Could not spawn {tile['name']}")
            actor.set_editor_property("tags", [ue.Name(tile["tag"])])
            component = actor.get_editor_property("static_mesh_component")
            require(component.set_static_mesh(mesh), f"Could not assign {tile['name']}")
            actor.set_actor_label("SVD " + tile["path"].stem)
            created += 1
    ue.log(f"Detail: {created} new actors, {len(pending)-created} skipped. Review before saving.")


def run_editor(tiles, args):
    import unreal as ue

    levels = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
    require(levels and not levels.is_in_play_in_editor(), "Stop PIE and use the level editor")
    require(not ue.AssetRegistryHelpers.get_asset_registry().is_loading_assets(),
            "Wait for asset discovery to finish")
    library = ue.get_editor_subsystem(ue.EditorAssetSubsystem)
    candidates = set(AXES)
    pending = []
    for tile in tiles:
        ue.log(f"Detail: {tile['name']} -> {tile['folder']}")
        mesh, matches = get_mesh(ue, library, tile, args.import_assets)
        candidates &= matches
        require(candidates, "Inconsistent axis mappings between tiles")
        pending.append((tile, mesh))
    for axes in sorted(candidates):
        ue.log(f"Candidate --axes {axes}: Base city pivot in cm {cm(CITY, axes)}")
    if args.place:
        require(args.axes in candidates, "Selected axes do not match imported geometry")
        place(ue, pending, args.axes)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="unreal_import.py", description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="Validate without Unreal (default)")
    mode.add_argument("--import-assets", action="store_true", help="Import missing meshes in UE")
    mode.add_argument("--place", action="store_true", help="Place previously imported meshes")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--dest", default="/Game/Silverville/Detail")
    parser.add_argument("--axes", choices=AXES)
    parser.add_argument("--limit", type=int, help="Process the first N tiles after validation")
    args = parser.parse_args(argv)
    require(re.fullmatch(r"/Game(?:/[A-Za-z0-9_]+)+", args.dest), "Use a folder under /Game")
    require(not args.place or args.axes, "--place requires calibrated --axes")
    require(args.limit is None or args.limit > 0, "--limit must be positive")
    tiles = plan(args.root, args.dest)
    print(f"Validated {len(tiles)} GLBs, {sum(t['triangles'] for t in tiles):,} triangles")
    tiles = tiles[:args.limit]
    if args.import_assets or args.place:
        run_editor(tiles, args)
    else:
        for tile in tiles:
            loc = cm(tile["origin"], args.axes) if args.axes else tile["origin"]
            print(tile["name"], "UE cm" if args.axes else "Blender m", loc, "->", tile["folder"])


if __name__ == "__main__":
    main()

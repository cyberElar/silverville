"""Check Silverville's indexed glTF tiles and shared textures, independently of Blender.

python -B live/ue5/validate.py output/UE5/Base --report output/UE5/Base/validation.json

The supported subset is static triangle meshes with one external binary per tile.
Bounds include every placed instance, using glTF axes and metres. Counts of unique
triangles count each mesh once per file. No UE installation is needed or tested.
"""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import sys
from urllib.parse import unquote, urlsplit

local = Path(__file__).resolve().parents[2] / "tmp/live-py"
if local.is_dir():
    sys.path.append(str(local))
import numpy as np
from PIL import Image


DTYPES = {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
WIDTHS = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
CHUNK = 65536
SMALL_AREA = 1e-12  # square metres, before the node transform


def require(condition, message):
    if not condition:
        raise ValueError(message)


def index(seq, key, label):
    require(type(key) is int and 0 <= key < len(seq), f"bad {label} index {key!r}")
    return seq[key]


def finite(number):
    value = float(number)
    require(math.isfinite(value), "non-finite JSON value")
    return value


def resource(folder, uri):
    link = urlsplit(uri)
    require(not (link.scheme or link.netloc or link.query or link.fragment), f"non-local URI {uri!r}")
    relative = Path(unquote(link.path))
    path = (folder / relative).resolve()
    require(not relative.is_absolute() and path.is_relative_to(folder), f"unsafe URI {uri!r}")
    require(path.is_file(), f"missing file {uri!r}")
    return path


def vector(value, size, label):
    v = np.asarray(value, dtype=np.float64)
    require(v.shape == (size,) and np.isfinite(v).all(), f"invalid {label}")
    return v


def transform(node):
    """glTF serialises matrices column-first. TRS acts as scale, rotation, translation."""
    if "matrix" in node:
        require(not node.keys() & {"translation", "rotation", "scale"}, "matrix and TRS on same node")
        m = vector(node["matrix"], 16, "matrix").reshape(4, 4).T
        require(np.allclose(m[3], (0, 0, 0, 1), atol=1e-7, rtol=0), "non-affine matrix")
    else:
        x, y, z, w = vector(node.get("rotation", [0, 0, 0, 1]), 4, "quaternion")
        require(abs(x*x + y*y + z*z + w*w - 1) < .0001, "unnormalized quaternion")
        m = np.eye(4)
        m[:3, :3] = [
            [1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
            [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
            [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)],
        ]
        m[:3, :3] *= vector(node.get("scale", [1]*3), 3, "scale")
        m[:3, 3] = vector(node.get("translation", [0]*3), 3, "translation")
    require(abs(np.linalg.det(m[:3, :3])) > 1e-20, "singular transform")
    return m


def placements(doc):
    nodes = doc["nodes"]
    roots = index(doc["scenes"], doc.get("scene", 0), "scene")["nodes"]
    stack = [(i, np.eye(4)) for i in roots]
    seen = set()
    groups = [[] for _ in doc["meshes"]]
    while stack:
        i, parent = stack.pop()
        node = index(nodes, i, "node")
        require(i not in seen, f"cycle or duplicate placement of node {i}")
        seen.add(i)
        world = parent @ transform(node)
        if "mesh" in node:
            index(groups, node["mesh"], "mesh").append(world)
        stack.extend((child, world) for child in node.get("children", []))
    require(len(nodes) == len(seen), "unreachable nodes")
    require(groups and all(groups), "empty scene or unplaced mesh")
    return groups


def accessors(doc, raw):
    views = doc["bufferViews"]
    for i, view in enumerate(views):
        start, size = view.get("byteOffset", 0), view["byteLength"]
        require(view["buffer"] == 0 and start >= 0 and size > 0 and start+size <= len(raw),
                f"bufferView {i} exceeds binary")
        if "byteStride" in view:
            stride = view["byteStride"]
            require(4 <= stride <= 252 and not stride % 4, f"bad stride in bufferView {i}")
    arrays = []
    for i, a in enumerate(doc["accessors"]):
        label = f"accessor {i}"
        require("sparse" not in a, f"{label} sparse encoding unsupported")
        view = index(views, a["bufferView"], "bufferView")
        dtype = np.dtype(DTYPES[a["componentType"]])
        width, count = WIDTHS[a["type"]], a["count"]
        packed = width*dtype.itemsize
        stride = view.get("byteStride", packed)
        start = a.get("byteOffset", 0)
        offset = start + view.get("byteOffset", 0)
        require(count > 0 and start >= 0 and stride >= packed and
                start + (count-1)*stride + packed <= view["byteLength"], f"{label} out of bounds")
        require(not offset % dtype.itemsize and not start % dtype.itemsize, f"{label} unaligned")
        data = np.ndarray((count, width), dtype, raw, offset, (stride, dtype.itemsize))
        for j in range(0, count, CHUNK):
            require(np.isfinite(data[j:j+CHUNK]).all(), f"{label} has non-finite data")
        for name, op in (("min", np.min), ("max", np.max)):
            if name in a:
                declared = vector(a[name], width, label + " " + name)
                actual = op(data, axis=0)
                match = (np.array_equal(actual, declared) if dtype.kind == "u" else
                         np.allclose(actual, declared, atol=1e-6, rtol=2e-7))
                require(match, f"{label} {name} differs from binary {actual}")
        arrays.append(data)
    return arrays


def check_materials(doc, folder, images):
    textures = doc.get("textures", [])
    paths = set()
    for image in doc.get("images", []):
        path = resource(folder, image["uri"])
        paths.add(path)
        if path not in images:
            with Image.open(path) as im:
                require(im.format in ("PNG", "JPEG"), f"unsupported image {path.name}")
                im.load()
                images[path] = im.size
    for tex in textures:
        index(doc["images"], tex["source"], "image")
        if "sampler" in tex:
            index(doc["samplers"], tex["sampler"], "sampler")
    uv_sets = []
    for mat in doc.get("materials", []):
        required = set()
        for block in (mat, mat.get("pbrMetallicRoughness", {})):
            for key, value in block.items():
                if key.endswith("Texture"):
                    index(textures, value["index"], "texture")
                    required.add("TEXCOORD_" + str(value.get("texCoord", 0)))
        uv_sets.append(required)
    return paths, uv_sets


def geometry(doc, arrays, uv_sets, primitive, stats):
    require(primitive.get("mode", 4) == 4, "expected TRIANGLES")
    attrs = primitive["attributes"]
    points = index(arrays, attrs["POSITION"], "position")
    meta = doc["accessors"][attrs["POSITION"]]
    require(meta["type"] == "VEC3" and meta["componentType"] == 5126 and
            "min" in meta and "max" in meta, "invalid POSITION or missing AABB")
    require("NORMAL" in attrs, "missing NORMAL")
    if "material" in primitive:
        required = index(uv_sets, primitive["material"], "material")
        require(required <= attrs.keys(), f"missing texture coordinates {required - attrs.keys()}")
    for name, key in attrs.items():
        values = index(arrays, key, name)
        require(len(values) == len(points), f"{name} count mismatch")
        width = values.shape[1]
        if name.startswith(("TEXCOORD_", "COLOR_")):
            require(width == 2 if name.startswith("TEXCOORD_") else width in (3, 4), f"bad {name}")
            require(values.dtype.kind == "f" or doc["accessors"][key].get("normalized"), f"bad {name} type")
        if name in ("NORMAL", "TANGENT"):
            require(width == (3 if name == "NORMAL" else 4) and values.dtype.kind == "f", f"bad {name}")
            for i in range(0, len(values), CHUNK):
                part = values[i:i+CHUNK]
                length = np.linalg.norm(part[:, :3], axis=1)
                require(np.max(np.abs(length-1)) <= .002, f"{name} lengths {length.min()}..{length.max()}")
                if width == 4:
                    require((np.abs(part[:, 3]) == 1).all(), "bad tangent handedness")
    ix = index(arrays, primitive["indices"], "indices")
    require(ix.shape[1] == 1 and ix.dtype.kind == "u" and ix.size % 3 == 0 and
            not doc["accessors"][primitive["indices"]].get("normalized"), "bad indices")
    require(ix.max() < min(len(points), np.iinfo(ix.dtype).max), "index out of bounds or reserved")
    faces = ix.reshape(-1, 3)
    for i in range(0, len(faces), CHUNK):
        abc = points[faces[i:i+CHUNK]].astype(np.float64)
        ab = abc[:, 1]-abc[:, 0]
        ac = abc[:, 2]-abc[:, 0]
        twice_area = np.linalg.norm(np.cross(ab, ac), axis=1)
        stats["zero_area"] += int((twice_area == 0).sum())
        stats["near_zero_area"] += int(((twice_area > 0) & (twice_area <= SMALL_AREA*2)).sum())
    stats["primitives"] += 1
    stats["unique_triangles"] += len(faces)
    return faces


def extend_bounds(bounds, points, matrices):
    """Calculate exact extrema with bounded memory even for instanced trees."""
    for start in range(0, len(points), 8192):
        p = points[start:start+8192].astype(np.float64)
        for j in range(0, len(matrices), 48):
            batch = matrices[j:j+48]
            for axis in range(3):
                coords = np.einsum("vi,ni->nv", p, batch[:, axis, :3])
                coords += batch[:, axis, 3, None]
                bounds[0, axis] = min(bounds[0, axis], coords.min())
                bounds[1, axis] = max(bounds[1, axis], coords.max())


def check_tile(path, images):
    doc = json.loads(path.read_text(encoding="utf-8-sig"), parse_float=finite, parse_constant=finite)
    require(doc["asset"]["version"] == "2.0", "unsupported glTF version")
    require(len(doc["buffers"]) == 1, "expected one external buffer")
    buf = doc["buffers"][0]
    binary = resource(path.parent, buf["uri"])
    require(binary == path.with_suffix(".bin"), "expected same-stem .bin")
    require(binary.stat().st_size == buf["byteLength"] > 0, "binary size mismatch")
    paths, uv_sets = check_materials(doc, path.parent, images)
    groups = placements(doc)
    raw = np.memmap(binary, dtype=np.uint8, mode="r")
    arrays = accessors(doc, raw)
    bounds = np.array([[math.inf]*3, [-math.inf]*3])
    stats = Counter(meshes=len(groups), nodes=len(doc["nodes"]), materials=len(uv_sets),
                    textures=len(doc.get("textures", [])), image_files=len(paths),
                    vertices=sum(len(arrays[k]) for k in {p["attributes"]["POSITION"]
                        for mesh in doc["meshes"] for p in mesh["primitives"]}))
    for mesh_id, (mesh, matrices) in enumerate(zip(doc["meshes"], groups)):
        require(mesh["primitives"], f"mesh {mesh_id} empty")
        used = {}
        for prim_id, primitive in enumerate(mesh["primitives"]):
            try:
                faces = geometry(doc, arrays, uv_sets, primitive, stats)
            except (KeyError, ValueError) as exc:
                raise ValueError(f"mesh {mesh_id} primitive {prim_id}: {exc}") from exc
            stats["instanced_triangles"] += len(faces)*len(matrices)
            key = primitive["attributes"]["POSITION"]
            if key not in used:
                used[key] = np.zeros(len(arrays[key]), dtype=bool)
            used[key][faces] = True
        for key, mask in used.items():
            points = arrays[key]
            extend_bounds(bounds, points if mask.all() else points[mask], np.asarray(matrices))
        stats["mesh_instances"] += len(matrices)
    require(np.isfinite(bounds).all() and np.all(bounds[0] <= bounds[1]), "invalid world AABB")
    stats["module_bytes"] = path.stat().st_size + binary.stat().st_size
    return stats, bounds, {m["name"] for m in doc.get("materials", []) if "name" in m}


def blender_bounds(box):
    # Blender X east, Y north, Z up -> glTF (X,Z,-Y). Reverse the min and
    # max on the negated axis so this can be compared with source coverage.
    if box is None:
        return None
    low, high = box
    return [[low[0], -high[2], low[1]], [high[0], -low[2], high[1]]]


def validate(folder):
    folder = folder.resolve()
    # Load_* are convenience scenes referencing the same buffers; aggregate
    # their totals only once, in the individual import modules.
    files = sorted(p for p in folder.glob("*.gltf") if not p.name.startswith(("Load_", "Library_")))
    totals, images, names, details, errors = Counter(), {}, set(), {}, []
    if not files:
        errors.append("No root-level glTF tiles found")
    for path in files:
        try:
            stats, bounds, materials = check_tile(path, images)
            names.update(materials)
            totals.update(stats)
            details[path.name] = {**stats, "aabb_gltf_m": bounds.tolist(),
                                  "aabb_blender_m": blender_bounds(bounds.tolist())}
            if stats["zero_area"]:
                errors.append(f"{path.name}: {stats['zero_area']} zero-area triangles")
        except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError, IndexError,
                Image.DecompressionBombError) as exc:
            errors.append(f"{path.name}: {exc}")
    totals["image_files"] = len(images)
    totals["texture_bytes"] = sum(path.stat().st_size for path in images)
    totals["payload_bytes"] = totals["module_bytes"] + totals["texture_bytes"]
    totals["payload_files"] = len(details)*2 + len(images)
    totals["distinct_material_names"] = len(names)
    boxes = np.asarray([tile["aabb_gltf_m"] for tile in details.values()])
    combined = [boxes[:, 0].min(axis=0).tolist(), boxes[:, 1].max(axis=0).tolist()] if details else None
    return dict(ok=not errors, gltf_files=len(files), totals=dict(totals), aabb_gltf_m=combined,
                aabb_blender_m=blender_bounds(combined),
                near_zero_threshold_m2=SMALL_AREA, errors=errors, tiles=details)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    report = validate(args.folder)
    if args.report:
        args.report.write_text(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False)+"\n",
                               encoding="utf-8")
    summary = {k: v for k, v in report.items() if k not in ("tiles", "errors")}
    print(json.dumps(dict(**summary, errors=report["errors"][:8], error_count=len(report["errors"]))))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())

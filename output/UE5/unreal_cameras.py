"""Validate Silverville close-ups offline. Only --place enters the UE editor."""

import argparse
from dataclasses import dataclass
import json
import math
from pathlib import Path


# Keep identical to unreal_import.py. The offline camera pair also works alone.
AXES = {
    "X-NegY": lambda x, y, z: (x, -y, z),
    "NegX-Y": lambda x, y, z: (-x, y, z),
    "Y-X": lambda x, y, z: (y, x, z),
    "NegY-NegX": lambda x, y, z: (-y, -x, z),
}
FILMBACK_MM = (36.0, 20.25)
IDS = {f"U{i:02d}" for i in range(1, 25)}


def default_views():
    folder = Path(__file__).resolve().parent
    local = folder / "detail-views.json"
    if local.is_file():
        return local
    return folder.parent.parent / "assets/closeup/detail-views.json"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def finite(value):
    return type(value) in (int, float) and math.isfinite(value)


def cm(point, axes):
    return tuple(v * 100.0 for v in AXES[axes](*point))


@dataclass(frozen=True)
class Camera:
    tag: str
    label: str
    eye: tuple
    target: tuple
    lens: float

    def rotation(self):
        # UE looks along +X, with positive yaw towards +Y and pitch towards +Z.
        dx, dy, dz = (b - a for a, b in zip(self.eye, self.target))
        return (math.degrees(math.atan2(dz, math.hypot(dx, dy))),
                math.degrees(math.atan2(dy, dx)))


def plan(path, axes=None):
    rows = json.loads(path.read_text(encoding="utf-8-sig"))
    require(isinstance(rows, list) and len(rows) == len(IDS), "Expected 24 views")
    remaining = IDS.copy()
    cameras = []
    for index, row in enumerate(rows, 1):
        require(isinstance(row, dict), f"View {index}: expected an object")
        key = row.get("id")
        require(isinstance(key, str) and key in remaining,
                f"View {index}: invalid or duplicate ID {key!r}")
        remaining.remove(key)
        for field in ("site", "title", "en"):
            text = row.get(field)
            require(isinstance(text, str) and text.strip() and text.isprintable(),
                    f"{key}: invalid {field}")
        for field in ("x", "y", "z", "yaw", "pitch", "lens"):
            require(finite(row.get(field)), f"{key}: invalid {field}")
        require(row["lens"] > 0, f"{key}: expected positive focal length in mm")
        eye = (row["x"], row["y"], row["z"])
        target = row.get("target")
        require(isinstance(target, list) and len(target) == 3 and all(map(finite, target)),
                f"{key}: expected three finite target coordinates")
        target = tuple(target)
        distance = math.dist(eye, target)
        require(distance > 0 and math.isfinite(distance * 100)
                and all(math.isfinite(v * 100) for v in eye + target),
                f"{key}: coincident or invalid camera/target")

        # views.py rounds to six decimal places in metres and nine in radians.
        yaw, pitch = row["yaw"], row["pitch"]
        require(abs(yaw) <= math.pi + 1e-9 and abs(pitch) <= math.pi / 2 + 1e-9,
                f"{key}: invalid source yaw/pitch in radians")
        direction = (-math.sin(yaw) * math.cos(pitch),
                     math.cos(yaw) * math.cos(pitch), math.sin(pitch))
        predicted = [p + d * distance for p, d in zip(eye, direction)]
        require(math.dist(predicted, target) <= 2e-6 + distance * 1e-9,
                f"{key}: target disagrees with source yaw/pitch")
        if axes is not None:
            eye, target = cm(eye, axes), cm(target, axes)
        label = f"SVD {key} {row['site']} - {row['title']} - {row['en']}"
        cameras.append(Camera("SVD_Camera_" + key, label, eye, target, row["lens"]))
    return cameras


def configure(ue, actor, camera):
    component = actor.get_cine_camera_component()
    film = component.get_editor_property("filmback")
    film.set_editor_property("sensor_width", FILMBACK_MM[0])
    film.set_editor_property("sensor_height", FILMBACK_MM[1])
    component.set_editor_property("filmback", film)
    component.set_editor_property("constrain_aspect_ratio", True)
    component.set_current_focal_length(camera.lens)
    require(math.isclose(component.get_editor_property("current_focal_length"),
                         camera.lens, rel_tol=1e-6),
            f"{camera.label}: check the UE lens preset limits")
    focus = component.get_editor_property("focus_settings")
    focus.set_editor_property("focus_method", ue.CameraFocusMethod.MANUAL)
    focus.set_editor_property("manual_focus_distance", math.dist(camera.eye, camera.target))
    component.set_editor_property("focus_settings", focus)


def run_editor(cameras):
    import unreal as ue

    levels = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
    require(levels and not levels.is_in_play_in_editor(), "Stop PIE and use the level editor")
    require(not ue.AssetRegistryHelpers.get_asset_registry().is_loading_assets(),
            "Wait for asset discovery to finish")
    editor = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    existing = {str(tag).casefold() for actor in editor.get_all_level_actors()
                for tag in actor.get_editor_property("tags")}
    created = 0
    with ue.ScopedEditorTransaction("Place Silverville Detail Cameras"):
        for camera in cameras:
            if camera.tag.casefold() in existing:
                ue.log_warning(f"Keeping existing actor for {camera.label}")
                continue
            pitch, yaw = camera.rotation()
            actor = editor.spawn_actor_from_class(
                ue.CineCameraActor, ue.Vector(*camera.eye),
                ue.Rotator(pitch=pitch, yaw=yaw, roll=0.0))
            require(actor is not None, f"Could not spawn {camera.label}")
            actor.set_editor_property("tags", [ue.Name(camera.tag)])
            actor.set_actor_label(camera.label)
            configure(ue, actor, camera)
            created += 1
    ue.log(f"Cameras: {created} new, {len(cameras)-created} skipped. Review before saving.")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="unreal_cameras.py", description=__doc__,
                                     allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="Validate without Unreal (default)")
    mode.add_argument("--place", action="store_true", help="Place missing CineCameraActors in UE")
    parser.add_argument("--views", type=Path, help="Override detail-views.json")
    parser.add_argument("--axes", choices=AXES, help="Use the calibrated Detail mapping")
    parser.add_argument("--limit", type=int, help="Process the first N views after validation")
    args = parser.parse_args(argv)
    if args.place and not args.axes:
        parser.error("--place requires calibrated --axes")
    if args.limit is not None and args.limit <= 0:
        parser.error("--limit must be positive")
    path = args.views or default_views()
    try:
        cameras = plan(path, args.axes)
    except (ValueError, OSError, OverflowError) as exc:
        parser.error(str(exc))
    print(f"Validated {len(cameras)} views from {path}, filmback {FILMBACK_MM[0]:g} x {FILMBACK_MM[1]:g} mm")
    cameras = cameras[:args.limit]
    if args.place:
        run_editor(cameras)
    else:
        print(f"UE cm ({args.axes})" if args.axes else "Blender m")
        for camera in cameras:
            eye = tuple(round(v, 6) for v in camera.eye)
            target = tuple(round(v, 6) for v in camera.target)
            print(camera.label, f"{camera.lens:g} mm", eye, "->", target)


if __name__ == "__main__":
    main()

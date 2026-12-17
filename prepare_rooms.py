"""Extract authored area lights and floor surfaces from the local USD asset cache."""

from pathlib import Path
import json

import numpy as np
from PIL import Image
from pxr import Usd, UsdGeom

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / ".assets/Assets"
ASSETS = ROOT / "assets"


def extract_lights():
    lights = {}
    for file in sorted((CACHE / "Room").glob("*/base0.usd")):
        stage = Usd.Stage.Open(str(file), load=Usd.Stage.LoadNone)
        for prim in stage.Traverse():
            if prim.GetTypeName() != "RectLight":
                continue

            def value(key):
                return prim.GetAttribute("inputs:" + key).Get()

            xf = np.asarray(UsdGeom.Xformable(prim).ComputeLocalToWorldTransform(0))
            scale = np.linalg.norm(xf[:3, :3], axis=1)
            lights[file.parent.name] = dict(
                color=[round(float(a), 5) for a in value("color")],
                position=xf[3, :3].tolist(),
                size=[value("width") * scale[0], value("height") * scale[1]],
                intensity=value("intensity") * 2 ** value("exposure"),
                normalize=value("normalize"),
            )
    (ASSETS / "rooms.json").write_text(json.dumps(lights, indent=2) + "\n")
    return len(lights)


def extract_floors():
    dest = ASSETS / "floors"
    dest.mkdir(exist_ok=True)
    for name in sorted(
        {
            json.loads(f.read_text())["Ground"]["materials"]["default"]
            for f in (ASSETS / "layouts").glob("*random*.json")
        }
    ):
        for file in sorted((CACHE / "Material" / name).glob("*")):
            key = file.name.lower()
            if (
                not key.endswith(("basecolor.png", "_diff.jpg", "screen.png", "screen_dash2.png"))
                or "mortar" in key
            ):
                continue
            with Image.open(file) as texture:
                texture.thumbnail((1024, 1024), Image.Resampling.LANCZOS)
                texture.convert("RGB").save(dest / (name + ".jpg"), quality=92)
            break
    return len(list(dest.glob("*.jpg")))


if __name__ == "__main__":
    print(extract_lights(), extract_floors())

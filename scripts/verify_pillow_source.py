"""Require the exact upstream Pillow source and verify the documented fix."""

import json
from importlib.metadata import distribution

import PIL
from PIL import Image, ImageMath

COMMIT = "f1d7ae17507a9131ee5f7599dd045a6ef4d40e08"
SOURCE = "https://github.com/python-pillow/Pillow.git"


def main() -> None:
    metadata = distribution("pillow").read_text("direct_url.json")
    if not metadata:
        raise RuntimeError("Pillow source provenance is absent")
    direct = json.loads(metadata)
    if (
        direct.get("url") != SOURCE
        or direct.get("vcs_info", {}).get("commit_id") != COMMIT
        or PIL.__version__ != "13.1.0.dev0"
    ):
        raise RuntimeError("Pillow source provenance/version mismatch")
    a = Image.new("I", (1, 1), -(2**31))
    b = Image.new("I", (1, 1), -1)
    for op, expected in (
        (lambda x: x["a"] / x["b"], -(2**31)),
        (lambda x: x["a"] % x["b"], 0),
    ):
        if ImageMath.lambda_eval(op, a=a, b=b).getpixel((0, 0)) != expected:
            raise RuntimeError("Pillow upstream overflow fix regression")
    print(f"Verified Pillow {PIL.__version__} from {COMMIT}; both regression cases passed")


if __name__ == "__main__":
    main()

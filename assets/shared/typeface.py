from functools import lru_cache
import os
from pathlib import Path
from PIL import ImageFont


@lru_cache(None)
def font(size, w=645):
    selected = os.environ.get("WIRE_FONT")
    choices = (
        [selected]
        if selected
        else [
            "C:/Windows/Fonts/NotoSerifSC-VF.ttf",
            "C:/Windows/Fonts/STZHONGS.TTF",
            "C:/Windows/Fonts/STSONG.TTF",
            "C:/Windows/Fonts/simsun.ttc",
            "/System/Library/Fonts/Supplemental/Songti.ttc",
            "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc",
        ]
    )
    file = next((f for f in choices if Path(f).is_file()), None)
    if file is None:
        raise FileNotFoundError("Set WIRE_FONT to a Chinese font path.")
    f = ImageFont.truetype(file, int(size * 2))
    try:
        axes = f.get_variation_axes()
    except (OSError, AttributeError):
        return f
    if len(axes) == 1:
        axis = axes[0]
        f.set_variation_by_axes([max(axis["minimum"], min(w, axis["maximum"]))])
    return f

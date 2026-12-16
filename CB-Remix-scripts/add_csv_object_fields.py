#!/usr/bin/env python3
"""
CB-Remix-scripts/add_csv_object_fields.py

CollectionBuilder-CSV finds each item's files through four metadata fields:

    object_location   the file itself (or a link to it)
    image_small       a medium image shown on the item page
    image_thumb       a small image for browse cards, the map and the timeline
    display_template  which item page layout to use (image, pdf, video, ...)

The CB-Remix spreadsheet uses the older CollectionBuilder-GH fields instead
("filename", "youtubeid", "vimeoid", "format"). This fills in the CSV fields
from those, ONLY where a CSV field is blank, so anything typed into the
spreadsheet always wins:

  - object_location <- filename ("Diaz.jpg" -> "/objects/Diaz.jpg",
    "objects/Diaz.jpg" -> "/objects/Diaz.jpg", full URLs unchanged),
    or a YouTube / Vimeo link built from youtubeid / vimeoid.
  - image_small / image_thumb <- for images and PDFs in objects/, the
    derivative files that the GitHub Actions build makes with
    `rake generate_derivatives` (objects/small/<name>_sm.jpg and
    objects/thumbs/<name>_th.jpg); for images elsewhere on the web, the
    image itself; for YouTube, the video's thumbnail.
  - display_template <- from format (image/*, application/pdf, audio/*,
    video/*, application/html -> "webpage", record, compound_object,
    multiple).

Usage (as a library):
    from add_csv_object_fields import add_csv_object_fields
    df = add_csv_object_fields(df)
"""

import pathlib
import re

import pandas as pd

# file types `rake generate_derivatives` makes small/thumb images for
DERIVATIVE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".pdf"}
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".tif", ".tiff"}
URL_RE = re.compile(r"^[a-z][a-z0-9+.-]*://", re.I)


def _clean(value) -> str:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return ""
    text = str(value).strip()
    return "" if text.lower() == "nan" else text


def _display_template(fmt: str, ext: str, has_video_id: bool) -> str:
    fmt = fmt.lower()
    if "compound" in fmt:
        return "compound_object"
    if "multiple" in fmt:
        return "multiple"
    if "record" in fmt:
        return "record"
    if has_video_id or fmt.startswith("video"):
        return "video"
    if fmt.startswith("audio"):
        return "audio"
    if "pdf" in fmt or ext == ".pdf":
        return "pdf"
    if "html" in fmt or "webpage" in fmt:
        return "webpage"
    if fmt.startswith("image") or ext in IMAGE_EXTENSIONS:
        return "image"
    return ""  # CollectionBuilder falls back to its generic item layout


def add_csv_object_fields(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    for col in ("object_location", "image_small", "image_thumb", "display_template"):
        if col not in df.columns:
            df[col] = ""

    filled = {"object_location": 0, "image_small": 0, "image_thumb": 0, "display_template": 0}

    for idx, row in df.iterrows():
        filename = _clean(row.get("filename", ""))
        youtube = _clean(row.get("youtubeid", ""))
        vimeo = _clean(row.get("vimeoid", ""))
        fmt = _clean(row.get("format", ""))
        obj = _clean(row.get("object_location", ""))
        small = _clean(row.get("image_small", ""))
        thumb = _clean(row.get("image_thumb", ""))
        template = _clean(row.get("display_template", ""))

        if not obj:
            if filename:
                if URL_RE.match(filename):
                    obj = filename
                elif "/" in filename:
                    obj = "/" + filename.lstrip("/")
                else:
                    obj = "/objects/" + filename
            elif youtube:
                obj = "https://www.youtube.com/watch?v=" + youtube
            elif vimeo:
                obj = "https://vimeo.com/" + vimeo
            if obj:
                df.at[idx, "object_location"] = obj
                filled["object_location"] += 1

        ext = pathlib.PurePosixPath(obj.split("?")[0]).suffix.lower() if obj else ""

        new_small, new_thumb = "", ""
        if obj.startswith("/objects/") and ext in DERIVATIVE_EXTENSIONS:
            # same names as rakelib/generate_derivatives.rake
            base = pathlib.PurePosixPath(obj).stem.lower()
            new_small = f"/objects/small/{base}_sm.jpg"
            new_thumb = f"/objects/thumbs/{base}_th.jpg"
        elif URL_RE.match(obj) and (fmt.lower().startswith("image") or ext in IMAGE_EXTENSIONS):
            new_small = new_thumb = obj
        elif youtube:
            new_small = new_thumb = f"https://img.youtube.com/vi/{youtube}/hqdefault.jpg"

        if not small and (new_small or thumb):
            df.at[idx, "image_small"] = new_small or thumb
            filled["image_small"] += 1
        if not thumb and new_thumb:
            df.at[idx, "image_thumb"] = new_thumb
            filled["image_thumb"] += 1

        if not template:
            template = _display_template(fmt, ext, bool(youtube or vimeo))
            if template:
                df.at[idx, "display_template"] = template
                filled["display_template"] += 1

    print(f"[INFO] [metadata] CollectionBuilder-CSV fields filled in: {filled}")
    return df

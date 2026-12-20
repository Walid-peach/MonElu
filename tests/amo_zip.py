"""An AMO export ZIP built in memory: one JSON file per acteur and per organe."""

import io
import json
import zipfile


def amo_zip(acteurs: list[dict], organes: list[dict] = ()) -> zipfile.ZipFile:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as zf:
        for i, acteur in enumerate(acteurs):
            zf.writestr(f"json/acteur/A{i}.json", json.dumps({"acteur": acteur}))
        for i, organe in enumerate(organes):
            zf.writestr(f"json/organe/O{i}.json", json.dumps({"organe": organe}))
    buffer.seek(0)
    return zipfile.ZipFile(buffer)

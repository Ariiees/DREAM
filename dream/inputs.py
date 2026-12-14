"""§6.1. Open the recorded streams in manuscript order."""
import json
from pathlib import Path
from data.fetch import manifest
from dream.ros1 import Recording, IndexedRecording
from dream.ros2 import Source

def definition(dataset):
    path = Path(__file__).resolve().parents[1] / "data" / "streams.json"
    return json.loads(path.read_text())[dataset]

def recording(dataset, folder=None, paths=None, per_topic=None):
    recipe = definition(dataset)
    if paths is None:
        paths = [Path(folder) / name for name in manifest()[dataset]["files"]]
    from data.select import select
    from dream.sqlite_source import SQLiteSource
    if recipe["adapter"] == "sqlite":
        src = SQLiteSource(recipe, paths[0])
    elif recipe["adapter"] == "ros2":
        src = Source(recipe["name"], paths[0].parent)
    else:
        adapter = Recording if recipe["adapter"] == "connections" else IndexedRecording
        src = adapter(recipe, paths)
    return select(src, recipe, per_topic)

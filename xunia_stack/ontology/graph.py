import json, time
from pathlib import Path

class OntologyGraph:
    def __init__(self, path="xunia_stack/ontology/evidence_graph.json"):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.data = json.loads(self.path.read_text()) if self.path.exists() else {"objects": {}, "evidence": []}

    def commit(self, record):
        if not record.passed:
            return False
        obj = record.payload
        self.data["objects"][obj["object_id"]] = obj
        self.data["evidence"].append({"ts": time.time(), "id": obj["object_id"], "reason": record.reason})
        self.path.write_text(json.dumps(self.data, indent=2))
        return True

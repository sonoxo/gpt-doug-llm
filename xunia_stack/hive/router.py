import asyncio, json, os, urllib.request
from pathlib import Path

class ModelRouter:
    def __init__(self, reg="xunia_stack/xuniabay/registry.json"):
        self.artifacts = {a["id"]: a for a in json.loads(Path(reg).read_text())["artifacts"]}

    def _post(self, url, model, prompt, key=None):
        req = urllib.request.Request(f"{url}/chat/completions",
            data=json.dumps({"model": model, "messages": [{"role": "user", "content": prompt}]}).encode(),
            headers={"Content-Type": "application/json", **({"Authorization": f"Bearer {key}"} if key else {})})
        with urllib.request.urlopen(req, timeout=5) as r:
            return json.loads(r.read().decode())["choices"][0]["message"]["content"]

    async def infer(self, model_id, prompt):
        art = self.artifacts.get(model_id, {})
        try:
            return await asyncio.to_thread(self._post, art["endpoint"], model_id, prompt, os.getenv("XUNIA_FRONTIER_KEY"))
        except Exception:
            return f"[local-sim:{model_id}] synthesized::{prompt}"

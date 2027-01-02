import asyncio
from xunia_stack.hive.router import ModelRouter
from xunia_stack.zyra.containment_gate import ZyraGate
from xunia_stack.ontology.graph import OntologyGraph

class GPTDougHive:
    def __init__(self):
        self.router = ModelRouter()
        self.graph = OntologyGraph()

    async def worker(self, task: str, model_id: str):
        raw = await self.router.infer(model_id, task)
        patch = {"object_id": f"xunia::{task}", "links": ["governs::zyra", f"model::{model_id}"], "provenance": {"model": model_id}, "output": raw}
        rec = ZyraGate.verify(patch)
        self.graph.commit(rec)
        return rec

    async def run(self, tasks):
        models = ["shoggoth-moe-base", "kimi-k3.1-pro", "mistral-5-flash"]
        return await asyncio.gather(*(self.worker(t, models[i % len(models)]) for i, t in enumerate(tasks)))

if __name__ == "__main__":
    print([r.__dict__ for r in asyncio.run(GPTDougHive().run(["cosmos", "greenhouse", "atlas"]))])

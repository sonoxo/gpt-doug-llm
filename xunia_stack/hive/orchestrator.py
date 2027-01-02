import asyncio, json
from pathlib import Path
from xunia_stack.zyra.containment_gate import ZyraGate
class GPTDougHive:
 def __init__(self): self.reg=json.loads(Path("xunia_stack/xuniabay/registry.json").read_text())
 async def run(self, tasks): return [ZyraGate.verify({"object_id":f"t::{hash(t)}","links":["zyra"],"provenance":{"tier":"shoggoth"},"task":t}) for t in tasks]
if __name__=="__main__": print([r.__dict__ for r in asyncio.run(GPTDougHive().run(["cosmos","greenhouse","atlas"]))])

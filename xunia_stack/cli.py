import asyncio, sys
from xunia_stack.hive.orchestrator import GPTDougHive

if __name__ == "__main__":
    tasks = sys.argv[1:] or ["cosmos", "greenhouse", "atlas"]
    res = asyncio.run(GPTDougHive().run(tasks))
    print(f"XUNIA HIVE COMPLETE: {sum(r.passed for r in res)}/{len(res)} passed ZyraGate")

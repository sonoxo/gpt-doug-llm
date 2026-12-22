#!/usr/bin/env python3
"""ZSwarm Mind Hive: bounded local NQ evidence orchestration.

Role modules are deterministic software components, not independent LLMs.
Default runs are in memory. Optional publication is advisory evidence only.
"""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "gpt_chaos"))
import neuralese as nq
from ai_killswitch import require_ai_allowed
from scripts import nq_skydive_brain as sky

SCHEMA = "xunia/zswarm-mind-hive/v1"
STAGES = ("GPT_DOUG","RED_PANDA","SKYDIVE","GPT_CHAOS","ZYRA","HIVE")
MAX_MATRIX = 4 * 1024 * 1024

def require(condition, message):
    if not condition:
        raise ValueError(message)

def demo_snapshots():
    key = b"DEMO ONLY -- never use as a live secret" * 2
    raw = sky.sd.demo()
    a = sky.sd.normalize(raw,key,"SYNTHETIC",250)
    raw["nodes"].append({"ID":"demo-bridge","Metadata":{"Type":"bridge"},"FutureField":"synthetic"})
    return sky.sd.normalize(raw,key,"SYNTHETIC",250), a

def run(job, snapshot=None, previous=None):
    require_ai_allowed("ZSwarm Mind Hive")
    require(isinstance(job,str) and 1 <= len(job.strip()) <= 1000,"Input must be 1-1000 characters")
    require(previous is None or snapshot is not None,"Previous snapshot requires current")
    evidence = []
    def emit(role, type_, data):
        require_ai_allowed("ZSwarm evidence stage")
        require(role == STAGES[len(evidence)],"Stage sequence changed")
        item = {"stage":len(evidence)+1,"role":role,"kind":type_,"data":data,
                "parent_sha256":evidence[-1]["sha256"] if evidence else None}
        item["sha256"] = nq.digest(item)
        evidence.append(item)
    # DOUG and Red Panda share one training/selection pass.
    model, benchmark = nq.rsi()
    packet = model.encode(job.strip())
    emit("GPT_DOUG","NEURALESE_INTENT",packet)
    baseline = benchmark["baseline"]["validation"]
    selected = benchmark["selected"]["validation"]
    held_out = benchmark["selected"]["heldout"]
    candidates = [{"alpha":x["alpha"],"bigrams":x["bigrams"],"correct":x["validation"]["correct"],
                   "count":x["validation"]["count"],"no_baseline_regression":x["no_baseline_regression"],
                   "promoted_at_step":x["selected_at_step"]} for x in benchmark["candidate_trials"]]
    emit("RED_PANDA","BOUNDED_RSI_SELECTION",{"baseline":baseline,"selected":selected,
        "heldout":held_out,"candidate_trials":candidates,"evaluation_scope":benchmark["evaluation_scope"],
        "model_id":model.model_id,"deployment":"NONE"})
    # SKYDIVE shares the same codec through its evidence review contract.
    if snapshot is None:
        emit("SKYDIVE","NO_SNAPSHOT",{"source":"NONE","flags":[]})
        sky_flags=[]
    else:
        observation=sky.analyze(snapshot,previous)
        sky_flags=observation["flags"]
        emit("SKYDIVE","GRAPH_EVIDENCE",{"source":observation["source"],
             "source_assertion":observation["source_assertion"],"snapshot_sha256":observation["snapshot_sha256"],
             "sample_status":observation["sample_status"],"summary":observation["summary"],
             "flags":sky_flags,"comparison":observation["comparison"]})
    review=nq.review(packet,{model.model_id})
    emit("GPT_CHAOS","PACKET_REVIEW",review)
    needs_review = packet["route"]=="unknown" or bool(sky_flags)
    emit("ZYRA","ADVISORY_POLICY",{"state":"REVIEW_REQUIRED" if needs_review else "ADVISORY_READY",
          "reason":"Unknown intent or bounded evidence warning" if needs_review else "Format validated; no authorization",
          "execution_authority":False,"quorum_claimed":False,"automatic_action":False})
    emit("HIVE","COMMIT_CANDIDATE",{"evidence_count":5,"publication":"NOT_PUBLISHED",
           "execution_authority":False,"runtime":"LOCAL_DETERMINISTIC_COMPONENTS"})
    report={"schema":SCHEMA,"records":evidence,"chain_head":evidence[-1]["sha256"],
            "quantum":nq.quantum_demo(),"execution_authority":False,"deployment":"NONE",
            "publication":"NOT_PUBLISHED"}
    require(validate_chain(report),"Evidence chain invalid")
    return report

def validate_chain(report):
    try:
        records=report["records"]
        if report["schema"]!=SCHEMA or len(records)!=len(STAGES) or report["execution_authority"] is not False:
            return False
        parent=None
        for index, record in enumerate(records):
            if set(record)!={"stage","role","kind","data","parent_sha256","sha256"}:
                return False
            if record["stage"]!=index+1 or record["role"]!=STAGES[index] or record["parent_sha256"]!=parent:
                return False
            if nq.digest({k:v for k,v in record.items() if k!="sha256"})!=record["sha256"]:
                return False
            parent=record["sha256"]
        return parent==report["chain_head"]
    except (ValueError,KeyError,TypeError):
        return False

def publish(report, state_dir, authorized=False):
    require_ai_allowed("ZSwarm Hive publication")
    require(authorized is True,"Explicit authorization required")
    require(validate_chain(report),"Invalid evidence chain")
    # Only publish minimal fields from a report generated in this process.
    # Rebuild the packet review and reject unknown execution authority.
    packet=report["records"][0]["data"]
    model,_=nq.rsi()
    review=nq.review(packet,{model.model_id})
    require(review==report["records"][3]["data"],"Unverified peer format check")
    p=Path(state_dir).expanduser()
    require(p.is_absolute() and p.is_dir() and not p.is_symlink(),"Select an existing absolute matrix directory")
    state=p/"state.json"
    require(state.is_file() and not state.is_symlink() and state.stat().st_size<=MAX_MATRIX,
            "Existing bounded matrix state required")
    current=json.loads(state.read_text())
    require(current.get("schema")=="uap-matrix/shared-space-v1" and
            current.get("execution_authority")=="NO_EXTERNAL_AUTHORITY_GRANTED" and
            current.get("human_authority") is True,"Unrecognized matrix authority")
    from uap_matrix import UAPMatrixSharedSpace
    m=UAPMatrixSharedSpace(state_dir=p)
    require_ai_allowed("ZSwarm Hive commit")
    receipt=m.publish("GPT_DOUG","EVIDENCE",{"schema":SCHEMA,"chain_head":report["chain_head"],
            "neuralese":packet,"chaos_review":review,"execution_authority":False},
            evidence={"source_kind":"LOCAL_BOUNDED_NQ_REVIEW"},policy_status="ADVISORY_ONLY")
    return receipt["event_id"]

def render(report):
    e=report["records"]
    r=e[1]["data"]
    source=e[2]["data"]["source"]
    lines=[
        "+"+"="*76+"+",
        " GPT-DOUG // ZSWARM MIND HIVE / DARK FALL",
        " LOCAL ROLE PIPELINE / OPERATOR AUTHORITY",
        "-"*78,
        "     [DOUG / N]------[RED PANDA / RSI]------[SKYDIVE]",
        "            \\               |                /",
        "             '---------[CHAOS / REVIEW]-------'",
        "                           |",
        "                    [ZYRA / POLICY]",
        "                           |",
        "                  [UAP-MATRIX / HIVE]",
        "-"*78,
        " INTENT ............ "+e[0]["data"]["route"].upper(),
        f" RSI VALIDATION .... {r['baseline']['correct']}/{r['baseline']['count']} -> {r['selected']['correct']}/{r['selected']['count']}",
        f" HELDOUT ........... {r['heldout']['correct']}/{r['heldout']['count']} (synthetic only)",
        f" CANDIDATE TRIALS .. {len(r['candidate_trials'])} (fixed finite selection)",
        " SKYDIVE SOURCE .... "+source,
        " CHAOS ............. "+e[3]["data"]["verdict"],
        " ZYRA .............. "+e[4]["data"]["state"],
        " HIVE .............. "+report["publication"],
        " CHAIN ............. "+("VERIFIED" if validate_chain(report) else "INVALID"),
        " Q ................. CLASSICAL SIMULATION",
    ]
    lines.extend(" WARNING ........... "+f for f in e[2]["data"]["flags"])
    lines.extend(["-"*78," NO REAL LLM SWARM / NO AUTOMATIC ACTION / NO MODEL WEIGHT UPDATES",
                  "+"+"="*76+"+"])
    return "\n".join(lines)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("job",nargs="?",default="map ontology entities")
    p.add_argument("--demo",action="store_true",help="include original SKYDIVE synthetic sample")
    p.add_argument("--snapshot");p.add_argument("--previous")
    p.add_argument("--json",action="store_true")
    p.add_argument("--state-dir");p.add_argument("--authorized",action="store_true")
    a=p.parse_args(argv)
    try:
        require_ai_allowed("ZSwarm command")
        require(not(a.demo and (a.snapshot or a.previous)),"Choose demo or input snapshot")
        require(not a.previous or a.snapshot,"Previous requires current")
        require(bool(a.state_dir)==a.authorized,"Publication requires both --state-dir and --authorized")
        if a.demo: current,previous=demo_snapshots()
        else:
            current=sky.sd.read_json(a.snapshot) if a.snapshot else None
            previous=sky.sd.read_json(a.previous) if a.previous else None
        report=run(a.job,current,previous)
        if a.authorized:
            report["event_id"]=publish(report,a.state_dir,True)
            report["publication"]="ADVISORY_EVENT_PUBLISHED"
        print(json.dumps(report,indent=2,sort_keys=True) if a.json else render(report))
    except (OSError,ValueError,TypeError,KeyError,OverflowError) as exc:
        print("ZSWARM STOP: "+type(exc).__name__,file=sys.stderr)
        return 2
    return 0

if __name__=="__main__":
    raise SystemExit(main())

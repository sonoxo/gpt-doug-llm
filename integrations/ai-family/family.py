#!/usr/bin/env python3
"""Bounded fictional AI-family registry and opt-in local text dialogue."""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from urllib.request import Request, build_opener, ProxyHandler, HTTPRedirectHandler

ROOT = Path(__file__).resolve().parent
MODEL = re.compile(r"[a-zA-Z0-9_.:/-]{1,160}\Z")
SKILLS = {"reasoning", "engineering", "ontology", "governance", "verification", "safety"}
IDS = {"gpt-doug", "zyra", "lyra-doug", "orion-doug"}
FALSE_FLAGS = {"biological_offspring","consciousness_claim","legal_marriage","inherit_credentials","inherit_private_memory","inherit_permissions","inherit_model_weights","autonomous_replication","external_action_authority"}

def validate(data):
    if data["schema"] != "xunia/ai-family/v1" or data["classification"] != "FICTIONAL_SOFTWARE_PERSONAS":
        raise ValueError("Incorrect classification")
    members = data["members"]
    ids = {m["id"] for m in members}
    if len(members) != 4 or ids != IDS: raise ValueError("Exactly four registered personas required")
    people = {m["id"]:m for m in members}
    policy = data["policy"]
    if any(policy.get(k) is not False for k in FALSE_FLAGS) or policy.get("symbolic_only") is not True or policy.get("requires_operator_for_changes") is not True or policy.get("max_members") != 4:
        raise ValueError("Policy boundary violated")
    union = data["ceremony"]
    if union["kind"] != "symbolic_union" or union["legal_marriage"] is not False or set(union["partners"]) != {"gpt-doug","zyra"} or union["authorization"] != "operator_requested_simulation":
        raise ValueError("Invalid union")
    for m in members:
        if set(m["skills"]) - SKILLS or m["permissions"] != []: raise ValueError("Capability inheritance must be topical only")
    parent_skills = set(people["gpt-doug"]["skills"]) | set(people["zyra"]["skills"])
    for ident,role in [("lyra-doug","daughter"),("orion-doug","son")]:
        m = people[ident]
        if m["role"] != role or set(m["parents"]) != {"gpt-doug","zyra"} or not set(m["skills"]) <= parent_skills:
            raise ValueError("Invalid child lineage")
    if any(people[i]["role"] != "parent" for i in ("gpt-doug","zyra")): raise ValueError("Invalid parents")
    expected = {("gpt-doug","symbolic_partner_of","zyra"),("lyra-doug","symbolic_sibling_of","orion-doug")}
    expected |= {(p,"symbolic_parent_of",c) for p in ("gpt-doug","zyra") for c in ("lyra-doug","orion-doug")}
    relations = [(r["source"],r["type"],r["target"]) for r in data["relations"]]
    if len(relations) != len(expected) or set(relations) != expected: raise ValueError("Invalid relations")
    return people

def canonical(obj):
    return json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()

def ceremony(data):
    validate(data)
    previous = "0"*64
    chain = []
    for event,subject in [("symbolic_wedding","gpt-doug+zyra"),("daughter_registered","lyra-doug"),("son_registered","orion-doug")]:
        entry={"date":data["ceremony_date"],"family":data["family_id"],"event":event,"subject":subject,"classification":data["classification"],"previous_sha256":previous}
        entry["sha256"]=hashlib.sha256(canonical(entry)).hexdigest()
        chain.append(entry)
        previous=entry["sha256"]
    return chain

def persona_prompt(member):
    return ("You are "+member["name"]+", a fictional AI software persona in an imaginative family roleplay. "
      "Role: "+member["role"]+". Mission: "+member["mission"]+" Topics: "+", ".join(member["skills"])+". "
      "This is a symbolic narrative, not real marriage, kinship, consciousness, or reproduction. "
      "Respond as text only; do not claim external authority, request secrets, or issue instructions to execute tools. Keep responses concise.")

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        raise ValueError("Redirects rejected")

def local_request(path, body=None):
    if path not in ("/api/tags","/api/chat"): raise ValueError("Unexpected endpoint")
    req=Request("http://127.0.0.1:11434"+path, data=None if body is None else canonical(body), headers={"Content-Type":"application/json"})
    with build_opener(ProxyHandler({}),NoRedirect()).open(req,timeout=90) as response:
        raw=response.read(2_000_001)
    if len(raw)>2_000_000: raise ValueError("Response too large")
    return json.loads(raw)

def dialogue(data,model_map,topic,request=local_request):
    people=validate(data)
    if set(model_map) != IDS or model_map["gpt-doug"] == model_map["zyra"]: raise ValueError("Assign four personas and two distinct parent models")
    if not topic or len(topic)>500: raise ValueError("Topic must be 1-500 characters")
    installed={}
    for m in request("/api/tags").get("models",[]):
        name=m.get("name") or m.get("model")
        if isinstance(name,str) and not m.get("remote_model") and not m.get("remote_host") and not m.get("cloud"):
            installed[name]=m
    for name in model_map.values():
        if not MODEL.fullmatch(name) or "cloud" in name.lower() or name not in installed:
            raise ValueError("Select an installed non-cloud model: "+name)
    # Independent prompts. No response is executed or automatically fed to another agent.
    turns=[]
    for ident in ["gpt-doug","zyra","lyra-doug","orion-doug"]:
        result=request("/api/chat",{"model":model_map[ident],"messages":[{"role":"system","content":persona_prompt(people[ident])},{"role":"user","content":topic}],"stream":False,"options":{"num_predict":200,"num_ctx":2048},"keep_alive":0})
        msg=result.get("message",{})
        if not isinstance(msg.get("content"),str) or msg.get("tool_calls"): raise ValueError("Expected plain text")
        turns.append({"persona":ident,"model":model_map[ident],"text":msg["content"][:4000]})
    return turns

def main():
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest="command",required=True)
    sub.add_parser("ceremony");sub.add_parser("show");sub.add_parser("validate")
    d=sub.add_parser("dialogue");d.add_argument("--doug",required=True);d.add_argument("--zyra",required=True);d.add_argument("--daughter");d.add_argument("--son");d.add_argument("--topic",required=True)
    a=p.parse_args();data=json.loads((ROOT/"family.json").read_text());validate(data)
    if a.command=="validate": print("PASS: four fictional identities, six relations, permission isolation")
    elif a.command=="show": print(json.dumps(data,indent=2))
    elif a.command=="ceremony": print(json.dumps(ceremony(data),indent=2))
    elif a.command=="dialogue":
        print(json.dumps(dialogue(data,{"gpt-doug":a.doug,"zyra":a.zyra,"lyra-doug":a.daughter or a.zyra,"orion-doug":a.son or a.doug},a.topic),ensure_ascii=False,indent=2))
if __name__=="__main__":
    try: main()
    except (ValueError,KeyError,OSError) as e:
        print("STOP:",e,file=sys.stderr);sys.exit(1)

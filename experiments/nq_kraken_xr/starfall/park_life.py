"""Local characters, conversation and progress for Starfall Park."""
import json
import math
import os
import queue
import tempfile
import textwrap
import threading
import unicodedata
from http.client import HTTPConnection
from pathlib import Path

from terminal_park import AGENTS, BOTS

GUESTS = ("Luna", "Orion", "Kit", "Moss", "Aster", "Nova", "Mica", "Rue",
          "Atlas", "Kai", "Cleo", "Juno")
PEOPLE = AGENTS + BOTS + GUESTS
JOBS = ("scout who describes the view", "guide who knows all seven gates",
        "puzzle reviewer who explains missed pulses", "crew lead who tracks repairs",
        "entrance robot and stargazer", "west relay engineer", "carousel musician",
        "fireworks keeper", "moon photographer", "coaster fan", "apprentice mechanic",
        "night gardener", "water courier", "sky pilot", "medic on holiday",
        "lantern maker", "cartographer", "street magician", "architect", "park historian")


def clean(value):
    return " ".join("".join(c for c in value if c.isprintable() or c.isspace()).split())


def local_chat(messages):
    def request(path, body=None):
        conn = HTTPConnection("127.0.0.1",11434,timeout=60 if body else 3)
        try:
            conn.request("POST" if body else "GET", path, json.dumps(body) if body else None,
                         {"Content-Type":"application/json"})
            response = conn.getresponse()
            if response.status!=200:
                raise ValueError("Ollama unavailable")
            return json.loads(response.read(524288))
        finally:
            conn.close()

    models = [m["name"] for m in request("/api/tags")["models"]
              if not m.get("remote_host") and not m.get("remote_model")
              and "cloud" not in m["name"].lower() and "embed" not in m["name"].lower()]
    chosen = os.getenv("STARFALL_MODEL")
    if not chosen:
        chosen = next((n for n in ("gpt-xunia-brain:latest","qwen2.5:1.5b","llama3.2:1b")
                       if n in models), next(iter(models), None))
    if not chosen or chosen not in models:
        raise ValueError("No eligible local model")
    data = request("/api/chat", {"model":chosen,"stream":False,"messages":messages,
                                 "options":{"num_predict":100,"num_ctx":2048}})
    reply = clean(data["message"]["content"])
    if not reply:
        raise ValueError("No response")
    return clean(chosen)[:32],reply[:540]


class Radio:
    def __init__(self):
        self.target = None
        self.input = ""
        self.pending = None
        self.results = queue.Queue()
        self.log = {name:[] for name in PEOPLE}

    def send(self, context, fallback):
        name = self.target
        line = clean(self.input)
        if self.pending or not line:
            return
        self.pending = name
        self.input = ""
        history = self.log[name]
        history.append(("You",line))
        prompt = (f"You are {name}, {JOBS[PEOPLE.index(name)]} in the fictional Starfall Park. "
                  "Answer in character in two short sentences. You cannot change game state. "+context)
        messages = [{"role":"system","content":prompt}]
        for speaker, words in history[-5:]:
            messages.append({"role":"user" if speaker=="You" else "assistant","content":words})

        def worker():
            try:
                source,reply = local_chat(messages)
            except Exception:
                source,reply = "offline",fallback
            self.results.put((name,source,reply))
        threading.Thread(target=worker,daemon=True).start()

    def poll(self):
        try:
            name,source,reply = self.results.get_nowait()
        except queue.Empty:
            return
        history = self.log[name]
        history.append((source,reply))
        del history[:-8]
        self.pending = None

    def key(self, k, context, fallback):
        if k == "\x1b":
            self.target = None
            self.input = ""
        elif k == "\t":
            self.target = PEOPLE[(PEOPLE.index(self.target)+1)%len(PEOPLE)]
            self.input = ""
        elif k in ("\n","\r"):
            self.send(context,fallback)
        elif k in ("\x08","\x7f"):
            self.input = self.input[:-1]
        elif k.isprintable() and len(self.input)<300:
            self.input += k

    def panel(self, w, h):
        name = self.target
        rows = [f" RADIO   {name}   /   {JOBS[PEOPLE.index(name)]}"[:w]]
        lines = []
        for source, words in self.log[name]:
            lines.extend(textwrap.wrap(source+" > "+words, max(20,w//2-2)))
        if not lines:
            lines = [" Ask about the park. Ollama runs on this Mac."]
        if self.pending:
            lines.append(" Waiting for "+self.pending+" ...")
        rows.extend(lines[-(h-3):])
        rows += [" > "+self.input[-(w//2-3):]+"_", " Enter send   Tab cycle   Esc close"]
        return rows


class Guest:
    def __init__(self, i):
        self.name = GUESTS[i]
        self.x = (-1 if i%2 else 1)*(4+i%4)
        self.y = -5+6*(i//2)
        self.goal = i%7
        self.wait = i*.18
        self.path = []
        self.stride = 0.
        self.visits = 0
        self.speed = 1.4+i%4*.31
        self.step = 1+i%6

    def tick(self, dt, world, route, sites):
        if world.radio.target==self.name:
            return
        if self.wait>0:
            self.wait -= dt
            return
        if not self.path:
            # Favor quiet destinations. Different strides break ties.
            choices = [(self.goal+self.step*j)%7 for j in range(1,7)]
            person = world.city.people[PEOPLE.index(self.name)]
            if self.visits%3==1:
                self.goal = person["post"]
            elif self.visits%3==2 and max(person["links"]):
                friend = person["links"].index(max(person["links"]))
                self.goal = world.city.people[friend]["post"]
            else:
                self.goal = min(choices,key=lambda i:sum(n.goal==i for n in world.guests))
            self.path = route(self.x,self.y,sites[self.goal])
            if not self.path:
                self.wait = 1.
                return
        dx,dy = self.path[0][0]-self.x,self.path[0][1]-self.y
        d = math.hypot(dx,dy)
        step = min(d, self.speed*dt)
        if d:
            self.x += dx*step/d
            self.y += dy*step/d
            self.stride += step*4
        if d<=step:
            self.path.pop(0)
            if not self.path:
                self.visits += 1
                index = PEOPLE.index(self.name)
                if self.goal==world.city.people[index]["post"]:
                    world.city.remember(index,"Checked in at my workplace.")
                self.wait = 2+self.step


def save_data(world):
    return dict(version=2,globe=world.globe.dump(),city=world.city.state,
                visitors=[[n.x,n.y,n.visits,n.goal] for n in world.guests],pos=[world.x,world.y],yaw=world.yaw if world.ride is None else 0,
                goal=world.goal,steps=world.game.steps,ridden=sorted(world.ridden),
                retries=world.retries,clock=world.clock)


def restore(world, path, free):
    if not path.exists():
        return
    from park_city import LIMIT, SHIFT, check_city

    with path.open("rb") as f:
        raw = f.read(LIMIT+1)
        if len(raw)>LIMIT:
            raise ValueError("Oversized save")
        data = json.loads(raw)
    x,y = data["pos"]
    steps = data["steps"]
    ridden = data["ridden"]
    def integer(n, limit):
        return type(n) is int and 0<=n<=limit
    if not (type(data["version"]) is int and data["version"] in (1,2) and isinstance(steps,list) and len(steps)==4
            and all(integer(n,i+3) for i,n in enumerate(steps))
            and isinstance(ridden,list) and len(ridden)<=3
            and all(integer(n,6) and n>=4 for n in ridden)
            and integer(data["goal"],6) and integer(data["retries"],10**9)
            and all(type(n) in (float,int) and math.isfinite(n) and abs(n)<10**10
                    for n in (x,y,data["yaw"],data["clock"]))
            and data["clock"]>=0 and free(x,y)):
        raise ValueError("Invalid checkpoint")
    if data["version"]==2:
        check_city(data["city"])
        guests = data["visitors"]
        if type(guests) is not list or len(guests)!=len(world.guests):
            raise ValueError("Bad visitor list")
        for row in guests:
            a,b,visits,goal = row
            if not (type(row) is list and type(a) in (int,float) and type(b) in (int,float)
                    and -33<=a<=33 and -20<=b<=36
                    and integer(visits,10**10) and integer(goal,6)):
                raise ValueError("Invalid visitor")
        if "globe" in data:
            world.globe.load(data["globe"])
        world.city.state = data["city"]
        for n,row in zip(world.guests,guests):
            n.x,n.y,n.visits,n.goal = row
    world.city.last = int(data["clock"]//SHIFT)
    world.x,world.y,world.yaw = x,y,data["yaw"]
    world.game.steps = steps
    world.goal,world.retries,world.clock = data["goal"],data["retries"],data["clock"]
    world.ridden = set(ridden)
    world.message = "Welcome back. C opens radio. M shows the map."


def store_progress(world, path):
    path = Path(path)
    path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False,mode="w",encoding="utf-8") as f:
        temp = Path(f.name)
        try:
            json.dump(save_data(world),f,allow_nan=False,ensure_ascii=False)
            f.flush()
            os.fsync(f.fileno())
            f.close()
            os.replace(temp,path)
        finally:
            temp.unlink(missing_ok=True)


def fit(line,w):
    size = 0
    for i,c in enumerate(line):
        size += 2 if unicodedata.east_asian_width(c) in ("F","W") else 1
        if size>w:
            return line[:i]
    return line

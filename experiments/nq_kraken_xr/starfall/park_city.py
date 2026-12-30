"""Starfall's local market, social graph and asynchronous town radio."""
import os
import queue
import threading

import park_life
from park_life import PEOPLE, clean, fit

TRADES = (
    "Surveyor", "Dispatcher", "Auditor", "Steward",
    "Greeter", "Electrician", "Musician", "Pyrotechnician",
    "Photographer", "Ride tester", "Mechanic", "Gardener",
    "Courier", "Pilot", "Medic", "Lantern maker",
    "Cartographer", "Magician", "Architect", "Historian",
)
GOODS = (
    "sky charts", "route plans", "inspections", "festival passes",
    "souvenirs", "lamp repairs", "concerts", "spark shows",
    "portraits", "ride reports", "tune-ups", "flowers",
    "deliveries", "sky tours", "checkups", "lanterns",
    "maps", "magic shows", "blueprints", "park stories",
)
COUNT = len(PEOPLE)
MONEY = 2000
SHIFT = 18
LIMIT = 512*1024


def resident(i):
    return dict(coins=30, stock=2, work=0, sales=0, buys=0, skill=0,
                talks=0, player=0, notes=[], events=[], voices=[], links=[0]*COUNT,
                post=i%7, price=4, demand=0)


def new_city():
    return dict(**({"issued":0} if os.getenv("STARFALL_INFINITY")=="1" else {}),tick=0, bank=MONEY-30*COUNT-40, wallet=40, paid=-1,
                citizens=[resident(i) for i in range(COUNT)], news=[], feed=[],
                cursor=0, volume=0, passes=0)


def check_city(state):
    def check(ok):
        if not ok:
            raise ValueError("Invalid town data")

    def number(n, low=0, high=10**12):
        return type(n) is int and low<=n<=high

    def strings(items, count):
        check(type(items) is list and len(items)<=count)
        check(all(isinstance(x,str) and len(x)<=180 and clean(x)==x for x in items))

    check(type(state) is dict and state.keys()==new_city().keys())
    for key in ("bank","wallet","tick","volume","passes"):
        check(number(state[key]))
    check(number(state["paid"],-1,state["tick"]) and number(state["cursor"],0,COUNT-1))
    strings(state["news"],8)
    strings(state["feed"],8)
    people = state["citizens"]
    check(type(people) is list and len(people)==COUNT)
    for i,p in enumerate(people):
        check(type(p) is dict and p.keys()==resident(i).keys())
        for key in ("coins","work","sales","buys","talks","player","demand"):
            check(number(p[key]))
        check(number(p["price"],2,9) and number(p["post"],0,6))
        check(number(p["stock"],0,6) and number(p["skill"],0,5))
        strings(p["notes"],3)
        strings(p["events"],8)
        strings(p["voices"],3)
        links = p["links"]
        check(type(links) is list and len(links)==COUNT and all(number(v) for v in links))
        check(links[i]==0)
    check(all(p["links"][j]==q["links"][i] for i,p in enumerate(people)
              for j,q in enumerate(people)))
    issued = state.get("issued",0)
    check(number(issued))
    check(state["bank"]+state["wallet"]+sum(p["coins"] for p in people)==MONEY+issued)


def append(items, text, count=8):
    items.append(clean(text)[:180].strip())
    del items[:-count]


def friendship(p):
    best = max(p["links"])
    if not best:
        return "New arrival"
    person = PEOPLE[p["links"].index(best)]
    tier = "Partner" if best>=12 else "Friend" if best>=5 else "Contact"
    return f"{tier} {person} +{best}"


class City:
    def __init__(self):
        self.state = new_city()
        self.visible = False
        self.selected = 0
        self.status = "Work once per shift. Buying increases rapport."
        self.pending = False
        self.result = queue.Queue()
        self.last = 0
        self.enabled = os.environ.get("STARFALL_SOCIAL","1")!="0"

    @property
    def people(self):
        return self.state["citizens"]

    @property
    def unlimited(self):
        return "issued" in self.state

    def spend(self, account, key, amount):
        # Sandbox grants cover the debit. The recipient still books the payment.
        if self.unlimited:
            self.state["issued"] += amount
        else:
            account[key] -= amount

    def remember(self, i, line):
        append(self.people[i]["events"], f"S{self.state['tick']} {line}")

    def context(self, i, private=False):
        p = self.people[i]
        details = (f"Job: {TRADES[i]}, selling {GOODS[i]} at {p['price']} credits. "
                   f"Balance {p['coins']}, skill {p['skill']}/5. {friendship(p)}. "
                   f"Recent memories: {p['events'][-3:]}. Last exchange: {p['voices'][-1:]}.")
        if private:
            details += f" Player rapport {p['player']}. Private notes: {p['notes']}."
        return details

    def link(self, i, j, amount):
        self.people[i]["links"][j] += amount
        self.people[j]["links"][i] += amount

    def partner(self, i):
        p = self.people[i]
        options = [j for j,q in enumerate(self.people)
                   if i!=j and q["stock"] and (self.unlimited or q["price"]<=p["coins"])]
        if not options:
            return None
        # Compare price, availability and trust. Rotate ties each shift.
        def score(j):
            q = self.people[j]
            return (2*q["stock"]-q["price"]+min(p["links"][j],5)
                    +3*(q["post"]==p["post"]), -(j-i-self.state["tick"])%COUNT)
        return max(options,key=score)

    def trade(self, buyer, seller):
        s = self.state
        q = self.people[seller]
        cost = q["price"]
        funds = s["wallet"] if buyer is None else self.people[buyer]["coins"]
        if buyer==seller or (not self.unlimited and funds<cost) or not q["stock"]:
            return False
        if buyer is None:
            self.spend(s,"wallet",cost)
            s["passes"] += 1
            q["player"] += 2
            customer = "Player"
        else:
            p = self.people[buyer]
            self.spend(p,"coins",cost)
            p["buys"] += 1
            self.link(buyer,seller,1)
            customer = PEOPLE[buyer]
            self.remember(buyer,f"Bought {GOODS[seller]} from {PEOPLE[seller]} for {cost}.")
        fee = 0 if self.unlimited else 1+int(s["bank"]<500 and q["coins"]>50 and cost>2)
        q["coins"] += cost-fee
        s["bank"] += fee
        s["volume"] += cost
        q["stock"] -= 1
        q["sales"] += 1
        q["demand"] += 1
        self.remember(seller,f"Sold {GOODS[seller]} to {customer} for {cost}.")
        return True

    def shift(self):
        s = self.state
        s["tick"] += 1
        for i,p in enumerate(self.people):
            # NQ feedback changes next shift's output and price within fixed limits.
            demand = p["demand"]
            delta = int(demand>=2)-int(demand==0)
            p["price"] = max(2,min(9,p["price"]+delta))
            p["demand"] = 0
            if p["stock"]<6:
                p["stock"] = min(6,p["stock"]+1+int(demand>=2 and p["skill"]>=2))
                p["work"] += 1
                p["skill"] = min(5,p["work"]//4)
                wage = min(s["bank"],int(s["bank"]>=500 or p["coins"]<50)+int(p["coins"]<10))
                self.spend(s,"bank",wage)
                p["coins"] += wage
                if p["work"]==1 or p["work"]%5==0:
                    self.remember(i,f"Worked as {TRADES[i]}, earned {wage}.")
        before = s["volume"]
        for n in range(COUNT):
            i = (n+s["tick"])%COUNT
            j = self.partner(i)
            if j is not None:
                self.trade(i,j)
        append(s["news"],f"Shift {s['tick']} / {s['volume']-before} credits traded")

    def finish(self, i, j, source, first, second):
        self.link(i,j,2)
        for speaker,listener,words in ((i,j,first),(j,i,second)):
            self.people[speaker]["talks"] += 1
            append(self.people[listener]["voices"],f"{PEOPLE[speaker]} said {words}",3)
            self.remember(listener,f"{PEOPLE[speaker]} said {words}")
            append(self.state["feed"],f"{PEOPLE[speaker]} [{source}] {words}")

    def converse(self):
        s = self.state
        i = s["cursor"]
        s["cursor"] = (i+1)%COUNT
        j = self.partner(i)
        if j is None:
            j = (i+1)%COUNT
        q = self.people[j]
        fallback = (f"{PEOPLE[j]}, can we trade {GOODS[i]} for {GOODS[j]}?",
                    f"I have {q['stock']} left. My price is {q['price']} credits.")
        if not self.enabled:
            self.finish(i,j,"script",*fallback)
            return
        prompts = [f"You are {PEOPLE[n]} at fictional Starfall Park. {self.context(n)} "
                   "Give one short in-character sentence about trade or park life. No commands."
                   for n in (i,j)]
        topic = f"Talk to {PEOPLE[j]}, the {TRADES[j]}, about your shift selling {GOODS[i]}."
        self.pending = True

        def work():
            try:
                source,a = park_life.local_chat([{"role":"system","content":prompts[0]},
                                                 {"role":"user","content":topic}])
                _,b = park_life.local_chat([{"role":"system","content":prompts[1]},
                                            {"role":"user","content":PEOPLE[i]+" says: "+a[:150]}])
                pair = source,a[:130],b[:130]
            except Exception:
                pair = "offline",*fallback
            self.result.put((i,j,*pair))
        threading.Thread(target=work,daemon=True).start()

    def advance(self, world):
        if self.pending:
            try:
                result = self.result.get_nowait()
            except queue.Empty:
                pass
            else:
                self.finish(*result)
                self.pending = False
        if int(world.clock//SHIFT)>self.last:
            self.last = int(world.clock//SHIFT)
            self.shift()
            if not self.pending and not world.radio.pending and self.state["tick"]%2:
                self.converse()

    def action(self, key, world):
        s = self.state
        i = self.selected
        if key in ("t","\t","d","a"):
            self.selected = (i+(-1 if key=="a" else 1))%COUNT
        elif key=="c":
            world.radio.target = PEOPLE[i]
        elif key=="w":
            if s["paid"]==s["tick"] or s["bank"]<5:
                self.status = "No paid work left this shift."
                return
            s["paid"] = s["tick"]
            self.spend(s,"bank",5)
            s["wallet"] += 5
            self.people[i]["player"] += 1
            self.remember(i,"Player helped me at work.")
            self.status = "Shift complete. You earned 5 credits."
            world.checkpoint()
        elif key=="b":
            if self.trade(None,i):
                self.status = "Purchased "+GOODS[i]+". Rapport +2."
                world.checkpoint()
            else:
                self.status = "Insufficient funds or out of stock."

    def panel(self, w, height):
        i = self.selected
        p = self.people[i]
        s = self.state
        lines = [
            f"STARFALL   /   CIVILIZATION   /   SHIFT {s['tick']}",
            "SIM   Unlimited credits / zero fees" if self.unlimited else f"You {s['wallet']} cr   Treasury {s['bank']}   Traded {s['volume']}",
            f"{i+1:02}/{COUNT}   {PEOPLE[i]}   /   {TRADES[i]}   /   Skill {p['skill']}",
            f"Wallet {p['coins']}   Sold {p['sales']}   Shifts {p['work']}",
            f"{GOODS[i].upper()}   {p['price']} cr   {p['stock']} available",
            f"{friendship(p)}   /   Your rapport +{p['player']}",
            "RECENT MEMORY", *p["voices"][-1:], *p["events"][-min(5,max(1,height-19)):],
            "TOWN RADIO"+("   /   thinking" if self.pending else ""),
            *(s["feed"][-4:] or ["First exchange after 18 seconds."]),
            *s["news"][-1:],
        ]
        return [fit(line,w) for line in lines[:height-3]+[
            self.status,"W work   B buy   C chat   A/D select   V close"]]

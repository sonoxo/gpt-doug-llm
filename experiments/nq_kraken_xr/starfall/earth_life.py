"""Lazy city simulation. One council balances supply and jobs per visited district."""
import math


def validate(data):
    if not isinstance(data,dict) or len(data)>2048:
        raise ValueError("Invalid atlas")
    for key,row in data.items():
        if not (isinstance(key,str) and len(key)<40 and key.isprintable() and
                type(row) is list and len(row)==6 and all(type(x) is int and 0<=x<=10**12 for x in row)
                and 1<=row[1]<=5000 and row[2]<=25000 and row[3]<=100 and row[4]<=5000):
            raise ValueError("Invalid settlement")
    return data


def update(data,center,tick):
    key = "%.4f,%.4f"%center
    if key not in data and len(data)>=2048:
        return None
    seed = sum((i+1)*ord(c) for i,c in enumerate(key))
    p = 80+seed%390
    row = data.setdefault(key,[max(0,tick-1),p,p,50,0,0])
    last,pop,food,approval,workers,helped = row
    # Coarse time steps bound catch-up work after a long absence.
    while last<tick:
        span = max(1,(tick-last)//32)
        demand = math.ceil(pop/4)
        desired = max(1,min(pop,round(demand+(pop-food)*.2)))
        workers = min(pop,round(.45*workers+.55*desired))
        output = workers*(.8+((seed+last*7)%11)/25)
        food = min(25000,max(0,food+round((output-demand)*span)))
        approval = max(0,min(100,approval+(1 if food>=demand else -3)*span))
        pop = max(1,min(5000,pop+span*((approval>70)-(approval<35))))
        last += span
    row[:] = last,pop,food,approval,min(workers,pop),helped
    return row

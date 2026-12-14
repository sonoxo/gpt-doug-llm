"""NQ SWARM: bounded two-model quantum reasoning evaluation, not model self-training."""
import argparse
import json
import math
import os
import shutil
import subprocess
import time

import neuralese_quantum as core
import nq_auto as auto

MODELS = ('qwen2.5:1.5b', 'llama3.2:1b')
# q0 is least-significant; output basis is 00, 01, 10, 11.
DEV = (
    ('superposition', [('H',0)], [.5,.5,0,0]),
    ('bell', [('H',0),('CX',0,1)], [.5,0,0,.5]),
    ('interference', [('H',0),('H',0)], [1,0,0,0]),
)
HOLDOUT = (
    ('flip', [('X',1)], [0,0,1,0]),
    ('bell_then_flip', [('H',0),('CX',0,1),('X',1)], [0,.5,.5,0]),
)
SYSTEM = ('Solve only the given two-qubit educational circuit. Start in |00>. '
          'q0 is the rightmost bit. H is Hadamard, X is Pauli-X, CX is controlled-X '
          'with control first. Return JSON object {"p":[p00,p01,p10,p11]}. '
          'Probabilities must be finite nonnegative numbers summing to one. No prose.')


def reference(task):
    p = [abs(x)**2 for x in core.simulate(task[1])]
    if any(abs(a-b)>1e-12 for a,b in zip(p,task[2])):
        raise RuntimeError('Simulator disagrees with analytic reference')
    return p


def parse(s):
    try:
        p = json.loads(s)['p']
        if not isinstance(p,list) or len(p)!=4:
            return None
        if any(type(v) not in (int,float) or not 0<=v<=1 for v in p):
            return None
        if not math.isclose(sum(p),1,abs_tol=1e-6):
            return None
        return [float(v) for v in p]
    except (ValueError,TypeError,KeyError,OverflowError,RecursionError):
        return None


def correct(p, expected):
    return p is not None and all(abs(a-b)<=1e-6 for a,b in zip(p,expected))


def attempt(llm, model, task, previous=None, peer=None):
    prompt = 'Circuit: '+json.dumps(task[1])+'; apply gates in listed order.'
    if previous is not None or peer is not None:
        prompt += (' Recompute from first principles. Prior candidate (may be wrong): '
                   +json.dumps(previous)+'; other model candidate (may be wrong): '
                   +json.dumps(peer)+'. Check bit order, amplitudes and normalization.')
    start = time.perf_counter()
    p = None
    error = None
    try:
        r = llm.request('/api/chat', {
            'model':model, 'messages':[{'role':'system','content':SYSTEM},
                                      {'role':'user','content':prompt}],
            'stream':False, 'format':'json', 'keep_alive':0,
            'options':{'temperature':0,'seed':42,'num_ctx':2048,'num_predict':128}
        }, timeout=120)
        p = parse(r['message']['content'])
        if p is None:
            error = 'invalid_probability_vector'
    except (OSError,ValueError,TypeError,KeyError) as e:
        error = type(e).__name__
    return {'model':model,'candidate':p,'correct':correct(p,reference(task)),
            'latency_ms':round((time.perf_counter()-start)*1000,2),'error':error}


def benchmark(llm):
    dev, holdout = [], []
    for task in DEV:
        first = [attempt(llm,m,task) for m in MODELS]
        revised = []
        for i,m in enumerate(MODELS):
            if first[i]['correct']:
                revised.append(first[i])
            else:
                revised.append(attempt(llm,m,task,first[i]['candidate'],first[1-i]['candidate']))
        dev.append({'task':task[0],'reference':reference(task),'first':first,'revised':revised})
        print('DEV',task[0],sum(x['correct'] for x in first),'->',
              sum(x['correct'] for x in revised),flush=True)
    for task in HOLDOUT:
        results = [attempt(llm,m,task) for m in MODELS]
        holdout.append({'task':task[0],'reference':reference(task),'results':results})
        print('HOLDOUT',task[0],sum(x['correct'] for x in results),'/',len(MODELS),flush=True)
    return {'release':'0.5-swarm-eval','models':list(MODELS),'development':dev,'held_out':holdout,
            'summary':{m:{'first_pass':sum(t['first'][i]['correct'] for t in dev),
                          'after_review':sum(t['revised'][i]['correct'] for t in dev),
                          'held_out':sum(t['results'][i]['correct'] for t in holdout)}
                       for i,m in enumerate(MODELS)},
            'denominators':{'development_per_model':len(DEV),'held_out_per_model':len(HOLDOUT)},
            'scope':'fixed quantum reasoning exercise; no weight, prompt-policy or source modification'}


def checks():
    if not __debug__:
        raise RuntimeError('Do not disable assertions')
    auto.check()
    for task in DEV+HOLDOUT:
        assert correct(reference(task),task[2])
    assert parse('{"p":[0.5,0,0,0.5]}') == [.5,0,0,.5]
    for invalid in ('{}','{"p":[true,0,0,0]}','{"p":[NaN,0,0,0]}',
                    '{"p":[-1,2,0,0]}','{"p":[0,0,0,0]}','not JSON'):
        assert parse(invalid) is None
    class Mock:
        def request(self,path,data,timeout):
            assert path == '/api/chat' and data['model'] in MODELS
            return {'message':{'content':'{"p":[1,0,0,0]}'}}
    report = benchmark(Mock())
    assert len(report['development']) == 3 and len(report['held_out']) == 2
    for m in MODELS:
        assert report['summary'][m] == {'first_pass':1,'after_review':1,'held_out':0}
    print('PASS: analytic reference, invalid-output rejection and mock benchmark; no real LLM called')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--self-test',action='store_true')
    p.add_argument('--setup',action='store_true',help='explicitly permit model downloads')
    args = p.parse_args()
    checks()
    if args.self_test:
        return
    with auto.LocalLLM(args.setup) as llm:
        tags = llm.request('/api/tags',timeout=5)
        installed = {x.get('name') for x in tags.get('models',[])}
        for model in MODELS:
            if model not in installed:
                if not args.setup:
                    raise RuntimeError('Missing '+model+'; restart with --setup')
                env = dict(os.environ, OLLAMA_HOST=llm.base, OLLAMA_NO_CLOUD='1')
                subprocess.run([shutil.which('ollama'),'pull',model],env=env,check=True,timeout=1800)
        print('LIVE LOCAL MODEL BENCHMARK (sequential, at most 16 inference calls)',flush=True)
        report = benchmark(llm)
        print(json.dumps(report,indent=2,allow_nan=False))


if __name__ == '__main__':
    main()

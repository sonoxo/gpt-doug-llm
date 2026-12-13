"""N/Q: local experimental neural intent encoding and two-qubit simulation."""
import argparse
import json
import math
import random
import re
import time

CORPUS = {
    'superposition': ('superposition', 'hadamard gate', 'equal zero one', 'qubit superposition'),
    'entanglement': ('entanglement', 'bell state', 'entangled qubits', 'quantum correlation'),
    'interference': ('interference', 'double hadamard', 'cancel amplitudes', 'reverse superposition'),
    'bit_flip': ('bit flip', 'pauli x', 'not gate', 'flip qubit'),
}
LABELS = tuple(CORPUS)
GATES = {'H': (1/math.sqrt(2), 1/math.sqrt(2), 1/math.sqrt(2), -1/math.sqrt(2)),
         'X': (0, 1, 1, 0)}
CIRCUITS = {'superposition': [('H', 0)], 'entanglement': [('H', 0), ('CX', 0, 1)],
            'interference': [('H', 0), ('H', 0)], 'bit_flip': [('X', 0)]}


def tokens(s):
    return set(re.findall(r'[a-z]+', s.lower()))


class NeuralEncoder:
    """Small trained softmax neural layer; not an LLM or a latent protocol."""
    def __init__(self):
        self.vocab = sorted(set().union(*(tokens(s) for rows in CORPUS.values() for s in rows)))
        self.w = [[0.0] * len(self.vocab) for _ in LABELS]
        for _ in range(240):
            for k, label in enumerate(LABELS):
                for s in CORPUS[label]:
                    x = self.features(s)
                    p = self.predict(x)
                    for i, row in enumerate(self.w):
                        for j, v in enumerate(x):
                            row[j] += 0.25 * ((i == k) - p[i]) * v

    def features(self, s):
        t = tokens(s)
        return [float(v in t) for v in self.vocab]

    def predict(self, x):
        z = [sum(a*b for a,b in zip(row,x)) for row in self.w]
        e = [math.exp(v-max(z)) for v in z]
        return [v/sum(e) for v in e]

    def encode(self, s):
        x = self.features(s)
        p = self.predict(x)
        k = max(range(len(p)), key=p.__getitem__)
        return (LABELS[k] if any(x) and p[k] >= 0.65 else None), dict(zip(LABELS,p))


def simulate(circuit):
    # Index convention: q0 is the least-significant bit; display q1 q0.
    state = [1+0j, 0j, 0j, 0j]
    for gate, *q in circuit:
        if gate == 'CX':
            for i in range(4):
                if i & (1 << q[0]) and not i & (1 << q[1]):
                    j = i ^ (1 << q[1]); state[i], state[j] = state[j], state[i]
        else:
            a,b,c,d = GATES[gate]
            for i in range(4):
                if not i & (1 << q[0]):
                    j = i | (1 << q[0]); u,v = state[i],state[j]
                    state[i],state[j] = a*u+b*v,c*u+d*v
    return state


def evaluate(n, query, shots=1024, seed=42):
    if not 1 <= shots <= 100000 or len(query) > 2048:
        raise ValueError('Use 1..100000 shots and at most 2048 characters')
    start = time.perf_counter()
    label, latent = n.encode(query)
    result = {'N': latent, 'intent': label, 'Q': None, 'backend': 'classical statevector simulator'}
    if label:
        state = simulate(CIRCUITS[label])
        p = [abs(a)**2 for a in state]
        counts = dict.fromkeys(('00','01','10','11'), 0)
        for i in random.Random(seed).choices(range(4), weights=p, k=shots):
            counts[f'{i:02b}'] += 1
        result['Q'] = {'gates': CIRCUITS[label], 'amplitudes': [[a.real,a.imag] for a in state],
                       'probabilities': dict(zip(counts,p)), 'counts': counts, 'shots': shots, 'seed': seed}
    result['latency_ms'] = (time.perf_counter()-start)*1000
    return result


def self_test(n):
    expected = {'superposition': [0.5,0.5,0,0], 'entanglement': [0.5,0,0,0.5],
                'interference': [1,0,0,0], 'bit_flip': [0,1,0,0]}
    for label, target in expected.items():
        for query in CORPUS[label]:
            r = evaluate(n,query)
            assert r['intent'] == label, query
            assert all(abs(a-b)<1e-12 for a,b in zip(r['Q']['probabilities'].values(),target))
            assert sum(r['Q']['counts'].values()) == 1024
    assert evaluate(n,'unrelated weather report')['Q'] is None
    print('PASS: 16 in-sample intent/circuit checks; unknown-input rejection; shot totals')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('query',nargs='?'); p.add_argument('--shots',type=int,default=1024)
    p.add_argument('--self-test',action='store_true'); args = p.parse_args()
    n = NeuralEncoder()
    if args.self_test:
        self_test(n); return
    if args.query is not None:
        print(json.dumps(evaluate(n,args.query,args.shots),indent=2)); return
    print('N/Q online (local simulation). Enter a concept, or quit.')
    while True:
        try:
            q = input('N > ')
            if q.strip().lower() in ('quit','exit'): break
            print(json.dumps(evaluate(n,q,args.shots),indent=2))
        except (EOFError,KeyboardInterrupt): break
        except ValueError as e: print(e)


if __name__ == '__main__':
    main()

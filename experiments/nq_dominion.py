"""DOMINION: fail-closed local NQ release console, standard library only."""
import argparse
import contextlib
import datetime
import hashlib
import io
import json
from pathlib import Path
import sys

import nq_global as gateway
import neuralese_quantum as core

VERSION = '0.3.0'
ROOT = Path(__file__).resolve().parent


def verify(n):
    if not __debug__:
        raise RuntimeError('Assertions disabled; refusing release verification')
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        gateway.check(n)
    return {
        'release': VERSION,
        'verified_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'status': 'self_tests_passed',
        'test_output': out.getvalue().splitlines(),
        'source_sha256': {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
                          for name in ('neuralese_quantum.py', 'nq_global.py', 'nq_dominion.py')},
        'languages': list(gateway.PACKS),
        'backend': 'classical two-qubit statevector simulator',
        'legal_certification': False,
        'external_execution': False,
        'application_input_persistence': False,
    }


def render(r):
    print('\nNQ /', r['language'], '|', r['decision'], '| %.3f ms' % r['latency_ms'])
    print(r['notice'])
    print(r['message'])
    if r['Q'] is None:
        print(' | '.join(r['available_concepts']))
        return
    print('N  / classifier scores (not calibrated confidence)')
    for label, p in r['N'].items():
        print(f'  {label:16s} {p:7.2%}  ' + '#' * round(p * 24))
    q = r['Q']
    print('Q  / gate sequence:', json.dumps(q['gates']))
    print('     STATE       THEORY    COUNT     OBSERVED')
    for state, p in q['probabilities'].items():
        count = q['counts'][state]
        print(f'     |{state}>       {p:7.2%}  {count:7d}  {count/q["shots"]:7.2%}  ' + '#' * round(p * 24))
    print('     shots:', q['shots'], '| fixed seed:', q['seed'])
    print('     policy:', r['policy'], '| jurisdiction review:', r['jurisdiction_review'])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('query', nargs='?')
    p.add_argument('--lang', choices=gateway.PACKS, default='en')
    p.add_argument('--shots', type=int, default=1024)
    p.add_argument('--verify', action='store_true', help='emit local verification report and exit')
    args = p.parse_args()
    if not 1 <= args.shots <= 100000:
        p.error('shots must be 1..100000')
    try:
        n = core.NeuralEncoder()
        report = verify(n)
    except Exception as e:
        print('DOMINION BLOCKED:', type(e).__name__, file=sys.stderr)
        return 1
    if args.verify:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0
    lang, shots = args.lang, args.shots
    if args.query is not None:
        r = gateway.run(n, args.query, lang, shots)
        render(r)
        return 0 if r['Q'] is not None else 2
    print('======================================================')
    print(' GPT-DOUG // XUNIA :: NQ DOMINION ' + VERSION)
    print(' N: NEURAL INTENT | Q: QUANTUM SIMULATION')
    print(' SELF-TEST GATE: PASS | LOCAL ONLY | NO API')
    print('======================================================')
    print('/lang CODE | /languages | /shots N | /status | /help | /quit')
    print(gateway.PACKS[lang][1])
    print(' | '.join(gateway.PACKS[lang][0]))
    while True:
        try:
            query = input(f'DOMINION [{lang}] > ')
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if query in ('/quit', 'quit', 'exit'):
            break
        if query == '/status':
            print(json.dumps(report, ensure_ascii=False, indent=2))
            continue
        if query == '/languages':
            print(' '.join(gateway.PACKS))
            continue
        if query == '/help':
            print('/lang CODE | /languages | /shots N | /status | /help | /quit')
            print(' | '.join(gateway.PACKS[lang][0]))
            continue
        if query.startswith('/lang '):
            candidate = query[6:].strip()
            if candidate not in gateway.PACKS:
                print('Unsupported language code')
                continue
            lang = candidate
            print(gateway.PACKS[lang][1])
            print(' | '.join(gateway.PACKS[lang][0]))
            continue
        if query.startswith('/shots '):
            raw = query[7:].strip()
            if not (raw.isascii() and raw.isdecimal() and len(raw) <= 6 and 1 <= int(raw) <= 100000):
                print('Use 1..100000 shots')
                continue
            shots = int(raw)
            print('Shots:', shots)
            continue
        render(gateway.run(n, query, lang, shots))
    return 0


if __name__ == '__main__':
    sys.exit(main())

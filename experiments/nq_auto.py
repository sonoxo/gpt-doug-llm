"""GPT-DOUG AUTO N+Q: bounded local chat and deterministic quantum routing."""
import argparse
import json
import os
import re
import shutil
import socket
import subprocess
import time
import unicodedata
import urllib.request
import urllib.error

import nq_global as gateway
import nq_dominion as dominion
import neuralese_quantum as core

MODEL = 'qwen2.5:1.5b'
SYSTEM = ('You are GPT-DOUG NQ, a local assistant. Reply in the language of the user '
          'when possible. Be clear about uncertainty. Quantum results supplied by the '
          'host are classical simulations, not physical hardware. Do not invent results '
          'or claim external actions. You have no tools or authority to execute commands.')


def safe_text(s):
    return ''.join(c for c in s if c in '\n\t' or unicodedata.category(c) not in ('Cc','Cf','Cs'))


def select_concept(query, preferred='en'):
    key = gateway.normalize(query)
    if not key:
        return None
    languages = [preferred] + [x for x in gateway.PACKS if x != preferred]
    hits = {}
    for lang in languages:
        for i, word in enumerate(gateway.PACKS[lang][0]):
            term = gateway.normalize(word)
            exact = key == term
            # Latin/Cyrillic/Arabic/Indic word boundaries; CJK substring matching.
            cjk = lang in ('zh-Hans','ja','ko')
            if exact or (term in key if cjk else re.search(r'(?<!\w)' + re.escape(term) + r'(?!\w)', key)):
                if i not in hits or exact and not hits[i][0]:
                    hits[i] = (exact, lang, word)
    exacts = [x for x in hits.values() if x[0]]
    if len(exacts) == 1:
        return exacts[0][1:]
    if len(hits) == 1:
        return next(iter(hits.values()))[1:]
    return None


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class LocalLLM:
    def __init__(self, setup=False):
        self.setup = setup
        self.proc = None
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
        self.history = []

    def request(self, path, data=None, timeout=120):
        body = None if data is None else json.dumps(data, ensure_ascii=False).encode('utf-8')
        req = urllib.request.Request(self.base + path, data=body, headers={'Content-Type':'application/json'})
        with self.opener.open(req, timeout=timeout) as r:
            raw = r.read(2_000_001)
            if len(raw) > 2_000_000:
                raise ValueError('Local response too large')
            return json.loads(raw)

    def __enter__(self):
        exe = shutil.which('ollama')
        if not exe:
            raise RuntimeError('Ollama not installed. Run brew install ollama.')
        with socket.socket() as s:
            s.bind(('127.0.0.1',0))
            port = s.getsockname()[1]
        self.base = 'http://127.0.0.1:' + str(port)
        env = dict(os.environ, OLLAMA_HOST='127.0.0.1:' + str(port), OLLAMA_NO_CLOUD='1')
        self.proc = subprocess.Popen([exe,'serve'], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            for _ in range(80):
                if self.proc.poll() is not None:
                    raise RuntimeError('Local Ollama server exited')
                try:
                    self.request('/api/version', timeout=0.5)
                    break
                except (OSError, ValueError):
                    time.sleep(0.25)
            else:
                raise RuntimeError('Local Ollama did not become ready')
            tags = self.request('/api/tags', timeout=5)
            if MODEL not in [m.get('name') for m in tags.get('models',[])]:
                if not self.setup:
                    raise RuntimeError('Model absent. Restart with --setup to download it.')
                subprocess.run([exe,'pull',MODEL],env=env,check=True,timeout=1800)
            return self
        except BaseException:
            self.close()
            raise

    def close(self):
        if self.proc is not None and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait()

    def __exit__(self, *args):
        self.close()

    def chat(self, query, result=None):
        prompt = query
        if result is not None:
            q = result['Q']
            data = {'language':result['language'], 'probabilities':q['probabilities'],
                    'counts':q['counts'], 'shots':q['shots'], 'gates':q['gates']}
            prompt = ('Explain this host-computed simulation in the user language. '
                      'Do not alter the numbers.\n' + json.dumps(data,ensure_ascii=False)
                      + '\nUser request: ' + query)
        user = {'role':'user','content':prompt}
        messages = [{'role':'system','content':SYSTEM}] + self.history[-4:] + [user]
        started = time.perf_counter()
        response = self.request('/api/chat', {'model':MODEL,'messages':messages,'stream':False,
                                'options':{'num_ctx':4096,'num_predict':384,'temperature':0.2}})
        answer = response.get('message',{}).get('content')
        if not isinstance(answer,str) or not answer.strip():
            raise ValueError('Empty local model response')
        answer = safe_text(answer)
        self.history = (self.history + [user,{'role':'assistant','content':answer[:2048]}])[-4:]
        print('LLM / %s / %.2f s' % (MODEL,time.perf_counter()-started))
        print(answer)


def check():
    n = core.NeuralEncoder()
    dominion.verify(n)
    for lang,(words,_,_) in gateway.PACKS.items():
        for word in words:
            assert select_concept(word,lang) == (lang,word)
            assert gateway.run(n,word,lang,128)['Q'] is not None
    assert select_concept('Explain quantum entanglement') == ('en','entanglement')
    assert select_concept('What is the capital of France?') is None
    assert select_concept('entanglement and superposition') is None
    assert select_concept('entanglement\u202e') is None
    assert safe_text('a\x1b[31mb') == 'a[31mb'
    print('PASS: inherited NQ tests and 53 AUTO routing/output checks (no LLM server required)')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--setup',action='store_true',help='allow one-time model download')
    p.add_argument('--self-test',action='store_true')
    p.add_argument('--quantum-only',action='store_true')
    p.add_argument('--lang',choices=gateway.PACKS,default='en')
    args = p.parse_args()
    if not __debug__:
        p.error('Assertions must remain enabled')
    check()
    if args.self_test:
        return 0
    n = core.NeuralEncoder()
    from contextlib import nullcontext
    try:
        with (nullcontext(None) if args.quantum_only else LocalLLM(args.setup)) as llm:
            lang = args.lang
            print('GPT-DOUG // AUTO N+Q | ' + ('Q only' if llm is None else MODEL))
            print('Automatic concept routing | /q TERM | /chat TEXT | /lang CODE | /reset | /quit')
            while True:
                try:
                    raw = input('DOUG NQ > ')
                except (EOFError,KeyboardInterrupt):
                    break
                if raw in ('/quit','quit','exit'):
                    break
                if raw == '/reset':
                    if llm: llm.history.clear()
                    print('Session memory cleared')
                    continue
                if raw.startswith('/lang '):
                    candidate = raw[6:].strip()
                    if candidate in gateway.PACKS:
                        lang = candidate
                        print(' | '.join(gateway.PACKS[lang][0]))
                    else: print('Unsupported language code')
                    continue
                if not raw.strip() or gateway.normalize(raw) is None:
                    print('Empty, oversized or control-character input rejected')
                    continue
                force_chat = raw.startswith('/chat ')
                force_q = raw.startswith('/q ')
                query = raw[6:] if force_chat else raw[3:] if force_q else raw
                hit = None if force_chat else select_concept(query,lang)
                r = None
                if hit:
                    r = gateway.run(n,hit[1],hit[0])
                    if r['Q'] is None:
                        print('NQ rejected the concept')
                        continue
                    dominion.render(r)
                elif force_q:
                    print('Choose exactly one supported concept:', ' | '.join(gateway.PACKS[lang][0]))
                    continue
                if llm:
                    try:
                        llm.chat(query,r)
                    except (OSError, ValueError, KeyError) as e:
                        print('LLM unavailable:', type(e).__name__)
                elif not hit:
                    print('Q-only mode: no recognized single concept')
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as e:
        print('AUTO NQ blocked:', safe_text(str(e)))
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

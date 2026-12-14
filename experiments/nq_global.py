"""N/Q Global Language Gateway v0.2: local, bounded circuit demonstrations."""
import argparse
import datetime
import json
import unicodedata
import time
from neuralese_quantum import NeuralEncoder, evaluate, self_test

# Four concepts in canonical circuit order. Localized text is initial terminology,
# not a certified translation or a general-purpose multilingual model.
CONCEPTS = ('superposition', 'entanglement', 'interference', 'bit flip')
PACKS = {
    'en': (('superposition', 'entanglement', 'interference', 'bit flip'), 'Local quantum simulation; no physical quantum hardware.', 'Unsupported concept. Choose one of the listed terms.'),
    'es': (('superposición', 'entrelazamiento', 'interferencia', 'inversión de bit'), 'Simulación cuántica local; sin hardware cuántico físico.', 'Concepto no admitido. Elija un término de la lista.'),
    'fr': (('superposition', 'intrication', 'interférence', 'inversion de bit'), 'Simulation quantique locale ; sans matériel quantique physique.', 'Concept non pris en charge. Choisissez un terme de la liste.'),
    'de': (('Superposition', 'Verschränkung', 'Interferenz', 'Bitflip'), 'Lokale Quantensimulation; keine physische Quantenhardware.', 'Nicht unterstütztes Konzept. Wählen Sie einen Begriff aus der Liste.'),
    'pt': (('superposição', 'emaranhamento', 'interferência', 'inversão de bit'), 'Simulação quântica local; sem hardware quântico físico.', 'Conceito não suportado. Escolha um termo da lista.'),
    'it': (('sovrapposizione', 'entanglement', 'interferenza', 'inversione di bit'), 'Simulazione quantistica locale; senza hardware quantistico fisico.', 'Concetto non supportato. Scegliere un termine dalla lista.'),
    'ar': (('التراكب', 'التشابك', 'التداخل', 'قلب البت'), 'محاكاة كمومية محلية؛ دون أجهزة كمومية فعلية.', 'مفهوم غير مدعوم. اختر مصطلحًا من القائمة.'),
    'hi': (('अध्यारोपण', 'क्वांटम उलझाव', 'व्यतिकरण', 'बिट फ्लिप'), 'स्थानीय क्वांटम सिमुलेशन; कोई वास्तविक क्वांटम हार्डवेयर नहीं।', 'असमर्थित अवधारणा। सूची से एक शब्द चुनें।'),
    'zh-Hans': (('叠加', '纠缠', '干涉', '比特翻转'), '本地量子模拟；不使用物理量子硬件。', '不支持此概念，请选择列表中的术语。'),
    'ja': (('重ね合わせ', '量子もつれ', '干渉', 'ビット反転'), 'ローカル量子シミュレーション。実機は使用しません。', '未対応の概念です。一覧から用語を選んでください。'),
    'ko': (('중첩', '얽힘', '간섭', '비트 반전'), '로컬 양자 시뮬레이션이며 실제 양자 하드웨어를 사용하지 않습니다.', '지원하지 않는 개념입니다. 목록에서 용어를 선택하세요.'),
    'ru': (('суперпозиция', 'запутанность', 'интерференция', 'инверсия бита'), 'Локальная квантовая симуляция; без физического квантового оборудования.', 'Неподдерживаемое понятие. Выберите термин из списка.'),
}
POLICY_VERSION = 'nq-global-0.2'
EXPECTED = ((.5,.5,0,0),(.5,0,0,.5),(1,0,0,0),(0,1,0,0))


def normalize(s):
    if len(s) > 2048 or any(unicodedata.category(c) in ('Cc','Cf','Cs') for c in s):
        return None
    return ' '.join(unicodedata.normalize('NFC', s).casefold().split())


def run(n, query, lang, shots=1024):
    started = time.perf_counter()
    words, notice, rejected = PACKS[lang]
    key = normalize(query)
    index = next((i for i,w in enumerate(words) if normalize(w) == key), None)
    result = {
        'policy': POLICY_VERSION, 'language': lang,
        'timestamp_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'notice': notice, 'input_retention': 'none_by_application',
        'scope': 'local_simulation_only', 'jurisdiction_review': 'not_performed',
        'decision': 'unsupported', 'message': rejected, 'available_concepts': words,
        'N': None, 'Q': None,
    }
    if index is not None:
        core = evaluate(n, CONCEPTS[index], shots)
        if core['intent'] == CONCEPTS[index].replace(' ', '_') and core['Q'] is not None:
            result.update(decision='simulated', message=words[index], N=core['N'], Q=core['Q'])
        else:
            result.update(decision='encoder_mismatch')
    result['latency_ms'] = (time.perf_counter()-started)*1000
    return result


def check(n):
    self_test(n)
    total = 0
    for lang,(words,_,_) in PACKS.items():
        for i,word in enumerate(words):
            for value in (word, unicodedata.normalize('NFD', word), word.upper()):
                r = run(n,value,lang,128)
                assert r['decision'] == 'simulated', (lang,i)
                assert all(abs(a-b)<1e-12 for a,b in zip(r['Q']['probabilities'].values(),EXPECTED[i]))
                assert sum(r['Q']['counts'].values()) == 128
                total += 1
        for bad in ('unrelated', words[0]+'; execute', words[0]+'\u202e', 'x'*2049):
            assert run(n,bad,lang)['Q'] is None
            total += 1
    print(f'PASS: {total} multilingual normalization, circuit and rejection checks')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('query',nargs='?')
    p.add_argument('--lang',choices=PACKS,default='en')
    p.add_argument('--shots',type=int,default=1024)
    p.add_argument('--self-test',action='store_true')
    args = p.parse_args()
    if not 1 <= args.shots <= 100000: p.error('shots must be 1..100000')
    n = NeuralEncoder()
    if args.self_test: check(n); return
    lang = args.lang
    if args.query is not None:
        print(json.dumps(run(n,args.query,lang,args.shots),ensure_ascii=False,indent=2)); return
    print('GPT-DOUG // NQ GLOBAL v0.2 | /lang CODE | /languages | /quit')
    print(PACKS[lang][1], ' | '.join(PACKS[lang][0]))
    while True:
        try:
            query = input(f'NQ [{lang}] > ')
        except (EOFError,KeyboardInterrupt): break
        if query in ('/quit','quit','exit'): break
        if query == '/languages':
            print(' '.join(PACKS)); continue
        if query.startswith('/lang '):
            candidate = query[6:].strip()
            if candidate not in PACKS: print('Unsupported language code'); continue
            lang = candidate
            print(PACKS[lang][1], ' | '.join(PACKS[lang][0])); continue
        print(json.dumps(run(n,query,lang,args.shots),ensure_ascii=False,indent=2))


if __name__ == '__main__':
    main()

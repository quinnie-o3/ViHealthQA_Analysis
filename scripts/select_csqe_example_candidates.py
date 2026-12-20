"""Select candidate train questions for the Vietnamese one-shot CSQE example (deterministic, seed 42).

Usage (from the repository root):  python scripts/select_csqe_example_candidates.py
Outputs docs/csqe/ung_vien_vi_du_mau.json (5 candidates, BM25 top-10 each, documents cut to 128 underthesea words).
Filters: train split; no PII finding; question and answer occur once and not in dev/test; no near-duplicate flags;
question 12-45 syllables; gold answer 40-128 words; gold answer at BM25 rank 2-10.
"""
import hashlib, json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from underthesea import word_tokenize
from src.preprocessing.utils import load_config
from src.retrieval.tokenize import VietnameseTokenizer
from src.retrieval.bm25 import BM25Retriever

cfg = load_config('configs/rq1.yaml', ROOT)
P = ROOT / 'data/processed'
rd = lambda f: [json.loads(l) for l in open(P / f, encoding='utf-8')]
corpus = {d['doc_id']: d['text'] for d in rd('corpus.jsonl')}
queries = {q['query_id']: q for q in rd('queries.jsonl')}
meta = {m['query_id']: m for m in rd('query_metadata.jsonl')}
pii_ids = {r['original_id'] for r in map(json.loads, open(ROOT / 'data/interim/pii_findings.jsonl', encoding='utf-8'))}

def words(t): return [w for w in word_tokenize(t) if re.search(r'\w', w)]
def truncate(text, n=128):
    toks = word_tokenize(text); out, pos, cnt = [], 0, 0
    for tok in toks:
        i = text.find(tok, pos)
        if i < 0: break
        pos = i + len(tok)
        if re.search(r'\w', tok):
            cnt += 1
            if cnt > n: return text[:i].rstrip(), True
    return text, False

def ok(q):
    m = meta[q['query_id']]
    if q['split'] != 'train' or q['original_id'] in pii_ids: return False
    if m['question_count'] != 1 or m['answer_count'] != 1 or m['answer_in_other_splits'] or m['question_in_other_splits']: return False
    if m['answer_contains_question'] or m['answer_equals_question'] or m['gt_near_duplicate_docs'] or m['question_near_duplicates_other_splits'] or m['gt_has_equivalent_variant']: return False
    nq, nd = len(q['text'].split()), len(words(corpus[m['doc_id']]))
    return 12 <= nq <= 45 and 40 <= nd <= 128

pool = sorted((q for q in queries.values() if q['split'] == 'train'), key=lambda q: hashlib.sha256(f"42:{q['query_id']}".encode()).hexdigest())
bcfg = cfg['bm25']
ids = sorted(corpus)
tok = VietnameseTokenizer()
bm = BM25Retriever(ids, tok, k1=bcfg.get('k1', 1.5), b=bcfg.get('b', 0.75), method=bcfg.get('method', 'lucene'))
bm.build([corpus[i] for i in ids], cache_dir=ROOT / 'outputs/indexes')
picked = []
for q in pool:
    if not ok(q): continue
    r = bm.search(q['query_id'], q['text'], 10)
    gold = meta[q['query_id']]['doc_id']
    if gold in r.doc_ids and r.doc_ids.index(gold) >= 1:
        picked.append((q, r, gold))
    if len(picked) == 5: break
out = []
for q, r, gold in picked:
    docs = []
    for rank, d in enumerate(r.doc_ids, 1):
        t, cut = truncate(corpus[d])
        docs.append({'rank': rank, 'doc_id': d, 'is_gold': d == gold, 'truncated': cut, 'text': t})
    out.append({'query_id': q['query_id'], 'original_id': q['original_id'], 'question': q['text'], 'gold_rank': r.doc_ids.index(gold) + 1, 'docs': docs})
OUT = ROOT / 'docs/csqe/ung_vien_vi_du_mau.json'; OUT.parent.mkdir(parents=True, exist_ok=True)
json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for c in out: print(c['query_id'], c['original_id'], 'gold@', c['gold_rank'], '|', c['question'])

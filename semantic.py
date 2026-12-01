"""Optional local semantic suggestions, deliberately separate from the score."""
import os
from functools import lru_cache
from pathlib import Path

from engine import analyze, cv_clauses, normalize, NEGATIVE, LEARNING
import re

THRESHOLD = 0.55
MAX_CLAUSES = 48
MAX_REQUIREMENTS = 30
MAX_CHARS = 500


class SemanticUnavailable(RuntimeError):
    pass


@lru_cache(maxsize=1)
def load_model(path):
    if not Path(path).is_dir():
        raise SemanticUnavailable('Modelo local não encontrado.')
    try:
        from sentence_transformers import SentenceTransformer
        return SentenceTransformer(path, local_files_only=True, trust_remote_code=False)
    except Exception as exc:
        raise SemanticUnavailable('Modelo semântico indisponível.') from exc


def suggestions(cv, job, model):
    rows = [r for r in analyze(cv, job)['rows'] if r['status'] == 'missing']
    clauses = [c[:MAX_CHARS] for c in cv_clauses(cv)
               if not re.search(NEGATIVE, normalize(c))
               and not re.search(LEARNING, normalize(c))]
    clauses = list(dict.fromkeys(clauses))[:MAX_CLAUSES]
    rows = rows[:MAX_REQUIREMENTS]
    if not rows or not clauses:
        return []
    queries = [f"{r['skill']}: {r['requirement'][0]}"[:MAX_CHARS] for r in rows]
    vectors = model.encode(queries + clauses, normalize_embeddings=True,
                           show_progress_bar=False)
    candidates = []
    for i, row in enumerate(rows):
        scores = [sum(float(a)*float(b) for a, b in zip(vectors[i], v))
                  for v in vectors[len(rows):]]
        best = max(range(len(scores)), key=scores.__getitem__)
        similarity = max(-1.0, min(1.0, scores[best]))
        if similarity >= THRESHOLD:
            candidates.append({'skill': row['skill'], 'evidence': clauses[best],
                               'similarity': round(similarity, 3)})
    return sorted(candidates, key=lambda item: item['similarity'], reverse=True)


def analyze_semantic(cv, job):
    path = os.getenv('CAREERMATCH_EMBEDDING_MODEL', '').strip()
    if not path:
        raise SemanticUnavailable('Análise semântica não configurada no servidor.')
    return {'suggestions': suggestions(cv, job, load_model(path)),
            'threshold': THRESHOLD, 'method': 'local-embedding-cosine',
            'note': 'Similaridade experimental: não comprova competência e não altera a pontuação.'}

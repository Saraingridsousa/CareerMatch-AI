"""Reproducible regression evaluation on synthetic labelled examples."""
import json
from pathlib import Path
from engine import analyze

FIXTURE = Path(__file__).parent / 'evaluation' / 'matching_cases.json'


def evaluate():
    cases = json.loads(FIXTURE.read_text(encoding='utf-8'))
    correct = total = exact = 0
    failures = []
    for case in cases:
        result = analyze(case['cv'], case['job'])
        actual = {r['skill']: [r['status'], r['weight']] for r in result['rows']}
        expected = case['expected']
        skills = set(actual) | set(expected)
        total += len(skills)
        correct += sum(actual.get(s) == expected.get(s) for s in skills)
        if actual == expected and result['score'] == case['score']:
            exact += 1
        else:
            failures.append({'id': case['id'], 'expected': expected,
                             'actual': actual, 'expected_score': case['score'],
                             'actual_score': result['score']})
    return {'cases': len(cases), 'exact_cases': exact,
            'correct_skill_labels': correct, 'total_skill_labels': total,
            'failures': failures,
            'scope': 'Synthetic regression fixtures; not real-world accuracy.'}


if __name__ == '__main__':
    report = evaluate()
    print(json.dumps(report, ensure_ascii=False, indent=2))
    raise SystemExit(1 if report['failures'] else 0)

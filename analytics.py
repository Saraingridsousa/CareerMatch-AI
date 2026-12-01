"""Compare opportunities using the same candidate text and transparent weights."""
from engine import analyze

CATEGORIES = {
    'Dados e IA': {'SQL','Power BI','Excel','Pandas','Machine Learning','ETL',
                   'Análise de dados','Tableau','Spark','R','NLP','Power Query',
                   'Scikit-learn','TensorFlow','PyTorch','Estatística',
                   'Visualização de dados','Airflow','dbt','BigQuery'},
    'Desenvolvimento': {'Python','Git','React','TypeScript','JavaScript','FastAPI',
                        'Java','Node.js','Testes','REST API','HTML','CSS','Next.js',
                        'C#','C++','MongoDB'},
    'Automação e infraestrutura': {'Docker','Automação','AWS','Azure','ServiceNow',
                                   'Power Automate','VBA','Google Apps Script',
                                   'Linux','Kubernetes','CI/CD'},
    'Competências transversais': {'Comunicação','Inglês','Scrum','Figma','LGPD'},
}


def coverage(rows):
    total = sum(r['weight'] for r in rows)
    covered = sum(r['weight'] for r in rows if r['found'])
    return {'score': round(100 * covered / total) if total else None,
            'covered': covered, 'total': total, 'count': len(rows)}


def compare_opportunities(cv, jobs):
    opportunities = []
    for job in jobs:
        result = analyze(cv, job['description'])
        rows = result['rows']
        categories = []
        for name, skills in CATEGORIES.items():
            selected = [r for r in rows if r['skill'] in skills]
            categories.append({'name': name, **coverage(selected)})
        unclassified = [r for r in rows if not any(r['skill'] in s for s in CATEGORIES.values())]
        if unclassified:
            categories.append({'name': 'Outras competências', **coverage(unclassified)})
        opportunities.append({
            'title': job['title'], 'score': result['score'],
            'required': coverage([r for r in rows if r['weight'] == 2]),
            'optional': coverage([r for r in rows if r['weight'] == 1]),
            'categories': categories,
            'missing': [r['skill'] for r in rows if not r['found']],
            'statuses': {status: sum(r['status'] == status for r in rows)
                         for status in ('mentioned','negative','learning','review','missing')}
        })
    return {'opportunities': opportunities,
            'note': 'Compare cobertura de competências reconhecidas, não chances de contratação. Vagas podem ter escopos e quantidades de requisitos diferentes.'}

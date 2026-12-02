import re
import unicodedata

SKILLS = {'Python':['python'], 'SQL':['sql','postgresql','postgres','mysql'], 'Power BI':['power bi','powerbi'], 'Excel':['excel'], 'Pandas':['pandas'], 'Machine Learning':['machine learning','aprendizado de maquina'], 'Git':['git','github'], 'React':['react','reactjs'], 'TypeScript':['typescript'], 'JavaScript':['javascript'], 'Docker':['docker'], 'FastAPI':['fastapi'], 'ETL':['etl','elt'], 'Automação':['automacao','automation'], 'Análise de dados':['analise de dados','data analysis'], 'Comunicação':['comunicacao','communication'], 'Inglês':['ingles','english'], 'Tableau':['tableau'], 'AWS':['aws'], 'Azure':['azure'], 'Spark':['spark','pyspark'], 'R':['linguagem r','r programming'], 'NLP':['nlp','processamento de linguagem natural'], 'Java':['java'], 'Node.js':['node.js','nodejs'], 'Testes':['testes','testing'], 'ServiceNow':['servicenow']}


SKILLS.update({
    'Power Automate': ['power automate'], 'Power Query': ['power query'],
    'VBA': ['vba'], 'Google Apps Script': ['apps script'],
    'MongoDB': ['mongodb'],
    'Linux': ['linux', 'ubuntu'], 'REST API': ['rest api', 'api rest', 'restful'],
    'HTML': ['html', 'html5'], 'CSS': ['css', 'css3'],
    'Next.js': ['next.js', 'nextjs'], 'Scikit-learn': ['scikit-learn', 'sklearn'],
    'TensorFlow': ['tensorflow'], 'PyTorch': ['pytorch'],
    'Estatística': ['estatistica', 'statistics'], 'Visualização de dados': ['visualizacao de dados', 'data visualization'],
    'Airflow': ['airflow'], 'dbt': ['dbt'], 'BigQuery': ['bigquery'],
    'Kubernetes': ['kubernetes', 'k8s'], 'CI/CD': ['ci/cd', 'integracao continua'],
    'Scrum': ['scrum'], 'Figma': ['figma'], 'LGPD': ['lgpd'],
    'C#': ['c#', 'c sharp'], 'C++': ['c++', 'cpp'],
})

# Recognizable variants only: related activities are not proof of a specific tool.
SKILLS['Power BI'] += ['power-bi', 'microsoft power bi']
SKILLS['SQL'] += ['sql server', 'sqlite', 'mariadb']
SKILLS['Testes'] += ['teste unitario', 'testes unitarios', 'teste automatizado', 'testes automatizados', 'pytest', 'jest', 'junit', 'unit tests', 'automated testing']
SKILLS['Comunicação'] += ['comunicacao verbal', 'comunicacao escrita', 'comunicacao interpessoal', 'oral communication', 'written communication']
SKILLS['Automação'] += ['automatizacao', 'process automation']
SKILLS['Inglês'] += ['english language']
SKILLS.update({
    'DAX':['dax'],
    'GitHub Actions':['github actions'], 'Selenium':['selenium'],
    'Playwright':['playwright'], 'Dashboards':['dashboard','dashboards'],
    'Modelagem de dados':['modelagem de dados','data modeling','data modelling'],
    'Governança de dados':['governanca de dados','data governance'],
    'Qualidade de dados':['qualidade de dados','data quality'],
    'Power Apps':['power apps','powerapps'],
    'Inteligência artificial':['inteligencia artificial','artificial intelligence'],
    'IA generativa':['ia generativa','generative ai','genai'],
    'RAG':['rag','retrieval augmented generation'],
    'LLM':['llm','llms','large language models'],
})

OPTIONAL = r'\b(diferencia(?:l|is)|desejave(?:l|is)|nice to have|opciona(?:l|is)|preferred|desirable)\b'
REQUIRED = r'\b(requisitos?|obrigatorios?|necessarios?|required|must have|qualificacoes|responsabilidades|requirements)\b'
NEGATIVE = r'\b(nao (?:tenho|possuo|conheco|domino|sei|utilizei|usei|trabalhei|tive)|sem (?:experiencia|conhecimento|dominio|pratica|familiaridade)|no (?:experience|knowledge|familiarity)|never (?:used|worked)|not familiar|do not (?:have|know)|don.t (?:have|know))\b'
LEARNING = r'\b(estudando|aprendendo|pretendo aprender|interesse em aprender|em aprendizado|iniciando estudos|currently learning|learning|want to learn|beginning to learn)\b'


def normalize(text):
    return ''.join(c for c in unicodedata.normalize('NFKD', text.lower())
                   if not unicodedata.combining(c))


def contains(text, aliases):
    text = re.sub(r'\s+', ' ', text)
    return any(re.search(r'(?<!\w)' + re.escape(normalize(a)) + r'(?!\w)', text)
               for a in aliases)


def job_lines(job):
    """Carry requirement headings across bullet lists."""
    weight = 2
    # Split explicit inline headings, e.g. 'Requisitos: SQL. Diferenciais: Excel'.
    sections = re.sub(r'(?i)(?<!\w)(diferenciais?|desejáveis?|desejaveis?|requisitos?|requirements|nice to have|preferred)\s*:', r'\n\1:', job)
    for line in re.split(r'\n|;', sections):
        line = line.strip()
        if not line:
            continue
        value = normalize(line)
        optional = re.search(OPTIONAL, value)
        required = re.search(REQUIRED, value)
        # A heading or an explicitly labelled line changes the active section.
        if optional and (not required or optional.start() < required.start()):
            weight = 1
        elif required:
            weight = 2
        yield line, weight


def cv_clauses(cv):
    # Preserve decimal points and technology names such as Node.js.
    return [part.strip() for part in re.split(
        r'\n|;|(?<=[.!?])\s+|\s+(?:mas|porem|porém|contudo|but|however)\s+',
        cv, flags=re.IGNORECASE) if part.strip()]


def classify(clause, aliases):
    value = normalize(clause)
    if not contains(value, aliases):
        return None
    # Conservative: ambiguous clauses are not awarded positive coverage.
    if re.search(NEGATIVE, value):
        return 'negative'
    if re.search(LEARNING, value):
        return 'learning'
    return 'mentioned'


def analyze(cv, job):
    rows = []
    requirements = list(job_lines(job))
    clauses = cv_clauses(cv)
    for skill, aliases in SKILLS.items():
        req = [(line, weight) for line, weight in requirements
               if contains(normalize(line), aliases)]
        if not req:
            continue
        groups = {'mentioned': [], 'negative': [], 'learning': []}
        for clause in clauses:
            category = classify(clause, aliases)
            if category:
                groups[category].append(clause)
        positive = groups['mentioned']
        caution = groups['negative'] + groups['learning']
        # Contradictory evidence must be reviewed rather than scored.
        status = ('review' if positive and caution else 'mentioned' if positive else
                  'negative' if groups['negative'] else 'learning' if groups['learning'] else 'missing')
        rows.append(dict(skill=skill, weight=max(weight for _, weight in req),
                         found=status == 'mentioned', status=status,
                         evidence=positive, caution=caution,
                         requirement=[line for line, _ in req]))
    total = sum(r['weight'] for r in rows)
    covered = sum(r['weight'] for r in rows if r['found'])
    return {'score': round(100 * covered / total) if total else None,
            'rows': rows, 'method': 'contextual-lexical-v2',
            'coverage': {'covered_weight': covered, 'total_weight': total,
                         'required': sum(r['weight'] == 2 for r in rows),
                         'optional': sum(r['weight'] == 1 for r in rows)}}

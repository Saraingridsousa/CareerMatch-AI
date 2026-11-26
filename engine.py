import re
import unicodedata

SKILLS = {'Python':['python'], 'SQL':['sql','postgresql','mysql'], 'Power BI':['power bi','powerbi'], 'Excel':['excel'], 'Pandas':['pandas'], 'Machine Learning':['machine learning','aprendizado de maquina'], 'Git':['git','github'], 'React':['react','reactjs'], 'TypeScript':['typescript'], 'JavaScript':['javascript'], 'Docker':['docker'], 'FastAPI':['fastapi'], 'ETL':['etl','elt'], 'Automação':['automacao','automation'], 'Análise de dados':['analise de dados','data analysis'], 'Comunicação':['comunicacao','communication'], 'Inglês':['ingles','english'], 'Tableau':['tableau'], 'AWS':['aws'], 'Azure':['azure'], 'Spark':['spark','pyspark'], 'R':['linguagem r','r programming'], 'NLP':['nlp','processamento de linguagem natural'], 'Java':['java'], 'Node.js':['node.js','nodejs'], 'Testes':['testes','testing'], 'ServiceNow':['servicenow']}

def normalize(text):
    return ''.join(c for c in unicodedata.normalize('NFKD',text.lower()) if not unicodedata.combining(c))

def evidence(text, aliases):
    return [line.strip() for line in re.split(r'\n|;',text) if any(re.search(r'(?<!\w)'+re.escape(normalize(a))+r'(?!\w)',normalize(line)) for a in aliases)]

def analyze(cv, job):
    rows=[]
    for skill, aliases in SKILLS.items():
        req=evidence(job,aliases)
        if not req: continue
        optional=all(re.search(r'diferencial|desejavel|nice to have|opcional',normalize(line)) for line in req)
        found=evidence(cv,aliases)
        rows.append(dict(skill=skill,weight=1 if optional else 2,found=bool(found),evidence=found,requirement=req))
    total=sum(r['weight'] for r in rows)
    return {'score':round(100*sum(r['weight'] for r in rows if r['found'])/total) if total else None,'rows':rows}

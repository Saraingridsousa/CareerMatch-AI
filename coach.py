"""Four-week development plan based on recognised skills, not hiring predictions."""
import json
from engine import analyze
from ai_service import generate, AIUnavailable

PRACTICE = {
    'SQL': 'Crie uma base fictícia e resolva consultas com JOIN, agregações e filtros.',
    'Python': 'Escreva um script com funções, validação de entradas e testes básicos.',
    'Pandas': 'Limpe um CSV público e documente as transformações e agregações.',
    'Power BI': 'Monte um painel com dados públicos e documente medidas e indicadores.',
    'Excel': 'Crie uma planilha com fórmulas, validação e tabela dinâmica.',
    'React': 'Implemente uma interface responsiva com componentes e estados.',
    'Git': 'Versione um projeto com branches, commits e uma revisão de código.',
    'Docker': 'Conteinerize um projeto simples e documente como executá-lo.',
    'Automação': 'Mapeie uma rotina repetitiva e automatize uma etapa com dados fictícios.',
    'Power Automate': 'Modele um fluxo de teste com gatilho, condição e tratamento de falhas.',
}


def build_plan(cv, job, hours=5, use_ai=False):
    result = analyze(cv, job)
    gaps = sorted((r for r in result['rows'] if not r['found']),
                  key=lambda r: (-r['weight'], r['skill']))
    focus = gaps[:4]
    if not focus:
        focus = sorted(result['rows'], key=lambda r: (-r['weight'], r['skill']))[:4]
    skills = [{'skill': r['skill'], 'status': r['status'], 'weight': r['weight']} for r in focus]
    weeks = []
    for i in range(4):
        item = focus[i % len(focus)] if focus else None
        skill = item['skill'] if item else 'Exploração de requisitos'
        exercise = PRACTICE.get(skill, f'Crie um pequeno exercício demonstrável relacionado a {skill}.')
        if item and item['status'] == 'review':
            exercise = 'Revise as evidências contraditórias e registre somente fatos verificáveis. ' + exercise
        if not item:
            exercise = 'Identifique requisitos específicos da vaga e organize exemplos reais de experiências.'
        weeks.append({'week': i+1, 'focus': skill, 'hours': hours,
                      'tasks': ['Revise conceitos e fontes de estudo.', exercise,
                                'Documente o resultado, as dificuldades e o que aprendeu.'],
                      'deliverable': 'Registro de estudo e evidência prática revisável.'})
    plan = {'weeks': weeks, 'skills': skills, 'mode': 'local', 'ai_advice': None,
            'warning': None, 'note': 'Plano sugerido para aprendizado; não comprova domínio nem estima contratação.'}
    if use_ai:
        if not skills:
            plan['warning'] = 'Nenhuma competência reconhecida para enviar ao Gemini.'
            return plan
        try:
            # Only catalog names, known status, weights and time budget leave the server.
            plan['ai_advice'] = generate(
                'Em português, sugira atividades e entregáveis para um plano de 4 semanas. '
                'Não invente experiência, cursos específicos, links ou chances de contratação. '
                'Dados estruturados: ' + json.dumps({'skills': skills, 'hours_per_week': hours}, ensure_ascii=False))
            plan['mode'] = 'gemini'
        except AIUnavailable as exc:
            plan['warning'] = str(exc)
    return plan

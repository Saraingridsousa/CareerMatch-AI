"""Four-week development plan based on recognised skills, not hiring predictions."""
import json
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from typing import Annotated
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
    'Comunicação': 'Apresente um resultado fictício em três minutos: problema, ação, resultado e próximo passo.',
    'Testes': 'Implemente testes de sucesso, falha e limite com pytest ou outra ferramenta da sua stack.',
    'Inglês': 'Leia uma documentação técnica em inglês e grave uma explicação de dois minutos.',
    'Linux': 'Pratique navegação, permissões, pipes e busca de arquivos em um ambiente de teste.',
    'ETL': 'Construa um pipeline pequeno com extração, validação, transformação e carga de dados públicos.',
    'Estatística': 'Analise uma amostra fictícia com medidas de tendência central, dispersão e visualizações.',
    'Machine Learning': 'Compare um modelo simples com uma baseline, usando dados públicos e separação treino/teste.',
    'Visualização de dados': 'Escolha gráficos apropriados para três perguntas e explique as conclusões e limitações.',
    'Power Query': 'Importe dois arquivos CSV e documente a limpeza, tipos e combinação de tabelas.',
    'REST API': 'Consuma uma API pública, trate erros e documente requisições e respostas.',
    'CI/CD': 'Configure um workflow de teste e build em um repositório de exercícios.',
    'ServiceNow': 'Desenhe uma fila fictícia de chamados, categorias, SLA e regras de encaminhamento.',
}

DELIVERABLES = {
    'Power BI':'Dashboard com indicadores, filtros e medidas DAX documentadas.',
    'Comunicação':'Roteiro e apresentação de três minutos com feedback.',
    'Testes':'Suíte de testes com cenários e resultados registrados.',
    'Inglês':'Glossário técnico e gravação curta explicando um conceito.',
    'Linux':'Registro de comandos e resolução de um exercício de terminal.',
    'SQL':'Arquivo SQL com consultas e resultados esperados.',
    'Python':'Script executável, README e casos de teste.',
    'ETL':'Pipeline executável com validações e documentação.',
}

def practice_for(skill):
    return PRACTICE.get(skill, f'Crie um pequeno exercício demonstrável relacionado a {skill}.')


class AIWeek(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    week: int = Field(ge=1, le=4)
    tasks: list[Annotated[str, Field(min_length=1,max_length=500)]] = Field(min_length=3,max_length=3)
    deliverable: str = Field(min_length=1,max_length=500)


class AIPlan(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    weeks: list[AIWeek] = Field(min_length=4,max_length=4)


def integrate_ai(raw, weeks):
    # No markup rendering or provider-controlled IDs, focus, time or extra fields.
    parsed = AIPlan.model_validate_json(raw)
    by_week = {w.week:w for w in parsed.weeks}
    if set(by_week) != {1,2,3,4}:
        raise ValueError('Invalid weeks')
    result = []
    for week in weeks:
        ai = by_week[week['week']]
        tasks = [t.strip() for t in ai.tasks]
        deliverable = ai.deliverable.strip()
        if not all(tasks) or not deliverable or len(set(tasks)) != 3:
            raise ValueError('Invalid tasks')
        if any(any(mark in value for mark in ('**','###','```','\n','<','>')) for value in [*tasks,deliverable]):
            raise ValueError('Unexpected formatting')
        result.append({**week,'tasks':tasks,'deliverable':deliverable})
    return result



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
        exercise = practice_for(skill)
        if item and item['status'] == 'review':
            exercise = 'Revise as evidências contraditórias e registre somente fatos verificáveis. ' + exercise
        if not item:
            exercise = 'Identifique requisitos específicos da vaga e organize exemplos reais de experiências.'
        weeks.append({'week': i+1, 'focus': skill, 'hours': hours,
                      'tasks': ['Revise conceitos e fontes de estudo.', exercise,
                                'Documente o resultado, as dificuldades e o que aprendeu.'],
                      'deliverable': DELIVERABLES.get(skill, 'Registro de estudo e evidência prática revisável.')})
    plan = {'weeks': weeks, 'skills': skills, 'mode': 'local', 'ai_advice': None,
            'warning': None, 'note': 'Plano sugerido para aprendizado; não comprova domínio nem estima contratação.'}
    if use_ai:
        if not skills:
            plan['warning'] = 'Nenhuma competência reconhecida para enviar ao Gemini.'
            return plan
        try:
            # Only catalog names, known status, weights and time budget leave the server.
            raw = generate(
                'Em português, refine as atividades de cada semana, respeitando foco, ordem e horas. '
                'Não invente experiência, cursos específicos, links ou chances de contratação. '
                'Responda somente JSON: {"weeks":[{"week":1,"tasks":["atividade 1","atividade 2","atividade 3"],"deliverable":"entrega"}]}. '
                'Inclua exatamente quatro semanas e três tarefas distintas por semana. Cada texto deve ter até 500 caracteres, sem Markdown. '
                'Dados estruturados: ' + json.dumps({'skills': skills, 'weeks': [
                    {'week': w['week'], 'focus': w['focus'], 'hours': w['hours']} for w in weeks]}, ensure_ascii=False),
                json_output=True)
            plan['weeks'] = integrate_ai(raw, weeks)
            plan['mode'] = 'gemini'
        except AIUnavailable as exc:
            plan['warning'] = str(exc)
        except (ValidationError, ValueError, TypeError):
            plan['warning'] = 'A resposta da IA não passou na validação do cronograma.'
    return plan

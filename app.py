import streamlit as st
from engine import analyze
import os
import json
from io import BytesIO

st.set_page_config(page_title='CareerMatch AI',page_icon='✦',layout='wide')
st.markdown('''<style>.block-container{max-width:1120px;padding-top:3rem} [data-testid="stMetric"]{background:rgba(99,102,241,.08);padding:20px;border:1px solid rgba(99,102,241,.2);border-radius:16px} h1{letter-spacing:-2px}</style>''',unsafe_allow_html=True)
st.sidebar.title('✦ CareerMatch AI')
st.sidebar.caption('Seu próximo passo começa aqui.')
st.sidebar.info('Ferramenta para candidatos. Não há armazenamento permanente intencional de currículos. Evite dados pessoais desnecessários.')
st.title('Encontre o seu próximo passo.')
st.write('Compare seu currículo com uma oportunidade e descubra competências que você pode desenvolver.')
if 'cv' not in st.session_state: st.session_state.cv=''
if 'job' not in st.session_state: st.session_state.job=''
if st.button('Experimentar com dados fictícios'):
    st.session_state.cv='Desenvolvedora júnior. Projetos com Python, Pandas, Excel, Git e automação de processos.'
    st.session_state.job='Analista de Dados Jr.\nRequisitos: Python, SQL, Pandas, Excel.\nDiferencial: Power BI.'
    st.session_state.pop('result',None)
a,b=st.columns(2)
with a:
    st.subheader('01 / Seu perfil')
    f=st.file_uploader('Importar currículo PDF',type=['pdf'])
    if f and st.button('Extrair texto do PDF'):
        try:
            from pypdf import PdfReader
            if f.size>5_000_000: raise ValueError('Limite de 5 MB')
            reader=PdfReader(BytesIO(f.getvalue()))
            if len(reader.pages)>30: raise ValueError('Limite de 30 páginas')
            extracted='\n'.join(p.extract_text() or '' for p in reader.pages)
            if not extracted.strip(): st.warning('PDF sem texto extraível. Cole o texto manualmente.')
            else: st.session_state.cv=extracted[:30000]
        except Exception: st.error('Não foi possível ler o PDF. Cole o texto manualmente.')
    cv=st.text_area('Texto do currículo',key='cv',height=240,max_chars=30000)
with b:
    st.subheader('02 / A oportunidade')
    job=st.text_area('Descrição da vaga',key='job',height=310,max_chars=30000)
if st.button('Analisar compatibilidade',type='primary',use_container_width=True):
    if not cv.strip() or not job.strip(): st.warning('Preencha os dois campos.')
    else: st.session_state.result=(cv,job,analyze(cv,job))
if 'result' in st.session_state and st.session_state.result[:2]==(cv,job):
    r=st.session_state.result[2]; rows=r['rows']
    st.divider(); st.header('Seu diagnóstico')
    if r['score'] is None: st.warning('Nenhuma competência do catálogo foi identificada na vaga. Não é possível calcular o índice.')
    else:
        matched=[x for x in rows if x['found']]; missing=[x for x in rows if not x['found']]
        c,d,e=st.columns(3); c.metric('Cobertura textual',f"{r['score']}%"); d.metric('Competências mencionadas',len(matched)); e.metric('Sem cobertura confirmada',len(missing))
        st.progress(r['score']/100)
        st.caption('Índice de cobertura de competências reconhecidas: requisitos peso 2, diferenciais peso 1. Não mede proficiência, elegibilidade ou chance de contratação. Negações, aprendizado e contradições identificados pelas regras não recebem pontos; revise as evidências.')
        for x in rows:
            with st.expander(('✓ ' if x['found'] else '○ ')+x['skill']):
                st.write('Vaga: '+ ' | '.join(x['requirement'])); st.write('Currículo: '+(' | '.join(x['evidence']) or 'Sem menção positiva encontrada'))
                st.caption({'mentioned':'Menção identificada','negative':'Negação identificada','learning':'Em aprendizado','review':'Evidência contraditória','missing':'Sem menção'}[x['status']])
                if x['caution']: st.warning('Revisar: '+ ' | '.join(x['caution']))
        st.subheader('Próximos passos')
        for x in missing: st.write('• '+x['skill']+': revise se possui experiência comprovável; caso contrário, desenvolva um projeto prático.')
        st.download_button('Exportar diagnóstico JSON',json.dumps(r,ensure_ascii=False,indent=2),'diagnostico.json','application/json')
        st.subheader('Coach de carreira com IA')
        st.caption('Opcional. Envia somente nomes de competências e status, não o currículo completo, à API Gemini. A resposta é gerada por IA e deve ser revisada.')
        consent=st.checkbox('Autorizo o envio dessas informações ao Gemini')
        if st.button('Gerar plano de desenvolvimento',disabled=not consent):
            key=os.getenv('GEMINI_API_KEY'); model=os.getenv('GEMINI_MODEL')
            if not key or not model: st.info('Configure GEMINI_API_KEY e GEMINI_MODEL no servidor para ativar o coach.')
            else:
                try:
                    from google import genai
                    data=[{'competencia':x['skill'],'mencionada':x['found']} for x in rows]
                    response=genai.Client(api_key=key).models.generate_content(model=model,contents='Em português, gere um plano de estudos de 4 semanas para o candidato com base nestas competências. Não invente experiências nem estime chance de contratação. '+json.dumps(data,ensure_ascii=False))
                    st.write(response.text)
                except Exception: st.error('Serviço de IA indisponível. O diagnóstico local continua funcionando.')

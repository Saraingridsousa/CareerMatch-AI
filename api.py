from io import BytesIO
from pathlib import Path
from fastapi import FastAPI, File, UploadFile, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.exceptions import RequestValidationError
from security import SafetyMiddleware, provider_budget, public_demo
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from pypdf import PdfReader
from engine import analyze
from optimizer import review_resume, rewrite_excerpt
from ai_service import AIUnavailable
from analytics import compare_opportunities
from coach import build_plan
from interview import questions, feedback
from ai_service import configured
from semantic import analyze_semantic, SemanticUnavailable
import os, json, logging
from contextlib import asynccontextmanager
from starlette.concurrency import run_in_threadpool

def release_version():
    try:
        return json.loads((Path(__file__).parent/'frontend'/'package.json').read_text(encoding='utf-8'))['version']
    except (OSError, ValueError, KeyError):
        return 'unknown'


@asynccontextmanager
async def lifespan(application):
    if os.getenv('CAREERMATCH_DB_CHECK_ON_START','0') == '1':
        from accounts import verify_preprovisioned_database
        try:
            await run_in_threadpool(verify_preprovisioned_database)
            logging.getLogger('uvicorn.error').info('CareerMatch database startup check: OK')
        except Exception:
            logging.getLogger('uvicorn.error').warning('CareerMatch database startup check: FAILED')
    yield


app = FastAPI(title="CareerMatch AI", version=release_version(), lifespan=lifespan)
app.add_middleware(SafetyMiddleware)
from accounts import router as accounts_router, settings, current_account
from quotas import auth_required, reserve
app.include_router(accounts_router)
from library import router as library_router
app.include_router(library_router)


@app.exception_handler(RequestValidationError)
async def validation_error(request, exc):
    # Pydantic's default response can echo raw CVs and answers.
    return JSONResponse(status_code=422, content={"detail": "Dados inválidos. Confira os campos e limites."})


def pilot_ai_enabled():
    return public_demo() and os.getenv('CAREERMATCH_PILOT_AI','0') == '1'


def check_ai_budget(use_ai, request, feature='coach'):
    if not use_ai:
        return
    if public_demo():
        if not pilot_ai_enabled() or feature != 'coach':
            raise HTTPException(403, 'IA externa desativada para este recurso na demonstração pública.')
        config = settings()
        if not config or config['ACCOUNT_MODE'] != 'pilot':
            raise HTTPException(403, 'IA disponível apenas durante o piloto restrito.')
        if not current_account(request, config):
            raise HTTPException(401, 'Entre com uma conta autorizada para utilizar IA.')
        if not configured():
            raise HTTPException(503, 'Gemini ainda não configurado. Use o modo local.')
    if not configured():
        return
    # Local-only mode without configured auth retains the process-wide budget.
    if auth_required():
        config = settings()
        if not config:
            raise HTTPException(503, 'Autenticação necessária para IA não configurada.')
        if not current_account(request, config):
            raise HTTPException(401, 'Entre em sua conta para utilizar IA externa.')
    if not provider_budget.allow():
        raise HTTPException(429, "Limite temporário de IA atingido. Use o modo local.")
    if auth_required():
        reserve(request)



class AnalysisInput(BaseModel):
    cv: str = Field(min_length=1,max_length=30000)
    job: str = Field(min_length=1,max_length=30000)

class OpportunityInput(BaseModel):
    title: str = Field(min_length=1,max_length=100)
    description: str = Field(min_length=1,max_length=30000)


class ComparisonInput(BaseModel):
    cv: str = Field(min_length=1,max_length=30000)
    jobs: list[OpportunityInput] = Field(min_length=1,max_length=3)


@app.post("/api/compare")
def compare(data: ComparisonInput):
    if not data.cv.strip() or any(not j.title.strip() or not j.description.strip() for j in data.jobs):
        raise HTTPException(422, "Preencha o currículo, os títulos e as descrições.")
    return compare_opportunities(data.cv, [j.model_dump() for j in data.jobs])


class CoachInput(AnalysisInput):
    hours: int = Field(default=5, ge=1, le=20)
    use_ai: bool = False
    consent: bool = False


@app.get("/api/ai/status")
def ai_status(request: Request):
    config = settings()
    required = auth_required() or public_demo()
    account = current_account(request, config) if config else None
    allowed = not required or account is not None
    pilot = pilot_ai_enabled() and bool(config and config['ACCOUNT_MODE']=='pilot' and account)
    enabled = bool(configured() and allowed and (not public_demo() or pilot))
    features = {'coach':enabled,'interview':enabled and not public_demo(),'rewrite':enabled and not public_demo()}
    from quotas import remaining
    usage = remaining(config, account) if enabled and account else None
    return {'configured':enabled,'requires_account':required,'features':features,
            'pilot':bool(pilot),'usage':usage}


@app.post("/api/coach")
def coach(data: CoachInput, request: Request):
    if not data.cv.strip() or not data.job.strip():
        raise HTTPException(422, "Preencha os dois campos.")
    if data.use_ai and not data.consent:
        raise HTTPException(422, "Autorize o envio de competências ao Gemini.")
    check_ai_budget(data.use_ai, request)
    return build_plan(data.cv, data.job, data.hours, data.use_ai)


class InterviewFeedbackInput(BaseModel):
    kind: str = Field(max_length=20)
    skill: str | None = Field(default=None, max_length=100)
    answer: str = Field(min_length=1, max_length=4000)
    use_ai: bool = False
    consent: bool = False


@app.post("/api/interview")
def interview_questions(data: AnalysisInput):
    if not data.cv.strip() or not data.job.strip():
        raise HTTPException(422, "Preencha os dois campos.")
    return questions(data.cv, data.job)


@app.post("/api/interview/feedback")
def interview_feedback(data: InterviewFeedbackInput, request: Request):
    if not data.answer.strip():
        raise HTTPException(422, "Preencha sua resposta.")
    if data.use_ai and not data.consent:
        raise HTTPException(422, "Autorize o envio da resposta ao Gemini.")
    check_ai_budget(data.use_ai, request, 'interview')
    try:
        return feedback(data.kind, data.skill, data.answer, data.use_ai)
    except ValueError as exc:
        raise HTTPException(422, "Pergunta inválida.") from exc


@app.get("/api/config")
def app_config():
    return {"public_demo": public_demo()}


@app.get("/api/health")
def health(): return {"status":"ok"}


@app.get("/api/version")
def version():
    return {"version": app.version}

@app.post("/api/analyze")
def match(data: AnalysisInput):
    if not data.cv.strip() or not data.job.strip():
        raise HTTPException(422,"Preencha os dois campos.")
    return analyze(data.cv,data.job)

@app.post("/api/optimize")
def optimize(data: AnalysisInput):
    if not data.cv.strip() or not data.job.strip():
        raise HTTPException(422, "Preencha os dois campos.")
    return review_resume(data.cv, data.job)


class RewriteInput(BaseModel):
    excerpt: str = Field(min_length=1,max_length=1000)
    skill: str = Field(min_length=1,max_length=100)
    consent: bool = False


@app.post("/api/optimize/rewrite")
def rewrite(data: RewriteInput, request: Request):
    if not data.consent:
        raise HTTPException(422, 'Autorize o envio do trecho selecionado.')
    check_ai_budget(True, request, 'rewrite')
    try:
        return {'suggestion':rewrite_excerpt(data.excerpt,data.skill),
                'note':'Sugestão de IA. Confira cada fato e edite manualmente; nada foi alterado.'}
    except ValueError as exc:
        raise HTTPException(422,'Trecho ou competência inválidos.') from exc
    except AIUnavailable as exc:
        raise HTTPException(503,'IA indisponível. A revisão local continua disponível.') from exc


@app.post("/api/semantic")
def semantic_match(data: AnalysisInput):
    if not data.cv.strip() or not data.job.strip():
        raise HTTPException(422, "Preencha os dois campos.")
    try:
        return analyze_semantic(data.cv, data.job)
    except SemanticUnavailable as exc:
        raise HTTPException(503, str(exc)) from exc
    except Exception:
        raise HTTPException(503, "Não foi possível executar a análise semântica.")


@app.post("/api/pdf")
async def pdf(file: UploadFile = File(...)):
    try:
        raw=await file.read(5_000_001)
        if len(raw)>5_000_000: raise HTTPException(413,"Limite de 5 MB.")
        if not raw.startswith(b"%PDF-"): raise HTTPException(422,"PDF inválido.")
        reader=PdfReader(BytesIO(raw))
        if reader.is_encrypted: raise HTTPException(422,"PDF protegido por senha não suportado.")
        if len(reader.pages)>30: raise HTTPException(422,"Limite de 30 páginas.")
        text="\n".join(p.extract_text() or "" for p in reader.pages).strip()
        if not text: raise HTTPException(422,"PDF sem texto extraível. Cole o texto manualmente.")
        return {"text":text[:30000]}
    except HTTPException: raise
    except Exception: raise HTTPException(422,"Não foi possível extrair o texto.")
    finally: await file.close()

dist=Path(__file__).parent/"frontend"/"dist"
if dist.exists():
    app.mount("/assets",StaticFiles(directory=dist/"assets"),name="assets")
    @app.get("/")
    def home(): return FileResponse(dist/"index.html")

    @app.get("/favicon.svg", include_in_schema=False)
    def favicon(): return FileResponse(dist/"favicon.svg", media_type="image/svg+xml")

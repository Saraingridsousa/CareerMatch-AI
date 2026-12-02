"""Optional Google OpenID Connect accounts and revocable server-side sessions."""
import base64
import hashlib
import hmac
import json
from typing import Literal
from pydantic import BaseModel, Field
import os
import secrets
import time
from functools import lru_cache
from urllib.parse import urlencode, urlsplit

import httpx
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import RedirectResponse, JSONResponse
from google.auth.transport.requests import Request as GoogleRequest
from google.oauth2.id_token import verify_oauth2_token
from itsdangerous import URLSafeTimedSerializer
from sqlalchemy import create_engine, text, event
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError, SQLAlchemyError

router = APIRouter(prefix='/api/auth')
STATE_COOKIE = 'cm_oauth'
SESSION_COOKIE = 'cm_session'
SESSION_SECONDS = 7 * 86400


def settings():
    config = {key: os.getenv(key, '').strip() for key in (
        'GOOGLE_CLIENT_ID', 'GOOGLE_CLIENT_SECRET', 'CAREERMATCH_AUTH_SECRET',
        'CAREERMATCH_BASE_URL', 'CAREERMATCH_DATABASE_URL')}
    if not all(config.values()) or len(config['CAREERMATCH_AUTH_SECRET']) < 32:
        return None
    origin = urlsplit(config['CAREERMATCH_BASE_URL'])
    if origin.path not in ('', '/') or origin.query or origin.fragment or origin.username or origin.password:
        return None
    if origin.scheme != 'https' and not (origin.scheme == 'http' and origin.hostname in ('localhost','127.0.0.1')):
        return None
    if not origin.hostname:
        return None
    config['CAREERMATCH_BASE_URL'] = config['CAREERMATCH_BASE_URL'].rstrip('/')
    # Never enable hosted accounts with ephemeral SQLite or a plaintext database connection.
    if origin.scheme == 'https':
        try:
            db_url = make_url(config['CAREERMATCH_DATABASE_URL'])
            if db_url.drivername not in ('postgres','postgresql','postgresql+psycopg') or not db_url.host or db_url.query.get('sslmode') not in ('require','verify-ca','verify-full'):
                return None
        except (ArgumentError, ValueError):
            return None
    # Hosted accounts must be deliberately enabled. Local development remains opt-in via credentials.
    mode = os.getenv('CAREERMATCH_ACCOUNT_MODE', 'disabled' if origin.scheme == 'https' else 'open').strip().lower()
    allowed = frozenset(value.strip().casefold() for value in os.getenv('CAREERMATCH_PILOT_EMAILS','').split(',') if value.strip())
    if mode not in ('pilot','open') or (mode == 'pilot' and not allowed):
        return None
    config['ACCOUNT_MODE'] = mode
    config['PILOT_EMAILS'] = allowed
    return config


@lru_cache(maxsize=4)
def database(url, initialize=True):
    parsed = make_url(url)
    options = {'pool_pre_ping': True, 'hide_parameters': True}
    if parsed.get_backend_name() == 'postgresql':
        options.update(pool_size=3, max_overflow=2, pool_timeout=8, pool_recycle=300, connect_args={'connect_timeout':8})
    engine = create_engine(url, **options)
    if engine.dialect.name == 'sqlite':
        @event.listens_for(engine, 'connect')
        def enable_foreign_keys(connection, record):
            connection.execute('PRAGMA foreign_keys=ON')
    if not initialize:
        try:
            with engine.connect() as db:
                for table in ('cm_accounts','cm_sessions','cm_trackers','cm_library','cm_ai_usage'):
                    db.execute(text('SELECT 1 FROM '+table+' LIMIT 0'))
        except Exception:
            engine.dispose()
            raise
        return engine
    with engine.begin() as db:
        if engine.dialect.name == 'postgresql':
            # Serialize first-start schema initialization across workers.
            db.execute(text('SELECT pg_advisory_xact_lock(2184851907)'))
        db.execute(text('CREATE TABLE IF NOT EXISTS cm_accounts (id VARCHAR(64) PRIMARY KEY, google_sub VARCHAR(255) UNIQUE NOT NULL, email VARCHAR(320) NOT NULL, name VARCHAR(200) NOT NULL)'))
        db.execute(text('CREATE TABLE IF NOT EXISTS cm_sessions (token_hash VARCHAR(64) PRIMARY KEY, account_id VARCHAR(64) NOT NULL REFERENCES cm_accounts(id) ON DELETE CASCADE, expires BIGINT NOT NULL)'))
        db.execute(text('CREATE TABLE IF NOT EXISTS cm_trackers (account_id VARCHAR(64) PRIMARY KEY REFERENCES cm_accounts(id) ON DELETE CASCADE, revision INTEGER NOT NULL, payload TEXT NOT NULL)'))
        db.execute(text('CREATE TABLE IF NOT EXISTS cm_library (account_id VARCHAR(64) NOT NULL REFERENCES cm_accounts(id) ON DELETE CASCADE, id VARCHAR(64) NOT NULL, kind VARCHAR(20) NOT NULL, title VARCHAR(100) NOT NULL, created_at BIGINT NOT NULL, payload TEXT NOT NULL, PRIMARY KEY(account_id,id))'))
        db.execute(text('CREATE TABLE IF NOT EXISTS cm_ai_usage (bucket VARCHAR(100) NOT NULL, day BIGINT NOT NULL, used INTEGER NOT NULL, PRIMARY KEY(bucket,day))'))
        db.execute(text('CREATE INDEX IF NOT EXISTS cm_sessions_expiry_idx ON cm_sessions(expires)'))
        db.execute(text('CREATE INDEX IF NOT EXISTS cm_sessions_account_idx ON cm_sessions(account_id)'))
        db.execute(text('CREATE INDEX IF NOT EXISTS cm_library_account_kind_idx ON cm_library(account_id,kind)'))
    return engine


def db_for(config):
    url = config['CAREERMATCH_DATABASE_URL']
    if url.startswith('postgres://'):
        url = 'postgresql+psycopg://' + url[len('postgres://'):]
    elif url.startswith('postgresql://'):
        url = 'postgresql+psycopg://' + url[len('postgresql://'):]
    initialize = os.getenv('CAREERMATCH_DB_INITIALIZE','1').strip() != '0'
    return database(url, initialize)


def verify_preprovisioned_database():
    """Read-only startup probe. Never log the URI or database exceptions."""
    url = os.getenv('CAREERMATCH_DATABASE_URL', '').strip()
    if not url or os.getenv('CAREERMATCH_DB_INITIALIZE','1').strip() != '0':
        raise RuntimeError('Preprovisioned database required')
    engine = db_for({'CAREERMATCH_DATABASE_URL':url})
    with engine.connect() as db:
        db.execute(text('SELECT 1'))
        for table in ('cm_accounts','cm_sessions','cm_trackers','cm_library','cm_ai_usage'):
            db.execute(text('SELECT 1 FROM '+table+' LIMIT 0'))
        if engine.dialect.name == 'postgresql':
            if db.execute(text("SELECT pg_has_role(current_user,'neon_superuser','MEMBER')")).scalar_one() if db.execute(text("SELECT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='neon_superuser')")).scalar_one() else False:
                raise RuntimeError('Runtime role must not be administrative')


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def signer(config):
    return URLSafeTimedSerializer(config['CAREERMATCH_AUTH_SECRET'], salt='careermatch-oidc-v1')


def cookie_options(config):
    return {'httponly': True, 'secure': config['CAREERMATCH_BASE_URL'].startswith('https://'),
            'samesite': 'lax', 'path': '/'}


class PilotDenied(ValueError):
    pass


def redirect_home(config, error=False, reason='failed'):
    response = RedirectResponse(config['CAREERMATCH_BASE_URL'] + ('/?login='+reason if error else '/'), status_code=303)
    response.delete_cookie(STATE_COOKIE, **cookie_options(config))
    return response


def authenticate(config, claims, previous_token=''):
    sub = claims.get('sub')
    email = claims.get('email')
    if not isinstance(sub, str) or not sub or len(sub) > 255 or not isinstance(email, str) or not email or len(email)>320 or claims.get('email_verified') is not True:
        raise ValueError('Invalid identity')
    if config['ACCOUNT_MODE'] == 'pilot' and email.strip().casefold() not in config['PILOT_EMAILS']:
        raise PilotDenied('Identity not allowed in pilot')
    name = str(claims.get('name') or 'Usuário')[:200]
    token = secrets.token_urlsafe(48)
    now = int(time.time())
    with db_for(config).begin() as db:
        db.execute(text('INSERT INTO cm_accounts (id,google_sub,email,name) VALUES (:id,:sub,:email,:name) ON CONFLICT (google_sub) DO UPDATE SET email=excluded.email,name=excluded.name'),
                   {'id': secrets.token_hex(16), 'sub': sub, 'email': email, 'name': name})
        account = db.execute(text('SELECT id FROM cm_accounts WHERE google_sub=:sub'), {'sub':sub}).scalar_one()
        db.execute(text('DELETE FROM cm_sessions WHERE expires<=:now'), {'now':now})
        if previous_token and len(previous_token)<=200:
            db.execute(text('DELETE FROM cm_sessions WHERE token_hash=:token'), {'token':digest(previous_token)})
        db.execute(text('INSERT INTO cm_sessions (token_hash,account_id,expires) VALUES (:token,:account,:expires)'),
                   {'token':digest(token),'account':account,'expires':now+SESSION_SECONDS})
    return token


def current_account(request, config):
    token = request.cookies.get(SESSION_COOKIE, '')
    if not token or len(token)>200:
        return None
    with db_for(config).connect() as db:
        row = db.execute(text('SELECT a.id,a.email,a.name FROM cm_accounts a JOIN cm_sessions s ON a.id=s.account_id WHERE s.token_hash=:token AND s.expires>:now'),
                         {'token':digest(token),'now':int(time.time())}).mappings().first()
        if row and config['ACCOUNT_MODE'] == 'pilot' and row['email'].strip().casefold() not in config['PILOT_EMAILS']:
            return None
        return dict(row) if row else None


def pilot_feature_access(config, account):
    return bool(config and account and account['email'].strip().casefold() in config['PILOT_EMAILS'])


def account_guard(request, account):
    if request.headers.get('x-careermatch-account') != account['id']:
        raise HTTPException(409, 'Sua conta mudou. Atualize a página.')


def revoke(request, config):
    token = request.cookies.get(SESSION_COOKIE, '')
    if token and len(token)<=200:
        with db_for(config).begin() as db:
            db.execute(text('DELETE FROM cm_sessions WHERE token_hash=:token'), {'token':digest(token)})


def mutation_guard(request, config):
    # Custom header prevents ordinary cross-origin HTML form submissions.
    if request.headers.get('x-careermatch-action') != '1' or request.headers.get('origin') != config['CAREERMATCH_BASE_URL']:
        raise HTTPException(403, 'Origem inválida.')


@router.get('/me')
def me(request: Request):
    config = settings()
    try:
        account = current_account(request, config) if config else None
    except SQLAlchemyError:
        raise HTTPException(503, 'Conta temporariamente indisponível. Tente novamente.') from None
    return {'configured': bool(config), 'account': account, 'pilot': bool(config and config['ACCOUNT_MODE']=='pilot'), 'pilot_features':pilot_feature_access(config, account)}


@router.get('/google')
def start():
    config = settings()
    if not config:
        raise HTTPException(503, 'Login Google não configurado.')
    state, nonce, verifier = (secrets.token_urlsafe(32) for _ in range(3))
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip('=')
    params = {'client_id':config['GOOGLE_CLIENT_ID'],'redirect_uri':config['CAREERMATCH_BASE_URL']+'/api/auth/callback',
              'response_type':'code','scope':'openid email profile','state':state,'nonce':nonce,
              'code_challenge':challenge,'code_challenge_method':'S256','prompt':'select_account'}
    response = RedirectResponse('https://accounts.google.com/o/oauth2/v2/auth?' + urlencode(params), status_code=303)
    response.set_cookie(STATE_COOKIE, signer(config).dumps({'state':state,'nonce':nonce,'verifier':verifier}),
                        max_age=600, **cookie_options(config))
    return response


def exchange(config, code, verifier):
    response = httpx.post('https://oauth2.googleapis.com/token', data={
        'client_id':config['GOOGLE_CLIENT_ID'],'client_secret':config['GOOGLE_CLIENT_SECRET'],
        'code':code,'grant_type':'authorization_code','redirect_uri':config['CAREERMATCH_BASE_URL']+'/api/auth/callback',
        'code_verifier':verifier}, timeout=15)
    response.raise_for_status()
    # Google's certificate fetch also needs an explicit bounded timeout.
    transport = GoogleRequest()
    def bounded_request(*args, **kwargs):
        kwargs['timeout'] = 10
        return transport(*args, **kwargs)
    return verify_oauth2_token(response.json()['id_token'], bounded_request, config['GOOGLE_CLIENT_ID'])


@router.get('/callback')
def callback(request: Request, code: str = '', state: str = '', error: str = ''):
    config = settings()
    if not config:
        raise HTTPException(503, 'Login Google não configurado.')
    try:
        if len(code)>4096 or len(state)>128 or len(error)>256:
            raise ValueError('Invalid callback parameters')
        saved = signer(config).loads(request.cookies.get(STATE_COOKIE, ''), max_age=600)
        if error or not code or not state or not hmac.compare_digest(state, saved['state']):
            raise ValueError('Invalid state')
        claims = exchange(config, code, saved['verifier'])
        if not hmac.compare_digest(str(claims.get('nonce','')), saved['nonce']):
            raise ValueError('Invalid nonce')
        token = authenticate(config, claims, request.cookies.get(SESSION_COOKIE,''))
    except PilotDenied:
        return redirect_home(config, error=True, reason='restricted')
    except Exception:
        return redirect_home(config, error=True)
    response = redirect_home(config)
    response.set_cookie(SESSION_COOKIE, token, max_age=SESSION_SECONDS, **cookie_options(config))
    return response


@router.post('/logout')
def logout(request: Request):
    config = settings()
    if not config:
        raise HTTPException(503, 'Login indisponível.')
    mutation_guard(request, config)
    account = current_account(request, config)
    if account:
        account_guard(request, account)
    revoke(request, config)
    response = JSONResponse({'ok':True})
    response.delete_cookie(SESSION_COOKIE, **cookie_options(config))
    return response


@router.delete('/account')
def delete_account(request: Request):
    config = settings()
    if not config:
        raise HTTPException(503, 'Login indisponível.')
    mutation_guard(request, config)
    account = current_account(request, config)
    if not account:
        raise HTTPException(401, 'Entre na sua conta.')
    account_guard(request, account)
    with db_for(config).begin() as db:
        db.execute(text('DELETE FROM cm_sessions WHERE account_id=:id'), {'id':account['id']})
        db.execute(text('DELETE FROM cm_trackers WHERE account_id=:id'), {'id':account['id']})
        db.execute(text('DELETE FROM cm_library WHERE account_id=:id'), {'id':account['id']})
        db.execute(text('DELETE FROM cm_ai_usage WHERE bucket=:bucket'), {'bucket':'account:'+account['id']})
        db.execute(text('DELETE FROM cm_accounts WHERE id=:id'), {'id':account['id']})
    response = JSONResponse({'ok':True})
    response.delete_cookie(SESSION_COOKIE, **cookie_options(config))
    return response


class Vacancy(BaseModel):
    id: str = Field(min_length=1, max_length=100)
    title: str = Field(min_length=1, max_length=100)
    company: str = Field(max_length=100)
    stage: Literal['saved','applied','interview','offer','closed']
    favorite: bool
    createdAt: str = Field(max_length=40)
    updatedAt: str = Field(max_length=40)


class Snapshot(BaseModel):
    id: str = Field(min_length=1, max_length=100)
    title: str = Field(min_length=1, max_length=100)
    score: int | None = Field(ge=0, le=100)
    required: int = Field(ge=0, le=200)
    optional: int = Field(ge=0, le=200)
    matched: int = Field(ge=0, le=200)
    createdAt: str = Field(max_length=40)


class Tracker(BaseModel):
    vacancies: list[Vacancy] = Field(max_length=200)
    history: list[Snapshot] = Field(max_length=200)


class TrackerUpdate(BaseModel):
    revision: int = Field(ge=0, le=2_000_000_000)
    data: Tracker


def require_account(request):
    config = settings()
    if not config:
        raise HTTPException(503, 'Login indisponível.')
    account = current_account(request, config)
    if not account:
        raise HTTPException(401, 'Sua sessão expirou. Entre novamente.')
    account_guard(request, account)
    return config, account


@router.get('/tracker')
def read_tracker(request: Request):
    config, account = require_account(request)
    with db_for(config).connect() as db:
        row = db.execute(text('SELECT revision,payload FROM cm_trackers WHERE account_id=:id'), {'id':account['id']}).mappings().first()
    return {'revision':row['revision'],'data':json.loads(row['payload'])} if row else {'revision':0,'data':{'vacancies':[],'history':[]}}


@router.put('/tracker')
def update_tracker(request: Request, update: TrackerUpdate):
    config, account = require_account(request)
    mutation_guard(request, config)
    for items in (update.data.vacancies, update.data.history):
        if len({item.id for item in items}) != len(items):
            raise HTTPException(422, 'Identificadores duplicados.')
    with db_for(config).begin() as db:
        db.execute(text('INSERT INTO cm_trackers (account_id,revision,payload) VALUES (:id,0,:empty) ON CONFLICT (account_id) DO NOTHING'),
                   {'id':account['id'],'empty':'{"vacancies":[],"history":[]}'})
        result = db.execute(text('UPDATE cm_trackers SET revision=revision+1,payload=:payload WHERE account_id=:id AND revision=:revision'),
                            {'payload':update.data.model_dump_json(),'id':account['id'],'revision':update.revision})
        if result.rowcount != 1:
            raise HTTPException(409, 'Dados alterados em outra sessão. Recarregue e tente novamente.')
    return {'revision':update.revision+1,'data':update.data.model_dump()}


@router.get('/export')
def export_account(request: Request):
    """Export user-visible account data only, never authentication material."""
    from security import public_demo
    config, account = require_account(request)
    demo = public_demo()
    with db_for(config).connect() as db:
        tracker = db.execute(text('SELECT payload FROM cm_trackers WHERE account_id=:id'), {'id':account['id']}).scalar_one_or_none()
        query = 'SELECT id,title,created_at,payload FROM cm_library WHERE account_id=:id'
        if demo:
            query += " AND kind <> 'resume'"
        rows = db.execute(text(query+' ORDER BY created_at DESC,id DESC'), {'id':account['id']}).mappings()
        records = [{'id':r['id'],'title':r['title'],'createdAt':r['created_at'],'payload':json.loads(r['payload'])} for r in rows]
        usage = db.execute(text('SELECT day,used FROM cm_ai_usage WHERE bucket=:bucket ORDER BY day'),{'bucket':'account:'+account['id']}).mappings()
        attempts = [dict(r) for r in usage]
    return {'schemaVersion':1,'exportedAt':int(time.time()),'profile':account,
            'tracker':json.loads(tracker) if tracker else {'vacancies':[],'history':[]},
            'library':records,'aiUsage':attempts,'resumeTextExcluded':demo}

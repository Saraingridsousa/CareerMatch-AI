"""Optional Google OpenID Connect accounts and revocable server-side sessions."""
import base64
import hashlib
import hmac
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
from itsdangerous import URLSafeTimedSerializer, BadData
from sqlalchemy import create_engine, text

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
    return config


@lru_cache(maxsize=4)
def database(url):
    engine = create_engine(url, pool_pre_ping=True)
    with engine.begin() as db:
        db.execute(text('CREATE TABLE IF NOT EXISTS cm_accounts (id VARCHAR(64) PRIMARY KEY, google_sub VARCHAR(255) UNIQUE NOT NULL, email VARCHAR(320) NOT NULL, name VARCHAR(200) NOT NULL)'))
        db.execute(text('CREATE TABLE IF NOT EXISTS cm_sessions (token_hash VARCHAR(64) PRIMARY KEY, account_id VARCHAR(64) NOT NULL REFERENCES cm_accounts(id) ON DELETE CASCADE, expires BIGINT NOT NULL)'))
    return engine


def db_for(config):
    url = config['CAREERMATCH_DATABASE_URL']
    if url.startswith('postgres://'):
        url = 'postgresql+psycopg://' + url[len('postgres://'):]
    elif url.startswith('postgresql://'):
        url = 'postgresql+psycopg://' + url[len('postgresql://'):]
    return database(url)


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def signer(config):
    return URLSafeTimedSerializer(config['CAREERMATCH_AUTH_SECRET'], salt='careermatch-oidc-v1')


def cookie_options(config):
    return {'httponly': True, 'secure': config['CAREERMATCH_BASE_URL'].startswith('https://'),
            'samesite': 'lax', 'path': '/'}


def redirect_home(config, error=False):
    response = RedirectResponse(config['CAREERMATCH_BASE_URL'] + ('/?login=failed' if error else '/'), status_code=303)
    response.delete_cookie(STATE_COOKIE, **cookie_options(config))
    return response


def authenticate(config, claims):
    sub = claims.get('sub')
    email = claims.get('email')
    if not isinstance(sub, str) or not sub or len(sub) > 255 or not isinstance(email, str) or not email or len(email)>320 or claims.get('email_verified') is not True:
        raise ValueError('Invalid identity')
    name = str(claims.get('name') or 'Usuário')[:200]
    token = secrets.token_urlsafe(48)
    now = int(time.time())
    with db_for(config).begin() as db:
        db.execute(text('INSERT INTO cm_accounts (id,google_sub,email,name) VALUES (:id,:sub,:email,:name) ON CONFLICT (google_sub) DO UPDATE SET email=excluded.email,name=excluded.name'),
                   {'id': secrets.token_hex(16), 'sub': sub, 'email': email, 'name': name})
        account = db.execute(text('SELECT id FROM cm_accounts WHERE google_sub=:sub'), {'sub':sub}).scalar_one()
        db.execute(text('DELETE FROM cm_sessions WHERE expires<=:now'), {'now':now})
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
        return dict(row) if row else None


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
    return {'configured': bool(config), 'account': current_account(request, config) if config else None}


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
    return verify_oauth2_token(response.json()['id_token'], GoogleRequest(), config['GOOGLE_CLIENT_ID'])


@router.get('/callback')
def callback(request: Request, code: str = '', state: str = '', error: str = ''):
    config = settings()
    if not config:
        raise HTTPException(503, 'Login Google não configurado.')
    try:
        saved = signer(config).loads(request.cookies.get(STATE_COOKIE, ''), max_age=600)
        if error or not code or not state or not hmac.compare_digest(state, saved['state']):
            raise ValueError('Invalid state')
        claims = exchange(config, code, saved['verifier'])
        if not hmac.compare_digest(str(claims.get('nonce','')), saved['nonce']):
            raise ValueError('Invalid nonce')
        token = authenticate(config, claims)
        revoke(request, config)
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
    with db_for(config).begin() as db:
        db.execute(text('DELETE FROM cm_sessions WHERE account_id=:id'), {'id':account['id']})
        db.execute(text('DELETE FROM cm_accounts WHERE id=:id'), {'id':account['id']})
    response = JSONResponse({'ok':True})
    response.delete_cookie(SESSION_COOKIE, **cookie_options(config))
    return response

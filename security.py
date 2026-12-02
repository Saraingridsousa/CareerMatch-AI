"""Small defensive limits for the public-demo API."""
import asyncio
import os
import threading
import time
from collections import deque

from starlette.responses import JSONResponse

def public_demo():
    return os.getenv('CAREERMATCH_PUBLIC_DEMO', '').strip().lower() in ('1', 'true', 'yes')


def pilot_pdf_enabled():
    return public_demo() and os.getenv('CAREERMATCH_PILOT_PDF','0') == '1'


def authorize_pdf(scope):
    # Import lazily to avoid a module cycle. Check before reading any upload body.
    from accounts import settings, current_account, account_guard, mutation_guard
    from starlette.requests import Request
    from fastapi import HTTPException
    config = settings()
    if not pilot_pdf_enabled() or not config or config['ACCOUNT_MODE'] != 'pilot':
        raise HTTPException(403, 'Importação de PDF restrita ao piloto.')
    request = Request(scope)
    account = current_account(request, config)
    if not account:
        raise HTTPException(403, 'Entre com uma conta autorizada para importar PDF.')
    account_guard(request, account)
    mutation_guard(request, config)


MAX_BODY = 6_000_000
JSON_LIMIT = 1_000_000
BODY_DEADLINE = 25
DEMO_WORK_PATHS = frozenset(('/api/analyze','/api/compare','/api/optimize','/api/coach','/api/interview','/api/interview/feedback'))


class SafetyMiddleware:
    """Cap incoming bodies before parsing and prevent sensitive response caching."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http':
            return await self.app(scope, receive, send)
        path = scope.get('path', '')
        is_api = path.startswith('/api/')

        async def protected_send(message):
            if message['type'] == 'http.response.start':
                headers = list(message.get('headers', []))
                headers.extend([
                    (b'x-content-type-options', b'nosniff'),
                    (b'x-frame-options', b'DENY'),
                    (b'referrer-policy', b'no-referrer'),
                    (b'permissions-policy', b'camera=(), microphone=(), geolocation=()'),
                ])
                if is_api:
                    headers.append((b'cache-control', b'no-store'))
                if path == '/':
                    headers.append((b'content-security-policy',
                                    b"default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"))
                message = {**message, 'headers': headers}
            await send(message)

        if scope.get('method') == 'GET' and path in ('/api/auth/google','/api/auth/callback') and not auth_budget.allow():
            return await JSONResponse({'detail':'Muitas tentativas de login. Tente novamente em instantes.'},status_code=429,headers={'Retry-After':'60'})(scope,receive,protected_send)

        if public_demo() and path == '/api/semantic':
            return await JSONResponse({'detail': 'Recurso indisponível na demonstração pública. Use a versão local.'}, status_code=403)(scope, receive, protected_send)

        if public_demo() and path == '/api/pdf':
            from fastapi import HTTPException
            from starlette.concurrency import run_in_threadpool
            try:
                await run_in_threadpool(authorize_pdf, scope)
            except HTTPException as exc:
                return await JSONResponse({'detail':exc.detail},status_code=exc.status_code)(scope,receive,protected_send)
            except Exception:
                return await JSONResponse({'detail':'Importação temporariamente indisponível.'},status_code=503)(scope,receive,protected_send)

        if public_demo() and scope.get('method') == 'POST' and path in DEMO_WORK_PATHS and not demo_budget.allow():
            return await JSONResponse({'detail':'A demonstração atingiu o limite temporário de requisições. Tente novamente em instantes.'},status_code=429,headers={'Retry-After':'60'})(scope,receive,protected_send)

        if is_api and scope.get('method') in ('POST', 'PUT', 'PATCH'):
            limit = MAX_BODY if path == '/api/pdf' else JSON_LIMIT
            headers = dict(scope.get('headers', []))
            try:
                declared = int(headers.get(b'content-length', b'0'))
            except ValueError:
                return await JSONResponse({'detail': 'Requisição inválida.'}, status_code=400)(scope, receive, protected_send)
            if declared < 0 or declared > limit:
                return await JSONResponse({'detail': 'Requisição muito grande.'}, status_code=413)(scope, receive, protected_send)
            data = bytearray()
            deadline = time.monotonic() + BODY_DEADLINE
            while True:
                try:
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        raise asyncio.TimeoutError
                    message = await asyncio.wait_for(receive(), timeout=min(20,remaining))
                except asyncio.TimeoutError:
                    return await JSONResponse({'detail': 'Tempo de envio excedido.'}, status_code=408)(scope, receive, protected_send)
                if message['type'] == 'http.disconnect':
                    return
                data.extend(message.get('body', b''))
                if len(data) > limit:
                    return await JSONResponse({'detail': 'Requisição muito grande.'}, status_code=413)(scope, receive, protected_send)
                if not message.get('more_body', False):
                    break
            body = bytes(data)
            delivered = False

            async def replay():
                nonlocal delivered
                if not delivered:
                    delivered = True
                    return {'type': 'http.request', 'body': body, 'more_body': False}
                return await receive()

            return await self.app(scope, replay, protected_send)
        return await self.app(scope, receive, protected_send)


class ProviderBudget:
    """Process-wide request budget; deploy a shared limiter for multiple replicas."""

    def __init__(self, limit=6, window=60):
        self.limit = limit
        self.window = window
        self.requests = deque()
        self.lock = threading.Lock()

    def allow(self, now=None):
        now = time.monotonic() if now is None else now
        with self.lock:
            while self.requests and now - self.requests[0] >= self.window:
                self.requests.popleft()
            if len(self.requests) >= self.limit:
                return False
            self.requests.append(now)
            return True


provider_budget = ProviderBudget()
# Bounded process-wide budget for a small public demo, not an individual-user quota.
# Avoid untrusted forwarded IP headers and unbounded per-address maps.
demo_budget = ProviderBudget(limit=120, window=60)

# Process-wide bounded OAuth traffic; test/pilot only, not per-user rate limiting.
auth_budget = ProviderBudget(limit=60, window=60)

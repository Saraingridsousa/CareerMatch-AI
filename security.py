"""Small defensive limits for the public-demo API."""
import asyncio
import os
import threading
import time
from collections import deque

from starlette.responses import JSONResponse

def public_demo():
    return os.getenv('CAREERMATCH_PUBLIC_DEMO', '').strip().lower() in ('1', 'true', 'yes')


MAX_BODY = 6_000_000
JSON_LIMIT = 1_000_000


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

        if public_demo() and path in ('/api/pdf', '/api/semantic'):
            return await JSONResponse({'detail': 'Recurso indisponível na demonstração pública. Use a versão local.'}, status_code=403)(scope, receive, protected_send)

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
            while True:
                try:
                    message = await asyncio.wait_for(receive(), timeout=20)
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

"""Small manual smoke test against the public fictitious-data demo."""
import json
from urllib.request import Request, urlopen
from urllib.error import HTTPError

BASE = 'https://careermatch-ai-1osl.onrender.com'


def request(path, payload=None):
    body = None if payload is None else json.dumps(payload).encode()
    req = Request(BASE + path, data=body, headers={'Content-Type':'application/json'})
    try:
        with urlopen(req,timeout=120) as response:
            if not response.url.startswith(BASE+'/'):
                raise RuntimeError('Unexpected redirect')
            return response.status,response.read()
    except HTTPError as exc:
        return exc.code,exc.read()


def expect(path, status, payload=None):
    actual, body = request(path,payload)
    if actual != status:
        raise RuntimeError(f'{path}: expected {status}, got {actual}')
    print(f'{path}: {actual}',flush=True)
    return body


if __name__ == '__main__':
    assert b'<html' in expect('/',200).lower()
    assert json.loads(expect('/api/health',200))['status']=='ok'
    assert json.loads(expect('/api/config',200))['public_demo'] is True
    assert json.loads(expect('/api/ai/status',200))['configured'] is False
    data={'cv':'Desenvolvedora júnior. Projetos com Python, Pandas, Excel, Git e automação de processos.',
          'job':'Analista de Dados Jr.\nRequisitos: Python, SQL, Pandas, Excel.\nDiferencial: Power BI.'}
    assert json.loads(expect('/api/analyze',200,data))['score']==67
    expect('/api/semantic',403,data)
    expect('/api/pdf',403,{})
    expect('/api/coach',403,{**data,'use_ai':True,'consent':True})
    expect('/api/optimize/rewrite',403,{'excerpt':'Projeto fictício Python','skill':'Python','consent':True})
    print('Public demo smoke test passed.')

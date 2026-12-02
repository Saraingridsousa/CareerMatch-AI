"""Bounded subprocess for text-only extraction; no network calls or permanent file storage."""
import json
import re
import os
import sys
import subprocess
import threading
from pathlib import Path

_slot = threading.BoundedSemaphore(1)


def extract_pdf(raw):
    from fastapi import HTTPException
    if not _slot.acquire(blocking=False):
        raise HTTPException(429, 'Já existe um PDF em processamento. Tente novamente.')
    try:
        # Do not pass OAuth, database or provider credentials to the child.
        env = {k:os.environ[k] for k in ('SYSTEMROOT','WINDIR','LANG','LC_ALL') if k in os.environ}
        env['PYTHONIOENCODING'] = 'utf-8'
        proc = subprocess.run([sys.executable, str(Path(__file__).resolve()), '--worker'],
                              input=raw, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              timeout=10, env=env, check=False)
        if proc.returncode != 0:
            raise HTTPException(422, 'PDF muito complexo ou inválido. Cole o texto manualmente.')
        data = json.loads(proc.stdout)
        if 'error' in data:
            raise HTTPException(422, data['error'])
        return data['text'][:30000]
    except subprocess.TimeoutExpired:
        raise HTTPException(422,'Tempo de leitura do PDF excedido. Cole o texto manualmente.') from None
    except (OSError, ValueError, KeyError, TypeError):
        raise HTTPException(422,'Não foi possível extrair o texto.') from None
    finally:
        _slot.release()


def clean_page(text):
    """Conservative line-wrap cleanup; preserve headings, bullets and negation."""
    text = text.replace('\u00ad','').replace('\u00a0',' ')
    output = []
    for raw in text.splitlines():
        line = re.sub(r'[ \t]+',' ',raw).strip()
        if not line:
            if output and output[-1]:
                output.append('')
            continue
        previous = output[-1] if output else ''
        # Join prose only when the following line starts with a lowercase word.
        # Never join standalone uppercase headings, bullets, dates or negation.
        if (previous and len(previous.split()) >= 2 and not previous.isupper()
                and not previous.endswith(('.',':',';','!','?'))
                and not re.match(r'^[•●▪‣*–—-]|^\d', previous)
                and line[0].islower()
                and not re.match(r'(?i)^(não|nao|sem|estudando|aprendendo|never|no experience)\b',line)):
            output[-1] += ' ' + line
        else:
            output.append(line)
    return '\n'.join(output).strip()


def worker():
    if sys.platform.startswith('linux'):
        import resource
        resource.setrlimit(resource.RLIMIT_AS, (192*1024**2, 192*1024**2))
        resource.setrlimit(resource.RLIMIT_CPU, (6, 6))
    from io import BytesIO
    from pypdf import PdfReader
    try:
        raw = sys.stdin.buffer.read(5_000_001)
        if len(raw)>5_000_000 or not raw.startswith(b'%PDF-'):
            return {'error':'PDF inválido ou acima de 5 MB.'}
        reader = PdfReader(BytesIO(raw))
        if reader.is_encrypted:
            return {'error':'PDF protegido por senha não suportado.'}
        if len(reader.pages)>30:
            return {'error':'Limite de 30 páginas.'}
        chunks = []
        remaining = 30000
        for page in reader.pages:
            chunk = clean_page((page.extract_text() or '')[:remaining])[:remaining]
            chunks.append(chunk)
            remaining -= len(chunk)+1
            if remaining<=0:
                break
        text = '\n'.join(chunks).strip()[:30000]
        return {'text':text} if text else {'error':'PDF sem texto extraível. Cole o texto manualmente.'}
    except Exception:
        return {'error':'Não foi possível extrair o texto. Confira o PDF e tente novamente.'}


if __name__ == '__main__' and sys.argv[1:] == ['--worker']:
    print(json.dumps(worker(),ensure_ascii=True))

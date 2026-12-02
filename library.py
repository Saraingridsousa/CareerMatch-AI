"""Explicitly saved account records; never automatically save input text."""
import json
import secrets
import time
from typing import Annotated, Literal

from fastapi import APIRouter, Request, HTTPException
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import text
from accounts import require_account, mutation_guard, db_for
from engine import SKILLS
from security import public_demo

router = APIRouter(prefix='/api/auth/library')


class StrictModel(BaseModel):
    model_config = ConfigDict(extra='forbid')


class Resume(StrictModel):
    kind: Literal['resume']
    text: str = Field(min_length=1, max_length=30000)
    consent: Literal[True]


class SkillStatus(StrictModel):
    skill: str = Field(max_length=100)
    status: Literal['mentioned','negative','learning','review','missing']
    weight: Literal[1,2]

    @model_validator(mode='after')
    def catalog(self):
        if self.skill not in SKILLS:
            raise ValueError('Competência desconhecida')
        return self


class Analysis(StrictModel):
    kind: Literal['analysis']
    skills: list[SkillStatus] = Field(max_length=100)

    @model_validator(mode='after')
    def unique(self):
        if len({s.skill for s in self.skills}) != len(self.skills):
            raise ValueError('Competências duplicadas')
        return self


class Week(StrictModel):
    week: int = Field(ge=1, le=4)
    focus: str = Field(min_length=1, max_length=100)
    hours: int = Field(ge=1, le=20)
    tasks: list[Annotated[str, Field(max_length=500)]] = Field(min_length=1,max_length=5)
    deliverable: str = Field(max_length=500)


class Plan(StrictModel):
    kind: Literal['plan']
    weeks: list[Week] = Field(min_length=4,max_length=4)
    completed: list[str] = Field(max_length=20)

    @model_validator(mode='after')
    def progress(self):
        if {w.week for w in self.weeks} != {1,2,3,4}:
            raise ValueError('Semanas inválidas')
        valid = {f'{w.week}-{i}' for w in self.weeks for i in range(len(w.tasks))}
        if len(set(self.completed)) != len(self.completed) or not set(self.completed) <= valid:
            raise ValueError('Atividades inválidas')
        return self


class Interview(StrictModel):
    kind: Literal['interview']
    questions: int = Field(ge=1,le=6)
    answered: int = Field(ge=0,le=6)
    reviewed: int = Field(ge=0,le=6)

    @model_validator(mode='after')
    def counts(self):
        if not self.reviewed <= self.answered <= self.questions:
            raise ValueError('Contagens inválidas')
        return self


Payload = Annotated[Resume | Analysis | Plan | Interview, Field(discriminator='kind')]


class CreateRecord(StrictModel):
    title: str = Field(min_length=1,max_length=100)
    payload: Payload


class Progress(StrictModel):
    task: str = Field(min_length=3,max_length=8)
    checked: bool


def serialize(row):
    return {'id':row['id'],'title':row['title'],'createdAt':row['created_at'],
            'payload':json.loads(row['payload'])}


@router.get('')
def list_records(request: Request, include_resumes: bool = True):
    config, account = require_account(request)
    with db_for(config).connect() as db:
        query = 'SELECT id,title,created_at,payload FROM cm_library WHERE account_id=:id'
        if public_demo() or not include_resumes:
            query += " AND kind <> 'resume'"
        rows = db.execute(text(query+' ORDER BY created_at DESC,id DESC'), {'id':account['id']}).mappings()
        records = [serialize(row) for row in rows]
    # Never expose stored resume text from the public demo.
    return {'records':[r for r in records if not public_demo() or r['payload']['kind'] != 'resume']}


@router.post('',status_code=201)
def create_record(request: Request, record: CreateRecord):
    config, account = require_account(request)
    mutation_guard(request, config)
    if record.payload.kind == 'interview':
        raise HTTPException(410, 'Simulação de entrevistas descontinuada. Registros antigos continuam disponíveis para exportação ou exclusão.')
    if not record.title.strip():
        raise HTTPException(422,'Informe um título.')
    if record.payload.kind == 'resume' and public_demo():
        raise HTTPException(403,'Currículos não são armazenados no modo demonstração.')
    payload = record.payload.model_dump()
    if record.payload.kind == 'resume' and not payload['text'].strip():
        raise HTTPException(422,'Currículo vazio.')
    if record.payload.kind == 'analysis':
        total = sum(s.weight for s in record.payload.skills)
        payload['score'] = round(100*sum(s.weight for s in record.payload.skills if s.status == 'mentioned')/total) if total else None
    rid = secrets.token_hex(16)
    now = int(time.time())
    with db_for(config).begin() as db:
        # Serialize record creation per account on PostgreSQL; SQLite obtains a write lock.
        db.execute(text('UPDATE cm_accounts SET id=id WHERE id=:id'), {'id':account['id']})
        count = db.execute(text('SELECT COUNT(*) FROM cm_library WHERE account_id=:id AND kind=:kind'),
                           {'id':account['id'],'kind':record.payload.kind}).scalar_one()
        limit = 10 if record.payload.kind == 'resume' else 30
        if count >= limit:
            raise HTTPException(409,f'Limite de {limit} registros deste tipo.')
        db.execute(text('INSERT INTO cm_library (account_id,id,kind,title,created_at,payload) VALUES (:account,:id,:kind,:title,:now,:payload)'),
                   {'account':account['id'],'id':rid,'kind':record.payload.kind,'title':record.title.strip(),'now':now,'payload':json.dumps(payload,ensure_ascii=False)})
    return {'id':rid,'title':record.title.strip(),'createdAt':now,'payload':payload}


@router.patch('/{record_id}/progress')
def update_progress(request: Request, record_id: str, progress: Progress):
    config, account = require_account(request)
    mutation_guard(request, config)
    with db_for(config).begin() as db:
        db.execute(text('UPDATE cm_accounts SET id=id WHERE id=:id'), {'id':account['id']})
        row = db.execute(text("SELECT id,title,created_at,payload FROM cm_library WHERE account_id=:account AND id=:id AND kind='plan'"), {'account':account['id'],'id':record_id}).mappings().first()
        if not row:
            raise HTTPException(404,'Plano não encontrado.')
        record = serialize(row)
        try:
            original = Plan.model_validate(record['payload'])
            valid = {f'{w.week}-{i}' for w in original.weeks for i in range(len(w.tasks))}
            if progress.task not in valid:
                raise ValueError('Atividade inválida')
            completed = set(original.completed)
            if progress.checked:
                completed.add(progress.task)
            else:
                completed.discard(progress.task)
            plan = Plan.model_validate({**record['payload'],'completed':sorted(completed)})
        except ValueError as exc:
            raise HTTPException(422,'Progresso inválido.') from exc
        record['payload'] = plan.model_dump()
        db.execute(text('UPDATE cm_library SET payload=:payload WHERE account_id=:account AND id=:id'), {'payload':plan.model_dump_json(),'account':account['id'],'id':record_id})
    return record


@router.delete('/{record_id}')
def delete_record(request: Request, record_id: str):
    config, account = require_account(request)
    mutation_guard(request, config)
    with db_for(config).begin() as db:
        result = db.execute(text('DELETE FROM cm_library WHERE account_id=:account AND id=:id'), {'account':account['id'],'id':record_id})
        if not result.rowcount:
            raise HTTPException(404,'Registro não encontrado.')
    return {'ok':True}

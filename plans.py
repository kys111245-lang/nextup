"""Session-scoped contest preparation plans and overlap checks."""
import json
from datetime import date, time
from typing import Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, model_validator

from sources import now


class PlanInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra='forbid')

    contest_id: str = Field(min_length=1, max_length=64)
    title: str = Field(min_length=1, max_length=120)
    date: date
    start: time
    end: time
    owner: str = Field('', max_length=80)
    notes: str = Field('', max_length=2000)
    status: Literal['todo', 'doing', 'done'] = 'todo'

    @model_validator(mode='after')
    def validate_interval(self):
        for clock in (self.start, self.end):
            if clock.tzinfo is not None or clock.second or clock.microsecond:
                raise ValueError('시간은 한국 시간으로 분 단위까지 입력해 주세요.')
        if self.end <= self.start:
            raise ValueError('종료 시각은 시작 시각보다 늦어야 합니다.')
        return self


class Plan(PlanInput):
    id: UUID
    contest_title: str
    created_at: str
    updated_at: str


class PlanSaved(BaseModel):
    plan: Plan
    overlaps: list[Plan]


class PlanStore:
    def __init__(self, agent_store):
        self.store = agent_store

    def list(self, session_id):
        with self.store.db() as db:
            rows = db.execute(
                'SELECT body FROM preparation_plans WHERE session_id=? ORDER BY day, start, id',
                (session_id,),
            )
            return [Plan.model_validate_json(row['body']) for row in rows]

    def get(self, session_id, plan_id):
        with self.store.db() as db:
            row = db.execute('SELECT body FROM preparation_plans WHERE session_id=? AND id=?',
                             (session_id, plan_id)).fetchone()
            return Plan.model_validate_json(row['body']) if row else None

    def save(self, session_id, payload, contest_title, plan_id=None):
        with self.store.db() as db:
            db.execute('BEGIN IMMEDIATE')
            previous = None
            if plan_id:
                existing = db.execute('SELECT body FROM preparation_plans WHERE session_id=? AND id=?',
                                      (session_id, plan_id)).fetchone()
                if not existing:
                    return None
                previous = json.loads(existing['body'])
            timestamp = now().isoformat()
            plan = Plan(**payload.model_dump(), id=plan_id or uuid4(), contest_title=contest_title,
                        created_at=previous['created_at'] if previous else timestamp,
                        updated_at=timestamp)
            identifier = str(plan.id)
            day = plan.date.isoformat()
            start, end = plan.start.isoformat(), plan.end.isoformat()
            rows = db.execute(
                '''SELECT body FROM preparation_plans
                   WHERE session_id=? AND day=? AND id<>? AND start<? AND end>?
                   ORDER BY start, id''',
                (session_id, day, identifier, end, start),
            ).fetchall()
            db.execute(
                '''INSERT INTO preparation_plans(session_id,id,day,start,end,body) VALUES(?,?,?,?,?,?)
                   ON CONFLICT(session_id,id) DO UPDATE SET
                   day=excluded.day,start=excluded.start,end=excluded.end,body=excluded.body''',
                (session_id, identifier, day, start, end, plan.model_dump_json()),
            )
            return PlanSaved(plan=plan, overlaps=[Plan.model_validate_json(row['body']) for row in rows])

    def delete(self, session_id, plan_id):
        with self.store.db() as db:
            return db.execute('DELETE FROM preparation_plans WHERE session_id=? AND id=?',
                              (session_id, plan_id)).rowcount > 0

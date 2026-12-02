"""Persistent UTC-day request quotas for authenticated external AI calls."""
import os
import time
from fastapi import HTTPException
from sqlalchemy import text
from accounts import settings, require_account, mutation_guard, db_for


def auth_required():
    return settings() is not None or os.getenv('CAREERMATCH_REQUIRE_AI_ACCOUNT','').lower() in ('1','true','yes')


def limit(name, default, maximum):
    try:
        return max(1,min(maximum,int(os.getenv(name,str(default)))))
    except ValueError:
        return default


def remaining(config, account):
    day = int(time.time()) // 86400
    caps = {'global':limit('CAREERMATCH_AI_GLOBAL_DAILY',100,10000),
            'account:'+account['id']:limit('CAREERMATCH_AI_ACCOUNT_DAILY',10,1000)}
    with db_for(config).connect() as db:
        used = dict(db.execute(text('SELECT bucket,used FROM cm_ai_usage WHERE day=:day AND bucket IN (:global,:account)'),
            {'day':day,'global':'global','account':'account:'+account['id']}).all())
    return {'remaining':min(max(0,cap-used.get(bucket,0)) for bucket,cap in caps.items()),
            'account_limit':caps['account:'+account['id']],'reset_at':(day+1)*86400}


def reserve(request):
    """Count attempts, including provider failures, and enforce both limits atomically."""
    config, account = require_account(request)
    mutation_guard(request, config)
    day = int(time.time()) // 86400
    buckets = [('global',limit('CAREERMATCH_AI_GLOBAL_DAILY',100,10000)),
               ('account:'+account['id'],limit('CAREERMATCH_AI_ACCOUNT_DAILY',10,1000))]
    with db_for(config).begin() as db:
        db.execute(text('DELETE FROM cm_ai_usage WHERE day < :old'),{'old':day-1})
        for bucket, cap in buckets:
            result = db.execute(text(
                'INSERT INTO cm_ai_usage (bucket,day,used) VALUES (:bucket,:day,1) '
                'ON CONFLICT (bucket,day) DO UPDATE SET used=cm_ai_usage.used+1 '
                'WHERE cm_ai_usage.used < :cap'
            ),{'bucket':bucket,'day':day,'cap':cap})
            if not result.rowcount:
                raise HTTPException(429,'Limite diário de IA atingido. Use o modo local ou tente após a virada do dia UTC.')

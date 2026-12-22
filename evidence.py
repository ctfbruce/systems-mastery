"""Append-only assessment index. Old rows remain the authority on answers."""
import json
from datetime import date, timedelta
import pathways
from catalogue import REGISTRY, DISPLAY, freeze

MIGRATIONS = [
    (
        'CREATE TABLE definitions(hash TEXT PRIMARY KEY, exercise TEXT, version INT, body TEXT)',
        '''CREATE TABLE observations(attempt INTEGER PRIMARY KEY, definition TEXT,
           run TEXT, first_try INT, fresh INT, verified INT, counted INT, legacy INT)''',
        '''CREATE TABLE facets(attempt INT, skill TEXT, dimension TEXT,
           PRIMARY KEY(attempt,skill,dimension))''',
        'CREATE INDEX by_facet ON facets(skill, dimension, attempt)',
        'CREATE INDEX by_run ON observations(run,attempt)',
        '''CREATE TABLE drafts(id INTEGER PRIMARY KEY, exercise TEXT, definition TEXT,
           born TEXT, kind TEXT, source TEXT, revision INT DEFAULT 0, hints INT DEFAULT 0,
           revealed INT DEFAULT 0, closed INT DEFAULT 0, blind INT, timer INT, outcome TEXT)''',
        'CREATE TABLE preferences(key TEXT PRIMARY KEY, value TEXT)',
        '''CREATE TABLE reading(topic TEXT PRIMARY KEY, section TEXT, notes TEXT,
           marks TEXT, revision INT, updated TEXT)''',
        'CREATE TABLE summaries(period TEXT PRIMARY KEY, body TEXT)',
        'CREATE TABLE interviews(id INTEGER PRIMARY KEY, rev INT, state TEXT, body TEXT)',
        'CREATE TABLE memory(card TEXT PRIMARY KEY, stability REAL, difficulty REAL, last TEXT)',
    ),
    (
        '''CREATE TABLE activity(id INTEGER PRIMARY KEY, day TEXT, kind TEXT,
           ref TEXT, seconds INT)''',
        'CREATE INDEX activity_day ON activity(day)',
        'CREATE INDEX by_date ON attempts(at)',
    ),
    ('CREATE TABLE reflections(day TEXT PRIMARY KEY, body TEXT, revision INT)',),
    pathways.MIGRATION,
    ('''CREATE TABLE round_changes(draft INTEGER PRIMARY KEY, at TEXT NOT NULL,
           baseline TEXT NOT NULL, early INTEGER NOT NULL)''',),
]


def remember(db,t):
    key,body=freeze(t)
    db.execute('INSERT OR IGNORE INTO definitions VALUES(?,?,?,?)',(key,t['id'],t['version'],body))
    return key


def definition(db,key):
    return json.loads(db.execute('SELECT body FROM definitions WHERE hash=?',(key,)).fetchone()[0])


def transfer_dates(db,catalogue):
    """Reserve a changed problem until a week after a successful original.

    Freeze eligibility at first opening. An early peek, including opening a
    copy without saving, makes this practice rather than a cold assessment.
    """
    changed={k:t['transferFrom'] for k,t in catalogue.items() if t.get('transferFrom')}
    seen={k for k, in db.execute('SELECT exercise FROM drafts UNION SELECT exercise FROM attempts')}
    if not changed.keys()-seen:
        return {}
    # A panel may have already shown this programming question.
    for body, in db.execute('SELECT body FROM interviews'):
        seen.update(q.get('code') for q in json.loads(body).get('questions',[]))
    sources=set(changed.values())
    passed={}
    for k,version,day in db.execute("""
        SELECT a.exercise,a.version,substr(a.at,1,10) FROM attempts a
        JOIN observations o ON a.id=o.attempt
        WHERE o.counted AND a.ok ORDER BY a.id"""):
        if k in sources and catalogue[k]['version']==version:
            passed.setdefault(k,date.fromisoformat(day)+timedelta(days=7))
    return {k:passed[source] for k,source in changed.items() if k not in seen and source in passed}


def index(db,row,t,run=None,verified=True,legacy=False):
    k=row['exercise']
    num=row['id']
    run=run or (f'card:{num}' if row['mode']=='review' else f"week:{k}:{row['version']}")
    prior=db.execute('''SELECT count(*),max(a.ok AND a.mode IN ('submit','practice','review')),min(a.ok)
        FROM observations o JOIN attempts a ON o.attempt=a.id WHERE o.run=?''',(run,)).fetchone()
    fresh=not db.execute('''SELECT 1 FROM attempts a JOIN observations o ON a.id=o.attempt
         WHERE a.exercise=? AND a.id<? AND o.run!=? LIMIT 1''',(k,num,run)).fetchone()
    # A passing check alone is never a completed solution. Keep failed checks
    # for diagnosis. Stop awarding evidence after the first pass in a run.
    counted=verified and not prior[1] and (row['mode'] not in ('check','trial') or not row['ok'])
    frozen=remember(db,t) if t and not legacy else None
    db.execute('INSERT INTO observations VALUES(?,?,?,?,?,?,?,?)',
               (num,frozen,run,int(prior[2]!=0),int(fresh),int(verified),int(counted),int(legacy)))
    if (counted and t and t.get('transferFrom') and fresh and run.startswith('draft:')
            and row['ok'] and not row['assisted'] and row['mode']=='practice'):
        # No credit for a successful check alone, or for waiting a week
        # between looking at the problem and submitting an old draft.
        draft=db.execute("""SELECT id FROM drafts WHERE id=? AND kind='delayed' AND blind
            AND NOT EXISTS(SELECT 1 FROM drafts WHERE exercise=? AND id!=?)""",
            (run[6:],k,run[6:])).fetchone()
        if draft:
            db.execute('INSERT OR IGNORE INTO facets VALUES(?,?,?)',(num,REGISTRY[t['skill']]['id'],'transfer'))
    if t:
        db.executemany('INSERT INTO facets VALUES(?,?,?)',(
            (num,REGISTRY[s]['id'],d) for s,dims in t['evidence'].items() for d in dims))


def migrate(db,catalogue):
    db.execute('BEGIN IMMEDIATE')
    db.execute('CREATE TABLE IF NOT EXISTS platform_version(version INT PRIMARY KEY)')
    version=db.execute('SELECT coalesce(max(version),0) FROM platform_version').fetchone()[0]
    if version>len(MIGRATIONS):
        raise ValueError('This profile requires a newer Systems Mastery.')
    for n,statements in enumerate(MIGRATIONS[version:],version+1):
        for sql in statements:
            db.execute(sql)
        db.execute('INSERT INTO platform_version VALUES(?)',(n,))
    # An old CLI can still add rows while an upgrade is being rolled out.
    for r in db.execute('''SELECT a.id,a.exercise,a.version,a.ok,a.mode FROM attempts a
                         LEFT JOIN observations o ON a.id=o.attempt
                         WHERE o.attempt IS NULL ORDER BY a.id'''):
        t=catalogue.get(r['exercise'])
        index(db,r,t,verified=bool(t and t['version']==r['version']),legacy=True)


def events(db):
    rows={}
    for r in db.execute('''SELECT a.id,a.at,a.exercise,a.version,a.ok,a.mode,a.assisted,a.seconds,
          o.run,o.first_try,o.fresh,o.verified,o.counted,o.legacy,f.skill,f.dimension,d.kind AS draft_kind
          FROM attempts a JOIN observations o ON a.id=o.attempt
          LEFT JOIN drafts d ON d.id=CASE WHEN o.run LIKE 'draft:%' THEN cast(substr(o.run,7) AS integer) END
          LEFT JOIN facets f ON f.attempt=a.id ORDER BY a.id'''):
        if r['id'] not in rows:
            item=dict(r)
            item.pop('skill')
            item.pop('dimension')
            item['facets']=[]
            item['guided']=r['exercise'].startswith(('bench-c','step-k')) or r['draft_kind']=='step'
            if item['guided']:
                item['assisted']=1
            item['day']=r['at'][:10]
            rows[r['id']]=item
        if r['dimension']=='transfer' and r['draft_kind']!='delayed':
            continue  # Legacy transfer had no delay or first-open requirement.
        if r['skill'] in DISPLAY:
            item['facets'].append((DISPLAY[r['skill']],r['dimension']))
    return list(rows.values())


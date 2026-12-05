import argparse, json, os, sqlite3, time
from pathlib import Path

p = Path(__file__).resolve().parent
manifest = json.loads((p / 'selection_manifest.json').read_text(encoding='utf-8'))
dest = p.parent / 'most important schemes.json'

def refresh(parent_pid):
    db = sqlite3.connect(p / '_parallel_jobs.db', timeout=10)
    rows = db.execute('select scheme_id,status,attempts,latency,result_status,last_error from jobs order by scheme_id').fetchall()
    db.close()
    jobs = {r[0]: {'status':r[1], 'attempts':r[2], 'latency_s':round(r[3],1) if r[3] else None,
                   'result_status':r[4], 'error':r[5]} for r in rows}
    extractions = []
    for item in manifest['selected_schemes']:
        sid = int(item['scheme_id'])
        f = p / f'{sid}.json'
        if f.exists():
            try:
                extractions.append(json.loads(f.read_text(encoding='utf-8')))
            except Exception as e:
                extractions.append({'scheme_id':sid,'scheme_name':item['scheme_name'],'status':'unreadable_output','error':str(e)})
    running = True
    if parent_pid:
        try: os.kill(parent_pid, 0)
        except OSError: running = False
    payload = {
        'overall_status':'running' if running else 'complete',
        'provider':'deepseek', 'model':'pipeline configured model',
        'catalogue_count':manifest['catalogue_scheme_count'],
        'requested_count':manifest['requested_count'],
        'selected_unique_scheme_count':manifest['selected_unique_scheme_count'],
        'status_counts':{key:sum(1 for v in jobs.values() if v['status']==key) for key in sorted({v['status'] for v in jobs.values()})},
        'selection_manifest':'most_important_schemes_run_20261204/selection_manifest.json',
        'run_artifact_dir':'most_important_schemes_run_20261204',
        'requested_items':manifest['requested_items'],
        'selected_schemes':[dict(x, job=jobs.get(int(x['scheme_id']))) for x in manifest['selected_schemes']],
        'extractions':extractions
    }
    tmp = dest.with_suffix('.json.tmp')
    tmp.write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding='utf-8')
    tmp.replace(dest)

ap=argparse.ArgumentParser(); ap.add_argument('--pid',type=int,default=0); a=ap.parse_args()
while True:
    refresh(a.pid)
    if not a.pid:
        break
    try: os.kill(a.pid,0)
    except OSError: break
    time.sleep(15)
refresh(a.pid)

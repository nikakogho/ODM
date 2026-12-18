"""Reserve one scheduled attempt before starting. The plan is the durable record."""
from datetime import datetime, timezone
import json
from pathlib import Path


def claim(path):
    lock = path.with_suffix('.lock')
    try:
        lock.mkdir()
    except FileExistsError:
        raise SystemExit('Stop. Another claim is in progress.')
    try:
        plan = json.loads(path.read_bytes())
        attempts = plan['attempts']
        tasks = plan['milestones']
        if plan['limit'] != 3 or len(attempts) >= 3:
            raise SystemExit('Stop. Attempt limit reached or changed.')
        if any(t['state'] not in ('done', 'open') for t in tasks):
            raise SystemExit('Stop. Work is blocked or already claimed.')
        task = next((t for t in tasks if t['state'] == 'open'), None)
        if not task or any(a['task'] == task['task'] for a in attempts):
            raise SystemExit('Stop. No fresh milestone.')
        task['state'] = 'claimed'
        attempts.append(dict(task=task['task'], started=datetime.now(timezone.utc).isoformat()))
        tmp = path.with_suffix('.new')
        tmp.write_text(json.dumps(plan, indent=2)+'\n', encoding='utf-8', newline='\n')
        tmp.replace(path)
        return task
    finally:
        lock.rmdir()


if __name__ == '__main__':
    print(json.dumps(claim(Path(__file__).with_name('plan.json')), indent=2))

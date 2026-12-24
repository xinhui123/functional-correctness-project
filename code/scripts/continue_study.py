"""Bounded continuation of the shared prefix, then independent discovery batches."""
import argparse
from datetime import datetime
import time

from run_search_group import check_deadline, run_group, record, BASE
import search_feedback as feedback
from machine_campaign import native, verified

PILOTS=['n5/testls','n5/adj90','n5/testts','n5/pm','n5/ph']
GUIDED=['n7/compacth','n7/compactm','n5/eng','n5/lm','n5/ts','n5/tm','n5/th']
STABILITY=['n4/m'+str(level)+arm for level in range(1,5) for arm in ('h','l')]


def complete(folder,count):
    if not (folder/'plan.json').is_file():
        return False
    p=native.read(folder/'plan.json')
    rows=[r for r in p['entries'] if 'skip' not in r]
    return len(rows)>=count and all(native.read(folder/r['slot']/'receipt.json')['status'] in
        ('scored','unscored') for r in rows[:count])


def wait_for_task(task,until,limit):
    folder=BASE/'n2'/(task[0]+'v')
    end=time.monotonic()+limit*60
    prepared=False
    while not complete(folder,8):
        check_deadline(until)
        if time.monotonic()>end:
            raise TimeoutError('Prefix group still incomplete. No input sent.')
        if not prepared and complete(folder,4):
            feedback.prepare(task,1)
            prepared=True
        time.sleep(10)
    time.sleep(10)


def run(task,until,wait_minutes,extras):
    if wait_minutes:
        wait_for_task(task,until,wait_minutes)
    for round_no,arm in [(1,'a'),(2,'b')]:
        check_deadline(until)
        record(f'Preparing round {round_no} for {task}')
        feedback.prepare(task,round_no)
        run_group(['n3/'+task[0]+arm],until)
    if extras:
        run_group(extras,until)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('task',choices=('lift','support'))
    cli.add_argument('--until',type=datetime.fromisoformat,required=True)
    cli.add_argument('--wait-minutes',type=int,default=0)
    cli.add_argument('--next',nargs='*',default=[])
    args=cli.parse_args()
    run(args.task,args.until,args.wait_minutes,args.next)

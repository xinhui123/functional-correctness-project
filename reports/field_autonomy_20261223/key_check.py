"""Replay a failed reference geometry with the local action binding. Calibration only."""
import os,sys
from pathlib import Path
os.environ['OPENBLAS_NUM_THREADS']='1'
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/scripts'))
from field_input_adapter import identity, remap, translated_inventory, verify_adapter
from field_autonomy.common import FAST, SCOPED, check, load, write
from field_autonomy.live import session

PILOT=FAST/'fa1'
TEST=FAST/'fa1_keycheck'


def main(live):
    from tempfile import TemporaryDirectory
    import besiegefield_windows_tasks as w
    import besiegefield_tasks as native
    profile=identity()
    print('Local bindings',profile,flush=True)
    inventory=translated_inventory(load(PILOT/'inventory.json'),profile)
    refs=['A-2-01-c5','A-1-00-c0']
    with remap(profile):
        cat=w.catalog()
        for key in refs:
            old=load(PILOT/'trials'/key/'receipt.json')
            with TemporaryDirectory() as tmp:
                job=native.compile_candidate(old['job']['program'],cat[old['task']],Path(tmp),'ms001122334455',ground=0.)
                verify_adapter(job,cat[old['task']])
                print(key,cat[old['task']]['controls'],flush=True)
        if not live:
            return
        TEST.mkdir(exist_ok=True)
        check((PILOT/'STOP').read_text().strip()=='adapter-mapping-break','Need isolation')
        with session(TEST,inventory) as e:
            for key in refs:
                old=load(PILOT/'trials'/key/'receipt.json')
                name=old['task']
                check(not old['result']['win'] and not load(PILOT/'progress.json')['settings'][name]['wins'],'Retired level')
                if (TEST/(key+'.json')).exists():
                    continue
                def charge(data):
                    marker=TEST/(key+'.json')
                    with marker.open('x') as f:
                        import json
                        json.dump(dict(data,profile=profile,calibration_only=True),f)
                result=e.launch(key,dict(tree=old['job']['program'],geometry=old['geometry']),name,charge)
                new=load(TEST/'trials'/key/'receipt.json')
                check(new['job']['program']==old['job']['program'],'Reference machine changed')
                verify_adapter(new['job'],cat[name])
                write(TEST/(key+'.result.json'),dict(old=old['result'],new=result,control=new['job']['analysis']['control_log']))
                print(key,old['result']['diag'],result['diag'],new['job']['analysis']['control_log'],flush=True)


if __name__=='__main__':
    main(sys.argv[1:]==['--live'])

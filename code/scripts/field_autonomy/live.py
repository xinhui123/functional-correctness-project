"""The only path from the search to actual Besiege physics."""
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4
from .common import FAST, SCOPED, check, load, write, filehash, digest, snapshot
from .signals import extract


def receipt_summary(job, setting):
    import besiegefield_tasks as native
    from recheck_search import check_bf
    capture=Path(job['capture_dir'])
    check(filehash(job['prepared_bsg'])==job['prepared_sha256'],'Blueprint changed')
    trace=check_bf(job,setting)
    a=job['analysis']
    diagnostics=extract(native.jsonl(capture/'samples.jsonl'),setting)
    return dict(**diagnostics,win=bool(a['native_scene_win']),score=a['score'],metric=a['score_name'],
                token=job['id'],blueprint=job['prepared_sha256'],raw=trace,simulated=a['simulated_seconds'])


class Evaluator:
    def __init__(self,run,game,cat,observer):
        self.run,self.game,self.cat,self.observer=run,game,cat,observer
        self.current=None

    def verified_scene(self,setting):
        import benchmark_scenes as sc
        state=sc.state(self.observer.command('ping'))
        check(sc.matches(state,'editor') and state.get('dirty') is False,'Expected clean editor')
        sc.check_physics(state)
        check(filehash(setting['source_level'])==setting['level_sha256'],'Asset changed')
        return {k:state[k] for k in ('game_version','name','fixed_delta','slider','time_scale')}

    def launch(self,key,item,name,charge):
        import besiegefield_tasks as native
        game=self.game
        setting=self.cat[name]
        check(name in SCOPED and not game.bridge.command('ping')['simulating'],'Expected idle game')
        folder=self.run/'trials'/key
        # Never reuse a monitor ID after a failed prelaunch import.
        token='ms'+uuid4().hex[:12]
        job=native.compile_candidate(item['tree'],setting,folder/token,token,ground=0.)
        receipt=folder/'receipt.json'
        record=dict(key=key,task=name,geometry=item['geometry'],job=job,status='prepared')
        write(receipt,record)
        original=game.ui.click
        def logged(action,*,hold=None):
            if action=='POS_START_SIMU' and record['status']=='prepared':
                check('capture_dir' in job and (Path(job['capture_dir'])/'before_screen.png').is_file(),
                      'No verified import')
                record['scene']=self.verified_scene(setting)
                check(filehash(job['prepared_bsg'])==job['prepared_sha256'],'Stale blueprint')
                record['status']='pending'
                write(receipt,record)
                charge(dict(token=token,blueprint=job['prepared_sha256']))
            original(action,hold=hold)
        game.ui.click=logged
        try:
            game.evaluate(job,setting,already_loaded=self.current==name)
        finally:
            game.ui.click=original
        self.current=name
        check(record['status']=='pending','Missing start')
        result=receipt_summary(job,setting)
        record.update(status='scored',result=result)
        write(receipt,record)
        return result

    def recover(self,key,item,name):
        import besiegefield_tasks as native
        import besiegefield_windows_tasks as w
        path=self.run/'trials'/key/'receipt.json'
        rec=load(path)
        check(rec['geometry']==item['geometry'] and rec['task']==name,'Recovery identity')
        job=rec['job']
        capture=Path(job['capture_dir'])
        source=self.game.bridge.root/'captures'/job['id']
        if source.is_dir() and (source/'outcome.json').is_file():
            from adaptive_game import copy_new
            for f in source.iterdir():
                if f.is_file() and f.suffix in ('.png','.json','.jsonl') and not (capture/f.name).exists():
                    copy_new(f,capture/f.name)
        if not (capture/'outcome.json').exists():
            return None
        setting=self.cat[name]
        job['analysis']=w.score(capture,setting,native.analyze(capture,job,setting))
        result=receipt_summary(job,setting)
        rec.update(status='scored',result=result,recovered=True)
        write(capture/'analysis.json',job['analysis'])
        write(path,rec)
        return result


@contextmanager
def session(run,inventory):
    import machine_campaign as m
    import field_study as f
    from buildarena_suite import bridge_for
    cat=f.w.catalog()
    for name in SCOPED:
        meta=inventory['settings'][name]
        if not meta.get('retired'):
            check(digest(cat[name])==meta['signature'],'Task contract changed: '+name)
    cfg=load(m.profile.LOCAL_CONFIG)
    cal=dict(screen=cfg['screen'],positions={k:cfg['positions'][k] for k in f.suite.UI_CONTROLS})
    manifest=dict(game_root=cfg['game_root'],ui_calibration=cal,capture_profile=f.w.CAPTURE_PROFILE)
    (FAST/'physics_evaluation').mkdir(exist_ok=True)
    (run/'physics_evaluation').mkdir(exist_ok=True)
    with m.native.console.exclusive_runner(FAST),m.keep_desktop_awake(),m.scenes.automatic(True):
        observer=bridge_for(Path(cfg['game_root']),timeout=20)
        scene=m.scenes.ensure_scene(observer,'editor',timeout=90)
        print('Observed stopped editor',scene['game_version'],flush=True)
        with f.online.Game(run,manifest) as game:
            m.checked_movement_input(game)
            yield Evaluator(run,game,cat,observer)

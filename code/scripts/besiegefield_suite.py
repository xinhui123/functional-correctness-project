"""Serial Windows task suite: one Sol generation, physics, at most three repairs."""
from __future__ import annotations
import argparse
import copy
from contextlib import ExitStack
import csv
from datetime import datetime, timezone
from decimal import Decimal
import json
import os
from pathlib import Path
import shutil
import sys
import time
import traceback
import uuid
from unittest.mock import patch
import xml.etree.ElementTree as ET
import httpx
import besiegefield_core as c
import besiegefield_tasks as t
import besiegefield_pilot as pilot
import adaptive_game as native
import matrix_physics_console as console
from bounded_openrouter import post_json
import experiment_api
import phase_evidence as phase
import phase_router as router

ROOT=c.ROOT
STORE=ROOT/'outputs/besiegefield_suite'
sys.path.insert(0, str(ROOT))
from local_config import get_openai_api_key, get_openrouter_api_key

OPENAI_BASE = 'https://api.openai.com/v1'
OPENROUTER_BASE = 'https://openrouter.ai/api/v1'
OPENAI_MODEL = 'gpt-6.1-sol'
API_MODELS = {'openrouter': c.MODEL, 'openai': OPENAI_MODEL}
API_BASES = {'openrouter': OPENROUTER_BASE, 'openai': OPENAI_BASE}
OPENAI_PRICES = dict(input='0.000002', output='0.00001', cached_input='0.0000001',
                     cache_write='0.0000025', source='https://developers.openai.com/api/docs/pricing')
UI_CONTROLS = {'POS_LEVEL_EDITOR', 'POS_LEVEL_OPEN', 'POS_LEVEL_CLOSE', 'POS_OPEN_FOLDER',
               'POS_ENTER_NAME', 'POS_OPEN_MACHINE', 'POS_EMPTY_SPACE', 'POS_START_SIMU'}
now=pilot.now
read=pilot.read
write=pilot.write

def save(run,m):
    m['updated_utc']=now();write(Path(run)/'manifest.json',m)

def source_hashes():
    result=pilot.sources()
    for p in [Path(__file__),Path(t.__file__),ROOT/'local_config.py',ROOT/'code/besiegefield_monitor/BesiegeFieldMonitor.cs',ROOT/'code/besiegefield_monitor/Mod.xml',ROOT/'outputs/besiegefield_setup/monitor_build/BesiegeFieldMonitor.dll']:
        result[str(p)]=c.sha(p)
    return result

def verify(run,m):
    provider = m.get('api_provider')
    if (m['schema']!=t.VERSION or provider not in API_MODELS
            or m['model']!=API_MODELS[provider] or m['max_repairs']!=3):
        raise ValueError('Unexpected BesiegeField API provider, model, or protocol.')
    if type(m.get('jev_evidence', False)) is not bool or (m.get('jev_evidence') and m.get('jev_model') != phase.JEV_MODEL):
        raise ValueError('Invalid Jev evidence mode.')
    if m.get('jev_evidence') and any(str(Path(module.__file__)) not in m['source_hashes'] for module in (phase, router)):
        raise ValueError('Jev evidence implementation is not pinned.')
    for path,digest in m['source_hashes'].items():
        if c.sha(path)!=digest: raise ValueError('Pinned source changed: '+path)
    for s in m['settings'].values():
        if c.sha(s['source_level'])!=s['level_sha256'] or c.sha(s['system_prompt'])!=s['system_prompt_sha256']: raise ValueError('Pinned scene/prompt changed')
    if 'ui_calibration' in m:
        ui_positions(m['ui_calibration'])

def ui_positions(calibration):
    width, height = calibration['screen']
    points = calibration['positions']
    if width <= 0 or height <= 0 or points.keys() != UI_CONTROLS:
        raise ValueError('UI calibration needs a positive screen size and all BesiegeField controls.')
    positions = {}
    for control, (x, y) in points.items():
        if not (0 <= x < width and 0 <= y < height):
            raise ValueError(f'UI calibration point {control} is outside the screen.')
        positions[control] = (x / width, y / height)
    return positions

def plan(args):
    game_root=args.game_root.resolve()
    if not (game_root/'Besiege.exe').is_file():
        raise FileNotFoundError(f'Besiege.exe not found in {game_root}. Set --game-root to the installation folder.')
    calibration = read(args.ui_calibration) if args.ui_calibration else None
    if calibration is not None:
        ui_positions(calibration)
    run=STORE/('sol25_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:5]);run.mkdir(parents=True)
    settings={}
    for task in t.TASKS:
        s=t.spec(task);d=run/'settings'/task.replace('/','_');d.mkdir(parents=True)
        p=d/'system_prompt.txt';p.write_text(t.prompt(s),encoding='utf-8')
        s.update(system_prompt=str(p),system_prompt_sha256=c.sha(p));settings[task]=s
    provider = args.api_provider or 'openai'
    prices = read(ROOT/'outputs/besiegefield_setup/sol_prices.json') if provider=='openrouter' else OPENAI_PRICES.copy()
    m=dict(schema=t.VERSION,run=str(run),created_utc=now(),api_provider=provider,model=API_MODELS[provider],max_tokens=32768,max_repairs=3,
           game_root=str(game_root),source_hashes=source_hashes(),settings=settings,status='planned',
           prices=prices,smokes=[],jobs=[],requests=[])
    if getattr(args, 'jev_evidence', False):
        m.update(jev_evidence=True, jev_model=phase.JEV_MODEL)
        deps = [phase.__file__, router.__file__, router.images.__file__, experiment_api.__file__]
        m['source_hashes'].update({str(Path(path)): c.sha(path) for path in deps})
    if calibration is not None:
        m['ui_calibration'] = calibration
    for task in t.TASKS:
        for i in range(1,6):m['jobs'].append(dict(id=task.replace('/','_')+'_'+str(i).zfill(2),task=task,sample=i,status='pending',revisions=[]))
    save(run,m);write(STORE/'latest.json',dict(run=str(run)))
    print('Run directory:',run,flush=True)
    print('25 designs; up to 100 GPT requests, one initial plus at most three repairs per design. '
          + ('Up to 75 extra Jev requests. ' if m.get('jev_evidence') else '')
          + 'Early stop on native scene win. No API calls yet.', flush=True)
    return run

class Bridge:
    def __init__(self,game_root):
        self.root=Path(game_root)/'Besiege_Data/Mods/BesiegeFieldMonitor';self.directory=self.root/'bridge'
    def check_idle(self,capture_profile=None):
        state=self.command('ping')
        if state['simulating']:raise RuntimeError('Stop physics before starting the runner.')
        if capture_profile and state.get('supported_capture_profile')!=capture_profile:
            raise RuntimeError(f'Restart Besiege with a monitor that supports {capture_profile}.')
        return state

    def command(self,action,**kwargs):
        token=uuid.uuid4().hex;body=dict(id=token,action=action,**{k:str(v) for k,v in kwargs.items()})
        self.directory.mkdir(exist_ok=True)
        temporary=self.directory/(token+'.pending');temporary.write_text(json.dumps(body),encoding='utf-8')
        for attempt in range(40):
            try:os.replace(temporary,self.directory/'request.json');break
            except PermissionError:
                if attempt==39:raise
                time.sleep(.1)
        deadline=time.monotonic()+30
        while time.monotonic()<deadline:
            try:r=read(self.directory/'response.json')
            except (OSError,ValueError):r={}
            if r.get('id')==token:
                if r.get('version') != t.MONITOR_VERSION:
                    raise ValueError(f"Expected {t.MONITOR_VERSION}, got {r.get('version')}. Install the current monitor and restart Besiege.")
                if r['status']=='error':raise RuntimeError('Native monitor: '+r['message'])
                return r
            time.sleep(.1)
        raise TimeoutError('Monitor did not acknowledge; enable BesiegeField Monitor and use an unlocked running game')
class Game:
    def __init__(self,run,m):self.run=Path(run);self.m=m;self.stack=ExitStack();self.bridge=Bridge(m['game_root'])
    def __enter__(self):
        (native.STORE/'physics_evaluation').mkdir(parents=True,exist_ok=True)
        self.stack.enter_context(console.exclusive_runner(native.STORE))
        try:
            self.bridge.check_idle(self.m.get('capture_profile'))
            sys.path.insert(0,str(c.ROOT/'baseline/BuildArena'))
            self.ui=console.ForegroundGame()
            self.stack.enter_context(patch.object(self.ui.config,'GAME_ROOT',Path(self.m['game_root'])))
            if 'ui_calibration' in self.m:
                calibration = self.m['ui_calibration']
                width, height = calibration['screen']
                screen_width, screen_height = self.ui.gui.size()
                if abs(screen_width / screen_height - width / height) > .005:
                    raise ValueError(f'Suite calibrated at {width}×{height}; fullscreen is {screen_width}×{screen_height}. Recalibrate before starting.')
                self.stack.enter_context(patch.dict(console.LEVEL_POSITIONS, ui_positions(calibration)))
            return self
        except BaseException:self.stack.close();raise
    def __exit__(self, exc_type, exc, exc_traceback):
        try:
            self.stop_physics()
        except Exception as cleanup_error:
            if exc is None:
                raise
            exc.add_note(f'Besiege cleanup also failed: {cleanup_error}')
        finally:
            self.stack.close()
    def stop_physics(self):
        # Releasing the monitor freeze lets the LAN editor handle its normal Stop action.
        if not self.bridge.command('release')['simulating']:
            return
        self.ui.click('POS_START_SIMU')
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            if not self.bridge.command('ping')['simulating']:
                return
            time.sleep(.2)
        raise RuntimeError('Besiege did not return to build mode after clicking Stop')
    def stop_check(self):
        if (self.run/'STOP').exists():raise InterruptedError('STOP file requested')
    def level(self,s):
        self.stop_check();self.stop_physics()
        native.copy_new(s['source_level'],Path(self.m['game_root'])/'Besiege_Data/CustomLevels'/(s['level_name']+'.blv'))
        with patch.object(console,'ENVIRONMENTS',console.ENVIRONMENTS+(s['level_name'],)):
            console.load_level(self.ui,s['level_name'],self.run)
        self.bridge.command('scene')
        inventory=t.jsonl(self.bridge.directory/'scene.jsonl')
        # Match every original scene entity before any simulation or generation.
        entities={v['id']:v for v in inventory}
        for row in s['scene_signature'].split(';'):
            sid,prefab,x,y,z=row.split('|');e=entities.get(sid)
            if not e or e['prefab']!=int(prefab) or any(abs(e[a]-float(v))>.02 for a,v in zip(('x','y','z'),(x,y,z))):raise ValueError('Loaded scene differs from source: '+sid)
        folder=self.run/'scene_inventory';folder.mkdir(exist_ok=True)
        write(folder/(s['level_name']+'.json'),inventory)
        ground=entities['6786419917733318148']['max_y'] if s['id']=='jump/jump_level1' else 0.
        if ground and not 9<ground<22:raise ValueError('Unexpected jump platform surface')
        return ground
    def prepare_candidate(self,rev,s,*,already_loaded=False):
        self.stop_check()
        if not already_loaded:self.level(s)
        if c.sha(rev['prepared_bsg'])!=rev['prepared_sha256']:raise ValueError('Candidate changed')
        native.copy_new(rev['prepared_bsg'],Path(self.m['game_root'])/'Besiege_Data/SavedMachines'/Path(rev['prepared_bsg']).name)
        for name in ('POS_OPEN_FOLDER','POS_ENTER_NAME'):self.ui.click(name);time.sleep(.6)
        self.ui.keys('ctrl','a');self.ui.keys('backspace');self.ui.text(rev['machine_name']);self.ui.click('POS_OPEN_MACHINE');time.sleep(3)
        self.ui.verify_loaded_machine(rev);self.ui.click('POS_EMPTY_SPACE')
        folder=self.run/'captures'/rev['id'];folder.mkdir(parents=True)
        rev['capture_dir']=str(folder)
        self.bridge.command('arm',token=rev['id'],machine=rev['machine_name'],guid_order=rev['guid_order'],
                            target_ids=','.join(s['target_ids']),scene_signature=s['scene_signature'],duration_ticks=s['duration_ticks'],
                            capture_profile=self.m.get('capture_profile',''))
        self.ui.screenshot(folder/'before_screen.png')
        return folder

    def evaluate(self,rev,s,*,already_loaded=False):
        folder=self.prepare_candidate(rev,s,already_loaded=already_loaded)
        print('PHYSICS',s['id'],rev['id'],s['duration_ticks']/100,'seconds;',rev['parts'],'parts',flush=True)
        self.ui.click('POS_START_SIMU');start=time.monotonic();deadline=start+120+s['duration_ticks']*.05
        source=self.bridge.root/'captures'/rev['id'];next_update=15
        while time.monotonic()<deadline:
            self.stop_check();self.ui.check()
            if (source/'outcome.json').exists():break
            try:reply=read(self.bridge.directory/'response.json')
            except (OSError,ValueError):reply={}
            if reply.get('id')==rev['id'] and reply.get('status')=='error':raise RuntimeError(reply['message'])
            if time.monotonic()-start>next_update:print('  Waiting for native telemetry:',round(time.monotonic()-start),'s',flush=True);next_update+=15
            time.sleep(.15)
        else:raise TimeoutError('No terminal native telemetry')
        self.ui.screenshot(folder/'after_screen.png')
        for path in source.iterdir():
            if path.suffix in ('.json','.jsonl','.png') and path.is_file():native.copy_new(path,folder/path.name)
        rev['analysis']=t.analyze(folder,rev,s);rev['physics_wall_seconds']=time.monotonic()-start
        rev['selected_images']=[]
        for phase in ('before','after'):
            for view in ('front','top','isometric','scene'):
                p=folder/(phase+'_'+view+'.png')
                if p.read_bytes()[:8]!=b'\x89PNG\r\n\x1a\n':raise ValueError('Missing PNG evidence')
                rev['selected_images'].append(dict(phase=phase,view=view,path=str(p),sha256=c.sha(p)))
        rev['status']='evaluated';write(folder/'analysis.json',rev['analysis'])
        self.stop_physics();self.ui.click('POS_EMPTY_SPACE')
        print('  NATIVE WIN:',rev['analysis']['success'],flush=True)

def check_openai_access(key):
    try:
        response = httpx.get(f'{OPENAI_BASE}/models/{OPENAI_MODEL}',
                             headers={'Authorization': 'Bearer '+key}, timeout=20, follow_redirects=False)
        response.raise_for_status()
    except httpx.HTTPStatusError as error:
        raise RuntimeError(f'OpenAI model lookup failed (HTTP {error.response.status_code}).') from None
    except httpx.RequestError:
        raise RuntimeError('Could not connect to api.openai.com for the model lookup.') from None
    if response.json().get('id') != OPENAI_MODEL:
        raise RuntimeError('OpenAI returned an unexpected model ID.')
    print(f'OpenAI API check passed: {OPENAI_MODEL} is accessible. No inference sent.', flush=True)


def api_key(provider):
    if provider == 'openai':
        return get_openai_api_key()
    key = get_openrouter_api_key()
    if not key.startswith('sk-or-'):
        raise RuntimeError('Use an OpenRouter key in [openrouter] or OPENROUTER_API_KEY.')
    return key


def openrouter_key_credit(key):
    try:
        response = httpx.get(f'{OPENROUTER_BASE}/key', headers={'Authorization': 'Bearer '+key},
                             timeout=20, follow_redirects=False)
        response.raise_for_status()
    except httpx.HTTPStatusError as error:
        raise RuntimeError(f'OpenRouter key lookup failed (HTTP {error.response.status_code}).') from None
    except httpx.RequestError:
        raise RuntimeError('Could not connect to openrouter.ai for the key lookup.') from None
    data = response.json()['data']
    return dict(checked_utc=now(), remaining_usd=data.get('limit_remaining'))


def check_api_access(provider):
    key = api_key(provider)
    if provider == 'openai':
        check_openai_access(key)
        return key, OPENAI_PRICES.copy()
    credit = openrouter_key_credit(key)
    prices = pilot.load_prices()
    if credit['remaining_usd'] is not None and Decimal(str(credit['remaining_usd'])) <= 0:
        raise RuntimeError('OpenRouter accepted the key, but its remaining key limit is exhausted.')
    print(f'OpenRouter API check passed: key accepted and {c.MODEL} listed. No inference sent.', flush=True)
    return key, prices


def openai_payload(system, prompt, images, max_tokens):
    body = c.payload(system, prompt, images, max_tokens)
    del body['provider']
    body['model'] = OPENAI_MODEL
    body['max_completion_tokens'] = body.pop('max_tokens')
    return body


def api_payload(provider, system, prompt, images, max_tokens):
    builder = c.payload if provider == 'openrouter' else openai_payload
    return builder(system, prompt, images, max_tokens)


def confirmed_quota_rejection(directory):
    try:
        http = read(directory/'response_http.json')
        reply = read(directory/'response.txt')
    except (OSError, ValueError):
        return None
    if not isinstance(http, dict) or not isinstance(reply, dict):
        return None
    headers = http.get('headers')
    error = reply.get('error')
    if (http.get('status') != 429 or not isinstance(headers, dict) or not isinstance(error, dict)
            or reply.get('choices') is not None or reply.get('usage') is not None):
        return None
    request_id = headers.get('x-request-id')
    code = error.get('code')
    if (not isinstance(request_id, str) or not request_id.startswith('req_')
            or error.get('type') != 'insufficient_quota'
            or code not in ('credit_balance_exhausted', 'insufficient_quota')):
        return None
    return dict(status='rejected', http_status=429, provider_error_code=code, provider_request_id=request_id)


def recorded_request(manifest, directory):
    record = next((r for r in manifest['requests'] if r.get('directory') == str(directory)), None)
    if record is None:
        record = read(directory/'started.json')
        record['directory'] = str(directory)
        manifest['requests'].append(record)
    return record


def inference(run,m,job,index,prompt,images,*,key=None):
    s=m['settings'][job['task']];system=Path(s['system_prompt']).read_text(encoding='utf-8')
    provider = m['api_provider']
    body = api_payload(provider,system,prompt,images,m['max_tokens'])
    request_root = run/'designs'/job['id']/'requests'
    attempt = 1
    directory = request_root/str(index)
    while (directory/'started.json').exists() and not (directory/'response.json').exists():
        rejection = confirmed_quota_rejection(directory)
        if rejection is None:
            raise RuntimeError('Unresolved paid request; refusing duplicate: '+str(directory))
        record = recorded_request(m, directory)
        if (record.get('api_provider',provider) != 'openai'
                or read(directory/'request.json') != openai_payload(system,prompt,images,m['max_tokens'])):
            raise ValueError('Rejected request did not match the original OpenAI payload')
        record.update(rejection)
        save(run,m)
        attempt += 1
        directory = request_root/f'{index}-attempt-{attempt}'
    response_file=directory/'response.json'
    if response_file.exists():
        if read(directory/'request.json')!=body:raise ValueError('Recovered request mismatch')
        response=read(response_file)
        record = recorded_request(m, directory)
        record.update(status='returned',usage=response.get('usage'),response_id=response.get('id'),recovered_from_saved_response=True)
        save(run,m);return response
    if key is None:
        key = api_key(provider)
    estimate=c.allowance(system,prompt,images,m['max_tokens'],m['prices'])
    print('API ESTIMATE:',json.dumps(estimate),flush=True)
    if provider == 'openrouter':
        credit = openrouter_key_credit(key)
        write(run/'latest_balance.json',credit)
        remaining = credit['remaining_usd']
        if remaining is not None and Decimal(str(remaining)) < Decimal(estimate['estimated_usd']):
            raise RuntimeError('OpenRouter key limit is below the next request allowance.')
    directory.mkdir(parents=True,exist_ok=True);write(directory/'request.json',body);write(directory/'images.json',images)
    record=dict(design=job['id'],revision=index,attempt=attempt,api_provider=provider,started_utc=now(),directory=str(directory),status='started',estimate=estimate)
    write(directory/'started.json',record);m['requests'].append(record);save(run,m)
    status,text=post_json(f'{API_BASES[provider]}/chat/completions',body,key,directory,total_seconds=900,label=job['id']+' revision '+str(index))
    (directory/'response.txt').write_text(text,encoding='utf-8')
    if status!=200:
        rejection = confirmed_quota_rejection(directory) if provider=='openai' else None
        if rejection:
            record.update(rejection, finished_utc=now())
            save(run,m)
            raise RuntimeError(f"OpenAI rejected the request ({rejection['provider_error_code']}). Resolve API billing before resuming this run.")
        raise RuntimeError('HTTP '+str(status)+'; no automatic retry; response preserved')
    response=json.loads(text)
    if response.get('error') or not response.get('choices'):raise RuntimeError('Provider error/no completion')
    write(response_file,response);record.update(status='returned',finished_utc=now(),usage=response.get('usage'),response_id=response.get('id'));save(run,m)
    return response

def smoke(run,m):
    print('FREE SMOKE: no key or model request; negative fixtures and native win-detector probe.',flush=True)
    with Game(run,m) as game:
        for task,s in m['settings'].items():
            if any(v['task']==task and v.get('passed') for v in m['smokes']):continue
            ground=game.level(s);s['ground_offset']=ground
            fixture=s['base_program'] or [dict(id='0',order_id=0,parent=-1,bp_id=-1),dict(id='1',order_id=1,parent=0,bp_id=0)]
            token='bfsm_'+uuid.uuid4().hex[:12];folder=run/'smoke'/token
            rev=t.compile_candidate(fixture,s,folder,token,ground=ground,fixture=True)
            record=dict(task=task,revision=rev,passed=False);m['smokes'].append(record);save(run,m)
            game.evaluate(rev,s,already_loaded=True)
            if rev['analysis']['success']:raise ValueError('Negative fixture unexpectedly wins; investigate native trigger before paid run')
            record['passed']=True;save(run,m)
        if not m.get('positive_probe'):
            # Separate explicit synthetic scene validates native win detection.
            s=copy.deepcopy(m['settings']['cogplate/cogplate_level0']);root=ET.parse(s['source_level']).getroot()
            goal=root.find("./Objects/Object[@Prefab='9003']")
            # The fixture falls from y=3 into the trigger (y=0 to 1.6).
            # Enter needs a boundary crossing, so do not start inside the volume.
            goal.find('Position').attrib.update(x='0', y='0', z='-1')
            goal.find('Scale').attrib.update(x='0.5', y='0.2', z='0.5')
            target = goal.find("./Data/StringArray[@key='lel-logic0-targets']/String")
            target.text = '2942|AnyBlock|0'
            path = run/'smoke'/'bf_native_win_probe_drop.blv'
            ET.ElementTree(root).write(path, encoding='utf-8', xml_declaration=True)
            s.update(id='probe/native_win', source_level=str(path), level_name=path.stem,
                     level_sha256=c.sha(path), duration_ticks=200, controls=[], base_program=[],
                     block_limitations=[0, 1], target_ids=[])
            s['scene_signature']=';'.join('|'.join([o.attrib['ID'],o.attrib['Prefab']]+[o.find('Position').attrib[a] for a in ('x','y','z')]) for o in root.findall('./Objects/Object'))
            game.level(s);token='bfprobe_'+uuid.uuid4().hex[:10]
            rev=t.compile_candidate([dict(id='0',order_id=0,parent=-1,bp_id=-1),dict(id='1',order_id=1,parent=0,bp_id=0)],s,run/'smoke'/token,token,ground=2.,fixture=True)
            game.evaluate(rev,s,already_loaded=True)
            if not rev['analysis']['success']:raise ValueError('Synthetic win probe did not produce native event')
            m['positive_probe']=rev;save(run,m)
    m['status']='smoke_passed';save(run,m)

def jev_request(run, manifest, job, index, payload, key):
    directory = run / 'designs' / job['id'] / 'requests' / (f'{index}-jev')
    response = directory / 'response.json'
    if response.is_file():
        if read(directory / 'request.json') != payload:
            raise ValueError('Recovered Jev request mismatch.')
        body = read(response)
        record = recorded_request(manifest, directory)
        experiment_api.record_usage(record, body, None)
        save(run, manifest)
        return body
    if (directory / 'started.json').exists():
        raise RuntimeError('Previous Jev attempt is unresolved; use the fallback bundle.')
    record = dict(purpose='jev_evidence', design=job['id'], revision=index,
                  model=payload['model'], api_provider='openrouter', directory=str(directory),
                  status='started', started_utc=now())
    write(directory / 'request.json', payload)
    write(directory / 'started.json', record)
    manifest['requests'].append(record)
    save(run, manifest)
    began = time.monotonic()
    try:
        status, body = router.decision_http(payload, key)
        record['http_status'] = status
        (directory / 'response.txt').write_text(body, encoding='utf-8')
        if status != 200:
            raise RuntimeError(f'Jev HTTP {status}')
        result = json.loads(body)
        if not isinstance(result, dict) or not isinstance(result.get('answers'), dict):
            raise ValueError('Missing Jev answers.')
        write(response, result)
        experiment_api.record_usage(record, result, None)
        return result
    finally:
        if record['status'] == 'started':
            record['status'] = 'unresolved_or_invalid'
        record.update(finished_utc=now(), seconds=time.monotonic()-began)
        save(run, manifest)


def record_phases(directory, revision, setting):
    series, controls = phase.besiegefield_trace(revision, setting)
    diagnostics = phase.describe(revision, setting['id'], series, controls)
    write(directory / 'phase_diagnostics.json', diagnostics)
    return diagnostics


def run_campaign(run,m):
    if len([v for v in m['smokes'] if v.get('passed')])!=5 or not m.get('positive_probe'):raise ValueError('Pass all five task smokes and native-win probe first')
    routed = m.get('jev_evidence', False)
    jev_key = experiment_api.api_key('openrouter') if routed else None
    key, m['prices'] = check_api_access(m['api_provider'])
    m.setdefault('started_utc',now());m['status']='running';save(run,m)
    print('RUN: 25 designs, at most three repairs each. Early stop on valid native win. '
          + ('Up to one Jev choice and four images per repair.' if routed else 'Eight before/after images per physics-based repair.'), flush=True)
    with Game(run,m) as game:
        for number,job in enumerate(m['jobs'],1):
            if job['status'] in ('passed','round_limit'):continue
            s=m['settings'][job['task']];job.setdefault('started_utc',now())
            print('DESIGN',str(number)+'/25',job['id'],flush=True)
            for index in range(4):
                game.stop_check()
                directory = run/'designs'/job['id']/'revisions'/str(index)
                if index<len(job['revisions']):
                    rev=job['revisions'][index]
                    if rev['status'] in ('evaluating','infrastructure_error'):raise RuntimeError('Inspect prior physics error; response preserved: '+job['id'])
                else:
                    previous=job['revisions'][-1] if job['revisions'] else None
                    prompt=t.task_prompt(s);images=[];prediction_schema=None
                    if previous:
                        history=[dict(revision=i,status=r['status'],analysis=r.get('analysis'),construction_error=r.get('construction_error')) for i,r in enumerate(job['revisions'])]
                        prompt+='\nREPAIR EVIDENCE\n'+json.dumps(dict(previous_program=previous.get('program'),history=history),ensure_ascii=False,indent=2)+'\nDiagnose the measured failure and return a complete corrected construction tree. Do not change the task or fixed board.'
                        if not routed:
                            prompt += ' These images are selected before/after machine views and wider views including scene targets.'
                        images=previous.get('selected_images',[])
                        if routed:
                            base = directory.with_name(str(previous['index']))
                            diagnostics = record_phases(base, previous, s)
                            available = router.native_images(previous, c.sha) if previous['status'] == 'evaluated' else []
                            selection, option = router.resolve_selection(
                                run/'designs'/job['id']/'reviews'/str(index), diagnostics, available, m['jev_model'],
                                lambda payload: jev_request(run, m, job, index, payload, jev_key))
                            images = option['frames']
                            prompt += '\nSELECTED EVIDENCE\n' + json.dumps(router.gpt_evidence(diagnostics, selection, option))
                            # The payload includes only image bytes, so supply their labels and actual times in text.
                            prompt += '\nFRAME METADATA\n' + json.dumps(
                                [{k: v for k, v in image.items() if k != 'path'} for image in images])
                            family = s['id'].split('/')[0]
                            prediction_schema = phase.prediction_schema(diagnostics, 'native_lift' if family == 'lift' else family)
                            prompt += phase.prediction_prompt(prediction_schema)
                    response=inference(run,m,job,index,prompt,images,key=key);choice=response['choices'][0];text=choice.get('message',{}).get('content')
                    rev=dict(index=index,status='construction_failed')
                    directory.mkdir(parents=True,exist_ok=True)
                    try:
                        if choice.get('finish_reason')!='stop' or not isinstance(text,str):raise ValueError('Incomplete/empty model output')
                        if prediction_schema is not None:
                            text, rev['physics_prediction'] = phase.split_prediction(text, prediction_schema)
                        program=c.parse_program(text);rev['program']=program;write(directory/'program.json',program)
                        rev.update(t.compile_candidate(program,s,directory,'bfc_'+uuid.uuid4().hex[:12],ground=s['ground_offset']))
                    except (ValueError,TypeError,KeyError,IndexError) as error:rev['construction_error']=str(error)
                    job['revisions'].append(rev);save(run,m)
                if rev['status']=='ready':
                    rev['status']='evaluating';save(run,m)
                    try:game.evaluate(rev,s)
                    except BaseException:rev.update(status='infrastructure_error',error=traceback.format_exc());save(run,m);raise
                    save(run,m)
                if routed:
                    record_phases(directory, rev, s)
                print('REVISION',index,rev['status'],json.dumps(rev.get('analysis',rev.get('construction_error'))),flush=True)
                if rev.get('analysis',{}).get('success'):
                    job.update(status='passed',final_revision=index,repairs_used=index,finished_utc=now());save(run,m);break
            else:job.update(status='round_limit',final_revision=3,repairs_used=3,finished_utc=now());save(run,m)
            report(run,m)
    m.update(status='completed',finished_utc=now());save(run,m);report(run,m)

def openai_usage_estimate(usage, prices):
    if not usage or 'prompt_tokens' not in usage or 'completion_tokens' not in usage:
        return None
    cached = (usage.get('prompt_tokens_details') or {}).get('cached_tokens') or 0
    uncached = usage['prompt_tokens'] - cached
    return (uncached * Decimal(prices['input']) + cached * Decimal(prices['cached_input'])
            + usage['completion_tokens'] * Decimal(prices['output']))


def report(run,m):
    rows=[];design_rows=[]
    for task in t.TASKS:
        jobs=[j for j in m['jobs'] if j['task']==task];done=[j for j in jobs if j['status'] in ('passed','round_limit')]
        initial=sum(bool(j['revisions'] and j['revisions'][0].get('analysis',{}).get('success')) for j in jobs)
        passed=sum(j['status']=='passed' for j in jobs)
        final=[j['revisions'][-1] for j in done]
        parts=[r['parts'] for r in final if 'parts' in r]
        row=dict(task=task,requested=5,finished=len(done),initial_successes=initial,final_successes=passed,success_percent=100*passed/5 if len(done)==5 else None,
                 mean_final_parts=sum(parts)/len(parts) if parts else None,parts_denominator=len(parts),mean_repairs=sum(j['repairs_used'] for j in done)/len(done) if done else None)
        rows.append(row)
        for j in jobs:
            revs=j['revisions'];r=revs[-1] if revs else {};a=r.get('analysis',{})
            design_rows.append(dict(id=j['id'],status=j['status'],repairs=j.get('repairs_used'),parts=r.get('parts'),success=a.get('success'),
                                    max_target_height=a.get('max_target_height'),max_root_height=a.get('max_root_height'),target_cog_rotation=a.get('target_cog_max_rotation_degrees'),
                                    construction_failures=sum(v['status']=='construction_failed' for v in revs),last_error=r.get('construction_error')))
    cost=sum(Decimal(str((r.get('usage') or {}).get('cost') or 0)) for r in m['requests'])
    provider = m.get('api_provider', 'openai')
    estimates = ([openai_usage_estimate(r.get('usage'),m.get('prices',OPENAI_PRICES)) for r in m['requests'] if r.get('api_provider', provider) == 'openai']
                 if provider == 'openai' else [])
    estimated_cost=sum((value for value in estimates if value is not None), Decimal(0))
    tokens={key:sum(int((r.get('usage') or {}).get(key) or 0) for r in m['requests']) for key in ('prompt_tokens','completion_tokens')}
    elapsed=(datetime.fromisoformat(m.get('finished_utc') or now())-datetime.fromisoformat(m['started_utc'])).total_seconds() if m.get('started_utc') else 0
    stats=dict(status=m['status'],settings=rows,attempted_requests=len(m['requests']),reported_cost_usd=str(cost),tokens=tokens,elapsed_wall_seconds=elapsed,
               rejected_requests=sum(r.get('status')=='rejected' for r in m['requests']),
               unknown_cost_requests=sum(r.get('status')!='rejected' and (r.get('usage') or {}).get('cost') is None for r in m['requests']),
               estimated_token_cost_usd=str(estimated_cost),requests_with_estimated_cost=sum(value is not None for value in estimates),
               jev_requests=sum(r.get('purpose')=='jev_evidence' for r in m['requests']),
               api_provider=m.get('api_provider'),model=m.get('model'),finished=sum(r['finished'] for r in rows),passed=sum(r['final_successes'] for r in rows),requested=25)
    write(run/'results.json',stats)
    for filename,data in [('results.csv',rows),('per_design.csv',design_rows)]:
        with (run/filename).open('w',encoding='utf-8-sig',newline='') as f:w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
    if provider == 'openrouter':
        cost_line = f"Provider-reported OpenRouter cost: USD {cost}. Requests with unknown cost: {stats['unknown_cost_requests']}."
    else:
        cost_line = (f"Estimated OpenAI token cost: USD {estimated_cost} across "
                     f"{stats['requests_with_estimated_cost']}/{stats['attempted_requests']} requests. See the OpenAI dashboard for billed charges.")
    if m.get('jev_evidence') and provider == 'openai':
        cost_line += f" Jev OpenRouter requests: {stats['jev_requests']}, reported cost USD {cost}."
    lines=['# BesiegeField Windows task suite','',f"Status: {m['status']}; {stats['finished']}/25 terminal designs.",cost_line,'',
           '| Task | n finished | Initial wins | Final wins | Final success % | Mean final parts | Mean repairs |','|---|---:|---:|---:|---:|---:|---:|']
    for r in rows:lines.append('| '+ ' | '.join(str(r[k]) if r[k] is not None else 'pending' for k in ('task','finished','initial_successes','final_successes','success_percent','mean_final_parts','mean_repairs'))+' |')
    lines+=['','Success = native scene win with a valid constrained construction and complete evidence. Construction failures count as design failures; unresolved infrastructure errors remain pending. Parts average excludes revisions that never compiled and records its denominator in CSV.','',
            'This is an independent Windows 1.90 task adaptation, not a reproduction of paper results. Native triggers may not fully enforce the natural-language task; inspect saved target motion, progress events and screenshots.','',
            '| Design | Status | Repairs | Parts | Construction failures |','|---|---|---:|---:|---:|']
    for r in design_rows:lines.append('| '+' | '.join(str(r[k]) for k in ('id','status','repairs','parts','construction_failures'))+' |')
    (run/'results.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print('PROGRESS:',json.dumps(stats),flush=True)
    return stats

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('stage',choices=('plan','check','api-check','smoke','run','status'))
    p.add_argument('--run-dir',type=Path)
    p.add_argument('--game-root',type=Path,help='Besiege installation folder, for a new plan')
    p.add_argument('--ui-calibration',type=Path,help='Measured fullscreen click locations JSON, for a new plan')
    p.add_argument('--api-provider',choices=tuple(API_MODELS),help='API provider for a new plan (default: openai)')
    p.add_argument('--jev-evidence', action='store_true', help='Use Jev for phase-aligned repair evidence selection.')
    args=p.parse_args()
    if args.stage != 'plan' and (args.game_root is not None or args.ui_calibration is not None or args.api_provider is not None or args.jev_evidence):
        p.error('Planning options are only used with plan; other stages read the manifest')
    if args.game_root is None:args.game_root=native.GAME_ROOT
    if args.stage=='plan':plan(args);return
    run=(args.run_dir or Path(read(STORE/'latest.json')['run'])).resolve();m=read(run/'manifest.json')
    if args.stage=='status':
        if (run/'results.json').is_file():
            print(json.dumps(read(run/'results.json'), indent=2))
        else:
            report(run,m)
        return
    verify(run,m)
    if args.stage=='check':print('Offline hashes and protocol checked. No game/API actions.');return
    if args.stage=='api-check':check_api_access(m['api_provider']);return
    (run/'physics_evaluation').mkdir(exist_ok=True)
    try:
        with console.exclusive_runner(run):
            if args.stage=='smoke':smoke(run,m)
            else:run_campaign(run,m)
    except BaseException:
        m.update(status='stopped_or_error',error=traceback.format_exc());save(run,m);report(run,m);raise

if __name__=='__main__':main()

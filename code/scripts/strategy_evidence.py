"""Bounded, provenance-bearing facts and selective images for strategy reviews."""
import base64
from collections import defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import xml.etree.ElementTree as ET

import buildarena_adaptive as a
from evaluate_one_shot_matrix import file_path

NUMBER=r'[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?'
METRICS=('pass','num_blocks','max_height','elevation_change','effective_propulsion_force',
         'ballast_max_weight_at_threshold','hold_time','max_transport_distance',
         'water_cannon_active','water_cannon_inactive','total_mass','lateral_deviation')


def contained(path, root):
    path,root=file_path(path).resolve(),file_path(root).resolve()
    if not path.is_relative_to(root):raise ValueError('Evidence path escapes revision/capture root.')
    return path


def traces(revision):
    root=Path(revision['directory'])
    result=[]
    for path in sorted(root.rglob('*operations.jsonl')):
        contained(path,root)
        scope=path.parent.relative_to(root).as_posix()
        if path.name=='assembly_operations.jsonl':scope='assembly'
        if scope=='.':scope='machine'
        for line in path.read_text(encoding='utf-8').splitlines():
            row=json.loads(line)
            result.append(dict(scope=scope,file=str(path.relative_to(root)),**row))
    return result


def positions(text):
    result={}
    pattern=r'<ID\s+([^:>]+):\s*([^>]+)>\s*\nPosition:\s*\[([^\]]+)\]([^<]*)'
    for match in re.finditer(pattern,text):
        xyz=[float(v) for v in re.findall(NUMBER,match[3])]
        if len(xyz)!=3 or not all(math.isfinite(v) for v in xyz):continue
        # Directions can contain angle brackets; restrict lookup before next ID.
        tail=text[match.end(3):].split('<ID ',1)[0]
        direction=re.search(r'Pointing at <([^>]+)>',tail)
        info=dict(block_type=match[2].strip(),position=xyz,direction=direction[1] if direction else None)
        for key,pattern in (
            ('inlet',r'Inlet is at\s*\[([^\]]+)\]'),('outlet',r'outlet is at\s*\[([^\]]+)\]'),
            ('heating_center',r'Heating up a spherical area with radius\s+'+NUMBER+r'\s+around\s*\[([^\]]+)\]')):
            found=re.search(pattern,tail)
            if found:
                value=[float(v) for v in re.findall(NUMBER,found[1])]
                if len(value)==3 and all(math.isfinite(v) for v in value):info[key]=value
        radius=re.search(r'Heating up a spherical area with radius\s+('+NUMBER+')',tail)
        if radius:info['heating_radius']=float(radius[1])
        result[match[1].strip()]=info
    return result


def build_facts(revision, expanded=False):
    rows=traces(revision)
    snapshots=defaultdict(dict);failures=[];edits=[]
    for row in rows:
        output=str(row.get('output',''));scope=row['scope'];observed=positions(output)
        evidence_id=f"{scope}:operation:{row.get('index')}"
        if row.get('success') is False or any(s in output.lower() for s in ('operation failed','overlapping detected','restored to previous state')):
            failures.append(dict(evidence_id=evidence_id,scope=scope,operation=row.get('op'),index=row.get('index'),
                requested=row.get('requested_params'),tool_reported_success=row.get('success'),tool_output=output[-(6000 if expanded else 2200):]))
        if row.get('op')=='shift_block':
            params=row.get('requested_params',{});bid=str(params.get('block_id'))
            before=snapshots[scope].get(bid);after=observed.get(bid)
            if before and after:
                delta=[y-x for x,y in zip(before['position'],after['position'])]
                edits.append(dict(evidence_id=evidence_id,block_id=bid,scope=scope,requested_shift=params.get('shift_real'),
                    before=before['position'],after=after['position'],reported_delta=delta,
                    observation='No position change in tool text' if all(abs(x)<1e-6 for x in delta) else 'Position changed in tool text',
                    limitation='Printed positions may be rounded; this is not an independent physical transform measurement.'))
        if row.get('op')=='add_machine':
            edits.append(dict(evidence_id=evidence_id,scope=scope,operation='add_machine',
                              requested_shift=row.get('requested_params',{}).get('init_shift'),reported_positions=observed))
        snapshots[scope].update(observed)
    for path in sorted(Path(revision['directory']).rglob('execution.json')):
        data=a.read(path)
        if data.get('error'):
            failures.append(dict(evidence_id=str(path.relative_to(revision['directory'])),scope=path.parent.name,
                                 error=data['error'][-(6000 if expanded else 2200):]))
    components=[dict(name=c.get('name'),status=c.get('status'),error=c.get('error','')[-2500:]) for c in revision.get('components',[]) if c.get('error')]
    context=[]
    if expanded:
        wanted=[]
        for n,row in enumerate(rows):
            if row.get('success') is False or row.get('op') in ('shift_block','add_machine'):
                wanted.extend(range(max(0,n-3),min(len(rows),n+2)))
        if not wanted:wanted=list(range(max(0,len(rows)-8),len(rows)))
        for n in sorted(set(wanted))[-12:]:
            row=rows[n]
            context.append(dict(scope=row['scope'],file=row['file'],index=row.get('index'),op=row.get('op'),
                requested=row.get('requested_params'),executed=row.get('executed_params'),success=row.get('success'),
                output=str(row.get('output',''))[-2000:]))
    exported=None
    if revision.get('machine_bsg') and Path(revision['machine_bsg']).is_file():
        tree=ET.parse(revision['machine_bsg']).getroot()
        exported=dict(sha256=a.digest(revision['machine_bsg']),coordinate_frame='Raw BSG local transforms, Unity Y up; include Global transform before comparing world poses.',
            total_blocks=len(tree.findall('./Blocks/Block')),included_block_limit=60,
            global_position=tree.find('./Global/Position').attrib if tree.find('./Global/Position') is not None else None,
            global_rotation=tree.find('./Global/Rotation').attrib if tree.find('./Global/Rotation') is not None else None,
            blocks=[dict(type_id=b.get('id'),guid=b.get('guid'),position=b.find('./Transform/Position').attrib,
                         rotation=b.find('./Transform/Rotation').attrib if b.find('./Transform/Rotation') is not None else None)
                    for b in tree.findall('./Blocks/Block')[:60] if b.find('./Transform/Position') is not None],
            limitation='BSG GUID/type IDs are not construction A_/B_ IDs; no unsupported identity mapping is inferred.')
    return dict(construction_status=revision['status'],top_level_error=revision.get('error','')[-1800:],
                component_errors=components,failed_operations=failures[-8:],edit_observations=edits[-16:],
                total_failed_records=len(failures),total_edit_observations=len(edits),
                expanded_operation_context=context,
                geometry={k:dict(list(v.items())[:60]) for k,v in snapshots.items()},
                geometry_scope_counts={k:len(v) for k,v in snapshots.items()},geometry_included_limit_per_scope=60,
                exported_transforms=exported,
                coordinate_system='Construction tool coordinates, Z up; screenshots use Unity Y up.')


def contract_results(revision, facts=None):
    program=a.read(revision['design_path']);facts=facts or build_facts(revision)
    checks=[]
    for goal in program.get('repair_contract',[]):
        item=dict(goal=goal,status='unknown',evidence='No matching tool geometry in this revision.')
        geometry=facts['geometry'].get(goal['scope'],{}).get(str(goal['block_id']))
        if geometry:
            if goal['kind']=='position':
                error=math.dist(geometry['position'],goal['target'])
                item.update(status='met' if error<=goal.get('tolerance',.05) else 'not_met',
                            observed=geometry['position'],distance=error,evidence='Parsed tool position summary (not an independent physical measurement).')
            elif goal['kind']=='direction_contains' and geometry.get('direction'):
                item.update(status='met' if goal['target'].lower() in geometry['direction'].lower() else 'not_met',
                            observed=geometry['direction'],evidence='Exact substring test against tool direction text.')
        checks.append(item)
    return checks


def fingerprint(program):
    """Operational identity excludes descriptive notes; no repeat physics for prose edits."""
    def clean(x):
        if isinstance(x,dict):return {k:clean(v) for k,v in x.items() if k not in ('note','summary','checks','repair_notes','repair_contract','name')}
        if isinstance(x,list):return [clean(v) for v in x]
        return x
    # Component names are symbolic assembly references and must be retained.
    source={k:program[k] for k in ('operations','assembly_operations','control_config','control_sequence') if k in program}
    source['expected_parts']=program.get('expected_parts')
    if 'components' in program:source['components']=[dict(component_name=c['name'],operations=c['operations'],expected_parts=c.get('expected_parts')) for c in program['components']]
    return hashlib.sha256(json.dumps(clean(source),sort_keys=True,separators=(',',':')).encode()).hexdigest()


def trajectory_events(revision):
    path=Path(revision.get('csv_path',''))
    if not path.is_file():return []
    frames=defaultdict(list)
    for row in csv.reader(path.read_text(encoding='utf-8').splitlines()):
        if len(row)!=5:continue
        try:t,x,y,z=float(row[0]),float(row[2]),float(row[3]),float(row[4])
        except ValueError:continue
        if all(math.isfinite(v) for v in (t,x,y,z)):frames[t].append((x,y,z))
    if not frames:return []
    # Original scored CSV is construction XYZ: its Z column is vertical.
    samples=[]
    for t,points in sorted(frames.items()):
        center=[sum(p[k] for p in points)/len(points) for k in range(3)]
        spread=max(math.dist(p,center) for p in points)
        samples.append((t,max(p[2] for p in points),spread))
    return [dict(kind='maximum_tracked_height',seconds=max(samples,key=lambda p:p[1])[0]),
            dict(kind='maximum_tracked_spread',seconds=max(samples,key=lambda p:p[2])[0],
                 limitation='Spread is an observation-selection heuristic, not proof of joint breakage.')]


def inventory(revision):
    if revision is None:return []
    images=a.image_inventory(revision)
    for item in images:item['source_time']=0 if item['phase']=='before' else revision.get('duration_seconds')
    root=Path(revision['capture_dir'])
    for item in revision.get('during_capture',{}).get('images',[]):
        p=contained(item['path'],root)
        if a.digest(p)!=item['sha256']:raise ValueError('During image changed.')
        if p.read_bytes()[:8]!=b'\x89PNG\r\n\x1a\n':raise ValueError('During image is not PNG.')
        images.append(dict(item,revision=revision['index'],coordinate_system='Unity Y up; construction API Z up',source_time=item['observed_seconds']))
    return images


def bundles(revision, images, max_images=4):
    if not images:return {'TEXT_ONLY':[]}
    def get(phase,view):return next((i for i in images if i['phase']==phase and i['view']==view),None)
    def distinct(seq):
        result=[]
        for x in seq:
            if x and x['path'] not in {i['path'] for i in result}:result.append(x)
        return result[:4]
    geometry=distinct([get('before',v) for v in ('isometric','front','top')]+[get('after','isometric')])
    live=[i for i in images if i['phase']=='during' and i['view']=='isometric']
    events=trajectory_events(revision)
    picks=[]
    for event in events:
        if live:picks.append(min(live,key=lambda i:abs(i['source_time']-event['seconds'])))
    if len({p['path'] for p in picks})<2 and live:
        picks.extend([live[0],live[-1]])
    motion=distinct([get('before','isometric')]+distinct(picks)[:2]+[get('after','isometric')])
    alternate=distinct([get('before',v) for v in ('back','right','left')]+[get('after','front')])
    groups=dict(TEXT_ONLY=[],GEOMETRY=geometry,MOTION=motion,ALTERNATE=alternate)
    if max_images>4:
        if type(max_images) is not int or not 12<=max_images<=16:raise ValueError('Expanded image limit must be 12..16.')
        # Geometry and motion previews remain four tiles. GPT gets the original
        # full-size files, with all endpoint angles before temporal additions.
        full=[get(phase,view) for phase in ('before','after') for view in a.VIEWS]
        live_times=[]
        for item in distinct(picks)[:2]:
            if item['source_time'] not in live_times:live_times.append(item['source_time'])
        for t in sorted(live_times):
            for view in ('isometric','front'):
                full.append(next((i for i in images if i['phase']=='during' and i['view']==view and i['source_time']==t),None))
        unique=[]
        for item in full:
            if item and item['path'] not in {i['path'] for i in unique}:unique.append(item)
        groups['FULL_CONTEXT']=unique[:max_images]
    return groups


def resources(manifest,number):
    used=sum(r.get('model')==a.model_for(manifest) for r in manifest.get('requests',[]))
    remaining=max(0,manifest['max_rounds']-used)
    current=number<=manifest['max_rounds'] and remaining>0
    return dict(current_review=number,max_reviews=manifest['max_rounds'],
        remaining_after_this_review=max(0,manifest['max_rounds']-number),
        max_gpt_repair_calls=manifest['max_rounds'],gpt_repair_calls_used=used,
        repair_calls_remaining_including_this_review=remaining,
        can_repair_in_this_review=current,can_test_current_repair=current,
        completed_physics_tests=sum(r['status']=='evaluated' for r in manifest['revisions']),
        allow_abandon=manifest.get('allow_abandon',True),
        clarification='Zero later reviews does not remove the repair and physical test available in this review. External/API infrastructure failures still stop execution.')


def sheet(directory,name,images):
    from PIL import Image,ImageOps,ImageDraw
    if not images:return None
    if len(images)>4:raise ValueError('Contact sheet exceeds four tiles.')
    directory=Path(directory);directory.mkdir(parents=True,exist_ok=True)
    out=directory/(name+'.png');side=288;caption=42
    canvas=Image.new('RGB',(side*2,(side+caption)*2),(235,235,235));draw=ImageDraw.Draw(canvas)
    for n,item in enumerate(images):
        p=Path(item['path'])
        if a.digest(p)!=item['sha256']:raise ValueError('Image changed before sheet creation.')
        with Image.open(file_path(p)) as source:
            tile=ImageOps.contain(source.convert('RGB'),(side,side))
        x=(n%2)*side;y=(n//2)*(side+caption)
        canvas.paste(tile,(x+(side-tile.width)//2,y))
        label=f"r{item['revision']} {item['phase']} {item['view']} t={item.get('source_time','?')}"
        draw.text((x+4,y+side+3),label,fill='black')
    on_disk = file_path(out)
    if on_disk.exists():
        import io
        buffer=io.BytesIO();canvas.save(buffer,format='PNG')
        if on_disk.read_bytes()!=buffer.getvalue():raise ValueError('Existing different contact sheet preserved.')
    else:canvas.save(on_disk)
    return dict(path=str(out),sha256=a.digest(out),source_images=images,width=canvas.width,height=canvas.height)


def image_part(item,detail='high'):
    path=Path(item['path'])
    if a.digest(path)!=item['sha256']:raise ValueError('Selected image changed before upload.')
    return dict(type='image_url',image_url=dict(url='data:image/png;base64,'+base64.b64encode(file_path(path).read_bytes()).decode(),detail=detail))


def make_review_evidence(run,manifest,number,expanded=False,include_previews=True,include_legacy_bundles=True):
    current=manifest['revisions'][-1]
    tested=next((r for r in reversed(manifest['revisions']) if r['status']=='evaluated'),None)
    facts=build_facts(current,expanded)
    images=inventory(tested)
    expanded_images=manifest.get('repair_image_policy')=='expanded_context_v1'
    groups = (bundles(tested, images, max_images=manifest.get('max_sol_images',16) if expanded_images else 4)
              if include_legacy_bundles else {'TEXT_ONLY': []})
    directory=Path(run)/'reviews'/f'review_{number:02}'
    directory.mkdir(parents=True,exist_ok=True)
    previews=[]
    for name in ('GEOMETRY','MOTION'):
        if include_previews and groups.get(name):previews.append(sheet(directory,name.lower()+'_preview',groups[name]))
    state=dict(task=manifest['task'],category=manifest['category'],level=manifest['level'],
        program_summary=a.program_summary(a.read(current['design_path'])),
        current_revision=current['index'],construction=facts,repair_contract_results=contract_results(current,facts),
        inspection_available=bool(traces(current)),
        last_repair_claims=a.read(current['design_path']).get('repair_notes'),
        resources=resources(manifest,number),
        history=[dict(revision=r['index'],status=r['status'],metrics={k:v for k,v in r.get('analysis',{}).items() if k in METRICS},
                      contract_results=contract_results(r)) for r in manifest['revisions']],
        available_image_bundles={k:[dict(phase=i['phase'],view=i['view'],revision=i['revision'],time=i.get('source_time'),sha256=i['sha256']) for i in v] for k,v in groups.items()},
        limitations=['Geometry observations are tool text; exact transforms can need separate verification.',
                      'Before/after time labels are nominal endpoints; during times use observer ticks/100 and can differ from Lua callback timing.',
                      'Heating flags are not direct proof of firing. Images cannot establish hidden thermal contact or joint forces.',
                      'No height gain alone is not proof of no useful subgoal progress. Decision probabilities are not calibrated physical success probabilities.'])
    if tested:state['last_valid_physics']=dict(revision=tested['index'],metrics={k:v for k,v in tested['analysis'].items() if k in METRICS},
                            coverage=tested['telemetry'],events=trajectory_events(tested) if include_legacy_bundles else [],
                            during_available=any(i['phase']=='during' for i in images),
                            during_warnings=tested.get('during_capture',{}).get('warnings',[]))
    a.write(directory/('expanded_evidence.json' if expanded else 'evidence.json'),state)
    if include_legacy_bundles:
        a.write(directory/'image_selection.json',dict(available_count=len(images),bundles=groups,jev_previews=previews,
            policy=('GPT receives all six before/six after views and up to four selected during frames, capped at sixteen; Jev <=2 four-tile sheets.' if expanded_images else 'Max two contact sheets for Jev and four selected full frames for GPT.')+' No image synthesis; labels and resizing only.'))
    return state,groups,previews

"""Strategy/evidence/image-budget tests; no actual API or Windows input."""
from contextlib import ExitStack
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/scripts'))
import buildarena_adaptive as a
import strategy_evidence as e
import strategy_workflow as w
import local_config
import adaptive_game


def program(angle=0):
    return dict(name='fixture',summary='Offline test fixture',expected_parts=1,
        operations=[dict(op='start',params={'init_rotation':[0,0,angle]}),dict(op='get_machine_summary',params={})],
        repair_notes=dict(diagnosis='fixture',evidence_basis=[],changed_components=[],expected_observable_effect=[],uncertainties=[]),
        repair_contract=[dict(scope='machine',block_id='1',kind='position',target=[0,0,0],tolerance=.05)])


def decision(sent,strategy='LOCAL_REPAIR',bundle='TEXT_ONLY'):
    answers={}
    for key,q in sent['questions'].items():
        choice=strategy if key=='strategy' else bundle if key=='evidence_bundle' else next(iter(q['criteria']))
        n=len(q['criteria']);answers[key]=dict(choice=choice,probabilities={k:1/n for k in q['criteria']})
    return {'answers':answers}


class StrategyTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(dir=ROOT/'outputs');self.addCleanup(self.temp.cleanup)
        self.run=Path(self.temp.name);(self.run/'combined_prompt.txt').write_text('Fixture original prompt.')
        self.initial=self.revision(0,'evaluated')
        self.manifest=dict(status='physics_ready_for_review',task='Fixture',category='lift',level='hard',seed_id='fixture',
            model=a.MODEL,max_rounds=3,max_tokens=1024,max_jev_requests=6,max_sol_images=4,max_jev_preview_images=2,
            decision_policy='strategy_v2',reviews_used=0,reviews=[],requests=[],revisions=[self.initial],
            planned_text_bytes=100,prices={a.MODEL:dict(input='.000002',output='.00001',cache_write='.000002',source='fixture',checked='fixture'),
            a.DECIDER:dict(input='.000000042',source='fixture',checked='fixture')})
        a.save(self.run,self.manifest)

    def revision(self,index,status='prepared'):
        directory=self.run/f'r{index}';directory.mkdir(exist_ok=True)
        a.write(directory/'design.json',program(index))
        return dict(index=index,id=f'fixture{index}',status=status,parts=1,directory=str(directory),design_path=str(directory/'design.json'),
                    analysis={'pass':False,'max_height':1} if status=='evaluated' else {},telemetry={})

    def image(self,name,phase='before',view='isometric',time=0):
        from PIL import Image
        p=self.run/(name+'.png');Image.new('RGB',(64,64),'orange').save(p)
        return dict(path=str(p),sha256=a.digest(p),phase=phase,view=view,source_time=time,revision=0)

    def execute(self,*,inspect=False,abandon=False,pass_at=None,duplicate=False):
        calls=[]
        def requested(run,m,name,endpoint,sent,key):
            calls.append(name);m['requests'].append(dict(name=name,model=sent['model']))
            if name.endswith('_sol'):return {'fixture':True}
            action='ABANDON' if abandon else 'INSPECT_EVIDENCE' if inspect and not name.endswith('_inspection') else 'LOCAL_REPAIR'
            return decision(sent,action)
        count=[0]
        def repaired(*args):
            count[0]+=1;return program(0 if duplicate else count[0])
        def built(run,m,index,design):
            rev=self.revision(index);a.write(Path(rev['design_path']),design);m['revisions'].append(rev);return rev
        def score(run,rev):rev.update(status='evaluated',analysis={'pass':rev['index']==pass_at,'max_height':100 if rev['index']==pass_at else 1},telemetry={})
        with (patch.object(a,'verify'),patch.object(a,'print_estimate'),patch.object(local_config,'get_openrouter_api_key',return_value='offline-key'),
              patch.object(adaptive_game,'AdaptiveGame') as game,patch.object(a,'request',side_effect=requested),
              patch.object(a,'parse_repair',side_effect=repaired),patch.object(a,'build_revision',side_effect=built),
              patch.object(a,'score_revision',side_effect=score),patch.object(a,'image_inventory',return_value=[]),
              patch.object(e,'make_review_evidence',return_value=({}, {'TEXT_ONLY':[]},[]))):
            w.run_strategy(self.run,game_ready=True)
        return a.read(self.run/'manifest.json'),calls,game.return_value.__enter__.return_value.evaluate.call_count

    def test_early_success_after_first_repair_stops(self):
        m,calls,physics=self.execute(pass_at=1)
        self.assertEqual((m['status'],m['reviews_used'],len(calls),physics),('passed',1,2,1))

    def test_three_round_cap_and_third_repair_is_physically_scored(self):
        m,calls,physics=self.execute()
        self.assertEqual((m['status'],m['reviews_used'],len(calls),physics),('round_limit',3,6,3))

    def test_inspection_adds_at_most_one_followup_per_round(self):
        m,calls,physics=self.execute(inspect=True)
        self.assertEqual((m['reviews_used'],len(calls),physics),(3,9,3))
        self.assertEqual(sum(x.endswith('_inspection') for x in calls),3)
        self.assertTrue(all(r.get('inspection') for r in m['reviews']))

    def test_abandon_stops_without_gpt_or_physics(self):
        m,calls,physics=self.execute(abandon=True)
        self.assertEqual((m['status'],len(calls),physics),('abandoned',1,0))

    def test_prose_only_repair_never_repeats_same_physics(self):
        m,calls,physics=self.execute(duplicate=True)
        self.assertEqual((len(calls),physics),(6,0))
        self.assertTrue(all('Operationally unchanged' in r['repair_error'] for r in m['reviews']))

    def test_failed_operation_and_false_success_text_are_included(self):
        d=Path(self.initial['directory'])/'engine';d.mkdir()
        rows=[dict(index=9,op='twist_block',success=False,requested_params={'block_id':4,'angle':90},output='Overlapping detected between block 4 and block 2')]
        (d/'operations.jsonl').write_text('\n'.join(json.dumps(x) for x in rows))
        (Path(self.initial['directory'])/'assembly_operations.jsonl').write_text(json.dumps(dict(index=2,op='add_machine',success=True,output='Operation failed! restored to previous state')))
        facts=e.build_facts(self.initial)
        self.assertEqual(len(facts['failed_operations']),2)
        self.assertIn('twist_block',[x['operation'] for x in facts['failed_operations']])
        self.assertTrue(e.build_facts(self.initial,expanded=True)['expanded_operation_context'])

    def test_geometry_and_no_shift_delta_are_observations_with_limitations(self):
        text='<ID 1: Torch>\nPosition: [1., 0., 2.]\nPointing at <straight down>\nHeating up a spherical area with radius 0.3 around [1.0,0.0,1.0]'
        rows=[dict(index=1,op='get_block_details',output=text),dict(index=2,op='shift_block',requested_params={'block_id':1,'shift_real':[0,0,-.2]},output=text)]
        (Path(self.initial['directory'])/'operations.jsonl').write_text('\n'.join(json.dumps(x) for x in rows))
        facts=e.build_facts(self.initial)
        self.assertEqual(facts['geometry']['machine']['1']['direction'],'straight down')
        self.assertEqual(facts['geometry']['machine']['1']['heating_center'],[1,0,1])
        self.assertEqual(facts['geometry']['machine']['1']['heating_radius'],.3)
        self.assertEqual(facts['edit_observations'][0]['reported_delta'],[0,0,0])
        self.assertIn('rounded',facts['edit_observations'][0]['limitation'])

    def test_contract_checks_met_not_met_and_unknown(self):
        p=program();p['repair_contract']=[dict(scope='machine',block_id='1',kind='position',target=[1,2,3]),
            dict(scope='machine',block_id='1',kind='direction_contains',target='up'),
            dict(scope='engine',block_id='absent',kind='position',target=[0,0,0])]
        a.write(Path(self.initial['design_path']),p)
        facts={'geometry':{'machine':{'1':{'position':[1,2,3],'direction':'straight down'}}}}
        self.assertEqual([x['status'] for x in e.contract_results(self.initial,facts)],['met','not_met','unknown'])

    def test_contract_rejects_nonfinite_positions_and_invalid_scopes(self):
        for goal in (dict(scope='machine',block_id=1,kind='position',target=[0,0,float('nan')]),dict(scope='eval',block_id=1,kind='position',target=[0,0,0])):
            p=program();p['repair_contract']=[goal]
            with self.assertRaises(ValueError):w.validate_contract(p)

    def test_fingerprint_ignores_prose_but_not_effective_operations(self):
        p=program();q=program();q['summary']='new claim';q['operations'][0]['params']['note']='new note'
        self.assertEqual(e.fingerprint(p),e.fingerprint(q))
        self.assertNotEqual(e.fingerprint(p),e.fingerprint(program(90)))
        q['expected_parts']=2
        self.assertNotEqual(e.fingerprint(p),e.fingerprint(q))

    def test_selects_at_most_four_originals_and_includes_during_timepoints(self):
        images=[self.image('before_'+v,'before',v) for v in a.VIEWS]
        images += [self.image('during_'+str(t)+'_'+v,'during',v,t) for t in (5,10,15,20,25) for v in a.VIEWS]
        images += [self.image('after_'+v,'after',v,30) for v in a.VIEWS]
        with patch.object(e,'trajectory_events',return_value=[{'seconds':12},{'seconds':24}]):groups=e.bundles(self.initial,images)
        self.assertTrue(all(len(x)<=4 for x in groups.values()))
        self.assertEqual([i['source_time'] for i in groups['MOTION']],[0,10,25,30])
        self.assertEqual(len(groups['GEOMETRY']),4)

    def test_expanded_images_keep_all_endpoint_angles_and_two_during_checkpoints(self):
        images=[self.image('before_'+v,'before',v) for v in a.VIEWS]
        images += [self.image('during_'+str(t)+'_'+v,'during',v,t) for t in (5,10,15,20,25) for v in a.VIEWS]
        images += [self.image('after_'+v,'after',v,30) for v in a.VIEWS]
        with patch.object(e,'trajectory_events',return_value=[{'seconds':12},{'seconds':24}]):
            groups=e.bundles(self.initial,images,max_images=16)
        full=groups['FULL_CONTEXT']
        self.assertEqual(len(full),16)
        self.assertEqual(len({i['path'] for i in full}),16)
        for phase in ('before','after'):
            self.assertEqual({i['view'] for i in full if i['phase']==phase},set(a.VIEWS))
        during=[i for i in full if i['phase']=='during']
        self.assertEqual({i['source_time'] for i in during},{10,25})
        self.assertEqual({i['view'] for i in during},{'isometric','front'})
        self.assertEqual(len(during),4)
        self.assertTrue(all(i in images for i in full))
        self.assertEqual(len(groups['GEOMETRY']),4)  # Jev preview sheet remains bounded.

    def test_expanded_endpoints_only_and_no_images_have_honest_fallbacks(self):
        images=[self.image(phase+'_'+v,phase,v) for phase in ('before','after') for v in a.VIEWS]
        groups=e.bundles(self.initial,images,max_images=16)
        self.assertEqual(len(groups['FULL_CONTEXT']),12)
        self.assertEqual(e.bundles(None,[],max_images=16),{'TEXT_ONLY':[]})

    def test_new_policy_disables_abandon_and_makes_rich_visual_context_mandatory(self):
        self.manifest.update(w.plan_settings(3))
        full=[self.image('context_'+str(i)) for i in range(16)]
        groups={'TEXT_ONLY':[],'MOTION':full[:4],'FULL_CONTEXT':full}
        sent=w.payload({},groups,[],self.manifest)
        self.assertNotIn('ABANDON',sent['questions']['strategy']['criteria'])
        self.assertNotIn('evidence_bundle',sent['questions'])
        self.assertEqual(sent['state']['fixed_evidence_bundle'],'FULL_CONTEXT')
        selected=w.parse_decision(decision(sent),sent)
        payload,chosen=w.repair_payload(self.run,self.manifest,selected,{},groups,self.initial)
        self.assertEqual(len(chosen),16)
        self.assertEqual(sum(p['type']=='image_url' for p in payload['messages'][0]['content']),16)
        self.assertTrue(all(p['image_url']['url'].startswith('data:image/png;base64,') for p in payload['messages'][0]['content'] if p['type']=='image_url'))
        with self.assertRaisesRegex(ValueError,'silently reduced'):
            w.repair_payload(self.run,self.manifest,dict(selected,evidence_bundle='TEXT_ONLY'),{},groups,self.initial)
        invalid=decision(sent);invalid['answers']['strategy']['choice']='ABANDON'
        with self.assertRaisesRegex(ValueError,'Invalid strategy'):
            w.parse_decision(invalid,sent)
        with self.assertRaisesRegex(ValueError,'cap exceeded'):
            w.repair_payload(self.run,self.manifest,selected,{},dict(groups,FULL_CONTEXT=full+[full[0]]),self.initial)

    def test_last_review_explicitly_retains_its_repair_and_test(self):
        self.manifest.update(w.plan_settings(3))
        self.manifest['requests']=[dict(model=a.MODEL),dict(model=a.MODEL),dict(model=a.DECIDER)]
        budget=e.resources(self.manifest,3)
        self.assertEqual(budget['remaining_after_this_review'],0)
        self.assertEqual(budget['repair_calls_remaining_including_this_review'],1)
        self.assertEqual(budget['gpt_repair_calls_used'],2)
        self.assertTrue(budget['can_repair_in_this_review'])
        self.assertTrue(budget['can_test_current_repair'])
        self.assertFalse(budget['allow_abandon'])

    def test_no_abandon_profile_can_pass_on_third_repair_and_still_stops_early(self):
        self.manifest.update(w.plan_settings(3))
        m,calls,physics=self.execute(pass_at=3)
        self.assertEqual((m['status'],m['reviews_used'],physics),('passed',3,3))

    def test_abandon_is_only_available_when_explicitly_enabled_for_new_profiles(self):
        self.manifest.update(w.plan_settings(3,allow_abandon=True))
        sent=w.payload({}, {'TEXT_ONLY':[]},[],self.manifest)
        self.assertIn('ABANDON',sent['questions']['strategy']['criteria'])

    def test_contact_sheet_keeps_source_provenance_and_refuses_changed_image(self):
        item=self.image('real_fixture');out=e.sheet(self.run/'previews','geometry',[item])
        self.assertEqual((out['width'],out['height']),(576,660))
        self.assertEqual(out['source_images'],[item])
        Path(item['path']).write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError,'changed'):e.image_part(item)

    def test_jev_receives_no_more_than_two_previews_and_no_inspection_loop(self):
        previews=[self.image('sheet_'+str(i)) for i in range(3)]
        sent=w.payload({}, {'TEXT_ONLY':[]},previews,self.manifest,inspected=True)
        self.assertEqual(len(sent['state']['preview_images']),2)
        self.assertNotIn('INSPECT_EVIDENCE',sent['questions']['strategy']['criteria'])
        self.assertNotIn('evidence_bundle',sent['questions'])
        self.assertNotIn('RESTORE_BEST',sent['questions']['strategy']['criteria'])
        empty=w.payload({'inspection_available':False},{'TEXT_ONLY':[]},[],self.manifest)
        self.assertNotIn('INSPECT_EVIDENCE',empty['questions']['strategy']['criteria'])

    def test_unsupported_action_or_bundle_is_rejected(self):
        sent=w.payload({}, {'TEXT_ONLY':[]},[],self.manifest)
        body=decision(sent);body['answers']['strategy']['choice']='CALL_UNLIMITED_MODELS'
        with self.assertRaises(ValueError):w.parse_decision(body,sent)
        with self.assertRaises(ValueError):w.repair_payload(self.run,self.manifest,{'evidence_bundle':'MISSING'}, {},{},self.initial)

    def test_selected_gpt_images_are_encoded_and_labelled_without_other_views(self):
        images=[self.image('frame_'+str(i),'during','isometric',5*i) for i in range(4)]
        sent,selected=w.repair_payload(self.run,self.manifest,{'strategy':'LOCAL_REPAIR','evidence_bundle':'MOTION'}, {},{'MOTION':images},self.initial)
        parts=sent['messages'][0]['content']
        self.assertEqual(sum(x['type']=='image_url' for x in parts),4)
        self.assertEqual(selected,images)
        sent,_=w.repair_payload(self.run,self.manifest,{'strategy':'LOCAL_REPAIR','evidence_bundle':'TEXT_ONLY'}, {},{'TEXT_ONLY':[]},self.initial)
        self.assertEqual(len(sent['messages'][0]['content']),1)

    def test_restore_base_is_an_earlier_tested_revision(self):
        self.manifest['revisions'].append(self.revision(1,'construction_failed'))
        self.assertEqual(w.best_previous(self.manifest)['index'],0)
        self.manifest['revisions'][0]['status']='construction_failed'
        self.assertIsNone(w.best_previous(self.manifest))

    def test_jev_six_request_cap_does_not_expand_gpt_three_repair_cap(self):
        self.manifest['requests']=[dict(model=a.DECIDER)]*6
        with patch('httpx.Client') as client:
            with self.assertRaisesRegex(ValueError,'request limit'):a.request(self.run,self.manifest,'new_jev','fixture',{'model':a.DECIDER},'offline-key')
        client.assert_not_called()
        self.manifest['requests']=[dict(model=a.MODEL)]*3
        with self.assertRaisesRegex(ValueError,'request limit'):a.request(self.run,self.manifest,'new_sol','fixture',{'model':a.MODEL},'offline-key')


if __name__=='__main__':unittest.main()

import copy
import json
import sys
import tempfile
import unittest
from contextlib import nullcontext
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import bounded_openrouter
import run_transport_agent as campaign
import transport_agent_policy as policy
import transport_agent_review as meta

a = campaign.a


class TransportAgentTests(unittest.TestCase):
    def test_live_runner_wiring_for_retrieval_build_repair_and_learning(self):
        from test_sol_lift_skills import SkillTests
        from collections import Counter
        original=campaign.runner.experiment
        stages=Counter()
        def exercise(run):
            def capture(stage,text,facts,frames):
                stages[stage]+=1
                return policy.apply(policy.DEFAULT,stage,text,facts,frames)
            return original(run,policy=capture)
        with patch.object(campaign.runner,'experiment',side_effect=exercise):
            SkillTests().exercise_campaign(campaign.BUILDER,2,inherited=True,category='transport')
        for stage in ('retrieve','initial','repair','learn'):
            self.assertGreater(stages[stage],0)

    def test_late_runtime_error_rolls_back_for_remaining_hooks(self):
        with tempfile.TemporaryDirectory() as tmp:
            run=Path(tmp)
            bad=copy.deepcopy(policy.DEFAULT)
            bad['code']='if stage == "repair":\n    text = facts["absent"]\n'+policy.BASE
            bad['prompts']['initial']='child active'
            apply=meta.hook(bad,run,[policy.DEFAULT])
            self.assertIn('child active',apply('initial','base',{},[])[0])
            self.assertEqual(apply('repair','base',{},[]),('base',[]))
            self.assertEqual(apply('initial','base',{},[]),('base',[]))
            self.assertEqual(a.read(run/'policy_rollback.json')['active'],meta.version_id(policy.DEFAULT))

    def test_code_changes_which_captioned_images_are_sent(self):
        v=copy.deepcopy(policy.DEFAULT)
        v['code']='if stage == "repair":\n    indices = indices[1:]\n'+policy.BASE
        v['prompts']['repair']='Check the chassis.'
        msg,idx=policy.apply(v,'repair','base',{},[{},{}])
        parts=campaign.runner.strategy.transform_frames(
            ['old','caption0','png0','caption1','png1'],msg,idx)
        self.assertEqual(parts,[dict(type='text',text='base\nCheck the chassis.'),'caption1','png1'])
        for code in ('import os\n'+policy.BASE,'return {"text":text,"indices":[1,1]}','while True:\n    pass'):
            v['code']=code
            with self.assertRaises(policy.PolicyError):
                policy.apply(v,'repair','base',{},[{},{}])

    def test_sol_tool_loop_reads_replays_edits_code_and_uses_promoted_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            run=root/'run'
            parent=copy.deepcopy(policy.DEFAULT)
            meta.hook(parent,run)('initial','construct',{},[])
            a.write(run/'summary.json',dict(final_passes=0))
            code='if stage == "review":\n    text = text + " Check invalid replies first."\n'+policy.BASE
            seq=iter([('read','summary.json',''),('edit','code',code),
                      ('test','',''),('finish','','Inspect the failed parse in summary.json')])
            def ask(directory,instruction,brief,schema,key,*,model,image):
                self.assertEqual(model,'openai/gpt-6.1-sol')
                k,t,v=next(seq)
                return dict(action=k,target=t,value=v,offset=0)
            first=meta.review(root/'r1',run,parent,{},'',ask)
            self.assertTrue(first['submitted'])
            self.assertIn('final_passes',a.read(root/'r1/s1/tool.json')['result'])
            def followup(directory,instruction,*args,**kw):
                self.assertIn('Check invalid replies first.',instruction)
                return dict(action='finish',target='',value='retain',offset=0)
            second=meta.review(root/'r2',run,first['candidate'],{},'',followup)
            self.assertFalse(second['submitted'])
            self.assertEqual(first,meta.review(root/'r1',run,parent,{},'',None))

    def test_historical_gpt5_generation_failure_real_parser_and_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            m=campaign.prepare(root,1)
            v=copy.deepcopy(policy.DEFAULT)
            v['prompts']['initial']='Test complete JSON.'
            response=a.read(campaign.SEED/'design_01/initial_generation/response.json')
            def fake_post(url,payload,*args,**kwargs):
                self.assertEqual(payload['model'],'gpt-5')
                self.assertIn('Test complete JSON.',payload['messages'][0]['content'])
                return 200,json.dumps(response)
            with patch.object(a,'STORE',root), \
                 patch.object(campaign.runner.game_profile,'use',return_value=nullcontext()), \
                 patch.object(campaign.batch,'check_observer'), \
                 patch.object(campaign.experiment_api,'api_key',return_value='test-only-key'), \
                 patch.object(campaign.runner.skills,'ask',return_value={'selected':[]}), \
                 patch.object(bounded_openrouter,'post_json',side_effect=fake_post) as http:
                run=campaign.stage(root,'main01',root/'seed',v,m['seeds'][0][:1])
                self.assertEqual(campaign.design_summary(run)['designs'][0]['status'],'generation_failed')
                self.assertEqual(len(list((run/'hook_inputs').glob('*/*.json'))),2)
                self.assertTrue((run/'design_01/initial_generation/error.txt').exists())
                campaign.stage(root,'main01',root/'seed',v,m['seeds'][0][:1])
                self.assertEqual(http.call_count,1)
            self.assertEqual(a.digest(root/'seed/library.json'),a.digest(run/'library.json'))

    def test_promotion_and_tie_keep_correct_parent_and_library(self):
        self.exercise_lineage(False)

    def test_review_only_change_is_judged_on_the_agent_it_produces(self):
        self.exercise_lineage(True)

    def exercise_lineage(self,review_only):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            m=campaign.prepare(root,2)
            received={}
            def stage(root,name,source,version,seeds):
                received[name]=(source,version,seeds)
                run=root/name
                run.mkdir()
                meta.hook(version,run)('initial','construct',{},[])
                won=name=='child01'
                summary=dict(initial_passes=int(won),final_passes=int(won),designs=[
                    dict(status='passed' if won else 'generation_failed') for _ in seeds])
                a.write(run/'summary.json',summary)
                a.write(run/'batch.json',dict(jobs=[{} for _ in seeds]))
                a.write(run/'skill_results.json',dict(skill_count=9,learned_pairs=13,
                         builder_calls=1,skill_model_calls=1,estimated_token_cost_usd='0'))
                return run
            def review(root,run,parent,context,key):
                child=copy.deepcopy(parent)
                if review_only and root.name.startswith('probe'):
                    child['prompts']['initial']+=parent['prompts']['review']
                else:
                    child['prompts']['review']+=' inspect parser'
                    if review_only:
                        a.write(root/'s2/replay.json',[dict(stage='review',changed=True)])
                    else:
                        child['prompts']['initial']+=' edit'
                return dict(candidate=child,submitted=True,reason='observed malformed JSON')
            campaign.run_campaign(root,m,stage,review,key='fixture')
            rows=m['history']
            self.assertTrue(rows[0]['promoted'])
            self.assertFalse(rows[1]['promoted'])
            self.assertEqual(rows[0]['active'],rows[1]['active'])
            if review_only:
                self.assertEqual(rows[0]['comparison']['target'],'agents produced by the two reviewers')
                self.assertNotEqual(rows[0]['comparison']['tested_versions'][1],rows[0]['active'])
            self.assertEqual(received['main02'][1],campaign.load_version(root,rows[0]['active']))
            self.assertEqual(received['parent01'][2],received['child01'][2])
            self.assertEqual(received['child01'][0],received['main02'][0])
            self.assertEqual(campaign.load_version(root,m['base']),policy.DEFAULT)
            campaign.run_campaign(root,m,None,None,key='fixture')


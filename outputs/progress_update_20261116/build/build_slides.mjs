export function build(p,d,h) {
  p.slides.keep([]);
  p.theme.defaultFont='Arial';
  const C={ink:'#162C45', muted:'#4C5D70', accent:'#096E68', pale:'#E9F3F2', stripe:'#F3F6F9', risk:'#9F3D24', riskBg:'#FBEFE8'};
  const text=(s,value,x,y,w,ht,size=27,bold=false,color=C.ink)=>{
    const shape=s.shapes.add({geometry:'textbox',position:{left:x,top:y,width:w,height:ht},fill:'none',line:{fill:'none',width:0}});
    shape.text=value;shape.text.style={typeface:'Arial',fontSize:size,bold,color,autoFit:'none',wrap:'word',insets:0};
    return shape;
  };
  const slide=(title,subtitle,notes)=>{
    const s=p.slides.add({width:1280,height:720});s.background.fill='#FFFFFF';
    text(s,title,64,42,1152,62,43,true);
    if(subtitle)text(s,subtitle,64,106,1152,42,21,false,C.muted);
    s.speakerNotes.text=notes;
    return s;
  };
  const bullets=(s,items,y,size=29,spacing=16,ht=280)=>{
    const shape=text(s,'',72,y,1132,ht,size);
    shape.text=h.makeNativeBulletParagraphs(items,{marginLeftPoints:20,hangingPoints:10,spaceAfterPoints:spacing});
    shape.text.style={typeface:'Arial',fontSize:size,color:C.ink,autoFit:'none',insets:0};
    return shape;
  };
  const table=(s,values,y,widths,height,font=23)=>{
    const t=s.tables.add({rows:values.length,columns:values[0].length,left:64,top:y,width:1152,height,columnWidths:widths,values});
    t.borders.assign({style:'solid',fill:'#D7DFE6',width:0.65});
    t.cells.block({row:0,column:0,rowCount:values.length,columnCount:values[0].length}).assign({
      textStyle:{typeface:'Arial',fontSize:font,color:C.ink},margins:{left:10,right:10,top:8,bottom:8},anchor:'center'});
    for(let r=0;r<values.length;r++)for(let c=0;c<values[0].length;c++){
      const cell=t.getCell(r,c);
      cell.text.style={typeface:'Arial',fontSize:r===0?font-1:font,bold:r===0,color:r===0?'#FFFFFF':C.ink,
        alignment:c===0?'left':'center',verticalAlignment:'middle'};
      cell.fill=r===0?C.ink:(r%2===0?C.stripe:'#FFFFFF');
    }
    return t;
  };
  const fmt=(v,n=1)=>Number(v).toLocaleString('en-US',{minimumFractionDigits:n,maximumFractionDigits:n});
  const task=t=>({lift:'Lift',support:'Support',transport:'Transport'})[t];
  const lvl=l=>({soft:1,medium:2,hard:3})[l];
  const src=d.source_paths;
  const baseNotes=`Local standalone Besiege 1.90 and original scorers. All success rates retain the requested denominator, including unbuildable outputs. Independent starting programs do not share repair history. Only within-design inference-time refinement is implemented. Sources: ${src.current}/campaign.json and nested batch/child manifests. Read-only audit: data.json, 84 raw/CSV hash pairs verified across fresh plus reused trajectories.`;

  // 1. Summary, without a separate cover.
  let s=slide('BuildArena progress update','16 November 2026',baseNotes);
  text(s,'GPT-only repair reaches 80% success',64,178,1152,64,48,true,C.accent);
  bullets(s,[
    '32/40 fresh designs passed, up from 21/40 before repair',
    'All 15 Support designs passed. Transport Level 2 remains 0/5',
    'API cost $8.19. GPT-5 campaign awaits execution'
  ],286,29,19,230);
  text(s,'Protocol: GPT-6.1 Sol, one initial generation, up to three repairs, early stop on pass',64,576,1152,58,23);
  text(s,'Full nine-setting total: 36/45, including five reused Lift Level 3 designs',64,653,1152,34,20,false,C.muted);

  // 2. Full task table, historical and current starts clearly distinguished.
  s=slide('Results across all nine settings','Success columns show percentages. Five designs per setting.',baseNotes+` Earlier one-shot baseline: ${src.old_matrix}/physics_evaluation/evaluation.json and paper_comparison.md. Earlier prompts and starts differ. Current initial/final use the same starts. Lift L3 imports the completed Nov 13 GPT-only control.`);
  const rows=[['Task / level','Earlier\nsuccess','Initial\nsuccess','Final\nsuccess','Final\nparts','Final\nindicator','Mean\nrepairs']];
  for(const g of d.groups)rows.push([`${task(g.category)} L${lvl(g.level)}${g.origin==='historical_reuse'?'*':''}`,
      `${g.old_oneshot_success}%`,`${g.initial_passes*20}%`,`${g.success_percent}%`,fmt(g.mean_final_parts),fmt(g.mean_indicator,g.category==='lift'&&g.level==='soft'?2:1),fmt(g.mean_repairs)]);
  const all=table(s,rows,157,[212,145,145,145,140,195,170],440,22);
  for(let r=1;r<rows.length;r++){
    all.getCell(r,3).fill=d.groups[r-1].success_percent===0?C.riskBg:C.pale;
    all.getCell(r,3).text.style={bold:true,color:d.groups[r-1].success_percent===0?C.risk:C.accent};
  }
  text(s,'Indicator: Lift L1 TWR, Lift L2–3 maximum height, Support maximum load, Transport displacement',64,635,1152,29,18,false,C.muted);
  text(s,'* Reused Nov 13 result. Earlier one shot uses different starts/prompts. Two unbuilt final Transport L2 outputs count as zero.',64,676,1152,35,17,false,C.muted);

  // 3. Cost and marginal benefit of current same-start repairs.
  s=slide('Transport uses most of the repair budget','Fresh designs only. Initial and final outcomes use the same starts.',baseNotes+` All costs include initial generation and repairs, exclude the historical Lift L3 result, and have settled provider usage. Fresh totals: ${JSON.stringify(d.fresh)}. Elapsed span includes a stopped screenshot-path error and user resumption, and is not an active-compute estimate.`);
  const costs=[['Task','Designs','Initial\npasses','Final\npasses','GPT\nrepairs','API cost']];
  for(const g of d.task_rows)costs.push([task(g.task)+(g.task==='lift'?' L1–2':''),g.n,`${g.initial_passes}/${g.n}`,`${g.final_passes}/${g.n}`,g.repairs,'$'+fmt(g.cost,2)]);
  costs.push(['Total',40,'21/40','32/40',40,'$8.19']);
  const ct=table(s,costs,160,[238,145,190,190,179,210],270,25);
  for(let c=0;c<6;c++){ct.getCell(4,c).fill=C.pale;ct.getCell(4,c).text.style={bold:true};}
  bullets(s,[
    'Transport consumed 68% of spend for two additional passes',
    'Level 2 used 15 repairs and $2.84 without a pass'
  ],468,27,13,128);
  text(s,'80 API calls: 40 generation + 40 repair. Recorded elapsed span 4h 09m, including interruption/resume.',64,641,1152,49,19,false,C.muted);

  // 4. Matched controller pilot, comparable repair-only cost.
  s=slide('GPT-only outperformed Jev on five matched starts','GPT-6.1 Sol, Lift Level 3, identical initial programs and evidence',`Sources: ${src.paired}/PAIRED_RESULTS_COMPARISON.md, batch and child manifests in ${src.paired} and ${src.jev}. Seed and prompt hashes match in all five pairs. Both use unified-v3, no abandonment, max three repairs, up to sixteen images. Actual images differ after trajectories diverge. API counts and costs below are repair stage only, excluding the shared $0.2487984 initial generation. This is one small stochastic pilot, not replicated evidence of a general causal ranking.`);
  const j=d.paired.jev,g=d.paired.gpt_only;
  table(s,[['Controller','Passes','Mean\nparts','Mean max\nheight','GPT / Jev\ncalls','Repair\ncost'],
    ['Jev routing','2/5 (40%)',fmt(j.parts),fmt(j.height),'13 / 17','$'+fmt(j.repair_cost,2)],
    ['GPT-only','4/5 (80%)',fmt(g.parts),fmt(g.height),'12 / 0','$'+fmt(g.repair_cost,2)]],165,[235,185,150,195,205,182],222,25);
  bullets(s,[
    'GPT-only gained two passes and lost none',
    '60% fewer repair-stage API calls and 16% lower repair cost',
    'Current Jev routing has no demonstrated benefit in this pilot'
  ],435,27,13,189);
  text(s,'Mean repair rounds: Jev 2.6, GPT-only 2.4. Five matched starts are insufficient for a general ranking.',64,656,1152,42,18,false,C.muted);

  // 5. Diagnosis and score validity.
  s=slide('Failure analysis and measurement limits','Official benchmark passes require separate engineering validation.',baseNotes+` Transport L2: final designs 3 and 4 failed construction, three final scored outputs remain below displacement threshold. Repair diagnoses propose wheel polarity, low running clearance and mounting problems, but no calibrated wheel-speed/contact-force evidence identifies a unique cause. Source: nested transport_medium child manifests, final design.json repair_notes and construction errors. Transport L3: all three passing final analyses have one_piece=false; analyze/sim_transport.py passes on displacement >10 with initial-height guard, plus >=4 wheels for soft; it does not check completed return or one_piece for medium/hard. Lift analyze/sim_lift.py and sim_common.py track maximum block height, which alone does not establish intact controlled ascent.`);
  table(s,[['Area','Observed result','Implication / next check'],
    ['Transport L2','0/5 after 15 repairs\nTwo final outputs unbuilt','Calibrate wheel polarity and clearance\nRepair hypotheses remain unverified'],
    ['Transport L3','3/5 official passes\nAll three fail wheel consistency check','Audit cargo retention and return trip\nDisplacement alone is insufficient'],
    ['Lift L2–3','Pass uses tracked height\nMaximum block can dominate','Track engine/chassis coherence\nCheck stable, intact ascent'],
    ['Self-improvement','Repair stays within each design\nNo cross-task memory','Within-design refinement demonstrated\nTransfer remains untested']
  ],158,[218,405,529],454,23);
  text(s,'Small n=5 per setting. Current evidence supports a repair baseline, with no claim of transferable learning.',64,647,1152,47,20,false,C.muted);

  // 6. Next steps, four concrete experiments rather than an implementation wish list.
  s=slide('Next experiments','Priority: establish a reliable control before adding more agents.',baseNotes+` GPT-5 campaign ${aPath(src.current)} is planned with zero paid requests as of audit. The proposed future experiments have not been launched. Retrieval or repair-memory promotion would need held-out tasks and matched inference budgets to support a transferable self-improvement claim.`);
  bullets(s,[
    'Run GPT-5 across all nine settings with the same repair protocol',
    'Calibrate wheel directions and clearances before more Transport L2 retries',
    'Compare GPT repair, fresh sampling and Jev on equal budgets',
    'Test validated repair memory on held-out tasks to measure transfer'
  ],181,30,24,367);
  text(s,'Decision point',64,596,1152,35,25,true,C.accent);
  text(s,'Keep GPT-only as the baseline. Add routing only when it improves success, cost or latency.',64,641,1152,55,25);

  // 7. Historical context appendix, clearly not a controlled causal comparison.
  s=slide('Appendix: earlier Support Level 3 baselines','Historical context. Results use different starts, prompts and inference budgets.',`Sources: ${src.support}; ${src.old_matrix}/physics_evaluation/paper_comparison.md; current support/hard batch. Paper Table 2 v7: https://arxiv.org/html/2510.16559v7, n=64. Paper Table 5 has 242 mean GPT-5 calls for Support L3. Historical paper figures were verified in the local source ledger on Nov 6. The original local baseline used the unmodified upstream scheduler, except provider/logging adapter, and the detailed audit found final blueprint delivery failures and construction turn ceilings. Local standalone game is 1.90, paper uses Steam 1.75. Nov 4 pilot and Nov 5 matrix are distinct batches. No controlled superiority or published-model ranking is claimed.`);
  table(s,[['Model / workflow','n','Mean\nparts','Success','Mean max\nload','Calls /\ndesign'],
    ['GPT-5 paper baseline',64,'115.6','10.9%','24.9','242'],
    ['Sol original workflow',5,'92.4','0%','0.0','294'],
    ['Sol one shot, Nov 4 pilot',5,'100.6','60%','147.7','1'],
    ['Sol one shot, Nov 5 matrix',5,'112.2','60%','161.3','1'],
    ['Sol + GPT-only repair, current',5,'83.4','100%','289.3','1.2']
  ],157,[397,66,150,150,179,170],367,23);
  bullets(s,[
    'Original-workflow audit found incomplete builds and a broken blueprint handoff',
    'New results support the simpler baseline, with matched replication still needed'
  ],559,24,13,112);
  text(s,'Paper: n=64, Steam 1.75. Local: n=5, standalone 1.90. Earlier matrix parts use successful exports only.',64,683,1152,29,16,false,C.muted);
}

function aPath(current) {
  return current.replace(/sol_20261116_115402_365d$/, 'gpt5_20261116_115408_6df5');
}

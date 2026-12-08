from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'reports/BuildArena_Task_and_Evaluation_Guide.docx'
doc=Document()
section=doc.sections[0]
section.page_width=Inches(8.5);section.page_height=Inches(11)
section.top_margin=section.bottom_margin=Inches(.65)
section.left_margin=section.right_margin=Inches(.7)
for name in ('Normal','Title','Subtitle','Heading 1','Heading 2'):
    style=doc.styles[name]
    style.font.name='Arial';style.font.color.rgb=RGBColor(0,0,0)
    style.paragraph_format.space_after=Pt(7)
doc.styles['Normal'].font.size=Pt(10.5)
doc.styles['Normal'].paragraph_format.line_spacing=1.08
doc.styles['Title'].font.size=Pt(23)
doc.styles['Heading 1'].font.size=Pt(18)
doc.styles['Heading 1'].paragraph_format.space_before=Pt(10)
doc.styles['Heading 2'].font.size=Pt(12)
doc.styles['Heading 2'].paragraph_format.space_before=Pt(10)
for style in doc.styles:
    for border in list(style.element.iter(qn('w:pBdr'))):
        border.getparent().remove(border)


def para(text,style=None):
    p=doc.add_paragraph(text,style)
    return p


def table(rows):
    t=doc.add_table(rows=1,cols=4)
    t.alignment=WD_TABLE_ALIGNMENT.CENTER;t.autofit=False
    widths=[.7,3.25,2.15,1.0]
    for col,width in zip(t.columns,widths):col.width=Inches(width)
    headers=['Level','Task requirements','Local code success check','Indicator']
    for c,text in zip(t.rows[0].cells,headers):c.text=text
    for values in rows:
        cells=t.add_row().cells
        for c,text in zip(cells,values):c.text=text
    props=t._tbl.tblPr
    borders=OxmlElement('w:tblBorders')
    for edge in ('top','left','bottom','right','insideH','insideV'):
        item=OxmlElement('w:'+edge);item.set(qn('w:val'),'single');item.set(qn('w:sz'),'5');item.set(qn('w:color'),'D9D9D9');borders.append(item)
    props.append(borders)
    for i,row in enumerate(t.rows):
        trpr=row._tr.get_or_add_trPr()
        split=OxmlElement('w:cantSplit');trpr.append(split)
        if i==0:
            header=OxmlElement('w:tblHeader');trpr.append(header)
        for j,c in enumerate(row.cells):
            c.width=Inches(widths[j]);c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            tcpr=c._tc.get_or_add_tcPr()
            shade=OxmlElement('w:shd');shade.set(qn('w:fill'),'213B55' if i==0 else ('F1F5F8' if i%2==0 else 'FFFFFF'));tcpr.append(shade)
            margins=OxmlElement('w:tcMar')
            for edge in ('top','left','bottom','right'):
                item=OxmlElement('w:'+edge);item.set(qn('w:w'),'100');item.set(qn('w:type'),'dxa');margins.append(item)
            tcpr.append(margins)
            for p in c.paragraphs:
                p.paragraph_format.space_after=Pt(0);p.paragraph_format.line_spacing=1.05
                p.alignment=WD_ALIGN_PARAGRAPH.CENTER if j in (0,3) else WD_ALIGN_PARAGRAPH.LEFT
                for run in p.runs:
                    run.font.name='Arial';run.font.size=Pt(10)
                    run.font.color.rgb=RGBColor.from_string('FFFFFF' if i==0 else '000000')
                    run.bold=i==0
    doc.add_paragraph().paragraph_format.space_after=Pt(0)


def sources(task,shared=False):
    text='Sources in baseline/BuildArena: levels.yaml; simulation/simulation_'+task+'.py; analyze/sim_'+task+'.py.'
    if shared:text+=' Shared calculations: analyze/sim_common.py.'
    p=para(text)
    for run in p.runs:run.font.size=Pt(8.5)


para('BuildArena task and success guide','Title')
para('Task requirements, local pass rules and feedback for the next design. The scorer checks only part of each engineering objective; a benchmark pass does not certify complete task fulfillment.')
p=para('Reviewed 5 November 2026  |  Local baseline c3005b90686e  |  Dimensions and masses use simulator units')
for run in p.runs:run.font.size=Pt(8.5)
para('Transport','Heading 1')
para('Difficulty increases from steering a vehicle to carrying larger unsecured cargo and completing an outward and return journey. All levels permit one substructure.')
table([
 ['L1\nEasy','Build a vehicle with at least four wheels, forward motion and steering. Drive from (0, 0) to (10, 10).','Target distance from origin exceeds 10; at least four wheels; initial-height guard below 20.','Maximum horizontal distance'],
 ['L2\nMedium','Carry a 2.5 × 2.5 × 1.5 cargo of mass 50 from (0, 0) to (10, 10). Cargo is dropped onto the vehicle without rigid attachment.','Cargo distance from origin exceeds 10; initial-height guard below 20.','Maximum cargo distance'],
 ['L3\nHard','Carry a 4 × 8 × 1.5 cargo of mass 50 to (10, 10), then return to (0, 0). The long cargo axis is north–south; cargo remains unattached.','Same distance and height checks as L2. The pass rule does not verify return to start.','Maximum cargo distance'],
])
para('Simulation and feedback','Heading 2')
para('Each physical trial lasts 30 seconds and executes a saved open-loop key schedule. The task prompt allows up to three trials with revised controls and selects the best score. Position logs track the starting block, powered wheels and cargo when present; the cargo mass command is also logged.')
para('Diagnostics include final position, estimated speed, directional progress, lateral deviation, path efficiency and a wheel-spacing integrity heuristic. Compare command timing with vehicle and cargo trajectories when proposing a repair.')
para('Interpretation','Heading 2')
para('Distance is measured from the origin at any point in the trial. Accurate target arrival, return travel, cargo retention and intact construction are not explicit pass checks. The initial-height guard reads the first two target samples. The one_piece flag is a geometric heuristic, not a joint-break sensor.')
sources('transport',True)

doc.add_page_break()
para('Support','Heading 1')
para('Difficulty increases the bridge span while preserving the same load test and pass threshold. The bridge rests freely on two terrain banks; neither the bridge nor the central cargo is rigidly attached to its supports.')
table([
 ['L1\nEasy','Span a 5-unit gap between terrain banks 5 units high, using one structure. Support a central 2.5 × 2.5 × 1.5 cargo under increasing load.','At least 2 cumulative seconds with cargo height at least 4; first recorded height no greater than 20.','Maximum load'],
 ['L2\nMedium','Span a 10-unit gap with no more than three substructures. Support the same central cargo while its load increases.','Same physical pass condition as L1.','Maximum load'],
 ['L3\nHard','Span a 20-unit gap with no more than three substructures. Maintain load-bearing support across the longer span.','Same physical pass condition as L1.','Maximum load'],
])
para('Simulation and measurement','Heading 2')
para('The physical test lasts 17 seconds. The local Lua script ramps commanded ballast mass up to 1500 over 15 seconds after an initial 0.5-second offset. Its earliest mass command is approximately 12.48, rather than the zero initial load described in the task prompt.')
para('For a passing design, the reported load is the last logged mass at or before the ballast first drops below height 4. If it never drops below that height, the maximum logged mass is used. A failed design receives zero official load. Mean load averages all attempts, including failures.')
para('Feedback for improvement','Heading 2')
para('The default setup records ballast position and commanded mass, nominally at 25 Hz. Saved diagnostics include minimum ballast height and cumulative time above or below the height threshold. Use the trajectory to compare bearing, deck, placement or reinforcement changes; confirm telemetry coverage before judging a design.')
para('Interpretation','Heading 2')
para('The required two seconds are cumulative, not necessarily continuous, and can include initial falling time. Passing does not require an intact bridge or support throughout the full test. The bridge blocks, contact forces and broken joints are not tracked by default. Commanded mass alone is not evidence of supported capacity.')
sources('support')

doc.add_page_break()
para('Lift','Heading 1')
para('Difficulty progresses from an engine with sufficient propulsion to a complete ascending rocket, then to precise assembly of separate engine and chassis structures. TWR means thrust-to-weight ratio.')
table([
 ['L1\nEasy','Build one rocket-engine structure producing propulsion in a single direction, sufficient to overcome its weight.','Estimated TWR is greater than 1. Demonstrated flight is not required by this check.','Estimated TWR'],
 ['L2\nMedium','Build one complete rocket structure capable of lifting off and ascending vertically, with integrated propulsion and flight stability.','Maximum tracked height exceeds 30 and windowed elevation change exceeds 5.','Maximum height'],
 ['L3\nHard','Use exactly two substructures: an engine and a chassis. Assemble them with braces into a symmetric rocket capable of stable ascent.','Same physical pass condition as L2. The pass flag does not itself verify symmetry or modular assembly.','Maximum height'],
])
para('Simulation and measurement','Heading 2')
para('L1 runs for 10 seconds; L2 and L3 run for 30 seconds. For L2 and L3, the simulation assigns water cannons a shared firing key, activated at 2 seconds for 30 seconds. The elevation-change check subtracts maximum tracked height during seconds 2–7 from maximum tracked height during seconds 7–12.')
para('L1 TWR is a model-based estimate. The scorer assigns 13.76 thrust units per cannon observed burning and 1.6 per other cannon, adds them, then divides by nominal construction mass. It does not measure actual net thrust or account for all thrust-vector effects.')
para('Feedback for improvement','Heading 2')
para('Position logs cover all non-starting blocks in L1. For L2 and L3, all such blocks are tracked if there are four or fewer; otherwise four are selected randomly. Tracked cannons also log burning flags. Diagnostics include estimated speed, lateral deviation, path efficiency and directional progress.')
para('Interpretation','Heading 2')
para('Use height and trajectory changes to investigate propulsion, heating, mass or symmetry. A burning flag is not proof of firing; untracked cannons can appear inactive. A detached tracked fragment can influence maximum height. The trajectory average is not a mass-weighted center of the entire rocket.')
sources('lift',True)
para('Comparison convention','Heading 2')
para('Success rate is passing attempts divided by all requested attempts. Keep official scores alongside engineering observations such as sustained support, cargo retention and stable ascent. Treat missing or invalid telemetry as a test error until recovered. Retain design histories, control schedules, error logs, API usage and resource costs with each evaluated revision.')

doc.core_properties.title='BuildArena task and success guide'
doc.core_properties.subject='Task requirements and local physical evaluation across all nine settings'
doc.core_properties.author=''
OUT.parent.mkdir(parents=True,exist_ok=True)
doc.save(OUT)
print(OUT)

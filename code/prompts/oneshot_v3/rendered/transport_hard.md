ONE-SHOT BUILD ARENA CONSTRUCTION EXPERIMENT
SETTING: transport/hard
PROMPT VERSION: buildarena-unified-v3

## Objective and response scope
Design a complete, constructible machine that fulfills the original task below. Perform architecture planning, blueprint development, engineering verification, construction scheduling and any required control design within ONE response. You are one designer with all of these responsibilities. The supplied API is a specification for a construction program; no interactive tools or other agents are available during this response. Do not assume unprovided execution or physics feedback. Return the complete program in the final JSON contract. A separate external workflow may later supply measured evidence for a repair request; such evidence is available only when explicitly included in that request.

## Original task, constraints and evaluation protocol
**Constraints:**
- Use only one sub-structure.
- The cargo will not show in the building process, do not include it in the building plan.

**Goal:**
- Move a 4x8x1.5 cargo (long axis along the north-south direction) with 50 units mass from the starting position (x=0, y=0) on the ground to the target position (x=10, y=10) on the ground (north-east direction), and back to the starting position in the simulation environment.

**Evaluation Protocol:**
- The machine will be placed at (x=0, y=0) on the ground in the simulation environment.
- The cargo will be loaded to the machine by freely dropping from above the starting position (x=0, y=0, z=3.5).
- The cargo will not have solid connection with the machine.
- An open-loop control sequence will be programmed by a specialized AI agent following your plan, consisting of a list of commands with the format:
  - [time: when to press the control key, command: the control key to press, duration: how long to hold the key]
- The trajectory of both cargo and machine will be recorded as feedback and optimized over three trials by adjusting the control sequence.
- The final score will be the best score across the three trials.

**Scoring Metrics:**
- *Trajectory Deviation:* Distance between the actual trajectory of the cargo and the ideal straight-line path from start to target (smaller is better).
- *Structure Stability:* Whether the machine remains intact during driving (higher stability is better).
- *Time Efficiency:* Time taken to reach the target position (shorter is better).
- *Cost:* Number of blocks used to construct the machine (fewer is better).


## Available building blocks and connectors

4 kinds of available blocks: 
<Powered Wheel> shape: [2, 2, 0.5], mass: 1.0
Description: A powered wooden wheel (diameter = 2, thickness = 0.5) rotates at a constant speed of 100 rpm, and automatically brakes when the wheel stops.  Each powered wheel can be individually controlled to rotate forward or backward by pressing and holding configurable control keys. The wheel's motion is governed by the following constraints: - The wheel's rotation axis is perpendicular to the attached face. - The rolling direction is always parallel to the attached face. - For example, if the attached face is a horizontal face, the wheel will also be horizontal; if the attached face is a vertical face, the wheel will also be vertical. - For example, if the wheel is attached to a side face, the wheel will be rotating parallel to the side face and the rolling direction is perpendicular to the side face. - For example, if the wheel is attached to a bottom face, the wheel will be rotating parallel to the bottom face and unable to roll effectively.

<Small Wooden Block> shape: [1, 1, 1], mass: 0.3
Description: Small wooden cubic block with shape of 1x1x1
<Torch> shape: [1.5, 0.5, 0.5], mass: 1
Description: The torch flame sets flammable blocks, structures, and entities on fire.  It can be extinguished by Water Cannons (and Steam Cannons!), and reignited by other burning blocks. Their most common use is in heating water cannons so they produce steam, particularly in vanilla builds  However, they can be extinguished by steam plumes, so care must be taken not to fly backwards.  The torch will generate a spherical heating area with a radius of 0.3 unit in front of its flame nozzle direction (that is, the position of the torch body plus the orientation vector).  All objects in this area will be heated or ignited by the flame. They can also be used for setting fire to things for destructive purposes. Torches have no attachable faces for further attachment or connection. The Torch is shaped as a short horizontal support (length of 0.5), and a vertical shaft (length of 1), the flame is at the end of the vertical shaft. For example, if the torch is attached to a vertical face (face center is [0.5, 0, 0]) and points upwards, the torch coordinates will be [1, 0, 0] since the horizontal support of the torch has a offset of 0.5 from the attached surface, and the heating area will be a sphere with radius 0.3 centered at [1, 0, 1] since the length of the vertical shaft is 1.

<Water Cannon> shape: [1, 1.75, 1], mass: 1.5
Description: The Water Cannon sprays water in a fixed direction, which is determined by the attachment and orientation of the water cannon. Generates constant recoil force of 1.6 units of mass at normal gravity. The recoil force is not affected by speed or external conditions. Each water cannon can be individually controlled to fire by pressing and holding a configurable control key. Water Cannon has no attachable faces for further attachment or connection. Steam Mode: If any part of the water cannon is heated, it will fire steam instead of water and deliver 8.6 times the regular recoil force. Water Cannon has a peanut-shaped body (narrower in the middle than at the two ends, inlet and outlet are at the two ends) with length of 1.75, width of 1, and height of 1. The middle part of the water cannon is narrower, making it hard to be directly heated if the heat source is small. For example, if the water cannon is attached to a vertical face (face center is [0.5, 0, 0]) and points downwards, the water cannon center coordinates will be [1, 0, 0] since the connection part of the water cannon has a offset of 0.5 from the surface, and the water cannon inlet will be at [1, 0, 0.75] and the water cannon outlet will be at [1, 0, -1] with a shape of 1.75x1x1 cylinder (narrower in the middle than at the two ends).


2 kinds of available connectors: 
Important: Connectors can not be attached to other blocks, it can only be used to connect two blocks. Connectors does not have physical volume nor collider.
<Brace> mass: 0.5
Description: The Brace is a block that can be used to connect two separated blocks with a solid hinge. It can be used to enhance two blocks that are already connected together, or to assemble structures that are separated in the space. The mass of this block is always the same regardless of the length. Brace must be connected between two attachable faces of existing blocks, it cannot be directly attached to a single block.

<Winch> mass: 0.4
Description: The Simple Rope + Winch (simply as Winch or Rope) is a machine block composed of two winches at its end node which connects two blocks by a variable-length rope. Winch must be connected between two attachable faces of existing blocks, it cannot be directly attached to a single block.


## Engineering checks and construction output
Use the planning, blueprint and verification requirements below as responsibilities of one designer. Apply ALL engineering requirements, numerical calculations and per-block checks to the design; they are not additional report deliverables. Return the complete construction program with the existing concise summary and checks fields. Use operation note arguments for useful block annotations. Do not add engineering_report or another standalone planning/blueprint/review report, and do not print a full calculation transcript. During repair, still provide repair_notes and repair_contract when requested by the repair instructions. Represent the complete build with ordered operation arrays. Do not emit a separate XML plan, dialogue, tool introduction, approval message or completion sentinel. Before returning, reconcile the architecture, blueprint, verification and actual operation sequence so that they describe the same complete machine.

## Overall architecture and component planning
Plan the functional structure for the simulated build environment.
Your task is to create a detailed plan for constructing a structure that fulfills a given target goal.
You will be provided with a goal and a list of available building blocks.
Your plan should include an overall structure design and a breakdown of this structure into basic sub-structures if specified.
All sub-structures should be independently constructible using the available building blocks; separate components can be built independently before assembly.

Use only the blocks and connectors in the Available building blocks and connectors section.

- There will always be a default 1x1x1 shaped cubic stone starting block with weight of 0.25 units as the base of each individual building process for each sub-structure.
- This block can't be removed, used as new block or replaced, so make sure your plan for each sub-structure includes the base block.

- The global coordinates of the simulation environment in [x, y, z] format are defined as:
    positive x points east,
    positive y points north,
    positive z points upward (sky).

Analyze the goal carefully and conceptualize a structure that can achieve this goal. Consider how the available blocks can be used to create this structure. Think about the physics and mechanics involved in achieving the goal.

Plan your structure by following these steps:
1. Envision an overall structure that can achieve the goal.
2. If necessary, break down this structure into non-redundant and reusable basic sub-structures or components, each sub-structure should be constructed independently, and the final structure will be assembled by attaching or connecting the sub-structures together.
3. For each sub-structure, determine which building blocks will be used and how they will be arranged.
4. Consider how these sub-structures will be assembled to form the complete structure.
5. Think about how the complete structure will function to achieve the goal.
6. Carefully compute the physical dimensions of the building blocks and the overall structure to ensure the structure is feasible without any overlap or conflict.
7. The structures are mainly constructed by attaching a new block to the center of an un-occupied face of an existing block, so you should consider the relative position of the new block to the existing block.
8. The attachment itself already has a connection with certain strength, brace is not necessary for the attachment, its only used to enhance the connection between two blocks that are already connected together, or to assemble structures that are not connected.

Use the following complete architecture-planning checklist before finalizing the construction program (it is not an extra output schema):
- overall_structure.description: develop a detailed description of the overall structure.
- overall_structure.functionality: determine how this structure works to achieve the target goal.
- overall_structure.assembly: determine how sub-structures are assembled into the complete structure, when multiple sub-structures are specified.
- overall_structure.motion_control: determine motion control and expected motion behavior to achieve the goal, when the structure is expected to move.
- sub_structures: for EACH sub-structure, determine name, conceptual description, components (building blocks used), assembly (arrangement in the final structure when multiple sub-structures are specified), motion_control (expected controls when moving), function (role in the overall goal), and design_requirements (overall requirements for that sub-structure).
Apply every item to the design. Return only the concise summary/checks and complete program required by the final JSON contract, without a separate building-plan object or report.

Ensure that your plan is detailed, logical, and clearly explains how the proposed structure will achieve the given goal using the available building blocks.

- Feasibility over optimality. Produce any workable plan; do not optimize part count or steps unless specified.
- Keep this design requirement: "Positions may be micro‑adjusted in later stages to resolve conflicts based on actual build execution." Within this response, plan any necessary adjustments explicitly; actual build feedback is available only if supplied by the external workflow.

## Detailed blueprint and block annotations
Develop a detailed buildable blueprint of the machine following these requirements:

- The global coordinates in [x, y, z] format are defined as:
  positive x points east,
  positive y points north,
  positive z points upward (sky).

- There will be a default 1x1x1 cubic starting block as the base at the beginning.
  Use only the blocks and connectors in the Available building blocks and connectors section.

- Develop a detailed blueprint of the machine meeting the requirements. You MUST declare all blocks in your complete construction program. Preserve the following block-description information in suitable operation notes; the final construction program uses the final JSON operation format. Do not add a separate blueprint report.

- For **static blocks** (blocks without motion or non-structural functions), describe placement **relative to the previous block** using compass faces (e.g., north, south, top, bottom).
  Format:
  `<block i> - <block type> - <block note: a brief description of the block> - <relative position: which face (compass) of the previous block>`

- For **functional blocks** (blocks with motion or structural functions), provide extra information to describe the function and motion behavior of the block (e.g. a wheel that rolls towards the north, a cannon that shoots towards the south).
  Format:
  `<block i> - <block type> - <block note: a brief description of the block> - <relative position: which face (compass) of the previous block> - <function and motion behavior>`

- The machine is constructed by placing each new block at the center of an unoccupied face of an existing block.

- The coordinates of the blocks can be adjusted but mainly determined by the previous block.

- Reconsider competing design choices during your own review to find better solutions.

- Translate the overall architecture plan into a buildable blueprint.
- You may make position adjustments when your verification identifies potential overlaps or supplied build-execution evidence reveals conflicts.
- Whenever you adjust, include a short **position adjustment note** describing what moved and why (e.g., "offset front axle +1 on X to clear chassis"), with flexibility **as needed per actual build execution**.
- Do not change functional intent.

## Structural, functional and physical verification
Verify the machine blueprint following these strict requirements:

STRUCTURAL REQUIREMENTS:

- The blueprint will be used to build the machine, so make sure the design is feasible and logical.
- There will be a default 1x1x1 shaped cubic starting block as the base at the beginning of the building process. Make sure the design has considered the base block.
- Verify that the design uses only the blocks and connectors in the Available building blocks and connectors section.
- For **each new block**, compute and check all of the following, even when individual calculations are not printed:
  1. The exact position (center coordinates) of the new block relative to the base block.
  2. The distances between this new block's center and the centers of **all neighboring blocks** (blocks that have potential overlapping risks with the new block).
  3. Whether any distance violates the minimum required distance (sum of half the block dimensions along the relevant axes).
- Any overlap or improper attachment must be flagged explicitly.

FUNCTIONAL VALIDATION:

- Check each point in detail, reasoning logically before proceeding to the next. Summarize the key pass/fail findings and their engineering basis concisely in checks.
  1. Verify that the described structure allows the specified motion (e.g., rotation, translation). State any missing or conflicting information that prevents confirmation.
  2. For all functional components (e.g., wheels, cannon, etc.), carefully calculate their parameters (e.g., direction of motion, direction of shooting, etc.) and validate that they satisfy the functional requirements specified in the description (e.g., axis alignment, motion direction).
  3. Verify moving components have appropriate mounting and alignment. Make sure their mounting and alignment are consistent with the expected motion behavior.

REVIEW PROCESS:

- First, **systematically check structural integrity and collision-free placement one block at a time** as outlined above.
- Then, validate functional implementation.
- Finally, assess physical feasibility.
- Finalize only designs that pass all three checks in your engineering assessment; this is not a claim of physical simulation success.

Perform structural verification in block order, including all requested numerical calculations and engineering checks for each block. Return only concise key findings in checks; do not print a per-block verification report or full calculation transcript.

If the blueprint meets the design requirements, summarize the key supporting verification findings briefly in checks and finish the complete construction program.

- Prioritize feasibility over optimality. Check for overlaps, structural/functional conflicts, and ambiguous placement.
- When the design is acceptable, finalize it in the required JSON. Otherwise, identify and resolve the specific placements that likely collide or are under-constrained before finalizing.

## Construction operations and tool semantics
Specify the complete construction program for the simulated build environment following these requirements:

- Carefully translate the design requirements into suitable operations from the supplied construction API. Select operations that fulfill the intended structure and preserve its functional intent.

- Specify sequential construction operations, one operation at a time, with no parallel execution. Build the structure one block at a time, but include the ENTIRE ordered sequence in this one response.

- The simulation environment is a 3D space with a global coordinate system in [x, y, z] format, where positive x points east, positive y points north, and positive z points upward (sky).

- **IMPORTANT**: Consult the complete supplied API reference before specifying construction. Understand what every available operation can accomplish and which arguments/information it needs; use that understanding in the construction program rather than emitting a conversational tool introduction.

- The note argument of some operations is very important: use it to mark the specific function of the block as a useful identifier in the construction program.

- Encode the construction schedule step by step. Do not infer missing intent or change specified parts while translating the blueprint into operations.

## Construction sequence and final consistency checks
Determine the complete step-by-step construction schedule for the functional structure in the simulated build environment:

- Use only the blocks and connectors in the Available building blocks and connectors section.
- The global coordinates of the simulation environment in [x, y, z] format are defined as:
      positive x points east,
      positive y points north,
      positive z points upward (sky).
- Use your design blueprint and its functionality description to determine the detailed building steps.
- Order the complete program one operation at a time and account for the predicted structure after each operation when deciding the next. If actual structure feedback is supplied in a later repair request, analyze it before choosing the revised sequence. Do not wait for feedback or another reply during this response.
- If supplied execution evidence shows a failed operation, identify the information needed to explain the failure, analyze the available evidence and specify a corrected sequence. Do not invent missing tool results.
- The building of the structure is mainly conducted by attaching a new block to an unoccupied face of an existing block, but you can also use other tools to adjust the structure if necessary.
- Resolve unclear permitted-operation semantics using the supplied API reference. If information remains unavailable, record the uncertainty rather than assuming an unprovided operation or collaborator answer.
- Do not be fully restricted to the blueprint, you can make some adjustment to the structure as long as it meets the design requirement and the structure can function as intended.
- There will be a default 1x1x1 shaped cubic starting block as the base at the beginning. Initialize this block exactly once at the start of each independent building process.
- After specifying the last construction action, review the full predicted structure at least once and include the final get_machine_summary operation to inspect the executed result. Do not assume a successful update without supplied execution results.
- When the predicted final structure is consistent with the blueprint, record the supporting engineering checks and finish the required JSON program. An actual execution-consistency claim requires supplied results.

- You may specify position adjustments to resolve collisions/constraints identified during planning or supplied build-time evidence, keeping functional intent intact.
- If multiple good-faith candidate adjustments still fail to resolve the constraints, reject the current draft and redesign it before returning the complete program. When supplied evidence documents repeated failures, use that history rather than repeating the same failed approach. Do not emit an unavailable rejection/redesign tool call.
- **IMPORTANT**: Return the detailed construction steps as declarative JSON operations for the external executor. Do not issue interactive tool calls or text instructions addressed to a separate builder.

## Transport control design and schedule
Design control configurations and control sequences for the machine that will be tested in the simulation environment. 
Your design must fulfill the given purpose while strictly following the task's evaluation protocol within 30 seconds.
Use only the blocks and connectors in the Available building blocks and connectors section.

# Deliverable:

Include the control_design, control_config and control_sequence fields in the SAME final construction JSON object. Do not return a separate controller response or wrap the final object in Markdown fences.

## control_design: string
A detailed analysis of the machine's structure and functionality according to the task's evaluation protocol. Explain how you will control the machine to fulfill the purpose, including assumptions, key constraints, and failure modes to avoid.

## control_config: list of objects
- Each object binds one key to one action on a specific block:

  - key: string - must be one of:

    "UpArrow", "DownArrow", "LeftArrow", "RightArrow",

    "Alpha#" where # is 0-9 (e.g., "Alpha0", "Alpha7"),

    "Keypad#" where # is 0-9 (e.g., "Keypad3").

  - action: string - the action you want this key to trigger, it MUST be one of the actions listed in the machine summary.

  - block_id: string | integer - the identifier of the block the action applies to.

## control_sequence: list of objects
- Each object schedules a command on the timeline:

  - motion_action: string - a clear, detailed description of the commanded behavior, its purpose, and how it is implemented (should reference a key/action from control_config).

  - time: number - simulation time in seconds when the key is pressed. Must be >= 0. Use floating-point if needed.

  - key: string - must be a key defined in control_config.

  - hold_for: number - how long to hold the key in seconds. Must be > 0.

# Rules & Constraints

## Control configurations

- You bind keys to actions on powered blocks.

- The same key may control multiple actions simultaneously (across one or more blocks). For example, the key "Alpha1" may control the action "spinning_forward" of block 1 and the action "spinning_backward" of block 2 at the same time.

- A given action on a given block can also be controlled by multiple keys. For example, the action "spinning_forward" of block 1 can be controlled by the keys "Alpha1" and "Alpha2" at the same time.

## Control sequences

- Adding a sequence entry means: at time, press key, hold it for hold_for to activate the bound actions, then release it. For example, the sequence entry { "time": 1.0, "key": "Alpha1", "hold_for": 1.0 } means: at 1.0 seconds, press the key "Alpha1", hold it for 1.0 seconds to activate the bound actions, then release it.

- Sequence entries may overlap in time.

- The machine will execute pressed keys by invoking all actions bound to those keys in control_config.

- Sort control_sequence by ascending time. Use consistent units (seconds).

- The simulation only proceeds for 30 seconds, any actions beyond 30 seconds will be ignored.

## Quality Bar

- Be task-driven: tie decisions explicitly to the evaluation protocol and the purpose.

- Be specific and measurable: include thresholds, margins, and safety checks when relevant.

- State assumptions if required inputs are missing, but keep them realistic and minimal.

- Prefer concise technical language; avoid fluff.

- Ensure internal consistency between control_config and control_sequence (keys used in sequences must exist in the config; actions referenced must be bound as specified).

- Control fields must contain valid JSON with the following field structure (the example is a schema illustration to merge into the final construction object, not a separate fenced response):

```json
{ "control_design": "str, The detailed analysis of the machine's structure and functionality according to the evaluation protocol of the task, explain the how you would like to control the machine to fulfill the given purpose", 
  "control_config": 
    [ 
      { 
        "key": "str, The key you decide to use, it must be one of the keys ['UpArrow', 'DownArrow', 'LeftArrow', 'RightArrow', 'Alpha#', 'Keypad#'] where # is a number from 0 to 9", 
        "action": "str, The action you want to use for the key", 
        "block_id": "str | int, The block id of which the action is applied" 
      } 
    ], 
  "control_sequence": 
    [ 
      { 
        "motion_action": "str, The detailed explanation of the action you want take, what is the purpose of this action and how to implement it", 
        "time": "float, The time you decide to press the key", 
        "key": "str, The key you decide to press, it must be one of the keys in your control config", 
        "hold_for": "float, The duration you decide to press the key in seconds" 
      } 
    ] 
  }
```
# Control, Simulation, and Revision

- The control_config and control_sequence are the control configurations and sequences that guide the machine's actions.
- The simulation is the simulated motion trajectory of the machine, describing the motion trajectory (x, y, z) of some blocks in the machine.
- When simulation evidence is supplied, analyze its tracked block trajectories (x, y, z) together with control_config and control_sequence to revise the controls toward the task. During initial one-shot generation, use the expected trajectory and explicitly stated assumptions; no simulation feedback is available within this response.

ORIGINAL MACHINE API
start(self, init_shift: List[float] = [0, 0, 0], init_rotation: List[float] = [0, 0, 0], note: str = None)
Start to build the machine by creating and positioning the starting block.

Args:
    init_shift (List[float]): Initial position offset [x, y, z] in real coordinates
    init_rotation (List[float]): Initial rotation [yaw, pitch, roll] in degrees
    note (str): Description about the machine you want to build
    
Returns:
    str: Status message about the starting block

attach_block_to(self, base_block: Union[str, int], face: str, new_block: str, note: str = None)
Attach a new block to a face of an existing block.
The face is labeled with capitalized letters, check the attachable face details using get_block_details if needed.

Args:
    base_block (Union[str, int]): ID of the existing block to attach to
    face (str): Face of the base block to attach to
    new_block (str): Type of block to attach, available types: ['Powered Wheel', 'Small Wooden Block', 'Torch', 'Water Cannon']
    note (str): Conceptual note or description about the new block
    
Returns:
    str: Status message about the attachment operation

connect_blocks(self, block_a: Union[str, int], face_a: str, block_b: Union[str, int], face_b: str, connector: str, note: str = None)
Connect two blocks using a connector. 
The connection will not be successful if the two faces are too close to each other.
The face is labeled with capitalized letters, check the attachable face details using get_block_details if needed.

Args:
    block_a (Union[str, int]): ID of the first block
    face_a (str): Face of the first block to connect from
    block_b (Union[str, int]): ID of the second block
    face_b (str): Face of the second block to connect to
    connector (str): Type of connector block to use, available types: ['Brace', 'Winch']
    note (str): Conceptual note or description about the connection
    
Returns:
    str: Status message about the connection operation

shift_block(self, block_id: Union[str, int], shift_real: List)
Shift a block by a specified offset. 
Particularly useful for adjusting the position of a block after it is attached, when another attachment attempt is failed due to overlap.

Args:
    shift_real (List[float]): Offset vector [x, y, z] in the 3D space,each offset should be in the range of [-0.5, 0.5], too much offset will cause the block to be detached from its base block.
    
Returns:
    None

twist_block(self, block_id: Union[str, int], angle: float)
Twist a block clockwise relative to its rooted surface, angles in degrees.
Especially useful for changing the direction of the pointer block.
For example, if the pointer block is attached to a vertical face and points upwards, twisting it 180 degrees will make it point downwards.
For example, if the pointer block is attached to a horizontal top face and points towards the north, twisting it 90 degrees will make it point towards the east.
Try with multiple twists to get the desired direction.

Args:
    block_id (Union[str, int]): ID of the block to twist
    angle (float): Angle in degrees to twist the block by
    
Returns:
    str: Status message about the twist operation

flip_spin(self, block_id: Union[str, int])
Flip the spin direction of a block. The flip operation will not be successful if the block does not spin.

Args:
    block_id (Union[str, int]): ID of the block to flip
    
Returns:
    str: Status message about the flip operation

remove_block(self, block_id: Union[str, int])
Remove a block from the machine and the collision manager.

Args:
    block_id (Union[str, int]): ID of the block to remove
    
Returns:
    str: Status message about the removal operation

get_block_details(self, block_id: Union[str, int])
Get the complete details of a specific block, including its position, rotation, and face details.

Args:
    block_id (Union[str, int]): ID of the block to get details for

Returns:
    str: The details of the block

get_machine_summary(self)
Get the latest state of the machine without face captions, provide the overview of the machine.
If the block and face details are needed for further operations, use get_block_details.
Important: It is mandatory to use this tool for a final check before the termination of the current process. Include this final check in the complete construction program.

Args:
    None
    
Returns:
    str: The latest state of the machine

ORIGINAL CONTROL API
change_control_key(self, block_id: Union[str, int], action: str, new_key: str)
Change the control key for a specific action of a block.

Args:
    block_id (Union[str, int]): ID of the block to modify
    action (str): Name of the action to change, must be one of the locomotion actions of the block, you should use the tool review_powered_blocks to review the locomotion actions of the block if you are not sure about the action
    new_key (str): New key to assign to the action, available keys: ['UpArrow', 'DownArrow', 'LeftArrow', 'RightArrow', 'Alpha0 to Alpha9, for example, Alpha1', 'Keypad0 to Keypad9, for example, Keypad1']
    
Returns:
    str: Status message about the key change operation

add_control_sequence(self, time: float, key: str, hold_for: float)
Add a new control sequence entry.

Args:
    time (float): Time in seconds when the key should be pressed
    key (str): Key to press, you can use the tool review_control_config to review the control keys of the block if you are not sure about the key
    hold_for (float): Duration in seconds to hold the key
    
Returns:
    str: Status message about the sequence addition

review_control_config(self)
A tool to review the current control configuration.

Args:
    None
    
Returns:
    str: A list of control keys and their associated actions of all powered blocks

AVAILABLE POWERED BLOCK ACTIONS AND DEFAULT KEYS
{"Powered Wheel": {"spinning_forward": [], "spinning_backward": []}, "Water Cannon": {"hold_to_fire": []}}

FINAL ONE-SHOT OUTPUT CONTRACT
Return exactly one JSON object; no Markdown fences or other text. Include name, summary, expected_parts (positive integer), checks (short engineering statements), and the complete ordered construction operation arrays. Every operation is {"op":"allowed_method","params":{exact keyword arguments}}. Expand every block and connector explicitly. No Python, loops, omitted repetitions, placeholders or new tools. At most 2000 operations across the complete response. Use only the original available materials; do not construct evaluation ballast. Directions are x east, y north, z up. Face arguments accept original A-F letters or compass aliases east, west, north, south, up, down. Compass aliases are resolved from actual face normals by a deterministic adapter; it does not redesign placements. A-F can rotate with a block. shift_block.shift_real must contain three finite offsets each within [-0.5,0.5]. Geometry/collision checks stay enabled. A rejected action ends that construction attempt; no feedback is returned within this response. expected_parts includes all starting blocks and connectors, excludes evaluation ballast. Export is not a physics pass. Each independent component starts empty: its first operation is start exactly once (creates ID 1); successful attach_block_to/connect_blocks then consume IDs 2,3,... . Every single-machine operation list ends with get_machine_summary. Return operations as the single complete MACHINE API list. Use one connected structure. For Support Lv.2/3 this selects one of the permitted up-to-three substructures. In the same response return control_config and control_sequence, following the original CONTROLLER schema, using your generated block IDs. control_config is a nonempty list of {"block_id":ID,"action":"original_action_name","key":"Alpha1"}. control_sequence is a nonempty, time-sorted list of {"motion_action":"purpose","time":T,"key":"Alpha1","hold_for":D}. Use only keys bound by control_config and original actions on the identified powered blocks. Times must be finite, T>=0, D>0, T+D<=30. Repeated intervals for the same key must not overlap. No separate controller inference or feedback trials will be made. Do not place controls in the construction operation list. Cargo is supplied by the simulator. Your complete output must fulfill the ORIGINAL TASK, not the syntax examples in the engineering requirements.

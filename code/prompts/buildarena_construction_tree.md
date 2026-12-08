# BuildArena construction tree

Use the original task, materials, and evaluation protocol below. Return one complete JSON object with `name` (string), `summary` (string), and `checks` (short engineering statements), plus the task-specific fields below. The construction representation is a tree with optional two-end connectors. BuildArena's Python builder executes the resulting design. Return bare JSON.

- Each machine tree is an ordered array of nodes. Use integer IDs in order starting at 1. The first node is the implicit Starting Block, for example `{"id":1}`. It can specify `position` [x,y,z] and `rotation` [yaw,pitch,roll] in degrees. Both default to zero.
- A regular node uses `{"id":2,"block":"Small Wooden Block","parent":1,"face":"north"}`. Use exact material names from the original block list. The parent is an earlier node. Faces are A–F in the parent frame or an unambiguous world direction (east, west, north, south, up, down). Build coordinates use east +X, north +Y, up +Z.
- A two-end node uses `{"id":3,"connector":"Brace","ends":[{"block":1,"face":"east"},{"block":2,"face":"east"}]}`. Each endpoint references an earlier node. Connector nodes consume IDs just like blocks. Examples show syntax only. Check actual geometry and endpoint reach.
- On a regular node, optional `twist` is a clockwise local angle in degrees, `offset` is a world-space [x,y,z] shift with each component within ±0.5, and `reverse_spin` is a boolean. If present, the builder applies twist, then offset, then spin reversal immediately after attachment. Later nodes see the resulting pose. Geometry and collision checks apply at every step.
- Expand all nodes explicitly. Use the simulator's prescribed controls and scoring. Keep construction topology, attachment choice, clearances, and actual physical behavior consistent with the task. If this is a repair, return the full revised tree and the requested repair evidence fields.
- Check the predicted structure after each attachment, including occupied faces and the effect of offsets or twists on later nodes. Review the complete predicted build against the blueprint before returning. When repairing, use the supplied execution evidence to address the affected attachment or placement and distinguish an expected effect from an observed one.
<!-- task -->
## Lift Level 3

Return `components` with the two keys `engine` and `chassis`, each an independent node array. IDs restart at 1 in each tree. Return `placements` with both keys, each holding `{"position":[x,y,z],"rotation":[yaw,pitch,roll]}` for its assembly transform. Use positions that avoid overlapping the two components.

Return `joins` as a list of `{"engine_block":1,"engine_face":"east","chassis_block":1,"chassis_face":"west","connector":"Brace"}` objects referencing IDs in their respective component trees. Include at least one valid inter-component Brace. Preserve the original modular assembly and firing protocol.
<!-- task -->
## Lift Levels 1 and 2

Return one connected `nodes` array. The simulator supplies the prescribed Lift firing protocol.
<!-- task -->
## Support construction

Return one connected `nodes` array, following the same one-structure convention as the prior BuildArena run. The simulator supplies the evaluation ballast.
<!-- task -->
## Transport construction and controls

Return one connected `nodes` array and the original task's `control_config` and `control_sequence`. Each control binding is `{"block_id":2,"action":"spinning_forward","key":"Alpha1"}`. Use the node ID and a supported action on that block. Each scheduled input is `{"motion_action":"purpose","time":2,"key":"Alpha1","hold_for":1}`. Both arrays are nonempty. Schedule times in ascending order, require nonnegative start times and positive holds, stay within 30 seconds, and avoid overlapping intervals for a key. Bind every scheduled key. For tasks that involve cargo, the simulator supplies it.

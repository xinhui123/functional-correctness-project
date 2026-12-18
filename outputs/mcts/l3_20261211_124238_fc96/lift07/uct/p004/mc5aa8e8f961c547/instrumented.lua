local matrix_rows = {}
local matrix_done = false
local function matrix_emit(value)
  if not matrix_done then table.insert(matrix_rows, value) end
end
-- Created 11/12/2026 15:08:26
local frame_count = 0
local refresh_rate = 25
-- Start of the control configuration
local alpha1 = machine.new_key_emulator('Alpha1')
-- End of the control configuration
local function play()
  end
local function update()
  end
local function late_update()
  end
local function fixed_update()
  -- frame-rate independent update (called 100 times per second)
  frame_count = frame_count + 1
  current_time = frame_count / 100
  if matrix_done then return end
  -- Start of the control sequence
  if current_time  >= 2.0 then alpha1.start() end
  if current_time  >= 32.0 then alpha1.stop() end
  -- End of the control sequence
  -- Print the position of the starting block every 1/5 seconds
  if frame_count % (100 / refresh_rate) == 0 then
    machine_info = machine.get_machine_info()
    block_A_4 = machine_info.get_block_info("SingleWoodenBlock_823240ce")
    position_A_4 = block_A_4.position()
    matrix_emit(string.format("%.2f, %s, %.1f, %.1f, %.1f", current_time, "ID_A_4", position_A_4.x, position_A_4.y, position_A_4.z))
    block_A_5 = machine_info.get_block_info("WaterCannon_eeb005ae")
    position_A_5 = block_A_5.position()
    burn_A_5 = block_A_5.burning()
    matrix_emit(string.format("%.2f, %s, %s", current_time, "ID_A_5", tostring(burn_A_5)))
    matrix_emit(string.format("%.2f, %s, %.1f, %.1f, %.1f", current_time, "ID_A_5", position_A_5.x, position_A_5.y, position_A_5.z))
    block_A_9 = machine_info.get_block_info("SingleWoodenBlock_9a6e70e6")
    position_A_9 = block_A_9.position()
    matrix_emit(string.format("%.2f, %s, %.1f, %.1f, %.1f", current_time, "ID_A_9", position_A_9.x, position_A_9.y, position_A_9.z))
    block_1 = machine_info.get_block_info("Brace_d38c6777")
    position_1 = block_1.position()
    matrix_emit(string.format("%.2f, %s, %.1f, %.1f, %.1f", current_time, "ID_1", position_1.x, position_1.y, position_1.z))
    end
  if frame_count >= 3000 and not matrix_done then
    matrix_done = true
    print("MATRIX_BEGIN mc5aa8e8f961c547\n" .. table.concat(matrix_rows, "\n") .. "\nMATRIX_END mc5aa8e8f961c547")
    for matrix_pad = 1, 22 do print(" ") end
  end
  end
local function on_gui()
  end
return {play = play, update = update, late_update = late_update, fixed_update = fixed_update, on_gui = on_gui} 

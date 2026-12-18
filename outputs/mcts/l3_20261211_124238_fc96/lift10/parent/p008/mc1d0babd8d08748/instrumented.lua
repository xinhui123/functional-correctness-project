local matrix_rows = {}
local matrix_done = false
local function matrix_emit(value)
  if not matrix_done then table.insert(matrix_rows, value) end
end
-- Created 11/12/2026 17:17:08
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
    block_2 = machine_info.get_block_info("Torch_75c5b2de")
    position_2 = block_2.position()
    matrix_emit(string.format("%.2f, %s, %.1f, %.1f, %.1f", current_time, "ID_2", position_2.x, position_2.y, position_2.z))
    block_3 = machine_info.get_block_info("WaterCannon_73729520")
    position_3 = block_3.position()
    burn_3 = block_3.burning()
    matrix_emit(string.format("%.2f, %s, %s", current_time, "ID_3", tostring(burn_3)))
    matrix_emit(string.format("%.2f, %s, %.1f, %.1f, %.1f", current_time, "ID_3", position_3.x, position_3.y, position_3.z))
    block_4 = machine_info.get_block_info("WaterCannon_74b35d2b")
    position_4 = block_4.position()
    burn_4 = block_4.burning()
    matrix_emit(string.format("%.2f, %s, %s", current_time, "ID_4", tostring(burn_4)))
    matrix_emit(string.format("%.2f, %s, %.1f, %.1f, %.1f", current_time, "ID_4", position_4.x, position_4.y, position_4.z))
    block_5 = machine_info.get_block_info("WaterCannon_2d0ce251")
    position_5 = block_5.position()
    burn_5 = block_5.burning()
    matrix_emit(string.format("%.2f, %s, %s", current_time, "ID_5", tostring(burn_5)))
    matrix_emit(string.format("%.2f, %s, %.1f, %.1f, %.1f", current_time, "ID_5", position_5.x, position_5.y, position_5.z))
    end
  if frame_count >= 3000 and not matrix_done then
    matrix_done = true
    print("MATRIX_BEGIN mc1d0babd8d08748\n" .. table.concat(matrix_rows, "\n") .. "\nMATRIX_END mc1d0babd8d08748")
    for matrix_pad = 1, 22 do print(" ") end
  end
  end
local function on_gui()
  end
return {play = play, update = update, late_update = late_update, fixed_update = fixed_update, on_gui = on_gui} 

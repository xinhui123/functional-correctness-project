local matrix_rows = {}
local matrix_done = false
local function matrix_emit(value)
  if not matrix_done then table.insert(matrix_rows, value) end
end
-- Created 11/12/2026 15:03:22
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
    block_A_3 = machine_info.get_block_info("WaterCannon_e5c6cf98")
    position_A_3 = block_A_3.position()
    burn_A_3 = block_A_3.burning()
    matrix_emit(string.format("%.2f, %s, %s", current_time, "ID_A_3", tostring(burn_A_3)))
    matrix_emit(string.format("%.2f, %s, %.1f, %.1f, %.1f", current_time, "ID_A_3", position_A_3.x, position_A_3.y, position_A_3.z))
    block_A_4 = machine_info.get_block_info("Torch_afe5be26")
    position_A_4 = block_A_4.position()
    matrix_emit(string.format("%.2f, %s, %.1f, %.1f, %.1f", current_time, "ID_A_4", position_A_4.x, position_A_4.y, position_A_4.z))
    block_A_6 = machine_info.get_block_info("WaterCannon_8e412134")
    position_A_6 = block_A_6.position()
    burn_A_6 = block_A_6.burning()
    matrix_emit(string.format("%.2f, %s, %s", current_time, "ID_A_6", tostring(burn_A_6)))
    matrix_emit(string.format("%.2f, %s, %.1f, %.1f, %.1f", current_time, "ID_A_6", position_A_6.x, position_A_6.y, position_A_6.z))
    block_B_2 = machine_info.get_block_info("SingleWoodenBlock_99bf79d1")
    position_B_2 = block_B_2.position()
    matrix_emit(string.format("%.2f, %s, %.1f, %.1f, %.1f", current_time, "ID_B_2", position_B_2.x, position_B_2.y, position_B_2.z))
    end
  if frame_count >= 3000 and not matrix_done then
    matrix_done = true
    print("MATRIX_BEGIN mc34a55fc084ff49\n" .. table.concat(matrix_rows, "\n") .. "\nMATRIX_END mc34a55fc084ff49")
    for matrix_pad = 1, 22 do print(" ") end
  end
  end
local function on_gui()
  end
return {play = play, update = update, late_update = late_update, fixed_update = fixed_update, on_gui = on_gui} 

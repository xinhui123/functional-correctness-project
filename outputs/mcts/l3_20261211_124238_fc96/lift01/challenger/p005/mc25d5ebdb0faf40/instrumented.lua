local matrix_rows = {}
local matrix_done = false
local function matrix_emit(value)
  if not matrix_done then table.insert(matrix_rows, value) end
end
-- Created 11/12/2026 14:10:39
local frame_count = 0
local refresh_rate = 25
-- Start of the control configuration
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
  -- End of the control sequence
  -- Print the position of the starting block every 1/5 seconds
  if frame_count % (100 / refresh_rate) == 0 then
    machine_info = machine.get_machine_info()
    block_2 = machine_info.get_block_info("WaterCannon_c64c9e94")
    position_2 = block_2.position()
    burn_2 = block_2.burning()
    matrix_emit(string.format("%.2f, %s, %s", current_time, "ID_2", tostring(burn_2)))
    matrix_emit(string.format("%.2f, %s, %.1f, %.1f, %.1f", current_time, "ID_2", position_2.x, position_2.y, position_2.z))
    block_3 = machine_info.get_block_info("Torch_2d8cc917")
    position_3 = block_3.position()
    matrix_emit(string.format("%.2f, %s, %.1f, %.1f, %.1f", current_time, "ID_3", position_3.x, position_3.y, position_3.z))
    block_4 = machine_info.get_block_info("Torch_c4cf176b")
    position_4 = block_4.position()
    matrix_emit(string.format("%.2f, %s, %.1f, %.1f, %.1f", current_time, "ID_4", position_4.x, position_4.y, position_4.z))
    block_5 = machine_info.get_block_info("Torch_546fc31a")
    position_5 = block_5.position()
    matrix_emit(string.format("%.2f, %s, %.1f, %.1f, %.1f", current_time, "ID_5", position_5.x, position_5.y, position_5.z))
    block_6 = machine_info.get_block_info("WaterCannon_2b4b71e6")
    position_6 = block_6.position()
    burn_6 = block_6.burning()
    matrix_emit(string.format("%.2f, %s, %s", current_time, "ID_6", tostring(burn_6)))
    matrix_emit(string.format("%.2f, %s, %.1f, %.1f, %.1f", current_time, "ID_6", position_6.x, position_6.y, position_6.z))
    block_7 = machine_info.get_block_info("WaterCannon_626d93a1")
    position_7 = block_7.position()
    burn_7 = block_7.burning()
    matrix_emit(string.format("%.2f, %s, %s", current_time, "ID_7", tostring(burn_7)))
    matrix_emit(string.format("%.2f, %s, %.1f, %.1f, %.1f", current_time, "ID_7", position_7.x, position_7.y, position_7.z))
    end
  if frame_count >= 1000 and not matrix_done then
    matrix_done = true
    print("MATRIX_BEGIN mc25d5ebdb0faf40\n" .. table.concat(matrix_rows, "\n") .. "\nMATRIX_END mc25d5ebdb0faf40")
    for matrix_pad = 1, 22 do print(" ") end
  end
  end
local function on_gui()
  end
return {play = play, update = update, late_update = late_update, fixed_update = fixed_update, on_gui = on_gui} 

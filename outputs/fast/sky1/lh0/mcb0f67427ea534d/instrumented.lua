local matrix_rows = {}
local matrix_done = false
local function matrix_emit(value)
  if not matrix_done then table.insert(matrix_rows, value) end
end
-- Created 17/12/2026 17:16:01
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
    block_A_18 = machine_info.get_block_info("WaterCannon_0e82d75a")
    position_A_18 = block_A_18.position()
    burn_A_18 = block_A_18.burning()
    matrix_emit(string.format("%.2f, %s, %s", current_time, "ID_A_18", tostring(burn_A_18)))
    matrix_emit(string.format("%.2f, %s, %.1f, %.1f, %.1f", current_time, "ID_A_18", position_A_18.x, position_A_18.y, position_A_18.z))
    block_A_20 = machine_info.get_block_info("WaterCannon_23cc57d7")
    position_A_20 = block_A_20.position()
    burn_A_20 = block_A_20.burning()
    matrix_emit(string.format("%.2f, %s, %s", current_time, "ID_A_20", tostring(burn_A_20)))
    matrix_emit(string.format("%.2f, %s, %.1f, %.1f, %.1f", current_time, "ID_A_20", position_A_20.x, position_A_20.y, position_A_20.z))
    block_B_10 = machine_info.get_block_info("SingleWoodenBlock_927b1e23")
    position_B_10 = block_B_10.position()
    matrix_emit(string.format("%.2f, %s, %.1f, %.1f, %.1f", current_time, "ID_B_10", position_B_10.x, position_B_10.y, position_B_10.z))
    block_B_12 = machine_info.get_block_info("SingleWoodenBlock_eaab1e1e")
    position_B_12 = block_B_12.position()
    matrix_emit(string.format("%.2f, %s, %.1f, %.1f, %.1f", current_time, "ID_B_12", position_B_12.x, position_B_12.y, position_B_12.z))
    end
  if frame_count >= 3000 and not matrix_done then
    matrix_done = true
    print("MATRIX_BEGIN mcb0f67427ea534d\n" .. table.concat(matrix_rows, "\n") .. "\nMATRIX_END mcb0f67427ea534d")
    for matrix_pad = 1, 22 do print(" ") end
  end
  end
local function on_gui()
  end
return {play = play, update = update, late_update = late_update, fixed_update = fixed_update, on_gui = on_gui} 

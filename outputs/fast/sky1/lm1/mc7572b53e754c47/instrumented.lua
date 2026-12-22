local matrix_rows = {}
local matrix_done = false
local function matrix_emit(value)
  if not matrix_done then table.insert(matrix_rows, value) end
end
-- Created 17/12/2026 17:15:52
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
    block_18 = machine_info.get_block_info("SingleWoodenBlock_f0013543")
    position_18 = block_18.position()
    matrix_emit(string.format("%.2f, %s, %.1f, %.1f, %.1f", current_time, "ID_18", position_18.x, position_18.y, position_18.z))
    block_20 = machine_info.get_block_info("WaterCannon_1b41033f")
    position_20 = block_20.position()
    burn_20 = block_20.burning()
    matrix_emit(string.format("%.2f, %s, %s", current_time, "ID_20", tostring(burn_20)))
    matrix_emit(string.format("%.2f, %s, %.1f, %.1f, %.1f", current_time, "ID_20", position_20.x, position_20.y, position_20.z))
    block_30 = machine_info.get_block_info("WaterCannon_eb2b6ea3")
    position_30 = block_30.position()
    burn_30 = block_30.burning()
    matrix_emit(string.format("%.2f, %s, %s", current_time, "ID_30", tostring(burn_30)))
    matrix_emit(string.format("%.2f, %s, %.1f, %.1f, %.1f", current_time, "ID_30", position_30.x, position_30.y, position_30.z))
    block_32 = machine_info.get_block_info("WaterCannon_9e081ef0")
    position_32 = block_32.position()
    burn_32 = block_32.burning()
    matrix_emit(string.format("%.2f, %s, %s", current_time, "ID_32", tostring(burn_32)))
    matrix_emit(string.format("%.2f, %s, %.1f, %.1f, %.1f", current_time, "ID_32", position_32.x, position_32.y, position_32.z))
    end
  if frame_count >= 3000 and not matrix_done then
    matrix_done = true
    print("MATRIX_BEGIN mc7572b53e754c47\n" .. table.concat(matrix_rows, "\n") .. "\nMATRIX_END mc7572b53e754c47")
    for matrix_pad = 1, 22 do print(" ") end
  end
  end
local function on_gui()
  end
return {play = play, update = update, late_update = late_update, fixed_update = fixed_update, on_gui = on_gui} 

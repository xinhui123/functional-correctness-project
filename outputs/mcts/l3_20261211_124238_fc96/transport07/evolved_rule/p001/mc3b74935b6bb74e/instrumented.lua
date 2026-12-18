local matrix_rows = {}
local matrix_done = false
local function matrix_emit(value)
  if not matrix_done then table.insert(matrix_rows, value) end
end
-- Created 11/12/2026 18:38:52
local frame_count = 0
local refresh_rate = 25
local ballast_ref_key = "Ballast_16dbb3d1"
local mass_min = 5.0
local mass_max = 50.0
local ramp_duration = 2.0
-- Start of the control configuration
local alpha2 = machine.new_key_emulator('Alpha2')
local alpha4 = machine.new_key_emulator('Alpha4')
local alpha3 = machine.new_key_emulator('Alpha3')
local alpha1 = machine.new_key_emulator('Alpha1')
-- End of the control configuration
local function play()
  ballast_control = machine.get_refs_control(ballast_ref_key)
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
  local t = math.max(math.min((current_time - 0.5) / ramp_duration, 1.0), 0.005)
  mass_value = mass_min + (mass_max - mass_min) * t
  ballast_control.set_slider("mass", mass_value)
  if current_time  >= 2.0 then alpha1.start() end
  if current_time  >= 13.0 then alpha1.stop() end
  if current_time  >= 3.2 then alpha2.start() end
  if current_time  >= 13.0 then alpha2.stop() end
  if current_time  >= 15.0 then alpha3.start() end
  if current_time  >= 26.0 then alpha3.stop() end
  if current_time  >= 15.0 then alpha4.start() end
  if current_time  >= 24.8 then alpha4.stop() end
  -- End of the control sequence
  -- Print the position of the starting block every 1/5 seconds
  if frame_count % (100 / refresh_rate) == 0 then
    machine_info = machine.get_machine_info()
    block_1 = machine_info.get_block_info(0)
    position_1 = block_1.position()
    matrix_emit(string.format("%.2f, %s, %.1f, %.1f, %.1f", current_time, "ID_1", position_1.x, position_1.y, position_1.z))
    block_4 = machine_info.get_block_info("Wheel_bf347cd6")
    position_4 = block_4.position()
    matrix_emit(string.format("%.2f, %s, %.1f, %.1f, %.1f", current_time, "ID_4", position_4.x, position_4.y, position_4.z))
    block_6 = machine_info.get_block_info("Wheel_44107469")
    position_6 = block_6.position()
    matrix_emit(string.format("%.2f, %s, %.1f, %.1f, %.1f", current_time, "ID_6", position_6.x, position_6.y, position_6.z))
    block_12 = machine_info.get_block_info("Wheel_bd6f568f")
    position_12 = block_12.position()
    matrix_emit(string.format("%.2f, %s, %.1f, %.1f, %.1f", current_time, "ID_12", position_12.x, position_12.y, position_12.z))
    block_13 = machine_info.get_block_info("Wheel_48b546b1")
    position_13 = block_13.position()
    matrix_emit(string.format("%.2f, %s, %.1f, %.1f, %.1f", current_time, "ID_13", position_13.x, position_13.y, position_13.z))
    block_15 = machine_info.get_block_info("Wheel_2c3bcf3b")
    position_15 = block_15.position()
    matrix_emit(string.format("%.2f, %s, %.1f, %.1f, %.1f", current_time, "ID_15", position_15.x, position_15.y, position_15.z))
    block_24 = machine_info.get_block_info("Wheel_40684d26")
    position_24 = block_24.position()
    matrix_emit(string.format("%.2f, %s, %.1f, %.1f, %.1f", current_time, "ID_24", position_24.x, position_24.y, position_24.z))
    block_Ballast = machine_info.get_block_info("Ballast_16dbb3d1")
    position_Ballast = block_Ballast.position()
    matrix_emit(string.format("%.2f, %s, %.1f", current_time, "ID_Ballast", mass_value))
    matrix_emit(string.format("%.2f, %s, %.1f, %.1f, %.1f", current_time, "ID_Ballast", position_Ballast.x, position_Ballast.y, position_Ballast.z))
    end
  if frame_count >= 3000 and not matrix_done then
    matrix_done = true
    print("MATRIX_BEGIN mc3b74935b6bb74e\n" .. table.concat(matrix_rows, "\n") .. "\nMATRIX_END mc3b74935b6bb74e")
    for matrix_pad = 1, 22 do print(" ") end
  end
  end
local function on_gui()
  end
return {play = play, update = update, late_update = late_update, fixed_update = fixed_update, on_gui = on_gui} 

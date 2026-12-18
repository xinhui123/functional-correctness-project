local matrix_rows = {}
local matrix_done = false
local function matrix_emit(value)
  if not matrix_done then table.insert(matrix_rows, value) end
end
-- Created 11/12/2026 17:43:48
local frame_count = 0
local refresh_rate = 25
local ballast_ref_key = "Ballast_cb14ff2c"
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
  if current_time  >= 2.0 then alpha2.start() end
  if current_time  >= 13.0 then alpha2.stop() end
  if current_time  >= 3.8 then alpha1.start() end
  if current_time  >= 13.0 then alpha1.stop() end
  if current_time  >= 15.0 then alpha3.start() end
  if current_time  >= 24.2 then alpha3.stop() end
  if current_time  >= 15.0 then alpha4.start() end
  if current_time  >= 26.0 then alpha4.stop() end
  -- End of the control sequence
  -- Print the position of the starting block every 1/5 seconds
  if frame_count % (100 / refresh_rate) == 0 then
    machine_info = machine.get_machine_info()
    block_1 = machine_info.get_block_info(0)
    position_1 = block_1.position()
    matrix_emit(string.format("%.2f, %s, %.1f, %.1f, %.1f", current_time, "ID_1", position_1.x, position_1.y, position_1.z))
    block_3 = machine_info.get_block_info("Wheel_0064cb66")
    position_3 = block_3.position()
    matrix_emit(string.format("%.2f, %s, %.1f, %.1f, %.1f", current_time, "ID_3", position_3.x, position_3.y, position_3.z))
    block_4 = machine_info.get_block_info("Wheel_b2eab1b6")
    position_4 = block_4.position()
    matrix_emit(string.format("%.2f, %s, %.1f, %.1f, %.1f", current_time, "ID_4", position_4.x, position_4.y, position_4.z))
    block_10 = machine_info.get_block_info("Wheel_3227e1fc")
    position_10 = block_10.position()
    matrix_emit(string.format("%.2f, %s, %.1f, %.1f, %.1f", current_time, "ID_10", position_10.x, position_10.y, position_10.z))
    block_11 = machine_info.get_block_info("Wheel_8aac8b1f")
    position_11 = block_11.position()
    matrix_emit(string.format("%.2f, %s, %.1f, %.1f, %.1f", current_time, "ID_11", position_11.x, position_11.y, position_11.z))
    block_18 = machine_info.get_block_info("Wheel_04192026")
    position_18 = block_18.position()
    matrix_emit(string.format("%.2f, %s, %.1f, %.1f, %.1f", current_time, "ID_18", position_18.x, position_18.y, position_18.z))
    block_21 = machine_info.get_block_info("Wheel_92cc85a9")
    position_21 = block_21.position()
    matrix_emit(string.format("%.2f, %s, %.1f, %.1f, %.1f", current_time, "ID_21", position_21.x, position_21.y, position_21.z))
    block_Ballast = machine_info.get_block_info("Ballast_cb14ff2c")
    position_Ballast = block_Ballast.position()
    matrix_emit(string.format("%.2f, %s, %.1f", current_time, "ID_Ballast", mass_value))
    matrix_emit(string.format("%.2f, %s, %.1f, %.1f, %.1f", current_time, "ID_Ballast", position_Ballast.x, position_Ballast.y, position_Ballast.z))
    end
  if frame_count >= 3000 and not matrix_done then
    matrix_done = true
    print("MATRIX_BEGIN mc56277b17d15848\n" .. table.concat(matrix_rows, "\n") .. "\nMATRIX_END mc56277b17d15848")
    for matrix_pad = 1, 22 do print(" ") end
  end
  end
local function on_gui()
  end
return {play = play, update = update, late_update = late_update, fixed_update = fixed_update, on_gui = on_gui} 

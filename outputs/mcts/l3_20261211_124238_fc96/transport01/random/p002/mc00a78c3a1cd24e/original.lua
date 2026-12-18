-- Created 11/12/2026 17:28:31
local frame_count = 0
local refresh_rate = 25
local ballast_ref_key = "Ballast_e878ffcc"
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
  -- Start of the control sequence
  local t = math.max(math.min((current_time - 0.5) / ramp_duration, 1.0), 0.005)
  mass_value = mass_min + (mass_max - mass_min) * t
  ballast_control.set_slider("mass", mass_value)
  if current_time  >= 2.0 then alpha2.start() end
  if current_time  >= 13.0 then alpha2.stop() end
  if current_time  >= 2.6 then alpha1.start() end
  if current_time  >= 13.0 then alpha1.stop() end
  if current_time  >= 15.0 then alpha3.start() end
  if current_time  >= 25.4 then alpha3.stop() end
  if current_time  >= 15.0 then alpha4.start() end
  if current_time  >= 26.0 then alpha4.stop() end
  -- End of the control sequence
  -- Print the position of the starting block every 1/5 seconds
  if frame_count % (100 / refresh_rate) == 0 then
    machine_info = machine.get_machine_info()
    block_1 = machine_info.get_block_info(0)
    position_1 = block_1.position()
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_1", position_1.x, position_1.y, position_1.z))
    block_3 = machine_info.get_block_info("Wheel_481664a7")
    position_3 = block_3.position()
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_3", position_3.x, position_3.y, position_3.z))
    block_5 = machine_info.get_block_info("Wheel_a473ca51")
    position_5 = block_5.position()
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_5", position_5.x, position_5.y, position_5.z))
    block_7 = machine_info.get_block_info("Wheel_a43b0a10")
    position_7 = block_7.position()
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_7", position_7.x, position_7.y, position_7.z))
    block_25 = machine_info.get_block_info("Wheel_0e835b94")
    position_25 = block_25.position()
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_25", position_25.x, position_25.y, position_25.z))
    block_26 = machine_info.get_block_info("Wheel_ea7640dd")
    position_26 = block_26.position()
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_26", position_26.x, position_26.y, position_26.z))
    block_Ballast = machine_info.get_block_info("Ballast_e878ffcc")
    position_Ballast = block_Ballast.position()
    print(string.format("%.1f, %s, %.1f", current_time, "ID_Ballast", mass_value))
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_Ballast", position_Ballast.x, position_Ballast.y, position_Ballast.z))
    end
  end
local function on_gui()
  end
return {play = play, update = update, late_update = late_update, fixed_update = fixed_update, on_gui = on_gui} 

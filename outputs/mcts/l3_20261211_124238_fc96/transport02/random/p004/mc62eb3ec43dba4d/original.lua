-- Created 11/12/2026 17:46:18
local frame_count = 0
local refresh_rate = 25
local ballast_ref_key = "Ballast_421da68a"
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
  if current_time  >= 2.0 then alpha1.start() end
  if current_time  >= 13.0 then alpha1.stop() end
  if current_time  >= 3.8 then alpha2.start() end
  if current_time  >= 13.0 then alpha2.stop() end
  if current_time  >= 15.0 then alpha3.start() end
  if current_time  >= 26.0 then alpha3.stop() end
  if current_time  >= 15.0 then alpha4.start() end
  if current_time  >= 24.2 then alpha4.stop() end
  -- End of the control sequence
  -- Print the position of the starting block every 1/5 seconds
  if frame_count % (100 / refresh_rate) == 0 then
    machine_info = machine.get_machine_info()
    block_1 = machine_info.get_block_info(0)
    position_1 = block_1.position()
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_1", position_1.x, position_1.y, position_1.z))
    block_8 = machine_info.get_block_info("Wheel_e0c7e120")
    position_8 = block_8.position()
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_8", position_8.x, position_8.y, position_8.z))
    block_10 = machine_info.get_block_info("Wheel_5c04b059")
    position_10 = block_10.position()
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_10", position_10.x, position_10.y, position_10.z))
    block_13 = machine_info.get_block_info("Wheel_cf73bd15")
    position_13 = block_13.position()
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_13", position_13.x, position_13.y, position_13.z))
    block_24 = machine_info.get_block_info("Wheel_07108e9b")
    position_24 = block_24.position()
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_24", position_24.x, position_24.y, position_24.z))
    block_Ballast = machine_info.get_block_info("Ballast_421da68a")
    position_Ballast = block_Ballast.position()
    print(string.format("%.1f, %s, %.1f", current_time, "ID_Ballast", mass_value))
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_Ballast", position_Ballast.x, position_Ballast.y, position_Ballast.z))
    end
  end
local function on_gui()
  end
return {play = play, update = update, late_update = late_update, fixed_update = fixed_update, on_gui = on_gui} 

-- Created 11/12/2026 17:45:24
local frame_count = 0
local refresh_rate = 25
local ballast_ref_key = "Ballast_beb47283"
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
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_1", position_1.x, position_1.y, position_1.z))
    block_2 = machine_info.get_block_info("Wheel_c9290755")
    position_2 = block_2.position()
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_2", position_2.x, position_2.y, position_2.z))
    block_3 = machine_info.get_block_info("Wheel_68ff71d7")
    position_3 = block_3.position()
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_3", position_3.x, position_3.y, position_3.z))
    block_12 = machine_info.get_block_info("Wheel_03f5ea0b")
    position_12 = block_12.position()
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_12", position_12.x, position_12.y, position_12.z))
    block_15 = machine_info.get_block_info("Wheel_04c823a8")
    position_15 = block_15.position()
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_15", position_15.x, position_15.y, position_15.z))
    block_Ballast = machine_info.get_block_info("Ballast_beb47283")
    position_Ballast = block_Ballast.position()
    print(string.format("%.1f, %s, %.1f", current_time, "ID_Ballast", mass_value))
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_Ballast", position_Ballast.x, position_Ballast.y, position_Ballast.z))
    end
  end
local function on_gui()
  end
return {play = play, update = update, late_update = late_update, fixed_update = fixed_update, on_gui = on_gui} 

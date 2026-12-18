-- Created 11/12/2026 18:20:11
local frame_count = 0
local refresh_rate = 25
local ballast_ref_key = "Ballast_9f2c5d8b"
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
  -- End of the control sequence
  -- Print the position of the starting block every 1/5 seconds
  if frame_count % (100 / refresh_rate) == 0 then
    machine_info = machine.get_machine_info()
    block_1 = machine_info.get_block_info(0)
    position_1 = block_1.position()
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_1", position_1.x, position_1.y, position_1.z))
    block_9 = machine_info.get_block_info("Wheel_b5442e82")
    position_9 = block_9.position()
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_9", position_9.x, position_9.y, position_9.z))
    block_15 = machine_info.get_block_info("Wheel_0f9d9ba1")
    position_15 = block_15.position()
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_15", position_15.x, position_15.y, position_15.z))
    block_16 = machine_info.get_block_info("Wheel_837aae74")
    position_16 = block_16.position()
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_16", position_16.x, position_16.y, position_16.z))
    block_19 = machine_info.get_block_info("Wheel_4059f8f8")
    position_19 = block_19.position()
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_19", position_19.x, position_19.y, position_19.z))
    block_Ballast = machine_info.get_block_info("Ballast_9f2c5d8b")
    position_Ballast = block_Ballast.position()
    print(string.format("%.1f, %s, %.1f", current_time, "ID_Ballast", mass_value))
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_Ballast", position_Ballast.x, position_Ballast.y, position_Ballast.z))
    end
  end
local function on_gui()
  end
return {play = play, update = update, late_update = late_update, fixed_update = fixed_update, on_gui = on_gui} 

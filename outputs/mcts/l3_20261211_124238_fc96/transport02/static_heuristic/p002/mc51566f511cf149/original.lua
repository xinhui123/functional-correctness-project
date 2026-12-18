-- Created 11/12/2026 17:41:26
local frame_count = 0
local refresh_rate = 25
local ballast_ref_key = "Ballast_425c16f3"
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
    block_10 = machine_info.get_block_info("Wheel_d4c9fbdd")
    position_10 = block_10.position()
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_10", position_10.x, position_10.y, position_10.z))
    block_14 = machine_info.get_block_info("Wheel_ebbba06f")
    position_14 = block_14.position()
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_14", position_14.x, position_14.y, position_14.z))
    block_19 = machine_info.get_block_info("Wheel_c434e9f9")
    position_19 = block_19.position()
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_19", position_19.x, position_19.y, position_19.z))
    block_21 = machine_info.get_block_info("Wheel_fdf94ee5")
    position_21 = block_21.position()
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_21", position_21.x, position_21.y, position_21.z))
    block_Ballast = machine_info.get_block_info("Ballast_425c16f3")
    position_Ballast = block_Ballast.position()
    print(string.format("%.1f, %s, %.1f", current_time, "ID_Ballast", mass_value))
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_Ballast", position_Ballast.x, position_Ballast.y, position_Ballast.z))
    end
  end
local function on_gui()
  end
return {play = play, update = update, late_update = late_update, fixed_update = fixed_update, on_gui = on_gui} 

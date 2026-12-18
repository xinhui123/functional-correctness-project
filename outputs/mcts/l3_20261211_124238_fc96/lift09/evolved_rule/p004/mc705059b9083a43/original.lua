-- Created 11/12/2026 15:28:09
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
  -- Start of the control sequence
  if current_time  >= 2.0 then alpha1.start() end
  if current_time  >= 32.0 then alpha1.stop() end
  -- End of the control sequence
  -- Print the position of the starting block every 1/5 seconds
  if frame_count % (100 / refresh_rate) == 0 then
    machine_info = machine.get_machine_info()
    block_A_2 = machine_info.get_block_info("WaterCannon_828f21f9")
    position_A_2 = block_A_2.position()
    burn_A_2 = block_A_2.burning()
    print(string.format("%.1f, %s, %s", current_time, "ID_A_2", tostring(burn_A_2)))
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_A_2", position_A_2.x, position_A_2.y, position_A_2.z))
    block_A_3 = machine_info.get_block_info("Torch_6d28ff18")
    position_A_3 = block_A_3.position()
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_A_3", position_A_3.x, position_A_3.y, position_A_3.z))
    block_A_4 = machine_info.get_block_info("WaterCannon_51c16d7e")
    position_A_4 = block_A_4.position()
    burn_A_4 = block_A_4.burning()
    print(string.format("%.1f, %s, %s", current_time, "ID_A_4", tostring(burn_A_4)))
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_A_4", position_A_4.x, position_A_4.y, position_A_4.z))
    block_B_2 = machine_info.get_block_info("SingleWoodenBlock_ea8cb5a6")
    position_B_2 = block_B_2.position()
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_B_2", position_B_2.x, position_B_2.y, position_B_2.z))
    end
  end
local function on_gui()
  end
return {play = play, update = update, late_update = late_update, fixed_update = fixed_update, on_gui = on_gui} 

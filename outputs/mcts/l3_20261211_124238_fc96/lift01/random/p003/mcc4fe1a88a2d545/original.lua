-- Created 11/12/2026 14:11:44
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
    block_A_3 = machine_info.get_block_info("WaterCannon_7f770475")
    position_A_3 = block_A_3.position()
    burn_A_3 = block_A_3.burning()
    print(string.format("%.1f, %s, %s", current_time, "ID_A_3", tostring(burn_A_3)))
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_A_3", position_A_3.x, position_A_3.y, position_A_3.z))
    block_B_2 = machine_info.get_block_info("SingleWoodenBlock_900c0d05")
    position_B_2 = block_B_2.position()
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_B_2", position_B_2.x, position_B_2.y, position_B_2.z))
    block_B_3 = machine_info.get_block_info("SingleWoodenBlock_4b69745e")
    position_B_3 = block_B_3.position()
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_B_3", position_B_3.x, position_B_3.y, position_B_3.z))
    block_1 = machine_info.get_block_info("Brace_10df18ee")
    position_1 = block_1.position()
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_1", position_1.x, position_1.y, position_1.z))
    end
  end
local function on_gui()
  end
return {play = play, update = update, late_update = late_update, fixed_update = fixed_update, on_gui = on_gui} 

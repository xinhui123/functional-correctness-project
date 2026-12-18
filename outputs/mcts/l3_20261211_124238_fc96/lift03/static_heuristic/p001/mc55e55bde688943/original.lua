-- Created 11/12/2026 14:29:44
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
    block_A_6 = machine_info.get_block_info("WaterCannon_24bf9ec6")
    position_A_6 = block_A_6.position()
    burn_A_6 = block_A_6.burning()
    print(string.format("%.1f, %s, %s", current_time, "ID_A_6", tostring(burn_A_6)))
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_A_6", position_A_6.x, position_A_6.y, position_A_6.z))
    block_B_3 = machine_info.get_block_info("SingleWoodenBlock_aa0377b0")
    position_B_3 = block_B_3.position()
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_B_3", position_B_3.x, position_B_3.y, position_B_3.z))
    block_B_4 = machine_info.get_block_info("SingleWoodenBlock_2b7da9f2")
    position_B_4 = block_B_4.position()
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_B_4", position_B_4.x, position_B_4.y, position_B_4.z))
    block_B_8 = machine_info.get_block_info("SingleWoodenBlock_04950566")
    position_B_8 = block_B_8.position()
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_B_8", position_B_8.x, position_B_8.y, position_B_8.z))
    end
  end
local function on_gui()
  end
return {play = play, update = update, late_update = late_update, fixed_update = fixed_update, on_gui = on_gui} 

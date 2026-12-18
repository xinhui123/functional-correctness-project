-- Created 11/12/2026 14:34:23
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
    block_A_5 = machine_info.get_block_info("Torch_63265abe")
    position_A_5 = block_A_5.position()
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_A_5", position_A_5.x, position_A_5.y, position_A_5.z))
    block_B_2 = machine_info.get_block_info("SingleWoodenBlock_7b976004")
    position_B_2 = block_B_2.position()
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_B_2", position_B_2.x, position_B_2.y, position_B_2.z))
    block_B_3 = machine_info.get_block_info("SingleWoodenBlock_9fd28975")
    position_B_3 = block_B_3.position()
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_B_3", position_B_3.x, position_B_3.y, position_B_3.z))
    block_B_4 = machine_info.get_block_info("SingleWoodenBlock_49bb788e")
    position_B_4 = block_B_4.position()
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_B_4", position_B_4.x, position_B_4.y, position_B_4.z))
    end
  end
local function on_gui()
  end
return {play = play, update = update, late_update = late_update, fixed_update = fixed_update, on_gui = on_gui} 

-- Created 11/12/2026 17:27:43
local frame_count = 0
local refresh_rate = 25
-- Start of the control configuration
local alpha2 = machine.new_key_emulator('Alpha2')
local alpha4 = machine.new_key_emulator('Alpha4')
local alpha3 = machine.new_key_emulator('Alpha3')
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
  if current_time  >= 13.0 then alpha1.stop() end
  if current_time  >= 2.6 then alpha2.start() end
  if current_time  >= 13.0 then alpha2.stop() end
  -- End of the control sequence
  -- Print the position of the starting block every 1/5 seconds
  if frame_count % (100 / refresh_rate) == 0 then
    machine_info = machine.get_machine_info()
    block_1 = machine_info.get_block_info(0)
    position_1 = block_1.position()
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_1", position_1.x, position_1.y, position_1.z))
    block_3 = machine_info.get_block_info("Wheel_3b0dbd3c")
    position_3 = block_3.position()
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_3", position_3.x, position_3.y, position_3.z))
    block_5 = machine_info.get_block_info("Wheel_9a980b38")
    position_5 = block_5.position()
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_5", position_5.x, position_5.y, position_5.z))
    block_12 = machine_info.get_block_info("Wheel_69eef99b")
    position_12 = block_12.position()
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_12", position_12.x, position_12.y, position_12.z))
    block_13 = machine_info.get_block_info("Wheel_873ccb99")
    position_13 = block_13.position()
    print(string.format("%.1f, %s, %.1f, %.1f, %.1f", current_time, "ID_13", position_13.x, position_13.y, position_13.z))
    end
  end
local function on_gui()
  end
return {play = play, update = update, late_update = late_update, fixed_update = fixed_update, on_gui = on_gui} 

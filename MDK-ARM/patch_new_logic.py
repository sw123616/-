import sys

c_file = r'e:\MX\JNN\Core\Src\main.c'
with open(c_file, 'r', encoding='utf-8') as f:
    c_content = f.read()

old_init_str = '''  // CyberGear 初始化 (设置目标电机ID)
  cybergear_init(126); // 假设为默认的 126

  // 停止电机
  // 官方手册强调：在关节运行时不可切换控制方式，如需切换需要先发送停止运行命令。
  cybergear_stop();
  HAL_Delay(100);

  // 设置电机为“速度模式” (模式编号为 2)
  // 0: 运控模式 | 1: 位置模式 | 2: 速度模式 | 3: 电流模式
  cybergear_set_run_mode(2);
  HAL_Delay(100);

  // 使能电机运行
  cybergear_enable();
  HAL_Delay(100);

  // 下发目标速度让电机缓慢转动
  // 速度模式下，向字典索引 0x700A 写入 float 类型数值来设置速度 (单位: rad/s)
  // 2.0 rad/s 约等于 19转/分钟，是一个非常缓慢且安全的速度
  cybergear_write_float_param(0x700A, 20.0f);
  /* USER CODE END 2 */'''

new_init_str = '''  // CyberGear 初始化 (设置目标电机ID)
  // ⚠️提示：默认出厂ID是 127 (0x7F)，如果您没改过电机ID，这里应该填 127。填 126 除非您确认改过ID。
  cybergear_init(126);

  // 1. 停止电机 (安全起见)
  cybergear_stop();
  HAL_Delay(100);

  // 2. 设置电机为“速度模式” (模式编号为 2)
  cybergear_set_run_mode(2);
  HAL_Delay(100);

  // 3. 使能电机运行
  cybergear_enable();
  HAL_Delay(100);

  // 4. 【新增】设置预设最大电流指令 (limit_cur)
  // 向索引 0x7018 写入 float 参数，例如限制最大电流为 5.0A
  cybergear_write_float_param(0x7018, 5.0f);
  HAL_Delay(100);

  // 5. 下发目标速度让电机转动 (spd_ref)
  // 20.0 rad/s 大约是 191 rpm
  cybergear_write_float_param(0x700A, 20.0f);
  /* USER CODE END 2 */'''

c_content = c_content.replace(old_init_str, new_init_str)

with open(c_file, 'w', encoding='utf-8') as f:
    f.write(c_content)

print("done")
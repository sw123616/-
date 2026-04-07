import sys

c_file = r'e:\MX\JNN\Core\Src\main.c'
with open(c_file, 'r', encoding='utf-8') as f:
    c_content = f.read()

# 替换初始化和启动部分
old_init_str = '''  /* 4. 配置发送 Header */
  TxHeader.Identifier = 0x123;
  TxHeader.IdType = FDCAN_STANDARD_ID;
  TxHeader.TxFrameType = FDCAN_DATA_FRAME;
  TxHeader.DataLength = FDCAN_DLC_BYTES_8;
  TxHeader.ErrorStateIndicator = FDCAN_ESI_ACTIVE;
  TxHeader.BitRateSwitch = FDCAN_BRS_OFF;
  TxHeader.FDFormat = FDCAN_CLASSIC_CAN;
  TxHeader.TxEventFifoControl = FDCAN_NO_TX_EVENTS;
  TxHeader.MessageMarker = 0;
  /* USER CODE END 2 */'''

new_init_str = '''  /* 4. 配置发送 Header */
  TxHeader.Identifier = 0x123;
  TxHeader.IdType = FDCAN_STANDARD_ID;
  TxHeader.TxFrameType = FDCAN_DATA_FRAME;
  TxHeader.DataLength = FDCAN_DLC_BYTES_8;
  TxHeader.ErrorStateIndicator = FDCAN_ESI_ACTIVE;
  TxHeader.BitRateSwitch = FDCAN_BRS_OFF;
  TxHeader.FDFormat = FDCAN_CLASSIC_CAN;
  TxHeader.TxEventFifoControl = FDCAN_NO_TX_EVENTS;
  TxHeader.MessageMarker = 0;

  // 延时等待电机上电与系统稳定
  HAL_Delay(1000);

  // CyberGear 初始化 (设置目标电机ID)
  cybergear_init(127); // 假设为默认的 127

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
  cybergear_write_float_param(0x700A, 2.0f);
  /* USER CODE END 2 */'''

c_content = c_content.replace(old_init_str, new_init_str)

# 替换主循环部分
old_loop_str = '''  /* Infinite loop */
  /* USER CODE BEGIN WHILE */
  while (1)
  {
    can_txd();
    /* 定时发送 CAN 数据 */

    HAL_Delay(10); /* 延时 1 hao秒 */
    /* USER CODE END WHILE */'''

new_loop_str = '''  /* Infinite loop */
  /* USER CODE BEGIN WHILE */
  while (1)
  {
    // 主循环内可以定期闪烁 LED 或处理其他业务逻辑
    // HAL_GPIO_TogglePin(GPIOC, GPIO_PIN_13); // 根据实际硬件调整引脚
    
    // 注意：某些情况下如果开启了 CAN 接收超时看门狗，可能需要在此处循环下发速度指令
    cybergear_write_float_param(0x700A, 2.0f);
    
    HAL_Delay(500);
    /* USER CODE END WHILE */'''

c_content = c_content.replace(old_loop_str, new_loop_str)

with open(c_file, 'w', encoding='utf-8') as f:
    f.write(c_content)

print("done")
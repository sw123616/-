import sys

file_path = r'e:\MX\JNN\Core\Src\main.c'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# Replace PV
content = content.replace('/* USER CODE BEGIN PV */\n\n/* USER CODE END PV */', 
'''/* USER CODE BEGIN PV */
FDCAN_FilterTypeDef sFilterConfig;
FDCAN_TxHeaderTypeDef TxHeader;
FDCAN_RxHeaderTypeDef RxHeader;
uint8_t TxData[8] = {0x11, 0x22, 0x33, 0x44, 0x55, 0x66, 0x77, 0x88};
uint8_t RxData[8];
/* USER CODE END PV */''')

# Replace USER CODE BEGIN 2
content = content.replace('/* USER CODE BEGIN 2 */\n\n  /* USER CODE END 2 */',
'''/* USER CODE BEGIN 2 */

  /* 1. 配置过滤器：接收所有标准帧 */
  sFilterConfig.IdType = FDCAN_STANDARD_ID;
  sFilterConfig.FilterIndex = 0;
  sFilterConfig.FilterType = FDCAN_FILTER_MASK;
  sFilterConfig.FilterConfig = FDCAN_FILTER_TO_RXFIFO0;
  sFilterConfig.FilterID1 = 0x0000;
  sFilterConfig.FilterID2 = 0x0000;
  if (HAL_FDCAN_ConfigFilter(&hfdcan1, &sFilterConfig) != HAL_OK)
  {
    Error_Handler();
  }
  
  /* 配置全局过滤器：拒绝未匹配的帧 */
  HAL_FDCAN_ConfigGlobalFilter(&hfdcan1, FDCAN_REJECT, FDCAN_REJECT, FDCAN_REJECT_REMOTE, FDCAN_REJECT_REMOTE);

  /* 2. 启动 FDCAN */
  if (HAL_FDCAN_Start(&hfdcan1) != HAL_OK)
  {
    Error_Handler();
  }

  /* 3. 激活 FIFO0 接收中断 */
  if (HAL_FDCAN_ActivateNotification(&hfdcan1, FDCAN_IT_RX_FIFO0_NEW_MESSAGE, 0) != HAL_OK)
  {
    Error_Handler();
  }

  /* 4. 配置发送 Header */
  TxHeader.Identifier = 0x123;
  TxHeader.IdType = FDCAN_STANDARD_ID;
  TxHeader.TxFrameType = FDCAN_DATA_FRAME;
  TxHeader.DataLength = FDCAN_DLC_BYTES_8;
  TxHeader.ErrorStateIndicator = FDCAN_ESI_ACTIVE;
  TxHeader.BitRateSwitch = FDCAN_BRS_OFF;
  TxHeader.FDFormat = FDCAN_CLASSIC_CAN;
  TxHeader.TxEventFifoControl = FDCAN_NO_TX_EVENTS;
  TxHeader.MessageMarker = 0;
  /* USER CODE END 2 */''')

# Replace USER CODE BEGIN WHILE
content = content.replace('/* USER CODE BEGIN WHILE */\n  while (1)\n  {\n    /* USER CODE END WHILE */',
'''/* USER CODE BEGIN WHILE */
  while (1)
  {
    /* 定时发送 CAN 数据 */
    if (HAL_FDCAN_AddMessageToTxFifoQ(&hfdcan1, &TxHeader, TxData) != HAL_OK)
    {
      Error_Handler();
    }
    
    TxData[0]++; /* 修改数据以便观察 */
    HAL_Delay(1000); /* 延时 1 秒 */
    /* USER CODE END WHILE */''')

# Replace USER CODE BEGIN 4
content = content.replace('/* USER CODE BEGIN 4 */\n\n/* USER CODE END 4 */',
'''/* USER CODE BEGIN 4 */
void HAL_FDCAN_RxFifo0Callback(FDCAN_HandleTypeDef *hfdcan, uint32_t RxFifo0ITs)
{
  if((RxFifo0ITs & FDCAN_IT_RX_FIFO0_NEW_MESSAGE) != RESET)
  {
    /* 从 FIFO0 读取接收到的数据 */
    if (HAL_FDCAN_GetRxMessage(hfdcan, FDCAN_RX_FIFO0, &RxHeader, RxData) != HAL_OK)
    {
      Error_Handler();
    }
    
    /* 在这里可以添加对 RxData 的处理逻辑 */
  }
}
/* USER CODE END 4 */''')

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)

print("done")
import sys

# 处理 cybergear_arm.h
h_file = r'e:\MX\JNN\DSP\cybergear_arm.h'
with open(h_file, 'r', encoding='utf-8') as f:
    h_content = f.read()

h_content = h_content.replace('extern CAN_HandleTypeDef hcan1;', 'extern FDCAN_HandleTypeDef hfdcan1;')
h_content = h_content.replace('extern CAN_HandleTypeDef hcan2;', 'extern FDCAN_HandleTypeDef hfdcan2;')

with open(h_file, 'w', encoding='utf-8') as f:
    f.write(h_content)

# 处理 cybergear_arm.c
c_file = r'e:\MX\JNN\DSP\cybergear_arm.c'
with open(c_file, 'r', encoding='utf-8') as f:
    c_content = f.read()

c_content = c_content.replace('CAN_HandleTypeDef hcan1;', 'FDCAN_HandleTypeDef hfdcan1;')
c_content = c_content.replace('CAN_HandleTypeDef hcan2;', 'FDCAN_HandleTypeDef hfdcan2;')

# 替换 CAN2_SendFrame
old_send_frame = '''void CAN2_SendFrame(uint32_t extid, uint8_t *data, uint8_t len)
{
    CAN_TxHeaderTypeDef tx_header;
    uint32_t tx_mailbox;
    // 配置CAN扩展帧
    tx_header.IDE = CAN_ID_EXT;
    tx_header.ExtId = extid;
    tx_header.RTR = CAN_RTR_DATA;
    tx_header.DLC = len;
    // 发送帧
    HAL_CAN_AddTxMessage(&hcan2, &tx_header, data, &tx_mailbox);
}'''

new_send_frame = '''void CAN2_SendFrame(uint32_t extid, uint8_t *data, uint8_t len)
{
    FDCAN_TxHeaderTypeDef tx_header;
    // 配置CAN扩展帧
    tx_header.Identifier = extid;
    tx_header.IdType = FDCAN_EXTENDED_ID;
    tx_header.TxFrameType = FDCAN_DATA_FRAME;
    tx_header.DataLength = FDCAN_DLC_BYTES_8; // 简化的长度映射，假设传过来的都是8
    tx_header.ErrorStateIndicator = FDCAN_ESI_ACTIVE;
    tx_header.BitRateSwitch = FDCAN_BRS_OFF;
    tx_header.FDFormat = FDCAN_CLASSIC_CAN;
    tx_header.TxEventFifoControl = FDCAN_NO_TX_EVENTS;
    tx_header.MessageMarker = 0;
    // 发送帧
    HAL_FDCAN_AddMessageToTxFifoQ(&hfdcan2, &tx_header, data);
}'''
c_content = c_content.replace(old_send_frame, new_send_frame)

# 替换 CAN1_SendFeedback
old_send_feedback = '''void CAN1_SendFeedback(EndPoint_t *p)
{
    CAN_TxHeaderTypeDef tx_header;
    uint32_t tx_mailbox;
    uint8_t data[8] = {0};
    
    // 封装x/y坐标（float转4字节）
    memcpy(&data[0], &p->x, 4);
    memcpy(&data[4], &p->y, 4);
    // 配置CAN扩展帧
    tx_header.IDE = CAN_ID_EXT;
    tx_header.ExtId = CMD_FEEDBACK;
    tx_header.RTR = CAN_RTR_DATA;
    tx_header.DLC = 8;
    // 发送反馈
    HAL_CAN_AddTxMessage(&hcan1, &tx_header, data, &tx_mailbox);
}'''

new_send_feedback = '''void CAN1_SendFeedback(EndPoint_t *p)
{
    FDCAN_TxHeaderTypeDef tx_header;
    uint8_t data[8] = {0};
    
    // 封装x/y坐标（float转4字节）
    memcpy(&data[0], &p->x, 4);
    memcpy(&data[4], &p->y, 4);
    // 配置CAN扩展帧
    tx_header.Identifier = CMD_FEEDBACK;
    tx_header.IdType = FDCAN_EXTENDED_ID;
    tx_header.TxFrameType = FDCAN_DATA_FRAME;
    tx_header.DataLength = FDCAN_DLC_BYTES_8;
    tx_header.ErrorStateIndicator = FDCAN_ESI_ACTIVE;
    tx_header.BitRateSwitch = FDCAN_BRS_OFF;
    tx_header.FDFormat = FDCAN_CLASSIC_CAN;
    tx_header.TxEventFifoControl = FDCAN_NO_TX_EVENTS;
    tx_header.MessageMarker = 0;
    // 发送反馈
    HAL_FDCAN_AddMessageToTxFifoQ(&hfdcan1, &tx_header, data);
}'''
c_content = c_content.replace(old_send_feedback, new_send_feedback)

# 替换中断回调
old_rx_callback = '''void HAL_CAN_RxFifo0MsgPendingCallback(CAN_HandleTypeDef *hcan)
{
    if(hcan->Instance == CAN1)
    {
        CAN_RxHeaderTypeDef rx_header;
        uint8_t rx_data[8] = {0};
        EndPoint_t new_pos = target_pos;
        
        // 读取CAN1接收帧
        HAL_CAN_GetRxMessage(hcan, CAN_RX_FIFO0, &rx_header, rx_data);
        
        // 解析键盘指令
        if(rx_header.ExtId == CMD_KEY)'''

new_rx_callback = '''void HAL_FDCAN_RxFifo0Callback(FDCAN_HandleTypeDef *hfdcan, uint32_t RxFifo0ITs)
{
    if(hfdcan->Instance == FDCAN1 && ((RxFifo0ITs & FDCAN_IT_RX_FIFO0_NEW_MESSAGE) != RESET))
    {
        FDCAN_RxHeaderTypeDef rx_header;
        uint8_t rx_data[8] = {0};
        EndPoint_t new_pos = target_pos;
        
        // 读取CAN1接收帧
        HAL_FDCAN_GetRxMessage(hfdcan, FDCAN_RX_FIFO0, &rx_header, rx_data);
        
        // 解析键盘指令
        if(rx_header.Identifier == CMD_KEY)'''
c_content = c_content.replace(old_rx_callback, new_rx_callback)

# 替换剩余的 ExtId 为 Identifier
c_content = c_content.replace('rx_header.ExtId == CMD_POS', 'rx_header.Identifier == CMD_POS')
c_content = c_content.replace('rx_header.ExtId == CMD_QUERY', 'rx_header.Identifier == CMD_QUERY')

# 修复 memcpy 错误：在 C 中取宏的值地址会导致错误。
# 将宏转为局部变量。
old_pos_mode = '''    // 2. 设置位置模式速度限制（0x7017=CG_SPD_LIMIT）
    index = CG_ID_LIMIT_SPD;
    memcpy(&data[0], &index, 2);
    memcpy(&data[4], &CG_SPD_LIMIT, 4);
    CAN2_SendFrame(extid, data, 8);
    HAL_Delay(5);
    
    // 3. 设置位置模式电流限制（0x7018=CG_CUR_LIMIT）
    index = CG_ID_LIMIT_CUR;
    memcpy(&data[0], &index, 2);
    memcpy(&data[4], &CG_CUR_LIMIT, 4);
    CAN2_SendFrame(extid, data, 8);'''

new_pos_mode = '''    // 2. 设置位置模式速度限制（0x7017=CG_SPD_LIMIT）
    float spd_limit = CG_SPD_LIMIT;
    index = CG_ID_LIMIT_SPD;
    memcpy(&data[0], &index, 2);
    memcpy(&data[4], &spd_limit, 4);
    CAN2_SendFrame(extid, data, 8);
    HAL_Delay(5);
    
    // 3. 设置位置模式电流限制（0x7018=CG_CUR_LIMIT）
    float cur_limit = CG_CUR_LIMIT;
    index = CG_ID_LIMIT_CUR;
    memcpy(&data[0], &index, 2);
    memcpy(&data[4], &cur_limit, 4);
    CAN2_SendFrame(extid, data, 8);'''
c_content = c_content.replace(old_pos_mode, new_pos_mode)

with open(c_file, 'w', encoding='utf-8') as f:
    f.write(c_content)

print("done")
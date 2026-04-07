import sys

c_file = r'e:\MX\JNN\DSP\cybergear_arm.c'
with open(c_file, 'r', encoding='utf-8') as f:
    c_content = f.read()

old_str = '''    // 将结构体拼接为29位扩展帧ID
    // 拼接规则: Bit28~24 为 mode, Bit23~8 为 data, Bit7~0 为 id
    uint32_t extId = (txCanIdEx.mode << 24) | (txCanIdEx.data << 8) | txCanIdEx.id;
    
    // TODO: 在此处填入您的单片机 CAN 发送底层代码
    // 示例 (STM32):
    // TxHeader.ExtId = extId;
    // TxHeader.IDE = CAN_ID_EXT;
    // TxHeader.RTR = CAN_RTR_DATA;
    // TxHeader.DLC = txMsg.tx_dlen;
    HAL_CAN_AddTxMessage(&hcan, &TxHeader, txMsg.tx_data, &TxMailbox);'''

new_str = '''    // 将结构体拼接为29位扩展帧ID
    // 拼接规则: Bit28~24 为 mode, Bit23~8 为 data, Bit7~0 为 id
    uint32_t extId = (txCanIdEx.mode << 24) | (txCanIdEx.data << 8) | txCanIdEx.id;
    
    // 使用 FDCAN 接口发送 8 字节全 0 数据
    extern FDCAN_HandleTypeDef hfdcan1; // 声明外部 FDCAN 句柄 (根据实际使用的CAN口修改，如 hfdcan2)
    FDCAN_TxHeaderTypeDef tx_header;
    uint8_t zero_data[8] = {0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00};
    
    // 配置CAN扩展帧
    tx_header.Identifier = extId;
    tx_header.IdType = FDCAN_EXTENDED_ID;
    tx_header.TxFrameType = FDCAN_DATA_FRAME;
    tx_header.DataLength = FDCAN_DLC_BYTES_8;
    tx_header.ErrorStateIndicator = FDCAN_ESI_ACTIVE;
    tx_header.BitRateSwitch = FDCAN_BRS_OFF;
    tx_header.FDFormat = FDCAN_CLASSIC_CAN;
    tx_header.TxEventFifoControl = FDCAN_NO_TX_EVENTS;
    tx_header.MessageMarker = 0;
    
    // 发送全0帧
    HAL_FDCAN_AddMessageToTxFifoQ(&hfdcan1, &tx_header, zero_data);'''

c_content = c_content.replace(old_str, new_str)

with open(c_file, 'w', encoding='utf-8') as f:
    f.write(c_content)

print("done")
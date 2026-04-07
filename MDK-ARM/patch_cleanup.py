import sys

c_file = r'e:\MX\JNN\DSP\cybergear_arm.c'
with open(c_file, 'r', encoding='utf-8') as f:
    c_content = f.read()

# 删除 zero_data 数组定义
old_zero = '''    // 拼接规则: Bit28~24 为 mode, Bit23~8 为 data, Bit7~0 为 id
    uint32_t extId = (txCanIdEx.mode << 24) | (txCanIdEx.data << 8) | txCanIdEx.id;
    
 extern FDCAN_HandleTypeDef hfdcan2;
    FDCAN_TxHeaderTypeDef tx_header;
    uint8_t zero_data[8] = {0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00};
    
    // 配置CAN扩展帧
    tx_header.Identifier = extId;'''

new_zero = '''    // 拼接规则: Bit28~24 为 mode, Bit23~8 为 data, Bit7~0 为 id
    uint32_t extId = (txCanIdEx.mode << 24) | (txCanIdEx.data << 8) | txCanIdEx.id;
    
    extern FDCAN_HandleTypeDef hfdcan2;
    FDCAN_TxHeaderTypeDef tx_header;
    
    // 配置CAN扩展帧
    tx_header.Identifier = extId;'''

c_content = c_content.replace(old_zero, new_zero)

# 修复上次脚本漏掉的 cybergear_stop 函数中的 can_txd() 调用
old_stop = '''    txMsg.tx_dlen  = 8;
    for(uint8_t i = 0; i < 8; i++) {
        txMsg.tx_data[i] = 0;
    }
    
}'''

new_stop = '''    txMsg.tx_dlen  = 8;
    for(uint8_t i = 0; i < 8; i++) {
        txMsg.tx_data[i] = 0;
    }
    can_txd();
}'''

c_content = c_content.replace(old_stop, new_stop)

with open(c_file, 'w', encoding='utf-8') as f:
    f.write(c_content)

print("done")
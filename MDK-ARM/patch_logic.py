import sys

c_file = r'e:\MX\JNN\DSP\cybergear_arm.c'
with open(c_file, 'r', encoding='utf-8') as f:
    c_content = f.read()

# 修复 can_txd 函数：应该发送 txMsg.tx_data 而不是 zero_data
old_txd_str = '''    // 检查是否有可用空闲邮箱，防止发送队列满导致死机或发不出
    if (HAL_FDCAN_GetTxFifoFreeLevel(&hfdcan2) > 0)
    {
        HAL_FDCAN_AddMessageToTxFifoQ(&hfdcan2, &tx_header, zero_data);
    }'''

new_txd_str = '''    // 检查是否有可用空闲邮箱，防止发送队列满导致死机或发不出
    if (HAL_FDCAN_GetTxFifoFreeLevel(&hfdcan2) > 0)
    {
        HAL_FDCAN_AddMessageToTxFifoQ(&hfdcan2, &tx_header, txMsg.tx_data);
    }'''

c_content = c_content.replace(old_txd_str, new_txd_str)

# 修复其他指令函数：缺少对 can_txd() 的调用
old_enable = '''    txMsg.tx_dlen  = 8;
    for(uint8_t i = 0; i < 8; i++) {
        txMsg.tx_data[i] = 0;
    }
    
}'''
new_enable = '''    txMsg.tx_dlen  = 8;
    for(uint8_t i = 0; i < 8; i++) {
        txMsg.tx_data[i] = 0;
    }
    can_txd();
}'''
c_content = c_content.replace(old_enable, new_enable)

old_set_mode = '''    // Byte0~1 写入 Index, Byte4 写入模式值
    memcpy(&txMsg.tx_data[0], &index, 2);
    memcpy(&txMsg.tx_data[4], &runmode, 1);
    
}'''
new_set_mode = '''    // Byte0~1 写入 Index, Byte4 写入模式值
    memcpy(&txMsg.tx_data[0], &index, 2);
    memcpy(&txMsg.tx_data[4], &runmode, 1);
    can_txd();
}'''
c_content = c_content.replace(old_set_mode, new_set_mode)

old_write_param = '''    // Byte0~1 写入 Index, Byte4~7 写入浮点数值
    memcpy(&txMsg.tx_data[0], &index, 2);
    memcpy(&txMsg.tx_data[4], &ref, 4);

}'''
new_write_param = '''    // Byte0~1 写入 Index, Byte4~7 写入浮点数值
    memcpy(&txMsg.tx_data[0], &index, 2);
    memcpy(&txMsg.tx_data[4], &ref, 4);
    can_txd();
}'''
c_content = c_content.replace(old_write_param, new_write_param)

with open(c_file, 'w', encoding='utf-8') as f:
    f.write(c_content)

print("done")
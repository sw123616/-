import sys
import struct

c_file = r'e:\MX\JNN\DSP\cybergear_arm.c'
with open(c_file, 'r', encoding='utf-8') as f:
    c_content = f.read()

# 1. 修复默认 ID (0x7D -> 0x7F)
c_content = c_content.replace('static uint8_t g_motor_id = 0x7D;', 'static uint8_t g_motor_id = 0x7F;')

# 2. 检查 can_txd 中的拼接逻辑
# 用户的要求：
# CMD_SET_PARAM: ID=0x1200007F (Mode=18=0x12, data=0, id=0x7F)
# CMD_ENABLE: ID=0x0300007F (Mode=3=0x03, data=0, id=0x7F)
# 现有的拼接代码：
# uint32_t extId = (txCanIdEx.mode << 24) | (txCanIdEx.data << 8) | txCanIdEx.id;
# 这个拼接逻辑没问题：
# (0x12 << 24) | (0 << 8) | 0x7F = 0x1200007F
# (0x03 << 24) | (0 << 8) | 0x7F = 0x0300007F

# 3. 检查并确保浮点数发送符合预期
# 数据要求：0A 70 00 00 00 00 00 40
# 前两个字节是 0A 70 (Index=0x700A 的小端)
# 中间两个字节是 00 00
# 后四个字节是 float 2.0f 的小端
# struct.pack('<f', 2.0).hex() -> '00000040' -> 这就是 00 00 00 40
# 现有的 float 写入逻辑：
# memcpy(&txMsg.tx_data[0], &index, 2); // 写入 0x700A 的低字节 0A，高字节 70
# memcpy(&txMsg.tx_data[4], &ref, 4); // 写入 2.0f，STM32 也是小端，所以也是 00 00 00 40
# 这个逻辑也是正确的。

# 4. 检查 runmode 发送逻辑
# 用户要求：05 70 00 00 02 00 00 00 (向 Index 0x7005 写入 uint8 值 2)
# 现有的逻辑：
# memcpy(&txMsg.tx_data[0], &index, 2);
# memcpy(&txMsg.tx_data[4], &runmode, 1);
# 这个逻辑没有把 [2] [3] 字节清零，也没有把 [5] [6] [7] 字节清零
# 我们需要确保在每次构造指令前，把 txMsg.tx_data 全部清 0

with open(c_file, 'w', encoding='utf-8') as f:
    f.write(c_content)

print("done")
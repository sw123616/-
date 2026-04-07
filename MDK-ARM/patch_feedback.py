import sys

c_file = r'e:\MX\JNN\Core\Src\main.c'
with open(c_file, 'r', encoding='utf-8') as f:
    c_content = f.read()

# 1. 添加全局变量
old_pv = '''// 机械臂状态与目标变量
float target_x = 0.20f;
float target_y = 0.00f;
float joint1 = 0.0f;
float joint2 = 0.0f;
/* USER CODE END PV */'''

new_pv = '''// 机械臂状态与目标变量
float target_x = 0.20f;
float target_y = 0.00f;
float joint1 = 0.0f;
float joint2 = 0.0f;

// 定义全局变量，用于存储电机的真实反馈状态
float real_pos_j1 = 0.0f, real_vel_j1 = 0.0f, real_tor_j1 = 0.0f, temp_j1 = 0.0f;
float real_pos_j2 = 0.0f, real_vel_j2 = 0.0f, real_tor_j2 = 0.0f, temp_j2 = 0.0f;
/* USER CODE END PV */'''

c_content = c_content.replace(old_pv, new_pv)

# 2. 添加 uint_to_float 函数并更新中断回调函数
old_callback = '''// 4. FDCAN接收中断回调函数 (处理上位机指令)
void HAL_FDCAN_RxFifo0Callback(FDCAN_HandleTypeDef *hfdcan, uint32_t RxFifo0ITs)
{
    if((RxFifo0ITs & FDCAN_IT_RX_FIFO0_NEW_MESSAGE) != RESET)
    {
        /* 从 FIFO0 读取接收到的数据 */
        if (HAL_FDCAN_GetRxMessage(hfdcan, FDCAN_RX_FIFO0, &RxHeader, RxData) != HAL_OK)
        {
            Error_Handler();
        }
        
        // 假设上位机发送的控制帧 ID 为 0x20
        if(RxHeader.Identifier == 0x20)
        {
            // 假设 Byte0 = 1 代表位置控制指令
            if(RxData[0] == 1)
            {
                // 解析坐标 x 和 y (使用内存指针强转直接读取浮点数)
                float x = *(float*)&RxData[1];
                float y = *(float*)&RxData[4]; // 注意这里数据可能有重叠或对齐问题，实际通信建议使用 memcpy

                target_x = x; 
                target_y = y;
                
                // 执行逆运动学解算，得出两个关节角度
                arm_ik_solve(x, y, &joint1, &joint2);
                
                // 下发位置控制指令
                set_motor_pos(MOTOR_J1_ID, joint1);
                set_motor_pos(MOTOR_J2_ID, joint2);
            }
        }
    }
}'''

new_callback = '''// 16位无符号整型转浮点数 (用于解析反馈帧)
static float uint_to_float(uint16_t x, float x_min, float x_max, int bits)
{
    uint32_t span = (1 << bits) - 1;
    float offset = x_max - x_min;
    return offset * x / span + x_min;
}

// 4. FDCAN接收中断回调函数 (处理上位机指令 + 解析电机反馈)
void HAL_FDCAN_RxFifo0Callback(FDCAN_HandleTypeDef *hfdcan, uint32_t RxFifo0ITs)
{
    if((RxFifo0ITs & FDCAN_IT_RX_FIFO0_NEW_MESSAGE) != RESET)
    {
        /* 从 FIFO0 读取接收到的数据 */
        if (HAL_FDCAN_GetRxMessage(hfdcan, FDCAN_RX_FIFO0, &RxHeader, RxData) != HAL_OK)
        {
            Error_Handler();
        }
        
        // ==========================================
        // 分支 A: 接收上位机指令 (标准帧 ID: 0x20)
        // ==========================================
        if(RxHeader.IdType == FDCAN_STANDARD_ID && RxHeader.Identifier == 0x20)
        {
            if(RxData[0] == 1) // 位置控制指令
            {
                float x = *(float*)&RxData[1];
                float y = *(float*)&RxData[4];

                target_x = x; 
                target_y = y;
                
                arm_ik_solve(x, y, &joint1, &joint2);
                
                set_motor_pos(MOTOR_J1_ID, joint1);
                set_motor_pos(MOTOR_J2_ID, joint2);
            }
        }
        // ==========================================
        // 分支 B: 接收电机反馈帧 (扩展帧)
        // ==========================================
        else if(RxHeader.IdType == FDCAN_EXTENDED_ID)
        {
            // 解析 29位扩展帧 ID
            // Bit 28~24: 通信类型 | Bit 23~8: 电机主发数据 | Bit 7~0: 电机 CAN ID
            uint8_t mode = (RxHeader.Identifier >> 24) & 0x1F;
            uint8_t motor_id = RxHeader.Identifier & 0xFF;

            // 判断是否为通信类型 2 (电机运行状态反馈帧)
            if (mode == 2)
            {
                // 提取 8 字节数据载荷
                uint16_t pos_int = (RxData[0] << 8) | RxData[1];
                uint16_t vel_int = (RxData[2] << 8) | RxData[3];
                uint16_t tor_int = (RxData[4] << 8) | RxData[5];
                uint16_t temp_int= (RxData[6] << 8) | RxData[7];

                // 还原为真实物理量 (需要使用 cybergear_arm.h 中的 MAX/MIN 宏)
                float rx_pos    = uint_to_float(pos_int, P_MIN, P_MAX, 16);
                float rx_vel    = uint_to_float(vel_int, V_MIN, V_MAX, 16);
                float rx_torque = uint_to_float(tor_int, T_MIN, T_MAX, 16);
                float rx_temp   = temp_int / 10.0f; // 手册规定温度直接除以10

                // 区分并存储不同电机的状态
                if (motor_id == MOTOR_J1_ID) {
                    real_pos_j1 = rx_pos;
                    real_vel_j1 = rx_vel;
                    real_tor_j1 = rx_torque;
                    temp_j1     = rx_temp;
                }
                else if (motor_id == MOTOR_J2_ID) {
                    real_pos_j2 = rx_pos;
                    real_vel_j2 = rx_vel;
                    real_tor_j2 = rx_torque;
                    temp_j2     = rx_temp;
                }
            }
        }
    }
}'''

c_content = c_content.replace(old_callback, new_callback)

with open(c_file, 'w', encoding='utf-8') as f:
    f.write(c_content)

print("done")
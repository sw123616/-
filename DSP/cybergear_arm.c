#include "cybergear_arm.h"
#include <string.h> // 使用到了 memcpy

TxCanIdEx_t txCanIdEx;
TxMsg_t txMsg;

// 浮点数转整型映射函数 (用于运控模式数据压缩)
static uint16_t float_to_uint(float x, float x_min, float x_max, int bits)
{
    float span = x_max - x_min;
    float offset = x_min;
    if(x > x_max) x = x_max;
    else if(x < x_min) x = x_min;
    return (uint16_t) ((x - offset) * ((float)((1 << bits) - 1)) / span);
}

// 底层CAN发送函数
void can_txd(void)
{
    uint32_t extId = (txCanIdEx.mode << 24) | (txCanIdEx.data << 8) | txCanIdEx.id;
    extern FDCAN_HandleTypeDef hfdcan2;
    FDCAN_TxHeaderTypeDef tx_header;
    
    tx_header.Identifier = extId;
    tx_header.IdType = FDCAN_EXTENDED_ID;
    tx_header.TxFrameType = FDCAN_DATA_FRAME;
    tx_header.DataLength = FDCAN_DLC_BYTES_8;
    tx_header.ErrorStateIndicator = FDCAN_ESI_ACTIVE;
    tx_header.BitRateSwitch = FDCAN_BRS_OFF;
    tx_header.FDFormat = FDCAN_CLASSIC_CAN;
    tx_header.TxEventFifoControl = FDCAN_NO_TX_EVENTS;
    tx_header.MessageMarker = 0;
    
    if (HAL_FDCAN_GetTxFifoFreeLevel(&hfdcan2) > 0) {
        HAL_FDCAN_AddMessageToTxFifoQ(&hfdcan2, &tx_header, txMsg.tx_data);
    }
}

// 1、电机使能运行帧（通信类型3）
void motor_enable(uint8_t id, uint16_t master_id)
{
    txCanIdEx.mode = 3;
    txCanIdEx.id = id;
    txCanIdEx.res = 0;
    txCanIdEx.data = master_id;
    txMsg.tx_dlen = 8;
    for(uint8_t i=0; i<8; i++)
    {
        txMsg.tx_data[i] = 0;
    }
    can_txd();
}

// 2、运控模式电机控制指令（通信类型1）
void motor_controlmode(uint8_t id, float torque, float MechPosition, float speed, float kp, float kd)
{
    txCanIdEx.mode = 1;
    txCanIdEx.id = id;
    txCanIdEx.res = 0;
    txCanIdEx.data = float_to_uint(torque, T_MIN, T_MAX, 16);
    txMsg.tx_dlen = 8;
    txMsg.tx_data[0] = float_to_uint(MechPosition, P_MIN, P_MAX, 16) >> 8;
    txMsg.tx_data[1] = float_to_uint(MechPosition, P_MIN, P_MAX, 16);
    txMsg.tx_data[2] = float_to_uint(speed, V_MIN, V_MAX, 16) >> 8;
    txMsg.tx_data[3] = float_to_uint(speed, V_MIN, V_MAX, 16);
    txMsg.tx_data[4] = float_to_uint(kp, KP_MIN, KP_MAX, 16) >> 8;
    txMsg.tx_data[5] = float_to_uint(kp, KP_MIN, KP_MAX, 16);
    txMsg.tx_data[6] = float_to_uint(kd, KD_MIN, KD_MAX, 16) >> 8;
    txMsg.tx_data[7] = float_to_uint(kd, KD_MIN, KD_MAX, 16);
    can_txd();
}

// 3、电机停止运行帧（通信类型4）
void motor_reset(uint8_t id, uint16_t master_id)
{
    txCanIdEx.mode = 4;
    txCanIdEx.id = id;
    txCanIdEx.res = 0;
    txCanIdEx.data = master_id;
    txMsg.tx_dlen = 8;
    for(uint8_t i=0; i<8; i++)
    {
        txMsg.tx_data[i] = 0;
    }
    can_txd();
}

// 4、电机模式参数写入命令（通信类型18，运行模式切换）
// 优化：将 runmode 和 index 作为参数传入，避免全局变量污染
void motor_modechange(uint8_t id, uint16_t master_id, uint16_t index, uint8_t runmode)
{
    txCanIdEx.mode = 0x12; // 18的十六进制
    txCanIdEx.id = id;
    txCanIdEx.res = 0;
    txCanIdEx.data = master_id;
    txMsg.tx_dlen = 8;
    for(uint8_t i=0; i<8; i++)
    {
        txMsg.tx_data[i] = 0;
    }
    memcpy(&txMsg.tx_data[0], &index, 2);
    memcpy(&txMsg.tx_data[4], &runmode, 1);
    can_txd();
}

// 5、电机模式参数写入命令（通信类型18，控制参数写入）
// 优化：将 ref 和 index 作为参数传入
void motor_write(uint8_t id, uint16_t master_id, uint16_t index, float ref)
{
    txCanIdEx.mode = 0x12; // 18的十六进制
    txCanIdEx.id = id;
    txCanIdEx.res = 0;
    txCanIdEx.data = master_id;
    txMsg.tx_dlen = 8;
    for(uint8_t i=0; i<8; i++)
    {
        txMsg.tx_data[i] = 0;
    }
    memcpy(&txMsg.tx_data[0], &index, 2);
    memcpy(&txMsg.tx_data[4], &ref, 4);
    can_txd();
}

// 6、获取设备ID命令（通信类型0）
void motor_req_uid(uint8_t id, uint16_t master_id)
{
    txCanIdEx.mode = 0;
    txCanIdEx.id = id;
    txCanIdEx.res = 0;
    txCanIdEx.data = master_id;
    txMsg.tx_dlen = 8;
    for(uint8_t i=0; i<8; i++)
    {
        txMsg.tx_data[i] = 0;
    }
    can_txd();
}

// 7、设置电机CAN ID（通信类型7）
void motor_set_can_id(uint8_t id, uint16_t master_id, uint8_t new_id, uint8_t *uid)
{
    txCanIdEx.mode = 7;
    txCanIdEx.id = id;
    txCanIdEx.res = 0;
    // 数据区高8位为新ID，低8位为Master ID
    txCanIdEx.data = (new_id << 8) | master_id; 
    txMsg.tx_dlen = 8;
    if (uid != NULL) {
        for(uint8_t i=0; i<8; i++) {
            txMsg.tx_data[i] = uid[i];
        }
    } else {
        for(uint8_t i=0; i<8; i++) {
            txMsg.tx_data[i] = 0;
        }
    }
    can_txd();
}

// 8、设置电机零位（通信类型6）
void motor_set_zero(uint8_t id, uint16_t master_id)
{
    txCanIdEx.mode = 6;
    txCanIdEx.id = id;
    txCanIdEx.res = 0;
    txCanIdEx.data = master_id;
    
    txMsg.tx_dlen = 8;
    txMsg.tx_data[0] = 0x01; // Data[0]=1 代表将当前位置设为机械零位
    for(uint8_t i = 1; i < 8; i++)
    {
        txMsg.tx_data[i] = 0;
    }
    can_txd();
}

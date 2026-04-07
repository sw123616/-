#ifndef CYBERGEAR_ARM_H
#define CYBERGEAR_ARM_H

#include "main.h" 
#include "fdcan.h"
#include <stdint.h>
#include <string.h>

// CAN通信类型定义
#define CMD_GET_ID         0    // 获取设备ID
#define CMD_CTRL_MODE      1    // 运控模式电机控制指令
#define CMD_ENABLE         3    // 电机使能运行
#define CMD_STOP           4    // 电机停止运行
#define CMD_SET_ZERO       6    // 设置电机零位
#define CMD_SET_CAN_ID     7    // 设置电机CAN ID
#define CMD_SET_PARAM      18   // 单个参数写入 (0x12)

// 默认主机CAN ID
#define MASTER_CAN_ID      0x00 

// 运控模式参数限制 (依据官方手册)
#define P_MIN -12.5f
#define P_MAX 12.5f
#define V_MIN -30.0f
#define V_MAX 30.0f
#define KP_MIN 0.0f
#define KP_MAX 500.0f
#define KD_MIN 0.0f
#define KD_MAX 5.0f
#define T_MIN -12.0f
#define T_MAX 12.0f

// 扩展帧ID结构体 (29位ID拆分)
typedef struct {
    uint8_t mode;   // Bit 28~24: 通信类型
    uint16_t data;  // Bit 23~8: 数据区 (如 Master ID 或 运控模式的力矩)
    uint8_t res;    // 保留位
    uint8_t id;     // Bit 7~0: 目标电机CAN ID
} TxCanIdEx_t;

// CAN发送数据结构体
typedef struct {
    uint8_t tx_dlen;    // 数据长度，固定为8
    uint8_t tx_data[8]; // 8字节数据区
} TxMsg_t;

// 全局变量声明
extern TxCanIdEx_t txCanIdEx;
extern TxMsg_t txMsg;

// ==========================================

// 底层CAN发送函数
void can_txd(void); 

// 1. 电机使能运行帧（通信类型3）
void motor_enable(uint8_t id, uint16_t master_id);

// 2. 运控模式电机控制指令（通信类型1）
void motor_controlmode(uint8_t id, float torque, float MechPosition, float speed, float kp, float kd);

// 3. 电机停止运行帧（通信类型4）
void motor_reset(uint8_t id, uint16_t master_id);

// 4. 电机模式参数写入命令（通信类型18，运行模式切换）
void motor_modechange(uint8_t id, uint16_t master_id, uint16_t index, uint8_t runmode);

// 5. 电机模式参数写入命令（通信类型18，控制参数写入）
void motor_write(uint8_t id, uint16_t master_id, uint16_t index, float ref);

// 6. 获取设备ID命令（通信类型0）
void motor_req_uid(uint8_t id, uint16_t master_id);

// 7. 设置电机CAN ID（通信类型7）
void motor_set_can_id(uint8_t id, uint16_t master_id, uint8_t new_id, uint8_t *uid);

void motor_set_zero(uint8_t id, uint16_t master_id);

#endif // CYBERGEAR_ARM_H

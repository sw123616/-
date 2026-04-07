/* USER CODE BEGIN Header */
/**
  ******************************************************************************
  * @file           : main.c
  * @brief          : Main program body
  ******************************************************************************
  */
/* USER CODE END Header */
/* Includes ------------------------------------------------------------------*/
#include "main.h"
#include "fdcan.h"
#include "memorymap.h"
#include "gpio.h"

/* Private includes ----------------------------------------------------------*/
/* USER CODE BEGIN Includes */
#include "../../DSP/cybergear_arm.h"
#include <math.h>
/* USER CODE END Includes */

/* Private define ------------------------------------------------------------*/
/* USER CODE BEGIN PD */
// 双臂结构参数与电机ID定义
#define LINK1_LEN       0.40f   // 近端臂长 (米)
#define LINK2_LEN       0.255f   // 远端臂长 (米)

// 替换为您真实的电机ID
#define MOTOR_J1_ID     0x7C    // 近端电机 (124)
#define MOTOR_J2_ID     0x7F    // 远端电机 (127)
/* USER CODE END PD */

/* Private variables ---------------------------------------------------------*/
/* USER CODE BEGIN PV */
FDCAN_FilterTypeDef sFilterConfig;
FDCAN_TxHeaderTypeDef TxHeader;
FDCAN_RxHeaderTypeDef RxHeader;
uint8_t TxData[8];
uint8_t RxData[8];

// 机械臂状态与目标变量
float target_x = 0.65f;
float target_y = 0.00f;
float joint1 = 0.0f;
float joint2 = 0.0f;

// 定义全局变量，用于存储电机的真实反馈状态
float real_pos_j1 = 0.0f, real_vel_j1 = 0.0f, real_tor_j1 = 0.0f, temp_j1 = 0.0f;
float real_pos_j2 = 0.0f, real_vel_j2 = 0.0f, real_tor_j2 = 0.0f, temp_j2 = 0.0f;
/* USER CODE END PV */

/* Private function prototypes -----------------------------------------------*/
void SystemClock_Config(void);
/* USER CODE BEGIN PFP */
void arm_ik_solve(float x, float y, float *q1, float *q2);
void motors_init(void);
void set_motor_pos(uint8_t id, float pos_rad);
/* USER CODE END PFP */

/* Private user code ---------------------------------------------------------*/
/* USER CODE BEGIN 0 */

// 1. 逆运动学解算函数
void arm_ik_solve(float x, float y, float *q1, float *q2)
{
    float r = sqrtf(x*x + y*y);
    float min_r = fabsf(LINK1_LEN - LINK2_LEN);
    float max_r = LINK1_LEN + LINK2_LEN - 0.01f; // 留出0.01防奇异点

    if(r < min_r) r = min_r;
    if(r > max_r) r = max_r;

    float c2 = (r*r - LINK1_LEN*LINK1_LEN - LINK2_LEN*LINK2_LEN) / (2.0f * LINK1_LEN * LINK2_LEN);
    if(c2 > 1.0f)  c2 = 1.0f;
    if(c2 < -1.0f) c2 = -1.0f;

    float th2 = acosf(c2);
    float alpha = atan2f(y, x);
    float beta  = atan2f(LINK2_LEN * sinf(th2), LINK1_LEN + LINK2_LEN * c2);
    float th1 = alpha - beta;

    *q1 = th1;
    *q2 = th2;
}

// 2. 双电机初始化 (包含零点标定逻辑)
void motors_init(void)
{
    // === 初始化近端电机 (J1) ===
    motor_reset(MOTOR_J1_ID, MASTER_CAN_ID); 
    HAL_Delay(25); // 停止后稍作延时
    
    //修改点 2：将当前物理姿态标定为零点 
    motor_set_zero(MOTOR_J1_ID, MASTER_CAN_ID); 
    HAL_Delay(50); // 等待电机内部 Flash/RAM 写入完成
    
    motor_write(MOTOR_J1_ID, MASTER_CAN_ID, 0x7018, 8.0f); // 限制电流 1A (测试用)
    motor_enable(MOTOR_J1_ID, MASTER_CAN_ID);              // 使能
    HAL_Delay(30);

    // === 初始化远端电机 (J2) ===
    motor_reset(MOTOR_J2_ID, MASTER_CAN_ID);
    HAL_Delay(25);
    
    //修改点 2：将当前物理姿态标定为零点
    motor_set_zero(MOTOR_J2_ID, MASTER_CAN_ID);
    HAL_Delay(25);
    
    motor_write(MOTOR_J2_ID, MASTER_CAN_ID, 0x7018, 8.0f); // 限制电流 1A
    motor_enable(MOTOR_J2_ID, MASTER_CAN_ID);              // 使能
    HAL_Delay(100);

    set_motor_pos(MOTOR_J1_ID, 0.0f);
    set_motor_pos(MOTOR_J2_ID, 0.0f);

}

// 3. 发送电机位置指令 (使用运控模式)
void set_motor_pos(uint8_t id, float pos_rad)
{
    float target_torque = 0.0f;
    float target_speed  = 0.0f;
    float kp = 25.0f; // 刚度
    float kd = 20.0f; // 阻尼

    motor_controlmode(id, target_torque, pos_rad, target_speed, kp, kd);
}

// 16位无符号整型转浮点数 (用于解析反馈帧)
static float uint_to_float(uint16_t x, float x_min, float x_max, int bits)
{
    uint32_t span = (1 << bits) - 1;
    float offset = x_max - x_min;
    return offset * x / span + x_min;
}

// 4. FDCAN接收中断回调函数
void HAL_FDCAN_RxFifo0Callback(FDCAN_HandleTypeDef *hfdcan, uint32_t RxFifo0ITs)
{
    if((RxFifo0ITs & FDCAN_IT_RX_FIFO0_NEW_MESSAGE) != RESET)
    {
        if (HAL_FDCAN_GetRxMessage(hfdcan, FDCAN_RX_FIFO0, &RxHeader, RxData) != HAL_OK)
        {
            Error_Handler();
        }
        
        // ==========================================
        // 分支 A: 接收上位机坐标指令 (标准帧 ID: 0x20)
        // ==========================================
        if(RxHeader.IdType == FDCAN_STANDARD_ID && RxHeader.Identifier == 0x20)
        {
            // 直接将 8 个字节对半拆分为 X 和 Y 坐标（单位：米）
            // 注意：Byte 0~3 为 X，Byte 4~7 为 Y
            float x = *(float*)&RxData[0];
            float y = *(float*)&RxData[4];

            target_x = x; 
            target_y = y;
            
            // 逆运动学解算，将直角坐标转换为两个电机的目标角度
            arm_ik_solve(x, y, &joint1, &joint2);
            
            // 将解算出的角度分别下发给近端和远端电机
            set_motor_pos(MOTOR_J1_ID, joint1);
            set_motor_pos(MOTOR_J2_ID, joint2);
        }
        // ==========================================
        // 分支 B: 接收电机反馈帧 (扩展帧)
        // ==========================================
        else if(RxHeader.IdType == FDCAN_EXTENDED_ID)
        {
            uint8_t mode = (RxHeader.Identifier >> 24) & 0x1F;
            uint8_t motor_id = RxHeader.Identifier & 0xFF;

            if (mode == 2)
            {
                uint16_t pos_int = (RxData[0] << 8) | RxData[1];
                uint16_t vel_int = (RxData[2] << 8) | RxData[3];
                uint16_t tor_int = (RxData[4] << 8) | RxData[5];
                uint16_t temp_int= (RxData[6] << 8) | RxData[7];

                float rx_pos    = uint_to_float(pos_int, P_MIN, P_MAX, 16);
                float rx_vel    = uint_to_float(vel_int, V_MIN, V_MAX, 16);
                float rx_torque = uint_to_float(tor_int, T_MIN, T_MAX, 16);
                float rx_temp   = temp_int / 10.0f; 

                // 区分并存储近端与远端电机的状态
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
}
/* USER CODE END 0 */

/**
  * @brief  The application entry point.
  * @retval int
  */
int main(void)
{
  HAL_Init();
  SystemClock_Config();
  MX_GPIO_Init();
  MX_FDCAN2_Init();

  /* USER CODE BEGIN 2 */
  sFilterConfig.IdType = FDCAN_STANDARD_ID;
  sFilterConfig.FilterIndex = 0;
  sFilterConfig.FilterType = FDCAN_FILTER_MASK;
  sFilterConfig.FilterConfig = FDCAN_FILTER_TO_RXFIFO0;
  sFilterConfig.FilterID1 = 0x0000;
  sFilterConfig.FilterID2 = 0x0000;
  if (HAL_FDCAN_ConfigFilter(&hfdcan2, &sFilterConfig) != HAL_OK)
  {
    Error_Handler();
  }
  
  HAL_FDCAN_ConfigGlobalFilter(&hfdcan2, 
    FDCAN_ACCEPT_IN_RX_FIFO0, 
    FDCAN_ACCEPT_IN_RX_FIFO0, 
    FDCAN_REJECT_REMOTE, 
    FDCAN_REJECT_REMOTE
  );

  if (HAL_FDCAN_Start(&hfdcan2) != HAL_OK)
  {
    Error_Handler();
  }

  if (HAL_FDCAN_ActivateNotification(&hfdcan2, FDCAN_IT_RX_FIFO0_NEW_MESSAGE, 0) != HAL_OK)
  {
    Error_Handler();
  }

  // 延时等待上电稳定
  HAL_Delay(1000);

  // 初始化双臂电机
  motors_init();

  /* USER CODE END 2 */

  while (1)
  {
    HAL_Delay(50);
  }
}

/**
  * @brief System Clock Configuration
  * @retval None
  */
void SystemClock_Config(void)
{

  RCC_OscInitTypeDef RCC_OscInitStruct = {0};
  RCC_ClkInitTypeDef RCC_ClkInitStruct = {0};
  HAL_PWREx_ConfigSupply(PWR_LDO_SUPPLY);
  __HAL_PWR_VOLTAGESCALING_CONFIG(PWR_REGULATOR_VOLTAGE_SCALE3);
  while(!__HAL_PWR_GET_FLAG(PWR_FLAG_VOSRDY)) {}
  RCC_OscInitStruct.OscillatorType = RCC_OSCILLATORTYPE_HSE;
  RCC_OscInitStruct.HSEState = RCC_HSE_ON;
  RCC_OscInitStruct.PLL.PLLState = RCC_PLL_ON;
  RCC_OscInitStruct.PLL.PLLSource = RCC_PLLSOURCE_HSE;
  RCC_OscInitStruct.PLL.PLLM = 2;
  RCC_OscInitStruct.PLL.PLLN = 12;
  RCC_OscInitStruct.PLL.PLLP = 2;
  RCC_OscInitStruct.PLL.PLLQ = 3;
  RCC_OscInitStruct.PLL.PLLR = 2;
  RCC_OscInitStruct.PLL.PLLRGE = RCC_PLL1VCIRANGE_3;
  RCC_OscInitStruct.PLL.PLLVCOSEL = RCC_PLL1VCOMEDIUM;
  RCC_OscInitStruct.PLL.PLLFRACN = 0;
  if (HAL_RCC_OscConfig(&RCC_OscInitStruct) != HAL_OK) { Error_Handler(); }
  RCC_ClkInitStruct.ClockType = RCC_CLOCKTYPE_HCLK|RCC_CLOCKTYPE_SYSCLK
                              |RCC_CLOCKTYPE_PCLK1|RCC_CLOCKTYPE_PCLK2
                              |RCC_CLOCKTYPE_D3PCLK1|RCC_CLOCKTYPE_D1PCLK1;
  RCC_ClkInitStruct.SYSCLKSource = RCC_SYSCLKSOURCE_PLLCLK;
  RCC_ClkInitStruct.SYSCLKDivider = RCC_SYSCLK_DIV1;
  RCC_ClkInitStruct.AHBCLKDivider = RCC_HCLK_DIV2;
  RCC_ClkInitStruct.APB3CLKDivider = RCC_APB3_DIV2;
  RCC_ClkInitStruct.APB1CLKDivider = RCC_APB1_DIV2;
  RCC_ClkInitStruct.APB2CLKDivider = RCC_APB2_DIV2;
  RCC_ClkInitStruct.APB4CLKDivider = RCC_APB4_DIV2;
  if (HAL_RCC_ClockConfig(&RCC_ClkInitStruct, FLASH_LATENCY_0) != HAL_OK) { Error_Handler(); }
}

void Error_Handler(void)
{
  __disable_irq();
  while (1) {}
}

#ifdef  USE_FULL_ASSERT
void assert_failed(uint8_t *file, uint32_t line) {}
#endif /* USE_FULL_ASSERT */

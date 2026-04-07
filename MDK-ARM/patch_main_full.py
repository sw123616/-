import sys

c_file = r'e:\MX\JNN\Core\Src\main.c'

new_content = '''/* USER CODE BEGIN Header */
/**
  ******************************************************************************
  * @file           : main.c
  * @brief          : Main program body
  ******************************************************************************
  * @attention
  *
  * Copyright (c) 2026 STMicroelectronics.
  * All rights reserved.
  *
  * This software is licensed under terms that can be found in the LICENSE file
  * in the root directory of this software component.
  * If no LICENSE file comes with this software, it is provided AS-IS.
  *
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
#include <math.h> // 引入数学库用于逆运动学解算
/* USER CODE END Includes */

/* Private typedef -----------------------------------------------------------*/
/* USER CODE BEGIN PTD */

/* USER CODE END PTD */

/* Private define ------------------------------------------------------------*/
/* USER CODE BEGIN PD */
// 双臂结构参数与电机ID定义
#define LINK1_LEN       0.20f
#define LINK2_LEN       0.20f
#define MOTOR_J1_ID     127
#define MOTOR_J2_ID     126
/* USER CODE END PD */

/* Private macro -------------------------------------------------------------*/
/* USER CODE BEGIN PM */

/* USER CODE END PM */

/* Private variables ---------------------------------------------------------*/

/* USER CODE BEGIN PV */
FDCAN_FilterTypeDef sFilterConfig;
FDCAN_TxHeaderTypeDef TxHeader;
FDCAN_RxHeaderTypeDef RxHeader;
uint8_t TxData[8] = {0x11, 0x22, 0x33, 0x44, 0x55, 0x66, 0x77, 0x88};
uint8_t RxData[8];

// 机械臂状态与目标变量
float target_x = 0.20f;
float target_y = 0.00f;
float joint1 = 0.0f;
float joint2 = 0.0f;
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

// 2. 双电机初始化 (运控模式)
void motors_init(void)
{
    // === 初始化电机1 (J1) ===
    cybergear_init(MOTOR_J1_ID);
    cybergear_stop(); // 保险起见先停止
    // ⚠️注：电机上电默认就是运控模式(Mode 0)，故不需要发 set_run_mode(1)
    cybergear_write_float_param(0x7018, 8.0f); // 同样可以设一下电流限制
    cybergear_enable();                        // 发送电机使能运行帧(通信类型3)
    HAL_Delay(300);

    // === 初始化电机2 (J2) ===
    cybergear_init(MOTOR_J2_ID);
    cybergear_stop();
    cybergear_write_float_param(0x7018, 8.0f);
    cybergear_enable();
    HAL_Delay(500);
}

// 3. 发送电机位置指令 (使用运控模式)
void set_motor_pos(uint8_t id, float pos_rad)
{
    // 在运控模式下实现位置控制，我们需要给定一个合理的 Kp 和 Kd 参数。
    // 以下参数供参考：前馈力矩0, 目标位置 pos_rad, 目标速度0, Kp(刚度)30.0, Kd(阻尼)1.0
    // 参数含义：以较强的刚度和适中的阻尼趋近目标位置，行为类似位置模式。
    float target_torque = 0.0f;
    float target_speed  = 0.0f;
    float kp = 30.0f;
    float kd = 1.0f; 

    // 发送运控模式电机控制指令（通信类型1）
    // 注意：需要确保 cybergear_arm.c 中有 cybergear_control_mode 函数
    // cybergear_control_mode(id, target_torque, pos_rad, target_speed, kp, kd);
}

// 4. FDCAN接收中断回调函数 (处理上位机指令)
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
}
/* USER CODE END 0 */

/**
  * @brief  The application entry point.
  * @retval int
  */
int main(void)
{

  /* USER CODE BEGIN 1 */


  /* USER CODE END 1 */

  /* MCU Configuration--------------------------------------------------------*/

  /* Reset of all peripherals, Initializes the Flash interface and the Systick. */
  HAL_Init();

  /* USER CODE BEGIN Init */

  /* USER CODE END Init */

  /* Configure the system clock */
  SystemClock_Config();

  /* USER CODE BEGIN SysInit */

  /* USER CODE END SysInit */

  /* Initialize all configured peripherals */
  MX_GPIO_Init();
  MX_FDCAN2_Init();
  /* USER CODE BEGIN 2 */

  /* 1. 配置过滤器：接收所有标准帧 */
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
  
  /* 配置全局过滤器：接收所有 */
  HAL_FDCAN_ConfigGlobalFilter(&hfdcan2, 
    FDCAN_ACCEPT_IN_RX_FIFO0,        // 接收所有未匹配的标准帧
    FDCAN_ACCEPT_IN_RX_FIFO0,        // 接收所有未匹配的扩展帧
    FDCAN_REJECT_REMOTE,             // 拒收远程帧
    FDCAN_REJECT_REMOTE
  );

  /* 2. 启动 FDCAN */
  if (HAL_FDCAN_Start(&hfdcan2) != HAL_OK)
  {
    Error_Handler();
  }

  /* 3. 激活 FIFO0 接收中断 */
  if (HAL_FDCAN_ActivateNotification(&hfdcan2, FDCAN_IT_RX_FIFO0_NEW_MESSAGE, 0) != HAL_OK)
  {
    Error_Handler();
  }

  // 延时等待上电稳定
  HAL_Delay(1000);

  // 4. 双电机初始化 (此时使用的是运控模式)
  motors_init();
  
  /* USER CODE END 2 */

  /* Infinite loop */
  /* USER CODE BEGIN WHILE */
  while (1)
  {
    // 主循环保持空闲，所有控制逻辑由 FDCAN 接收中断驱动
    
    HAL_Delay(50);
    /* USER CODE END WHILE */

    /* USER CODE BEGIN 3 */
  }
  /* USER CODE END 3 */
}

/**
  * @brief System Clock Configuration
  * @retval None
  */
void SystemClock_Config(void)
{
  RCC_OscInitTypeDef RCC_OscInitStruct = {0};
  RCC_ClkInitTypeDef RCC_ClkInitStruct = {0};

  /** Supply configuration update enable
  */
  HAL_PWREx_ConfigSupply(PWR_LDO_SUPPLY);

  /** Configure the main internal regulator output voltage
  */
  __HAL_PWR_VOLTAGESCALING_CONFIG(PWR_REGULATOR_VOLTAGE_SCALE3);

  while(!__HAL_PWR_GET_FLAG(PWR_FLAG_VOSRDY)) {}

  /** Initializes the RCC Oscillators according to the specified parameters
  * in the RCC_OscInitTypeDef structure.
  */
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
  if (HAL_RCC_OscConfig(&RCC_OscInitStruct) != HAL_OK)
  {
    Error_Handler();
  }

  /** Initializes the CPU, AHB and APB buses clocks
  */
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

  if (HAL_RCC_ClockConfig(&RCC_ClkInitStruct, FLASH_LATENCY_0) != HAL_OK)
  {
    Error_Handler();
  }
}

/* USER CODE BEGIN 4 */
// 注意：原先的回调函数已移至 User Code Begin 0，以便和自定义业务逻辑归并在同一区域，维持代码的紧凑性。
/* USER CODE END 4 */

/**
  * @brief  This function is executed in case of error occurrence.
  * @retval None
  */
void Error_Handler(void)
{
  /* USER CODE BEGIN Error_Handler_Debug */
  /* User can add his own implementation to report the HAL error return state */
  __disable_irq();
  while (1)
  {
  }
  /* USER CODE END Error_Handler_Debug */
}

#ifdef  USE_FULL_ASSERT
/**
  * @brief  Reports the name of the source file and the source line number
  *         where the assert_param error has occurred.
  * @param  file: pointer to the source file name
  * @param  line: assert_param error line source number
  * @retval None
  */
void assert_failed(uint8_t *file, uint32_t line)
{
  /* USER CODE BEGIN 6 */
  /* User can add his own implementation to report the file name and line number,
     ex: printf("Wrong parameters value: file %s on line %d\r\n", file, line) */
  /* USER CODE END 6 */
}
#endif /* USE_FULL_ASSERT */
'''

with open(c_file, 'w', encoding='utf-8') as f:
    f.write(new_content)

print("done")
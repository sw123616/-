import sys

# 处理 cybergear_arm.h
h_file = r'e:\MX\JNN\DSP\cybergear_arm.h'
with open(h_file, 'r', encoding='utf-8') as f:
    h_content = f.read()

old_inc = '''#ifndef CYBERGEAR_ARM_H
#define CYBERGEAR_ARM_H

#include <stdint.h>
#include <string.h>'''

new_inc = '''#ifndef CYBERGEAR_ARM_H
#define CYBERGEAR_ARM_H

#include "main.h" // 包含 HAL 库头文件，提供 FDCAN_HandleTypeDef 等定义
#include "fdcan.h"
#include <stdint.h>
#include <string.h>'''

h_content = h_content.replace(old_inc, new_inc)

with open(h_file, 'w', encoding='utf-8') as f:
    f.write(h_content)

# 处理 main.c
c_file = r'e:\MX\JNN\Core\Src\main.c'
with open(c_file, 'r', encoding='utf-8') as f:
    c_content = f.read()

old_inc2 = '''/* USER CODE BEGIN Includes */

/* USER CODE END Includes */'''

new_inc2 = '''/* USER CODE BEGIN Includes */
#include "../../DSP/cybergear_arm.h"
/* USER CODE END Includes */'''

c_content = c_content.replace(old_inc2, new_inc2)

with open(c_file, 'w', encoding='utf-8') as f:
    f.write(c_content)

print("done")
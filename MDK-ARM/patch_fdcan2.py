import sys

# 1. 替换 main.c
c_file = r'e:\MX\JNN\Core\Src\main.c'
with open(c_file, 'r', encoding='utf-8') as f:
    c_content = f.read()

c_content = c_content.replace('hfdcan1', 'hfdcan2')
c_content = c_content.replace('FDCAN1', 'FDCAN2')
c_content = c_content.replace('MX_FDCAN1_Init', 'MX_FDCAN2_Init')

with open(c_file, 'w', encoding='utf-8') as f:
    f.write(c_content)

# 2. 替换 cybergear_arm.c
cyber_file = r'e:\MX\JNN\DSP\cybergear_arm.c'
with open(cyber_file, 'r', encoding='utf-8') as f:
    cyber_content = f.read()

cyber_content = cyber_content.replace('hfdcan1', 'hfdcan2')
cyber_content = cyber_content.replace('FDCAN1', 'FDCAN2')

with open(cyber_file, 'w', encoding='utf-8') as f:
    f.write(cyber_content)

# 3. 替换 cybergear_arm.h
h_file = r'e:\MX\JNN\DSP\cybergear_arm.h'
with open(h_file, 'r', encoding='utf-8') as f:
    h_content = f.read()

h_content = h_content.replace('hfdcan1', 'hfdcan2')
h_content = h_content.replace('FDCAN1', 'FDCAN2')

with open(h_file, 'w', encoding='utf-8') as f:
    f.write(h_content)

print("done")
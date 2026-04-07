import sys

c_file = r'e:\MX\JNN\DSP\cybergear_arm.c'
with open(c_file, 'r', encoding='utf-8') as f:
    c_content = f.read()

c_content = c_content.replace('static uint8_t g_motor_id = 127;', 'static uint8_t g_motor_id = 0x7D;')

with open(c_file, 'w', encoding='utf-8') as f:
    f.write(c_content)

print("done")
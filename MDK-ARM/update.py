import sys
import os

file_path = r'E:\MX\JNN\Core\Src\main.c'

with open(file_path, 'rb') as f:
    content = f.read()

old_str = b"""  // \xe5\x88\x9d\xe5\xa7\x8b\xe5\x8c\x96\xe5\x8f\x8c\xe8\x87\x82\xe7\x94\xb5\xe6\x9c\xba\r\n  motors_init();\r\n  \r\n  /* USER CODE END 2 */"""

# If the file uses different encoding for comments, we might not match the Chinese characters.
# So let's match ASCII parts.
old_ascii = b"motors_init();\r\n  \r\n  /* USER CODE END 2 */"
new_ascii = b"motors_init();\r\n  \r\n  // Move to initial pos\r\n  set_motor_pos(MOTOR_J1_ID, 0.0f);\r\n  set_motor_pos(MOTOR_J2_ID, 3.14159265f);\r\n  \r\n  /* USER CODE END 2 */"

if old_ascii in content:
    content = content.replace(old_ascii, new_ascii)
    with open(file_path, 'wb') as f:
        f.write(content)
    print("Success ASCII match \\r\\n")
else:
    old_ascii_n = b"motors_init();\n  \n  /* USER CODE END 2 */"
    new_ascii_n = b"motors_init();\n  \n  // Move to initial pos\n  set_motor_pos(MOTOR_J1_ID, 0.0f);\n  set_motor_pos(MOTOR_J2_ID, 3.14159265f);\n  \n  /* USER CODE END 2 */"
    if old_ascii_n in content:
        content = content.replace(old_ascii_n, new_ascii_n)
        with open(file_path, 'wb') as f:
            f.write(content)
        print("Success ASCII match \\n")
    else:
        print("old_str not found")

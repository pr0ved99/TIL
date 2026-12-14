"""Build a temporary native PC fixture only. No cross-compiler or device I/O."""
from contextlib import contextmanager
import hashlib
from pathlib import Path
import re
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
TESTS=ROOT/'03_Firmware/tests'
sys.path.insert(0,str(TESTS))
from reproduce_uart_reconnect import HAL, STM, ESP

STM_NAMES=('uart_mvp_protocol','uart_frame_parser','ring_buffer','drive_command_mapper','motor_output','distance_move')
ESP_NAMES=tuple('wifi_control_'+k for k in ('contract','executor','owner','state','ticket'))
SOURCES=[STM/side/(name+suffix) for name in STM_NAMES for side,suffix in (('Inc','.h'),('Src','.c'))]
SOURCES+=[ESP/(name+suffix) for name in ESP_NAMES for suffix in ('.h','.c')]
EXTRA=[STM/'Inc/main.h',ESP/'wifi_link_main.c',TESTS/'reproduce_uart_reconnect.py',
       TESTS/'drive_output_profile_host_fixture.c',HERE/'receiver.c']


def between(source,start,end):
    assert source.count(start)==1 and source.count(end)==1
    return source[source.index(start):source.index(end)]


@contextmanager
def receiver():
    assert __debug__
    inputs={p:p.read_bytes() for p in SOURCES+EXTRA}
    flags=re.findall(r'^#define TMR_(?:SENSOR_LINK_BENCH|GYRO_STREAM|LINK_DIAGNOSTICS)_ENABLED\s+[01]U',
                     inputs[EXTRA[0]].decode(),re.M)
    assert [x[-2] for x in flags]==['0','1','1']
    page=inputs[EXTRA[1]].decode()
    assert 'session->last_cmd_ms < 50U' in page and 'nextCmdAt=performance.now()+80;' in page
    disarm=between(page,'#define WIFI_COMMAND_QUEUE_LENGTH','/* HTTP 태스크가 넣고')+between(
        page,'static bool wifi_command_parse_u32(','static const char PAGE[]')
    hal=HAL.replace('typedef struct { int unused; } TIM_HandleTypeDef;',
        'typedef struct { void *Instance; uint32_t arr; uint32_t compare[2]; } TIM_HandleTypeDef;')
    hal=hal.replace('#endif','\n'.join(flags)+'''
#define TIM4 ((void *)4)
#define TIM_CHANNEL_1 0
#define TIM_CHANNEL_2 1
#define MOTOR_LEFT_DIR_GPIO_Port ((void *)0)
#define MOTOR_RIGHT_DIR_GPIO_Port ((void *)0)
#define MOTOR_LEFT_DIR_Pin 8
#define MOTOR_RIGHT_DIR_Pin 9
#define __HAL_TIM_GET_AUTORELOAD(t) ((t)->arr)
#define __HAL_TIM_SET_COMPARE(t,c,v) ((t)->compare[c]=(v))
void HAL_Delay(uint32_t);
void HAL_GPIO_WritePin(void *, uint16_t, GPIO_PinState);
HAL_StatusTypeDef HAL_TIM_PWM_Start(TIM_HandleTypeDef *, uint32_t);
HAL_StatusTypeDef HAL_TIM_PWM_Stop(TIM_HandleTypeDef *, uint32_t);
HAL_StatusTypeDef HAL_UART_Transmit_IT(UART_HandleTypeDef *, uint8_t *, uint16_t);
#endif
''')
    mock=inputs[EXTRA[3]].decode().split('static void feed(')[0]
    # Simulated milliseconds are controlled by the event stream. Keep HAL waits
    # in a separate counter, without pretending to simulate the motor electronics.
    mock=mock.replace('host_ms += delay;', 'mock_delay += delay;')
    with tempfile.TemporaryDirectory(prefix='tmr31-') as tmp:
        work=Path(tmp)
        for path in SOURCES+[HERE/'receiver.c']:
            (work/path.name).write_bytes(inputs[path])
        (work/'main.h').write_text(hal)
        (work/'mock.inc').write_text(mock)
        (work/'disarm.inc').write_text(disarm)
        program=work/'receiver'
        subprocess.run(['/usr/bin/cc','-std=c11','-Wall','-Wextra','-Werror','-O1','-g',
                        '-fsanitize=undefined','-fno-sanitize-recover=undefined',
                        'receiver.c',*[n+'.c' for n in STM_NAMES[1:]+ESP_NAMES],
                        '-o',str(program)],check=True,cwd=work,timeout=35)
        yield program
    assert all(p.read_bytes()==raw for p,raw in inputs.items())


def execute(program,frames):
    proc=subprocess.run([str(program)],input=frames,text=True,capture_output=True,timeout=10)
    if proc.returncode:
        raise RuntimeError(proc.stderr+'\n'+proc.stdout[-600:])
    return proc.stdout


if __name__=='__main__':
    with receiver() as target:
        print(execute(target,sys.stdin.read()),end='')

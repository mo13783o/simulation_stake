
import sys
import tty
import termios
import select
import subprocess

MSG = """
Arm Control Keyboard Interface (Fast CLI Publisher)
===================================================
Select joint:
  1 : j1_arm_joint
  2 : j2_arm_joint
  3 : j3_arm_joint
  4 : j4_arm_joint
  5 : j5_arm_joint
  6 : j6_arm_joint
  7 : left_finger_joint
  8 : right_finger_joint

Controls:
  a : move selected joint in negative direction
  d : move selected joint in positive direction
  z : decrease step size
  x : increase step size
  h : show this help
  q : quit

Notes:
  - Uses the same working CLI publish path.
  - Motion publish is non-blocking.
  - Step-size keys only update the interface.
  - Make sure arm_hold.py is NOT running.
"""

JOINT_NAMES = [
    'j1_arm_joint',
    'j2_arm_joint',
    'j3_arm_joint',
    'j4_arm_joint',
    'j5_arm_joint',
    'j6_arm_joint',
    'left_finger_joint',
    'right_finger_joint',
]

JOINT_LIMITS = {
    'j1_arm_joint': (-3.15, 3.15),
    'j2_arm_joint': (-3.15, 3.15),
    'j3_arm_joint': (-3.15, 3.15),
    'j4_arm_joint': (-3.15, 3.15),
    'j5_arm_joint': (-3.15, 3.15),
    'j6_arm_joint': (-3.15, 3.15),
    'left_finger_joint': (0.0, 0.03),
    'right_finger_joint': (0.0, 0.03),
}

DEFAULT_STEPS = {
    'j1_arm_joint': 0.08,
    'j2_arm_joint': 0.08,
    'j3_arm_joint': 0.08,
    'j4_arm_joint': 0.08,
    'j5_arm_joint': 0.08,
    'j6_arm_joint': 0.08,
    'left_finger_joint': 0.003,
    'right_finger_joint': 0.003,
}

TARGET = [
    0.0,
    0.06011904852060823,
    0.9396320513964307,
    0.5918561271006455,
    0.07347421104476304,
    0.011443470494072017,
    6.560296563715441e-05,
    0.0014771922272849441,
]

SELECTED = 0
STEP_SCALE = 1.0
active_proc = None


def get_key(timeout=0.05):
    fd = sys.stdin.fileno()
    old_settings = termios.tcgetattr(fd)
    try:
        tty.setraw(fd)
        rlist, _, _ = select.select([sys.stdin], [], [], timeout)
        if rlist:
            return sys.stdin.read(1)
        return None
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)


def clamp(joint_name, value):
    lower, upper = JOINT_LIMITS[joint_name]
    return max(lower, min(upper, value))


def build_yaml():
    joint_names_str = ', '.join([f"'{j}'" for j in JOINT_NAMES])
    positions_str = ', '.join([repr(v) for v in TARGET])
    return (
        '{'
        f"joint_names: [{joint_names_str}], "
        'points: [{' 
        f"positions: [{positions_str}], "
        'time_from_start: {sec: 2, nanosec: 0}'
        '}]'
        '}'
    )


def cleanup_process():
    global active_proc
    if active_proc is not None and active_proc.poll() is not None:
        active_proc = None


def publish_once_nonblocking():
    global active_proc
    cleanup_process()

    yaml_msg = build_yaml()
    cmd = [
        'ros2', 'topic', 'pub', '--once',
        '/arm_controller/joint_trajectory',
        'trajectory_msgs/msg/JointTrajectory',
        yaml_msg,
    ]

    active_proc = subprocess.Popen(
        cmd,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def print_status(extra=''):
    joint = JOINT_NAMES[SELECTED]
    step = DEFAULT_STEPS[joint] * STEP_SCALE
    lower, upper = JOINT_LIMITS[joint]
    busy = 'BUSY' if active_proc is not None else 'READY'
    print("\r" + " " * 170 + "\r", end='')
    print(
        f"Selected [{SELECTED + 1}] {joint} | "
        f"target={TARGET[SELECTED]:.6f} | "
        f"step={step:.6f} | limits=({lower:.3f}, {upper:.3f}) | {busy} {extra}",
        end='',
        flush=True,
    )


def move_selected(direction):
    joint = JOINT_NAMES[SELECTED]
    step = DEFAULT_STEPS[joint] * STEP_SCALE
    TARGET[SELECTED] = clamp(joint, TARGET[SELECTED] + direction * step)
    publish_once_nonblocking()
    print_status()


def main():
    global SELECTED, STEP_SCALE, active_proc

    print(MSG)
    print('Ready. Press keys in this terminal.')
    print_status()

    try:
        while True:
            cleanup_process()
            key = get_key(0.03)

            if key is None:
                continue

            if key in ('q', 'Q', '\x03'):
                print('\nExiting.')
                break

            if key in ('h', 'H'):
                print('\n' + MSG)
                print_status()
                continue

            if key in '12345678':
                SELECTED = int(key) - 1
                print()
                print_status()
                continue

            if key == 'z':
                STEP_SCALE = max(0.25, STEP_SCALE / 2.0)
                print()
                print_status('(step down)')
                continue

            if key == 'x':
                STEP_SCALE = min(16.0, STEP_SCALE * 2.0)
                print()
                print_status('(step up)')
                continue

            if key == 'a':
                move_selected(-1.0)
                continue

            if key == 'd':
                move_selected(1.0)
                continue

    except KeyboardInterrupt:
        print('\nInterrupted.')
    finally:
        if active_proc is not None and active_proc.poll() is None:
            active_proc.terminate()


if __name__ == '__main__':
    main()

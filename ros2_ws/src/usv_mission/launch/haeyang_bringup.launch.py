"""공식 텀프로젝트 월드(haeyangnuri) 실행: 교수님 제공 월드·배(3 추진기) + 우리 자율운항 노드.

  ros2 launch usv_mission haeyang_bringup.launch.py                 # GUI
  ros2 launch usv_mission haeyang_bringup.launch.py headless:=true
  ros2 launch usv_mission haeyang_bringup.launch.py autonomy:=false  # 시뮬레이터만

- 월드: official/60-텀프로젝트/TP_haeyang/haeyangnuri.sdf (레포에 동봉, 수정 없음)
- 배:   ~/capstone_ws/wamv/wamv_term_lite.urdf — 없으면 교수님 스크립트(make_wamv_term.sh lite)로 만든다
- 출발: (0, -32) 북향. 노드가 뜨면 /vrx/release 로 배를 풀고 미션이 시작된다.
"""
import math
import os
import subprocess

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, OpaqueFunction, TimerAction
from launch.conditions import IfCondition, UnlessCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

import vrx_gz.launch
from vrx_gz.model import Model

HOME = os.path.expanduser('~')
REPO = os.environ.get('USV_REPO', os.path.join(HOME, 'repo'))      # run_all.sh 가 넘겨 줌
OFFICIAL = os.path.join(REPO, 'official', '60-텀프로젝트')
WORLD_SRC = os.path.join(OFFICIAL, 'TP_haeyang', 'haeyangnuri.sdf')
URDF = os.path.join(HOME, 'capstone_ws', 'wamv', 'wamv_term_lite.urdf')
MISSION_SHARE = get_package_share_directory('usv_mission')
PARAMS = os.path.join(MISSION_SHARE, 'config', 'mission_haeyang.yaml')
START = [0.0, -32.0, 0.0, 0.0, 0.0, math.pi / 2]


def prepare(context):
    """월드를 ASCII 경로로 복사하고(가제보가 한글 경로를 싫어함), 배 URDF 가 없으면 만든다."""
    wdir = os.path.join(HOME, 'capstone_ws', 'worlds')
    os.makedirs(wdir, exist_ok=True)
    world = os.path.join(wdir, 'haeyangnuri.sdf')
    if not os.path.exists(world) or os.path.getmtime(WORLD_SRC) > os.path.getmtime(world):
        import re
        src = open(WORLD_SRC, encoding='utf-8').read()
        # GUI 오른쪽 패널(Component inspector · Entity tree · View angle)은 3D 화면을 좁혀 녹화에 방해되므로 뗀다
        src = re.sub(r'\s*<plugin filename="(ComponentInspector|EntityTree|ViewAngle)".*?</plugin>', '', src, flags=re.S)
        open(world, 'w', encoding='utf-8').write(src)
    if not os.path.exists(URDF):
        subprocess.run(['bash', os.path.join(OFFICIAL, 'TP_vrx_lite', 'make_wamv_term.sh'), 'lite'], check=True)

    headless = LaunchConfiguration('headless').perform(context).lower() == 'true'
    extra = LaunchConfiguration('extra_gz_args').perform(context)
    if LaunchConfiguration('virtual_sensors').perform(context).lower() == 'true':
        # 가상 센서 모드: 렌더링 센서(카메라·라이다)를 뺀 URDF 를 따로 만들어 쓴다 (소프트웨어 렌더링 PC)
        lite_urdf = os.path.join(HOME, 'capstone_ws', 'wamv', 'wamv_term_lite_norender.urdf')
        if not os.path.exists(lite_urdf) or os.path.getmtime(URDF) > os.path.getmtime(lite_urdf):
            import re
            src = open(URDF, encoding='utf-8').read()
            # 속성 순서가 name/type 어느 쪽이든 렌더링 센서 블록을 통째로 뗀다
            src = re.sub(r'<sensor\b[^>]*type="(camera|gpu_ray|gpu_lidar)"[^>]*>.*?</sensor>', '', src, flags=re.S)
            open(lite_urdf, 'w', encoding='utf-8').write(src)
        urdf = lite_urdf
    else:
        urdf = URDF

    wamv = Model('wamv', 'wam-v', START)
    wamv.set_urdf(urdf)
    actions = []
    actions.extend(vrx_gz.launch.simulation(os.path.splitext(world)[0], headless=headless,
                                            paused=False, extra_gz_args=extra))
    actions.extend(vrx_gz.launch.spawn('full', 'haeyangnuri', [wamv]))
    actions.extend(vrx_gz.launch.competition_bridges('haeyangnuri'))     # /clock, /vrx/contacts 등
    actions.append(Node(package='ros_gz_bridge', executable='parameter_bridge', name='thrust_bridge',
                        parameters=[{'config_file': os.path.join(MISSION_SHARE, 'config', 'thrust_bridge3.yaml')}],
                        output='screen'))
    return actions


def generate_launch_description():
    def node(exe, extra=None):
        return Node(package='usv_mission', executable=exe, name=exe,
                    parameters=[PARAMS, {'use_sim_time': True}, extra or {}],
                    output='screen', emulate_tty=True)

    virtual = LaunchConfiguration('virtual_sensors')
    vnode = Node(package='usv_mission', executable='virtual_sensors_node', name='virtual_sensors_node',
                 parameters=[PARAMS, {'use_sim_time': True, 'world_file': WORLD_SRC}],
                 output='screen', emulate_tty=True, condition=IfCondition(virtual))
    real = [Node(package='usv_mission', executable=exe, name=exe, parameters=[PARAMS, {'use_sim_time': True}],
                 output='screen', emulate_tty=True, condition=UnlessCondition(virtual))
            for exe in ('lidar_node', 'camera_node')]
    mission = node('mission_haeyang_node', {
        'dock_target_shape': LaunchConfiguration('dock_shape'),
        'dock_target_color': LaunchConfiguration('dock_color'),
    })
    release = ExecuteProcess(cmd=['gz', 'topic', '-t', '/vrx/release', '-m', 'gz.msgs.Empty', '-p', ''],
                             output='screen')
    # 측위·인지·배 풀기는 항상, 판단·제어 노드는 autonomy:=true 일 때만 (false 면 Simulink 가 그 자리를 맡는다)
    perception = TimerAction(period=LaunchConfiguration('node_delay'),
                             actions=[node('localization_node'), vnode, *real, release])
    autonomy = TimerAction(period=LaunchConfiguration('node_delay'),
                           actions=[node('controller_node'), mission],
                           condition=IfCondition(LaunchConfiguration('autonomy')))
    # Simulink 모드: 인지 요약 브리지(/usv/percep/*) 만 더 띄운다 — 판단·제어는 TP_auto_vrx.slx
    simulink = TimerAction(period=LaunchConfiguration('node_delay'),
                           actions=[node('percep_bridge_node', {
                               'dock_target_shape': LaunchConfiguration('dock_shape'),
                               'dock_target_color': LaunchConfiguration('dock_color')}),
                                    node('tcp_bridge_node')],      # Mac MATLAB 용 TCP 중계 (접속이 없으면 아무 명령도 내지 않는다)
                           condition=UnlessCondition(LaunchConfiguration('autonomy')))
    return LaunchDescription([
        DeclareLaunchArgument('headless', default_value='false'),
        DeclareLaunchArgument('autonomy', default_value='true'),
        DeclareLaunchArgument('virtual_sensors', default_value='true'),
        DeclareLaunchArgument('node_delay', default_value='10.0'),
        DeclareLaunchArgument('dock_shape', default_value='circle'),
        DeclareLaunchArgument('dock_color', default_value='green'),
        DeclareLaunchArgument('extra_gz_args', default_value='--render-engine-server ogre --render-engine-gui ogre'),
        OpaqueFunction(function=prepare),
        perception,
        autonomy,
        simulink,
    ])

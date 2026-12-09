"""전체 실행: VRX 시뮬레이터(커스텀 코스 + 경량 WAM-V) + 자율운항 노드 5개.

  ros2 launch usv_mission usv_bringup.launch.py              # GUI 포함
  ros2 launch usv_mission usv_bringup.launch.py headless:=true
  ros2 launch usv_mission usv_bringup.launch.py autonomy:=false   # 시뮬레이터만

vrx_gz 의 competition.launch.py 는 config_file 과 urdf 를 동시에 쓸 수 없어서
(스폰 위치 + 경량 URDF 둘 다 필요) vrx_gz.launch 의 simulation()/spawn() 을 직접 호출한다.
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (AppendEnvironmentVariable, DeclareLaunchArgument,
                            OpaqueFunction, TimerAction)
from launch.conditions import IfCondition, UnlessCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

import vrx_gz.launch
from vrx_gz.model import Model

WORLDS_SHARE = get_package_share_directory('usv_worlds')
MISSION_SHARE = get_package_share_directory('usv_mission')
WAMV_URDF = os.path.join(WORLDS_SHARE, 'urdf', 'wamv_lite.urdf.xacro')
PARAMS = os.path.join(MISSION_SHARE, 'config', 'mission.yaml')

# WAM-V 초기 포즈: 출발 부두(원점 (-548,190), yaw=pi) 가운데 베이 안, 선수는 부두 뒷벽(서쪽) 방향
SPAWN_POSE = [-549.5, 181.0, 0.0, 0.0, 0.0, 3.14159]


def launch_sim(context):
    headless = LaunchConfiguration('headless').perform(context).lower() == 'true'
    extra = LaunchConfiguration('extra_gz_args').perform(context)
    world_name = LaunchConfiguration('world').perform(context)      # usv_course | usv_course_lite
    world_path = os.path.join(WORLDS_SHARE, 'worlds', world_name)   # 확장자 없이 (vrx_gz 가 .sdf 붙임)
    if LaunchConfiguration('virtual_sensors').perform(context).lower() == 'true':
        # 가상 센서 모드: 렌더링 센서(카메라/LiDAR)를 WAM-V 에서 빼서 시뮬레이션을 실시간으로 돌린다
        os.environ['USV_CAMERA'] = '0'
        os.environ['USV_LIDAR'] = '0'
    wamv = Model('wamv', 'wam-v', SPAWN_POSE)
    wamv.set_urdf(os.environ.get('USV_URDF', WAMV_URDF))   # 디버그용: 환경변수로 URDF 교체 가능
    actions = []
    actions.extend(vrx_gz.launch.simulation(world_path, headless=headless, paused=False, extra_gz_args=extra))
    actions.extend(vrx_gz.launch.spawn('full', world_name, [wamv]))
    actions.extend(vrx_gz.launch.competition_bridges(world_name))   # /clock 등 공통 브리지
    # gz-sim 7.0.0 Thruster 플러그인은 <topic> 미지원 → 기본 cmd_thrust 토픽으로 추력 명령을 추가 연결
    actions.append(Node(package='ros_gz_bridge', executable='parameter_bridge', name='thrust_bridge',
                        parameters=[{'config_file': os.path.join(WORLDS_SHARE, 'config', 'thrust_bridge.yaml')}],
                        output='screen'))
    return actions


def generate_launch_description():
    def node(exe):
        return Node(package='usv_mission', executable=exe, name=exe,
                    parameters=[PARAMS, {'use_sim_time': True}], output='screen', emulate_tty=True)

    virtual = LaunchConfiguration('virtual_sensors')
    world_file = [os.path.join(WORLDS_SHARE, 'worlds', ''), LaunchConfiguration('world'), '.sdf']
    virtual_node = Node(package='usv_mission', executable='virtual_sensors_node', name='virtual_sensors_node',
                        parameters=[PARAMS, {'use_sim_time': True, 'world_file': world_file}],
                        output='screen', emulate_tty=True, condition=IfCondition(virtual))
    real_nodes = [Node(package='usv_mission', executable=exe, name=exe,
                       parameters=[PARAMS, {'use_sim_time': True}], output='screen', emulate_tty=True,
                       condition=UnlessCondition(virtual)) for exe in ('lidar_node', 'camera_node')]

    autonomy_nodes = TimerAction(
        period=LaunchConfiguration('node_delay'),
        actions=[node('localization_node'), virtual_node, *real_nodes,
                 node('controller_node'), node('mission_node')],
        condition=IfCondition(LaunchConfiguration('autonomy')))

    return LaunchDescription([
        DeclareLaunchArgument('headless', default_value='false'),
        # true: 월드 기반 가상 LiDAR/카메라 (GPU 없는 개발 PC용) / false: Gazebo 렌더링 센서 + lidar_node/camera_node
        DeclareLaunchArgument('virtual_sensors', default_value='true'),
        # usv_course: 전체(지형 포함) / usv_course_lite: 지형 메시 제외(소프트웨어 렌더링 개발용)
        DeclareLaunchArgument('world', default_value='usv_course'),
        DeclareLaunchArgument('autonomy', default_value='true'),
        DeclareLaunchArgument('node_delay', default_value='12.0'),
        # 소프트웨어 렌더링 환경에서는 센서 렌더 엔진을 ogre(1세대)로 두는 것이 훨씬 빠르다
        DeclareLaunchArgument('extra_gz_args', default_value='--render-engine-server ogre'),
        AppendEnvironmentVariable('GZ_SIM_RESOURCE_PATH', os.path.join(WORLDS_SHARE, 'models')),
        AppendEnvironmentVariable('GZ_SIM_RESOURCE_PATH', os.path.join(WORLDS_SHARE, 'worlds')),
        OpaqueFunction(function=launch_sim),
        autonomy_nodes,
    ])

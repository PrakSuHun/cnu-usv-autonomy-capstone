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
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

import vrx_gz.launch
from vrx_gz.model import Model

WORLDS_SHARE = get_package_share_directory('usv_worlds')
MISSION_SHARE = get_package_share_directory('usv_mission')
WORLD = os.path.join(WORLDS_SHARE, 'worlds', 'usv_course')           # 확장자 없이 (vrx_gz 가 .sdf 붙임)
WAMV_URDF = os.path.join(WORLDS_SHARE, 'urdf', 'wamv_lite.urdf.xacro')
PARAMS = os.path.join(MISSION_SHARE, 'config', 'mission.yaml')

# WAM-V 초기 포즈: 출발 부두(원점 (-548,190), yaw=pi) 가운데 베이 안, 선수는 부두 뒷벽(서쪽) 방향
SPAWN_POSE = [-549.5, 181.0, 0.0, 0.0, 0.0, 3.14159]


def launch_sim(context):
    headless = LaunchConfiguration('headless').perform(context).lower() == 'true'
    wamv = Model('wamv', 'wam-v', SPAWN_POSE)
    wamv.set_urdf(WAMV_URDF)
    actions = []
    actions.extend(vrx_gz.launch.simulation(WORLD, headless=headless, paused=False, extra_gz_args=''))
    actions.extend(vrx_gz.launch.spawn('full', 'usv_course', [wamv]))
    actions.extend(vrx_gz.launch.competition_bridges('usv_course'))   # /clock 등 공통 브리지
    return actions


def generate_launch_description():
    def node(exe):
        return Node(package='usv_mission', executable=exe, name=exe,
                    parameters=[PARAMS, {'use_sim_time': True}], output='screen', emulate_tty=True)

    autonomy_nodes = TimerAction(
        period=LaunchConfiguration('node_delay'),
        actions=[node('localization_node'), node('lidar_node'), node('camera_node'),
                 node('controller_node'), node('mission_node')],
        condition=IfCondition(LaunchConfiguration('autonomy')))

    return LaunchDescription([
        DeclareLaunchArgument('headless', default_value='false'),
        DeclareLaunchArgument('autonomy', default_value='true'),
        DeclareLaunchArgument('node_delay', default_value='12.0'),
        AppendEnvironmentVariable('GZ_SIM_RESOURCE_PATH', os.path.join(WORLDS_SHARE, 'models')),
        AppendEnvironmentVariable('GZ_SIM_RESOURCE_PATH', os.path.join(WORLDS_SHARE, 'worlds')),
        OpaqueFunction(function=launch_sim),
        autonomy_nodes,
    ])

"""전체 실행: VRX 시뮬레이터(커스텀 코스 + WAM-V) + 자율운항 노드 5개.

  ros2 launch usv_mission usv_bringup.launch.py              # GUI 포함
  ros2 launch usv_mission usv_bringup.launch.py headless:=true
  ros2 launch usv_mission usv_bringup.launch.py autonomy:=false   # 시뮬레이터만
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (AppendEnvironmentVariable, DeclareLaunchArgument,
                            IncludeLaunchDescription, TimerAction)
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    worlds_share = get_package_share_directory('usv_worlds')
    mission_share = get_package_share_directory('usv_mission')
    vrx_launch = os.path.join(get_package_share_directory('vrx_gz'), 'launch', 'competition.launch.py')

    # competition.launch.py 는 확장자를 떼고 '.sdf' 를 붙이므로 확장자 없는 경로를 넘긴다
    world = os.path.join(worlds_share, 'worlds', 'usv_course')
    wamv_cfg = os.path.join(worlds_share, 'config', 'usv_wamv.yaml')
    params = os.path.join(mission_share, 'config', 'mission.yaml')

    headless = LaunchConfiguration('headless')
    autonomy = LaunchConfiguration('autonomy')
    node_delay = LaunchConfiguration('node_delay')

    sim = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(vrx_launch),
        launch_arguments={
            'world': world,
            'config_file': wamv_cfg,
            'headless': headless,
            'bridge_competition_topics': 'False',
        }.items())

    def node(exe):
        return Node(package='usv_mission', executable=exe, name=exe,
                    parameters=[params], output='screen', emulate_tty=True)

    autonomy_nodes = TimerAction(
        period=node_delay,
        actions=[node('localization_node'), node('lidar_node'), node('camera_node'),
                 node('controller_node'), node('mission_node')],
        condition=IfCondition(autonomy))

    return LaunchDescription([
        DeclareLaunchArgument('headless', default_value='false'),
        DeclareLaunchArgument('autonomy', default_value='true'),
        DeclareLaunchArgument('node_delay', default_value='12.0'),
        AppendEnvironmentVariable('GZ_SIM_RESOURCE_PATH', os.path.join(worlds_share, 'models')),
        AppendEnvironmentVariable('GZ_SIM_RESOURCE_PATH', os.path.join(worlds_share, 'worlds')),
        sim,
        autonomy_nodes,
    ])

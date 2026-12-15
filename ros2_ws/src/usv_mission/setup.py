import os
from glob import glob

from setuptools import setup

package_name = 'usv_mission'

setup(
    name=package_name,
    version='1.0.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
        (os.path.join('share', package_name, 'config'), glob('config/*.yaml')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='박수훈',
    maintainer_email='86775077+PrakSuHun@users.noreply.github.com',
    description='USV 자율운항 텀프로젝트: haeyangnuri 7 구간 (항로추종·위치유지·옆걸음 도킹·탐색·장애물회피)',
    license='MIT',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'localization_node = usv_mission.localization_node:main',
            'lidar_node = usv_mission.lidar_node:main',
            'camera_node = usv_mission.camera_node:main',
            'controller_node = usv_mission.controller_node:main',
            'virtual_sensors_node = usv_mission.virtual_sensors_node:main',
            'mission_haeyang_node = usv_mission.mission_haeyang_node:main',
            'percep_bridge_node = usv_mission.percep_bridge_node:main',
            'tcp_bridge_node = usv_mission.tcp_bridge_node:main',
        ],
    },
)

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
    description='USV 자율운항 텀프로젝트: 이안 → 장애물 회피 → 위치 유지 → 도킹',
    license='MIT',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'localization_node = usv_mission.localization_node:main',
            'lidar_node = usv_mission.lidar_node:main',
            'camera_node = usv_mission.camera_node:main',
            'controller_node = usv_mission.controller_node:main',
            'mission_node = usv_mission.mission_node:main',
            'virtual_sensors_node = usv_mission.virtual_sensors_node:main',
            'mission_haeyang_node = usv_mission.mission_haeyang_node:main',
        ],
    },
)

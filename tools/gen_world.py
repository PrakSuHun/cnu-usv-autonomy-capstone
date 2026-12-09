#!/usr/bin/env python3
"""텀프로젝트 코스 월드(usv_course.sdf)와 고정 표식 도크 모델(usv_dock)을 생성한다.

VRX 소스의 scan_dock_deliver_task.sdf 에서 GUI/물리/파랑/바람 설정을 그대로 가져오고,
그 위에 아래 코스를 배치한다. (좌표: sydney_regatta ENU, x=동, y=북)

  출발 부두  dock_2022_base  원점 (-548, 190) yaw=pi  → 베이가 동쪽(+x)으로 열림, WAM-V 는 가운데 베이
  부표 36개  mb_marker_buoy_*  x∈[-546,-506], y∈[196,232]  6×6 지터 격자
  위치 유지  station_marker  (-494, 212)  반경 5 m
  도크      usv_dock(dock_2022 복제, 표식 고정)  (-480, 190) yaw=1.0
            베이1 red circle / 베이2 green triangle(목표) / 베이3 blue cross

사용법:  python3 tools/gen_world.py <vrx 소스 경로>
"""
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
WORLDS_PKG = os.path.join(HERE, '..', 'ros2_ws', 'src', 'usv_worlds')

BUOY_COLORS = ['red', 'green', 'white', 'black']
BUOY_PLUGIN = """      <plugin name="vrx::PolyhedraBuoyancyDrag" filename="libPolyhedraBuoyancyDrag.so">
        <fluid_density>1000</fluid_density>
        <fluid_level>0.0</fluid_level>
        <linear_drag>25.0</linear_drag>
        <angular_drag>2.0</angular_drag>
        <buoyancy name="collision_outer">
          <link_name>link</link_name>
          <pose>0 0 -0.3 0 0 0</pose>
          <geometry><cylinder><radius>0.325</radius><length>0.1</length></cylinder></geometry>
        </buoyancy>
        <wavefield><topic>/vrx/wavefield/parameters</topic></wavefield>
      </plugin>
"""

# 코스 배치 (mission.yaml 과 일치해야 함)
PIER = (-548.0, 190.0, 3.14159)
FIELD_X = (-548.0, -498.0)
FIELD_Y = (194.0, 238.0)
STATION = (-470.0, 215.0)
DOCK = (-480.0, 190.0, 1.0)
PLACARDS = {1: ('circle', 'red'), 2: ('triangle', 'green'), 3: ('cross', 'blue')}
# 웨이포인트 주변은 비워서 통과 가능하게 (회피 알고리즘이 할 일을 남기되 불가능하지 않게)
KEEP_CLEAR = [((-540.0, 196.0), 5.0), ((-510.0, 212.0), 5.0)]


def buoys(seed=2026):
    rnd = random.Random(seed)
    out = []
    nx, ny = 6, 6
    dx = (FIELD_X[1] - FIELD_X[0]) / (nx - 1)
    dy = (FIELD_Y[1] - FIELD_Y[0]) / (ny - 1)
    i = 0
    for r in range(ny):
        for c in range(nx):
            x = FIELD_X[0] + c * dx + rnd.uniform(-1.0, 1.0)
            y = FIELD_Y[0] + r * dy + rnd.uniform(-0.8, 0.8)
            for (kx, ky), kr in KEEP_CLEAR:
                if (x - kx) ** 2 + (y - ky) ** 2 < kr ** 2:
                    x += kr if x > kx else -kr
            color = BUOY_COLORS[i % len(BUOY_COLORS)]
            out.append(f"""    <include>
      <name>buoy_{i:02d}_{color}</name>
      <pose>{x:.2f} {y:.2f} 0 0 0 0</pose>
      <uri>https://fuel.gazebosim.org/1.0/openrobotics/models/mb_marker_buoy_{color}</uri>
{BUOY_PLUGIN}    </include>
""")
            i += 1
    return ''.join(out)


def make_dock_model(vrx):
    src = open(os.path.join(vrx, 'vrx_gz', 'models', 'dock_2022', 'model.sdf')).read()
    src = src.replace('<model name="robotx_dock_2022">', '<model name="usv_dock">')
    src = src.replace('robotx_dock_2022::', 'usv_dock::')
    src = src.replace('<shuffle>true</shuffle>', '<shuffle>false</shuffle>')
    for n, (shape, color) in PLACARDS.items():
        src = src.replace(
            f'<robot_namespace>vrx/dock_2022_placard{n}</robot_namespace>',
            f'<shape>{shape}</shape>\n            <color>{color}</color>\n'
            f'            <robot_namespace>vrx/usv_dock_placard{n}</robot_namespace>')
    # 베이 진입 판정용 contain 플러그인 토픽 이름도 바꾼다 (있을 경우)
    src = src.replace('/vrx/dock_2022/', '/vrx/usv_dock/')
    d = os.path.join(WORLDS_PKG, 'models', 'usv_dock')
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, 'model.sdf'), 'w').write(src)
    open(os.path.join(d, 'model.config'), 'w').write("""<?xml version="1.0"?>
<model>
  <name>usv_dock</name>
  <version>1.0</version>
  <sdf version="1.6">model.sdf</sdf>
  <description>VRX dock_2022 복제. 표식 고정: 베이1 red circle, 베이2 green triangle, 베이3 blue cross</description>
</model>
""")


def make_world(vrx):
    base = open(os.path.join(vrx, 'vrx_gz', 'worlds', 'scan_dock_deliver_task.sdf')).read()
    # 월드 이름
    base = base.replace('<world name="scan_dock_deliver_task">', '<world name="usv_course">')
    # 초기 카메라: 코스 전체가 보이도록
    base = re.sub(r'<camera_pose>[^<]*</camera_pose>',
                  '<camera_pose>-516 152 42 0 0.66 1.5708</camera_pose>', base)   # 코스 전체 조감
    # 기본 환경(레가타 지형, 파랑, 바람)까지만 남기고 과제 전용 모델은 제거
    head = base.split('<include>\n      <name>platform</name>')[0]
    # 시연 영상용: 오른쪽 도킹 패널(컴포넌트 인스펙터, 엔티티 트리, 시점 각도)을 빼서 3D 화면을 넓힌다
    for plugin in ('ComponentInspector', 'EntityTree', 'ViewAngle'):
        head = re.sub(r'\n\s*<plugin filename="%s"[^>]*>.*?</plugin>' % plugin, '', head, flags=re.S)
    assert 'ComponentInspector' not in head
    wind = re.search(r'    <!-- Load the plugin for the wind -->.*?</plugin>\n', base, re.S).group(0)

    body = f"""
{wind}
    <!-- ================= 텀프로젝트 코스 ================= -->

    <!-- 1) 출발 부두: WAM-V 는 가운데 베이에서 출발 (이안) -->
    <include>
      <name>start_pier</name>
      <pose>{PIER[0]} {PIER[1]} 0 0 0 {PIER[2]}</pose>
      <uri>dock_2022_base</uri>
    </include>

    <!-- 2) 장애물 부표 36개 -->
{buoys()}
    <!-- 3) 위치 유지 목표점 (반경 5 m 링) -->
    <include>
      <name>station_marker</name>
      <pose>{STATION[0]} {STATION[1]} 0 0 0 0</pose>
      <uri>station_marker</uri>
    </include>

    <!-- 4) 도크: 베이1 red circle / 베이2 green triangle(목표) / 베이3 blue cross -->
    <include>
      <name>usv_dock</name>
      <pose>{DOCK[0]} {DOCK[1]} 0 0 0 {DOCK[2]}</pose>
      <uri>usv_dock</uri>
    </include>

  </world>
</sdf>
"""
    out = os.path.join(WORLDS_PKG, 'worlds', 'usv_course.sdf')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, 'w').write(head.rstrip() + '\n' + body)
    print('wrote', out)

    # 경량판: 지형 메시(sydney_regatta) 제외. 소프트웨어 렌더링 환경에서 센서 렌더 초기화/속도용.
    lite_head = re.sub(r'    <include>\n      <pose> 0 0 0\.2 0 0 0 </pose>\n'
                       r'      <uri>https://fuel\.gazebosim\.org/1\.0/openrobotics/models/sydney_regatta</uri>\n'
                       r'    </include>\n', '', head)
    lite_head = lite_head.replace('<world name="usv_course">', '<world name="usv_course_lite">')
    assert 'sydney_regatta</uri>' not in lite_head, '지형 include 제거 실패'
    out_lite = os.path.join(WORLDS_PKG, 'worlds', 'usv_course_lite.sdf')
    open(out_lite, 'w').write(lite_head.rstrip() + '\n' + body)
    print('wrote', out_lite)


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    make_dock_model(sys.argv[1])
    make_world(sys.argv[1])

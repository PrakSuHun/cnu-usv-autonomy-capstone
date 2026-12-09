# USV 자율운항 텀프로젝트 — 개발/시뮬레이션 환경
# Ubuntu 22.04 + ROS 2 Humble + Gazebo Garden + VRX (humble 브랜치)
# Mac(arm64)에서도 동작하도록 멀티아키텍처 패키지만 사용, 렌더링은 Mesa 소프트웨어 렌더링.
FROM ubuntu:22.04

ARG DEBIAN_FRONTEND=noninteractive
ENV LANG=C.UTF-8 LC_ALL=C.UTF-8 TZ=Asia/Seoul

# ---------- 기본 도구 ----------
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates curl gnupg lsb-release locales sudo tzdata wget \
    build-essential cmake git python3-pip python3-venv vim nano tmux \
    && rm -rf /var/lib/apt/lists/*

# ---------- ROS 2 Humble ----------
RUN curl -sSL https://raw.githubusercontent.com/ros/rosdistro/master/ros.key \
      -o /usr/share/keyrings/ros-archive-keyring.gpg \
 && echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/ros-archive-keyring.gpg] \
      http://packages.ros.org/ros2/ubuntu $(. /etc/os-release && echo $UBUNTU_CODENAME) main" \
      > /etc/apt/sources.list.d/ros2.list

# ---------- Gazebo Garden ----------
RUN curl -sSL https://packages.osrfoundation.org/gazebo.gpg \
      -o /usr/share/keyrings/pkgs-osrf-archive-keyring.gpg \
 && echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/pkgs-osrf-archive-keyring.gpg] \
      http://packages.osrfoundation.org/gazebo/ubuntu-stable $(lsb_release -cs) main" \
      > /etc/apt/sources.list.d/gazebo-stable.list

# ros-humble-ros-gzgarden 바이너리는 arm64에 없으므로 ros_gz는 아래에서 소스 빌드한다.
RUN apt-get update && apt-get install -y --no-install-recommends \
    ros-humble-desktop \
    gz-garden python3-sdformat13 \
    python3-colcon-common-extensions python3-rosdep python3-vcstool \
    ros-humble-xacro ros-humble-joint-state-publisher ros-humble-robot-localization \
    ros-humble-cv-bridge ros-humble-image-transport ros-humble-tf2-tools \
    ros-humble-rviz2 ros-humble-rqt-image-view \
    && rm -rf /var/lib/apt/lists/*

# ---------- 소프트웨어 렌더링 + 가상 데스크톱(noVNC) ----------
RUN apt-get update && apt-get install -y --no-install-recommends \
    mesa-utils libgl1-mesa-dri libegl1-mesa libglu1-mesa \
    xvfb x11-utils x11-xserver-utils dbus-x11 \
    xfce4 xfce4-terminal tigervnc-standalone-server novnc websockify \
    ffmpeg python3-opencv python3-numpy python3-scipy python3-yaml fonts-nanum \
    && rm -rf /var/lib/apt/lists/*

RUN pip3 install --no-cache-dir "setuptools==58.2.0" transforms3d shapely matplotlib

# ---------- 사용자 ----------
ARG USER=cnu
RUN useradd -m -s /bin/bash -G sudo ${USER} \
 && echo "${USER} ALL=(ALL) NOPASSWD:ALL" > /etc/sudoers.d/${USER}
USER ${USER}
WORKDIR /home/${USER}

# ---------- VRX 빌드 ----------
# ros_gz(humble 브랜치)를 GZ_VERSION=garden 으로 소스 빌드 + VRX(humble 브랜치)
RUN mkdir -p vrx_ws/src && cd vrx_ws/src \
 && git clone --depth 1 -b humble https://github.com/gazebosim/ros_gz.git \
 && git clone --depth 1 -b humble https://github.com/osrf/vrx.git
RUN sudo rosdep init 2>/dev/null || true; rosdep update
RUN cd vrx_ws && . /opt/ros/humble/setup.sh \
 && sudo apt-get update \
 && rosdep install --from-paths src --ignore-src -r -y \
      --skip-keys="gz-garden gz-sim7 gz-transport12 gz-msgs9 gz-math7 gz-common5 gz-plugin2 gz-rendering7 gz-sensors7 gz-utils2 gz-fuel-tools8 gz-gui7 gz-physics6 sdformat13 ros_gz_sim ros_gz_bridge ros_gz_interfaces ros_gz_image" \
 && sudo rm -rf /var/lib/apt/lists/*
# ros_ign_* 호환 셸 패키지와 데모는 필요 없으므로 제외
RUN cd vrx_ws && . /opt/ros/humble/setup.sh \
 && GZ_VERSION=garden colcon build --merge-install --event-handlers console_direct+ \
      --cmake-args -DCMAKE_BUILD_TYPE=Release \
      --packages-skip ros_gz ros_gz_sim_demos ros_gz_point_cloud test_ros_gz_bridge \
        ros_ign ros_ign_bridge ros_ign_gazebo ros_ign_gazebo_demos ros_ign_image ros_ign_interfaces \
 && rm -rf build log

# ---------- 환경 ----------
ENV GZ_VERSION=garden \
    LIBGL_ALWAYS_SOFTWARE=1 \
    QT_X11_NO_MITSHM=1 \
    DISPLAY=:1 \
    ROS_DOMAIN_ID=0 \
    ROS_LOCALHOST_ONLY=1

# 대화형(.bashrc)·비대화형(BASH_ENV, docker exec bash -c) 모두에서 ROS 환경이 잡히도록 한 파일로 모은다
RUN printf '%s\n' \
      'source /opt/ros/humble/setup.bash' \
      'source $HOME/vrx_ws/install/setup.bash' \
      '[ -f $HOME/ros2_ws/install/setup.bash ] && source $HOME/ros2_ws/install/setup.bash' \
      > ~/.ros_env \
 && echo 'source ~/.ros_env' >> ~/.bashrc
ENV BASH_ENV=/home/cnu/.ros_env

COPY --chown=${USER}:${USER} entrypoint.sh /home/${USER}/entrypoint.sh
RUN chmod +x /home/${USER}/entrypoint.sh

EXPOSE 6080 5901
ENTRYPOINT ["/home/cnu/entrypoint.sh"]
CMD ["sleep", "infinity"]

cmake_minimum_required(VERSION 3.8)
project(usv_worlds)

find_package(ament_cmake REQUIRED)

install(DIRECTORY worlds models config urdf
  DESTINATION share/${PROJECT_NAME})

ament_package()

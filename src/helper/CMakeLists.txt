cmake_minimum_required(VERSION 3.8)
project(helper)

if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

find_package(ament_cmake REQUIRED)

# Install resources (URDF, meshes, launch, config, etc.)
install(DIRECTORY
  launch
  urdf
  meshes
  config
  scripts
  worlds
  DESTINATION share/${PROJECT_NAME}
)

ament_package()


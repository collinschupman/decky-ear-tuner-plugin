cmake_minimum_required(VERSION 3.14)
project(decky_ear_tuner LANGUAGES CXX)

enable_testing()
set(CMAKE_RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}")
add_subdirectory(
  "${CMAKE_CURRENT_SOURCE_DIR}/../shared/ear-tuner/native"
  "${CMAKE_BINARY_DIR}/ear-tuner"
)

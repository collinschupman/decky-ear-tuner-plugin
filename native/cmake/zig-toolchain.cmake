# Ad hoc toolchain file for comparing a Zig-cross-compiled rebuild of the
# tracked shared/ear-tuner/native/build/decky_ear_tuner_backend against a fresh candidate
# build. Not part of the maintained build system; used only for a one-off
# validation during submission-readiness review. See docs/RELEASE_CHECKLIST.md.
set(CMAKE_SYSTEM_NAME Linux)
set(CMAKE_SYSTEM_PROCESSOR x86_64)

set(ZIG_EXECUTABLE "$ENV{HOME}/.local/zig-toolchain/zig" CACHE FILEPATH "")

set(CMAKE_C_COMPILER "${ZIG_EXECUTABLE}")
set(CMAKE_C_COMPILER_ARG1 "cc -target x86_64-linux-gnu")
set(CMAKE_CXX_COMPILER "${ZIG_EXECUTABLE}")
set(CMAKE_CXX_COMPILER_ARG1 "c++ -target x86_64-linux-gnu")

set(CMAKE_C_COMPILER_TARGET x86_64-linux-gnu)
set(CMAKE_CXX_COMPILER_TARGET x86_64-linux-gnu)

set(CMAKE_FIND_ROOT_PATH_MODE_PROGRAM NEVER)
set(CMAKE_FIND_ROOT_PATH_MODE_LIBRARY BOTH)
set(CMAKE_FIND_ROOT_PATH_MODE_INCLUDE BOTH)
set(CMAKE_FIND_ROOT_PATH_MODE_PACKAGE BOTH)

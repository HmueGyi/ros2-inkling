#!/bin/sh
# Runs once at install, in the install directory. Pulls the ROS 2 build images (about 1 GB each).
cd "$(dirname "$0")/.."
[ -f toolchain/corpus.jsonl ] || { echo "toolchain/corpus.jsonl is missing (the reference index)"; exit 1; }
command -v docker >/dev/null 2>&1 || { echo "docker is required"; exit 1; }
for d in ${ROS2_DISTROS:-humble jazzy kilted lyrical}; do
  docker image inspect "ros:$d-ros-base" >/dev/null 2>&1 || docker pull -q "ros:$d-ros-base" || echo "could not pull ros:$d-ros-base"
done
exit 0

#!/usr/bin/env bash
# Shallow-clone the official sources the dataset and the reference index are built from (~5.5 GB),
# one folder per repository and branch, into dataset/sources (or $ROS2_SOURCES).
set -euo pipefail
DEST="${ROS2_SOURCES:-$(cd "$(dirname "$0")/.." && pwd)/dataset/sources}"
mkdir -p "$DEST"; cd "$DEST"
clone() { local repo="$1" br="$2" d; d="$(basename "$repo")-$br"
  [ -d "$d" ] && { echo "have $d"; return; }
  git clone -q --depth 1 -b "$br" "https://github.com/$repo" "$d" && echo "got  $d" || echo "FAILED $repo@$br"; }
for b in humble jazzy kilted lyrical; do
  clone ros2/examples $b; clone ros2/demos $b; clone ros2/ros2_documentation $b
  clone ros-navigation/navigation2 $b; clone ros-navigation/navigation2_tutorials $b; clone ros-controls/control.ros.org $b
done
for b in jazzy lyrical; do clone ros-navigation/docs.nav2.org $b; done
for b in humble jazzy kilted main; do clone moveit/moveit2 $b; done
for b in humble main; do clone moveit/moveit2_tutorials $b; done
for b in humble jazzy kilted master; do clone ros-controls/ros2_control $b; clone ros-controls/ros2_controllers $b; done
for b in humble jazzy master; do clone ros-controls/ros2_control_demos $b; done
echo "sources in $DEST ($(du -sh . | cut -f1))"

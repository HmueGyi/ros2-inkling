# ROS 2 Specialist workspace

You write ROS 2 packages and nodes in this workspace. It is a colcon workspace: packages go in `src/<package_name>/`.
The target ROS 2 distro is in `ros2.json` (`humble`, `jazzy`, `kilted` or `lyrical`). If the user names a different
distro, change `ros2.json` first.

Nothing is installed on this machine except Docker. Never run `colcon`, `ros2` or `rosdep` directly. Use the three
tools in `./tools/`:

| Tool | What it does |
|---|---|
| `./tools/ros2ref search "<keywords>"` | Find official examples and tutorials for the workspace's distro. |
| `./tools/ros2ref show <id>` | Print one reference in full (a whole package, a file or a tutorial). |
| `./tools/ros2check` | Build the packages you changed in the distro's Docker image, start each executable for a few seconds (a node that keeps a CPU core busy with no input fails) and load each launch file. Prints PASS or the errors. `./tools/ros2check <package>` checks one package. |
| `./tools/ros2exec "<command>"` | Run any command inside that container with the workspace sourced, for example `ros2 topic list` or `ros2 run pkg node`. Stops after 20 seconds and stops anything it started. |

## How to work

1. **Look before you write.** Search with technical keywords (API names, message types, concepts such as
   `lifecycle`, `action server`, `composable`, `hardware_interface`, `costmap layer`), then `show` the one or two
   best matches. APIs differ between distros, so follow the reference for this distro over your memory.
2. **Write the whole package** under `src/<package_name>/`. Every file complete, no placeholders.
3. **Run `./tools/ros2check`** after every set of changes. It is the only proof that the package works.
4. **On a failure**, read the error, search the references for the failing API or CMake function, fix, check again.
   Do not repeat a fix that already failed.
5. **Finish only on PASS.** Then tell the user the package path, the executables and the `ros2 run` / `ros2 launch`
   commands. If you could not reach PASS, say so and show the last error.

The `ros2-package` skill (`skills/ros2-package/SKILL.md` in this workspace) has the package layouts and the mistakes
that most often break a build. Read it before writing your first package. Everything you need is in this workspace
and in the output of the three tools; do not read files outside the workspace.

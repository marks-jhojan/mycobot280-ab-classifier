"""Escena autocontenida para Ubuntu 22.04 / ROS 2 Humble / Gazebo Classic 11."""
from pathlib import Path
import importlib.util
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, RegisterEventHandler
from launch.event_handlers import OnProcessExit
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node


def generate_launch_description():
    carpeta = Path(__file__).resolve().parent
    spec = importlib.util.spec_from_file_location("crear_robot", carpeta / "crear_robot.py")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    urdf = modulo.crear_urdf(carpeta / "controladores.yaml")
    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(str(Path(get_package_share_directory("gazebo_ros")) / "launch/gazebo.launch.py")),
        launch_arguments={"world": str(carpeta / "aula.world"), "verbose": "false"}.items())
    rsp = Node(package="robot_state_publisher", executable="robot_state_publisher",
               parameters=[{"robot_description": urdf, "use_sim_time": True}], output="screen")
    spawn = Node(package="gazebo_ros", executable="spawn_entity.py",
                 arguments=["-entity", "brazo_aula", "-topic", "robot_description"], output="screen")
    js = Node(package="controller_manager", executable="spawner",
              arguments=["joint_state_broadcaster", "--controller-manager-timeout", "60"], output="screen")
    arm = Node(package="controller_manager", executable="spawner",
               arguments=["arm_controller", "--controller-manager-timeout", "60"], output="screen")
    return LaunchDescription([
        RegisterEventHandler(OnProcessExit(target_action=spawn, on_exit=[js])),
        RegisterEventHandler(OnProcessExit(target_action=js, on_exit=[arm])),
        gazebo, rsp, spawn])

"""Escena de aula para ROS 2 Jazzy / Gazebo Harmonic."""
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
    urdf = modulo.crear_urdf(carpeta / "controladores.yaml", moderno=True)
    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(str(Path(get_package_share_directory("ros_gz_sim")) / "launch/gz_sim.launch.py")),
        launch_arguments={"gz_args": "-r " + str(carpeta / "aula_harmonic.sdf")}.items())
    rsp = Node(package="robot_state_publisher", executable="robot_state_publisher",
               parameters=[{"robot_description": urdf, "use_sim_time": True}], output="screen")
    spawn = Node(package="ros_gz_sim", executable="create",
                 arguments=["-name", "brazo_aula", "-topic", "robot_description"], output="screen")
    js = Node(package="controller_manager", executable="spawner",
              arguments=["joint_state_broadcaster", "--controller-manager-timeout", "60"], output="screen")
    arm = Node(package="controller_manager", executable="spawner",
               arguments=["arm_controller", "--controller-manager-timeout", "60"], output="screen")
    clock = Node(package="ros_gz_bridge", executable="parameter_bridge",
                 arguments=["/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock"], output="screen")
    return LaunchDescription([
        RegisterEventHandler(OnProcessExit(target_action=spawn, on_exit=[js])),
        RegisterEventHandler(OnProcessExit(target_action=js, on_exit=[arm])),
        gazebo, rsp, clock, spawn])

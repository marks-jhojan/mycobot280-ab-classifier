"""Selector de robot para Humble/Gazebo Classic; solo simulación."""
from pathlib import Path
import importlib.util
import tempfile
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, RegisterEventHandler, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch.event_handlers import OnProcessExit
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node

def iniciar(context):
    base = Path(__file__).resolve().parent
    robot = LaunchConfiguration('robot').perform(context)
    if robot not in {'aula', 'mycobot280_jn'}:
        raise ValueError('Seleccione robot:=aula o robot:=mycobot280_jn')
    real = robot == 'mycobot280_jn'
    spec = importlib.util.spec_from_file_location('modelo_sim', base / ('crear_mycobot_real.py' if real else 'crear_robot.py'))
    module = importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    urdf = module.crear_urdf(base / ('controladores_mycobot.yaml' if real else 'controladores.yaml'))
    gazebo = IncludeLaunchDescription(PythonLaunchDescriptionSource(str(Path(get_package_share_directory('gazebo_ros'))/'launch/gazebo.launch.py')),
        launch_arguments={'world': str(base / ('mycobot_jn.world' if real else 'aula.world')), 'verbose':'false'}.items())
    rsp = Node(package='robot_state_publisher',executable='robot_state_publisher',parameters=[{'robot_description':urdf,'use_sim_time':True}],output='screen')
    # Spawning desde un archivo evita tomar un /robot_description antiguo
    # de otra escena cuando quedan publicadores descubiertos en el dominio.
    with tempfile.NamedTemporaryFile(mode='w',suffix='.urdf',prefix=robot+'_',delete=False,encoding='utf-8') as f:
        f.write(urdf)
        archivo = f.name
    spawn = Node(package='gazebo_ros',executable='spawn_entity.py',arguments=['-entity',robot,'-file',archivo],output='screen')
    js = Node(package='controller_manager',executable='spawner',arguments=['joint_state_broadcaster','--controller-manager-timeout','60'],output='screen')
    arm = Node(package='controller_manager',executable='spawner',arguments=['arm_controller','--controller-manager-timeout','60'],output='screen')
    return [RegisterEventHandler(OnProcessExit(target_action=spawn,on_exit=[js])),RegisterEventHandler(OnProcessExit(target_action=js,on_exit=[arm])),gazebo,rsp,spawn]

def generate_launch_description():
    return LaunchDescription([DeclareLaunchArgument('robot',default_value='mycobot280_jn'),OpaqueFunction(function=iniciar)])

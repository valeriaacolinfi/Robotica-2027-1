#!/usr/bin/env python3
from launch import LaunchDescription
from launch_ros.actions import Node
from ament_index_python import get_package_share_directory
from launch.substitutions import Command
from launch_ros.parameter_descriptions import ParameterValue

def generate_launch_description():
  # Ruta del paquete robot_description
  description_path = get_package_share_directory(
    "robot_description"
  )
  # Rutas de urdf y rviz conf
  urdf_path = description_path + "/urdf/robot_rrr_2.urdf"
  rviz_path = description_path + "/rviz/rviz.conf.rviz"
  # URDF como xacro, XACRO ES NECESARIO: Para crear y administrar modelos de robot en urdf, traer los links, las joins, las geometries etc
  urdf_xacro  = Command(["xacro ", urdf_path])
  # Modelo URDF como parámetro
  urdf_param = {"robot_description": 
                ParameterValue(urdf_xacro, value_type=str)}


  
  # Nodos: son programas independientes para tareas especificas: rviz, descripcion de estado del robot, estados de las juntas, 
  # se comunican con "Topicos" que son canales
  # los mensajes: son los datos que viajan por los canales (los topicos)
  
  # Rviz
  rviz_node = Node(
    package="rviz2",
    executable="rviz2",
    arguments=["-d", rviz_path]
  )
  # Robot description (publica urdf)
  robot_description_node = Node(
    package="robot_state_publisher",
    executable="robot_state_publisher",
    parameters=[urdf_param]
  )
  # Interfaz gráfica para publicar estado de juntas
  joint_publisher_node = Node(
    package="joint_state_publisher_gui",
    executable="joint_state_publisher_gui"
  )
  launch_description = LaunchDescription([
    rviz_node, robot_description_node, 
    joint_publisher_node
  ])
  return launch_description
  
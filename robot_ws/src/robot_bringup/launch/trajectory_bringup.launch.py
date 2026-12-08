#!/usr/bin/env python3
# Launch para mover el brazo siguiendo una trayectoria y verlo en RViz.
# A diferencia del de rviz_bringup, aquí ya no se mueven las juntas
# con sliders, entran los nodos de cinemática y hardware.

from launch import LaunchDescription
from launch_ros.actions import Node
from ament_index_python import get_package_share_directory
from launch.substitutions import Command
from launch_ros.parameter_descriptions import ParameterValue

def generate_launch_description():
  description_path = get_package_share_directory(
    "robot_description"
  )

  # el modelo del robot y la configuración guardada de rviz
  urdf_path = description_path + "/urdf/robot_rrr.urdf"
  rviz_path = description_path + "/rviz/rviz.conf.rviz"
  # pasa el archivo por xacro para expandir las macros
  urdf_xacro  = Command(["xacro ", urdf_path])
  # el modelo ya expandido se manda como parámetro en forma de texto
  urdf_param = {"robot_description": 
                ParameterValue(urdf_xacro, value_type=str)}
  
  # nodos: rviz, estado del robot, cinemática y hardware ###############
  
  # visualizador
  rviz_node = Node(
    package="rviz2",
    executable="rviz2",
    arguments=["-d", rviz_path]
  )
  # publica el urdf y las tf de cada eslabón según los ángulos
  robot_description_node = Node(
    package="robot_state_publisher",
    executable="robot_state_publisher",
    parameters=[urdf_param]
  )
  # calcula la trayectoria y la publica (cinemática)
  kinematics_node = Node(
    package="robot_kinematics",
    executable="trajectory_publisher"
  )
  # la parte del hardware, la que ejecuta el movimiento
  hardware_node = Node(
    package="robot_hardware",
    executable="robot_hardware"
  )
  # se levantan los cuatro juntos
  launch_description = LaunchDescription([
    rviz_node, robot_description_node, 
    kinematics_node, hardware_node
  ])
  return launch_description

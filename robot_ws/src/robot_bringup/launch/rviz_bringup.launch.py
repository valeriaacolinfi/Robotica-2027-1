#!/usr/bin/env python3
# Launch para ver el brazo en RViz y moverle las juntas a mano.
# Levanta los tres nodos de un jalón para no abrir tres terminales.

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

  # corre el comando xacro sobre el archivo para expandir las macros.
  urdf_xacro  = Command(["xacro ", urdf_path])
  # el resultado se pasa como parámetro, forzado a texto para que
  # ros no intente leerlo como yaml
  urdf_param = {"robot_description": 
                ParameterValue(urdf_xacro, value_type=str)}
  
  # nodos ############################################################
  
  # rviz, con -d abre ya con mi configuración
  rviz_node = Node(
    package="rviz2",
    executable="rviz2",
    arguments=["-d", rviz_path]
  )
  # publica el urdf y, con los ángulos de las juntas,
  # calcula dónde está cada eslabón (las tf)
  robot_description_node = Node(
    package="robot_state_publisher",
    executable="robot_state_publisher",
    parameters=[urdf_param]
  )
  # ventanita con sliders, publica en /joint_states
  # el ángulo de cada junta
  joint_publisher_node = Node(
    package="joint_state_publisher_gui",
    executable="joint_state_publisher_gui"
  )
  # todo lo que esté en esta lista es lo que se ejecuta
  launch_description = LaunchDescription([
    rviz_node, robot_description_node, 
    joint_publisher_node
  ])
  return launch_description
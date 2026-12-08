'''

Este codigo CONECTA los cálculos matemáticos de Kinematics.py con ROS 2.
Usa un NODO que recibe una posición deseada del EF, 
calcula la trayectoria y publica las posiciones que deben adoptar las juntas del robot.
'''

#!/usr/bin/env python3

#rclpy es una biblioteca que permite trabajar con ROS2 en Python
import rclpy
from rclpy.node import Node 
#Aqui se importa la clase Robot del archivo Kinematics.py
from robot_kinematics.Kinematics import Robot
#Importamos twist para usar mensaje que reciban las posiciones deseadas del efector final
from geometry_msgs.msg import Twist, PointStamped
#Importamos Joinstate para usar mensajes que indiquen el estado de las articulaciones del robot
from sensor_msgs.msg import JointState


class PublicadorTrayectoria(Node):

  def __init__(self):
    super().__init__("nodo_publicador")

    # Instanciar robot
    self.robot = Robot()

    # Recibe la postura deseada del EF mediante un mensaje Twist
    self.sub_twist = self.create_subscription(Twist, 
                                              "/goals_twist",     #topico de coord deseadas
                                              self.twist_callback,
                                              1)
    # Recibe las coordenadas del punto que seleccionamos en RViz
    self.sub_ps = self.create_subscription(PointStamped, 
                                            "/clicked_point", #topico para cuando picamos un punto en la malla de rviz
                                            self.ps_callback,
                                            1)
    
    # Publicador que manda las posiciones que deben alcanzar las juntas
    self.js_pub = self.create_publisher(JointState, 
                                        "/joint_states_goals", #topico de posiciones deseadas de las juntas
                                        1)
    
    # Recibimos las posiciones actuales de las joints del robot
    self.js_sub = self.create_subscription(
      JointState,"/joint_states", #topico de posiciones actuales de las juntas
      self.js_callback, 10)


##########################################################################################
    # Saber si el robot ya esta siguiendo una tray.
    self.is_moving = False

    # Mensaje de estado de las juntas
    self.joint_state_msg = JointState()
    # Nombres de las juntas, coinciden con los definidos en el URDF
    self.joint_state_msg.name = ["shoulder_joint",
                                 "arm_joint",
                                 "forearm_joint"]
  
  # Callback, funcion que se ejecuta cuando llega un mensaje al topico goals_twist
  def twist_callback(self, msg:Twist):
    if self.is_moving:
      return
    self.is_moving = True

    # Mostramos en la terminal la posicion recibida
    self.get_logger().info("Posición recibida: {}".format(str(msg.linear)))

    # Llamamos a def_tray de Kinematics.py para calcular la trayectoria
    self.robot.def_tray(

      # Angulos iniciales, se toman del estado actual de las juntas
      th_i=(self.js_current.position[0],
            self.js_current.position[1],
            self.js_current.position[2]),

      # Postura final que queremos alcanzar (x, z, beta)
      # En este caso la orientacion se recibe mediante angular.y
      xi_f=(msg.linear.x, 
            msg.linear.z, 
            msg.angular.y))

    # Mostramos la postura FINAL deseada del efector final
    self.get_logger().info("Posición final EF: {}".format
    (self.robot.xi_m[:, self.robot.muestras - 1]))

    # Mostramos los angulos FINALES calculados para las juntas
    self.get_logger().info("Posición final juntas: {}".format
    (self.robot.th_m[:, self.robot.muestras - 1]))
    

    # Graficas de la trayectoria y de las posiciones articulares
    self.robot.imp_tray()
    self.robot.imp_junt()

    # Comenzamos desde la primera muestra de la trayectoria
    self.current_pos = 0

    # El timer permite publicar cada muestra con una separacion de dt
    self.timer_pub = self.create_timer(self.robot.dt,self.timer_pub_callback)
  

  # Esta funcion se ejecuta cuando seleccionamos un punto en RViz
  def ps_callback(self, msg:PointStamped):

    # Verificamos que no se este ejecutando otra trayectoria
    if self.is_moving:
      return

    self.is_moving = True

    # Mostramos las coordenadas del punto seleccionado
    self.get_logger().info("Posición recibida: {}".format(str(msg.point)))

    # Calculamos la trayectoria desde la posicion actual hasta el punto
    self.robot.def_tray(

      # Theta inicial, corresponde a los angulos actuales de las juntas
      th_i=(self.js_current.position[0],
            self.js_current.position[1],
            self.js_current.position[2]), 

      # Xi final, solamente usamos x y z porque el robot trabaja en ese plano
      # Para este caso se deja la orientacion final en cero
      xi_f=(msg.point.x, 
            msg.point.z, 
            0))

    # Postura final deseada del EF
    self.get_logger().info("Posición final EF: {}".format
    (self.robot.xi_m[:, self.robot.muestras - 1]))

    # Posiciones finales calculadas para las articulaciones
    self.get_logger().info("Posición final juntas: {}".format
    (self.robot.th_m[:, self.robot.muestras - 1]))

    # Las graficas se dejan desactivadas para no interrumpir la ejecucion
    #self.robot.imp_tray()
    #self.robot.imp_junt()

    # Indice que utilizamos para recorrer las muestras
    self.current_pos = 0

    # El tiempo del timer depende de la frecuencia definida en Kinematics.py
    # Por defecto se trabaja a 15 Hz, es decir dt = 1/15 segundos
    self.timer_pub = self.create_timer(self.robot.dt,self.timer_pub_callback)


  # Esta funcion se ejecuta cada vez que se cumple el tiempo del timer
  def timer_pub_callback(self):

    # Agregamos al mensaje el tiempo actual de ROS2
    self.joint_state_msg.header.stamp = self.get_clock().now().to_msg()

    # Tomamos los 3 angulos correspondientes a la muestra actual
    # th_m contiene las posiciones articulares de toda la trayectoria
    self.joint_state_msg.position = [
      float(self.robot.th_m[0, self.current_pos]),
      float(self.robot.th_m[1, self.current_pos]),
      float(self.robot.th_m[2, self.current_pos])]

    # Se publica el mensaje en el topico /joint_states_goals
    self.js_pub.publish(self.joint_state_msg)

    # Pasamos a la siguiente muestra
    self.current_pos += 1

    # Al llegar a la condicion de termino se elimina el timer
    # y el robot queda disponible para recibir otra trayectoria
    if self.current_pos == (self.robot.muestras - 1):
      self.is_moving = False
      self.timer_pub.destroy()
  

  # Cada vez que recibimos un mensaje de /joint_states
  # actualizamos la variable que contiene los angulos actuales del robot
  def js_callback(self, msg:JointState):
    self.js_current = msg


# Programa principal
def main():
  try:

    # Inicializamos la comunicacion con ROS2
    rclpy.init()

    # Creamos una instancia del nodo
    publicador = PublicadorTrayectoria()

    # Mantiene el nodo ejecutandose para recibir y publicar mensajes
    rclpy.spin(publicador)

    # Finaliza la comunicacion con ROS2
    rclpy.shutdown()

  # Permite detener el programa mediante Ctrl+C
  except KeyboardInterrupt as e:
    print(e)


if __name__ == "__main__":
  main()
  
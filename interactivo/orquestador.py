#!/usr/bin/env python3
"""Recogida/colocación exclusiva de Gazebo. No tiene backend de hardware."""
import sys,json,time,threading,uuid,csv,math
from pathlib import Path
import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.action import ActionClient
from std_msgs.msg import String
from sensor_msgs.msg import JointState
from trajectory_msgs.msg import JointTrajectoryPoint
from control_msgs.action import FollowJointTrajectory
from builtin_interfaces.msg import Duration
from gazebo_msgs.srv import SpawnEntity,GetEntityState,DeleteEntity
from geometry_msgs.msg import Pose
from cinematica import ARM_NAMES,GRIP_NAMES,MULT,Cinematica
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'ros2'))
from comun import validar_pieza

class Orquestador(Node):
 def __init__(self):
  super().__init__('orquestador_cartones');self.busy=False;self.stop=threading.Event();self.q={};self.current={};self.decision=None;self.ack='';self.goal=None;self.attached=False
  self.count={'A':0,'B':0};self.cache=json.loads((ROOT/'config/poses_pick_place.json').read_text());self.kin=Cinematica()
  self.pub=self.create_publisher(String,'/practica_ia/operacion',20);self.piece=self.create_publisher(String,'/practica_ia/pieza',10);self.grasp=self.create_publisher(String,'/practica_ia/grasp_cmd',10)
  self.create_subscription(String,'/practica_ia/solicitud',self.recibir,10);self.create_subscription(String,'/practica_ia/decision',self.decidir,10)
  self.create_subscription(String,'/practica_ia/grasp_state',lambda m:setattr(self,'ack',m.data),10)
  self.create_subscription(JointState,'/joint_states',self.joints,10)
  self.create_subscription(String,'/practica_ia/detener',lambda m:self.detener(),10)
  self.arm=ActionClient(self,FollowJointTrajectory,'/arm_controller/follow_joint_trajectory');self.gripper=ActionClient(self,FollowJointTrajectory,'/gripper_trajectory_controller/follow_joint_trajectory')
  self.spawn=self.create_client(SpawnEntity,'/spawn_entity');self.get=None
  self.evidence=ROOT/'evidencias/pick_place';self.evidence.mkdir(parents=True,exist_ok=True)
  self.emit('listo','Introduce ancho y largo y pulsa Enter.')
 def joints(self,msg):self.q.update(zip(msg.name,msg.position))
 def decidir(self,msg):
  try:
   d=json.loads(msg.data)
   if d.get('id')==self.current.get('id') and d.get('clase') in ['A','B']:self.decision=d
  except (ValueError,TypeError):pass
 def emit(self,phase,detail,**extra):
  obj={'id':self.current.get('id',''),'fase':phase,'detalle':detail,'backend':'gazebo_pick_place','timestamp':time.time(),**extra}
  if self.decision:obj['clase']=self.decision['clase']
  self.pub.publish(String(data=json.dumps(obj,ensure_ascii=False)))
  print(json.dumps(obj,ensure_ascii=False),flush=True)
  with (self.evidence/'eventos.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(obj,ensure_ascii=False)+'\n')
 def recibir(self,msg):
  try:
   req=validar_pieza(json.loads(msg.data))
   if self.busy:
    self.pub.publish(String(data=json.dumps({'id':req['id'],'fase':'rechazado','detalle':'Espera a que termine la pieza actual.'})));return
   self.busy=True;self.current=req;self.decision=None;self.stop.clear();self.attached=False
   threading.Thread(target=self.ejecutar,daemon=True).start()
  except Exception as exc:self.pub.publish(String(data=json.dumps({'fase':'rechazado','detalle':str(exc)})))
 def detener(self):
  self.stop.set()
  if self.goal:self.goal.cancel_goal_async()
 def wait(self,future,timeout=15,check_stop=True):
  end=time.monotonic()+timeout
  while not future.done():
   if check_stop and self.stop.is_set():raise RuntimeError('Operación detenida por el usuario.')
   if time.monotonic()>end:raise TimeoutError('Sin respuesta de un servicio/controlador de Gazebo.')
   time.sleep(.02)
  return future.result()
 def service(self,client,req):
  if not client.wait_for_service(timeout_sec=5):raise RuntimeError('Servicio de Gazebo no disponible: '+client.srv_name)
  return self.wait(client.call_async(req))
 def state(self,name):
  if self.get is None:
   names=[n for n,t in self.get_service_names_and_types() if n.endswith('/get_entity_state')]
   if not names:raise RuntimeError('No se encontró GetEntityState. Revisar plugin gazebo_ros_state.')
   self.get=self.create_client(GetEntityState,names[0])
  req=GetEntityState.Request();req.name=name;req.reference_frame='world';r=self.service(self.get,req)
  if not r.success:raise RuntimeError('No se pudo observar la caja: '+r.status_message)
  return r.state.pose
 def move(self,client,names,target,minimum=1.5):
  if self.stop.is_set():raise RuntimeError('Operación detenida.')
  if not client.wait_for_server(timeout_sec=5):raise RuntimeError('Controlador de trayectoria ausente.')
  initial=[self.q.get(n,0.) for n in names];seconds=max(minimum,max(abs(a-b) for a,b in zip(initial,target))/.85)
  goal=FollowJointTrajectory.Goal();goal.trajectory.joint_names=names
  pt=JointTrajectoryPoint();pt.positions=list(map(float,target));pt.velocities=[0.]*len(names);sec=int(seconds);pt.time_from_start=Duration(sec=sec,nanosec=int((seconds-sec)*1e9));goal.trajectory.points=[pt];goal.goal_time_tolerance.sec=5
  handle=self.wait(client.send_goal_async(goal));self.goal=handle
  if not handle.accepted:raise RuntimeError('El controlador rechazó la trayectoria.')
  result=self.wait(handle.get_result_async(),timeout=seconds*3+10);self.goal=None
  if result.result.error_code!=0:raise RuntimeError('Trayectoria fallida: '+result.result.error_string)
  deadline=time.monotonic()+2
  while True:
   error=max(abs(self.q.get(n,float('inf'))-float(v)) for n,v in zip(names,target))
   if error<=math.radians(2) or time.monotonic()>deadline:break
   time.sleep(.03)
  with (self.evidence/'trayectorias.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps({'id':self.current.get('id'),'joints':names,'objetivo_rad':list(map(float,target)),'observado_rad':[self.q.get(n) for n in names],'error_max_rad':error})+'\n')
  if error>math.radians(2):raise RuntimeError(f'La articulación no confirmó la pose objetivo ({math.degrees(error):.1f} grados de diferencia).')
 def arm_pose(self,name):self.move(self.arm,ARM_NAMES,self.cache[name])
 def grip(self,q):self.move(self.gripper,GRIP_NAMES,(MULT*q).tolist(),minimum=1.0)
 def union(self,operation,name,check_stop=True):
  self.ack='';self.grasp.publish(String(data=operation+'|'+name));end=time.monotonic()+5
  while not self.ack:
   if check_stop and self.stop.is_set():raise RuntimeError('Operación detenida.')
   if time.monotonic()>end:raise TimeoutError('El plugin de agarre no confirmó la operación.')
   time.sleep(.02)
  if self.ack.startswith('error|'):raise RuntimeError('Agarre: '+self.ack)
  expected={'attach':'attached|','detach':'detached|','prepare':'prepared|'}[operation]
  if not self.ack.startswith(expected+name+'|'):raise RuntimeError('Confirmación de agarre incorrecta.')
  self.attached=operation=='attach'
 def ejecutar(self):
  req=self.current.copy();name='carton_'+uuid.uuid4().hex[:10];clase='';final=None;lift=None
  try:
   self.emit('creando','Creando caja de cartón con las dimensiones introducidas.',ancho_mm=req['ancho_mm'],largo_mm=req['largo_mm'])
   w,l=req['ancho_mm']/1000,req['largo_mm']/1000
   sdf=f'''<sdf version="1.6"><model name="{name}"><link name="carton"><inertial><mass>0.015</mass><inertia><ixx>{.015*(l*l+.012**2)/12}</ixx><iyy>{.015*(w*w+.012**2)/12}</iyy><izz>{.015*(w*w+l*l)/12}</izz></inertia></inertial><collision name="c"><geometry><box><size>{w} {l} .012</size></box></geometry><surface><contact><collide_bitmask>1</collide_bitmask></contact></surface></collision><visual name="carton"><geometry><box><size>{w} {l} .012</size></box></geometry><material><ambient>.69 .43 .20 1</ambient><diffuse>.69 .43 .20 1</diffuse></material></visual></link></model></sdf>'''
   spawn=SpawnEntity.Request();spawn.name=name;spawn.xml=sdf;spawn.initial_pose.position.x=.18;spawn.initial_pose.position.z=.051;spawn.initial_pose.orientation.w=1.
   result=self.service(self.spawn,spawn)
   if not result.success:raise RuntimeError('No se creó la caja: '+result.status_message)
   self.union('prepare',name)
   self.emit('clasificando','Consultando el modelo de regresión logística.')
   deadline=time.monotonic()+10
   while not any(i.node_name=='clasificador_piezas' for i in self.get_subscriptions_info_by_topic('/practica_ia/pieza')):
    if time.monotonic()>deadline:raise RuntimeError('El clasificador no está activo.')
    time.sleep(.1)
   time.sleep(.5);req['timestamp']=time.time();self.piece.publish(String(data=json.dumps(req)))
   deadline=time.monotonic()+10
   while self.decision is None:
    if time.monotonic()>deadline:raise TimeoutError('El modelo no respondió.')
    if self.stop.is_set():raise RuntimeError('Operación detenida.')
    time.sleep(.02)
   clase=self.decision['clase'];self.emit('predicho','Destino elegido por el modelo: '+clase)
   if self.count[clase]>=7:raise RuntimeError('Bandeja llena. Reinicia la escena para vaciarla.')
   self.emit('abriendo','Abriendo la pinza.');self.grip(.15)
   self.emit('aproximando','Aproximando el gripper a la zona de entrada.');self.arm_pose('entrada:0.170')
   self.emit('descendiendo','Descendiendo hasta la caja.');self.arm_pose('entrada:0.051')
   close=-.45+(min(req['ancho_mm'],60)-10)*(.47/50)
   self.emit('cerrando','Cerrando el gripper.');self.grip(close)
   self.union('attach',name);self.emit('sujeta','Caja sujeta mediante unión ideal temporal.')
   self.arm_pose('entrada:0.170');p=self.state(name);lift=p.position.z
   if lift<.125:raise RuntimeError('La caja no se elevó con el gripper.')
   self.emit('elevada','Elevación de la caja confirmada.',altura_observada_m=lift)
   self.emit('trasladando','Trasladando la caja a la categoría '+clase);self.arm_pose(clase+':0.170')
   z=.073+.012*self.count[clase];self.arm_pose(f'{clase}:{z:.3f}')
   self.emit('soltando','Abriendo la pinza y liberando la caja.');self.grip(.15);self.union('detach',name)
   self.arm_pose(clase+':0.170');time.sleep(.7);p=self.state(name);final=[p.position.x,p.position.y,p.position.z]
   y=.15 if clase=='A' else -.15
   if abs(final[0]-.10)>.058 or abs(final[1]-y)>.058 or not .045<final[2]<.16:raise RuntimeError('La caja no quedó dentro de la bandeja esperada.')
   self.count[clase]+=1;self.emit('colocada','Caja observada dentro de la categoría '+clase,posicion_observada_m=final)
   self.emit('retornando','Regresando a la posición de espera.');self.arm_pose('entrada:0.170')
   self.emit('completado','Proceso terminado. Puedes introducir otra pieza.',posicion_observada_m=final,conteos=self.count.copy())
   self.record(req,name,clase,'completado',lift,final,'')
  except Exception as exc:
   if self.attached:
    try:self.union('detach',name,check_stop=False)
    except Exception:pass
   self.emit('error',str(exc));self.record(req,name,clase,'error',lift,final,str(exc))
  finally:self.busy=False
 def record(self,req,name,clase,estado,lift,final,error):
  row={'id':req['id'],'modelo_caja':name,'ancho_mm':req['ancho_mm'],'largo_mm':req['largo_mm'],'prediccion':clase,'estado':estado,'altura_elevada_m':lift,'posicion_final_m':json.dumps(final),'detalle':error,'backend':'gazebo_agarre_ideal'}
  path=self.evidence/'registro_operaciones.csv';new=not path.exists()
  with path.open('a',encoding='utf-8',newline='') as f:
   writer=csv.DictWriter(f,fieldnames=list(row))
   if new:writer.writeheader()
   writer.writerow(row)

def main():
 rclpy.init();node=Orquestador()
 try:rclpy.spin(node)
 except KeyboardInterrupt:node.detener()
 finally:node.destroy_node();rclpy.shutdown()
if __name__=='__main__':main()

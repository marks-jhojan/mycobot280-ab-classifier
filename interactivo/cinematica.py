"""Cinemática oficial del brazo y TCP aproximado entre los dedos del gripper."""
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
from scipy.spatial.transform import Rotation
from scipy.optimize import least_squares

ROOT=Path(__file__).resolve().parents[1]
URDF=ROOT/'simulacion/modelos_oficiales/mycobot_description/urdf/mycobot_280_jn/mycobot_280_jn_adaptive_gripper.urdf'
ARM_NAMES=['joint2_to_joint1','joint3_to_joint2','joint4_to_joint3','joint5_to_joint4','joint6_to_joint5','joint6output_to_joint6']
GRIP_NAMES=['gripper_controller','gripper_base_to_gripper_left2','gripper_left3_to_gripper_left1','gripper_base_to_gripper_right3','gripper_base_to_gripper_right2','gripper_right3_to_gripper_right1']
MULT=np.array([1,1,-1,-1,-1,1])
TCP=np.array([0.,.080,0.])
TARGET_R=Rotation.from_euler('x',-np.pi/2).as_matrix()

def transform(xyz=(0,0,0),rpy=(0,0,0)):
 t=np.eye(4);t[:3,:3]=Rotation.from_euler('xyz',rpy).as_matrix();t[:3,3]=xyz;return t

class Cinematica:
 def __init__(self):
  # Errata XML del archivo oficial fijado: lower="-2.932"1.
  root=ET.fromstring(URDF.read_text(encoding='utf-8').replace('"-2.932"1','"-2.9321"'));self.origins=[];self.bounds=[]
  for name in ARM_NAMES:
   j=root.find(f"joint[@name='{name}']");o=j.find('origin');lim=j.find('limit')
   self.origins.append(transform(list(map(float,o.get('xyz').split())),list(map(float,o.get('rpy').split()))))
   self.bounds.append([float(lim.get('lower'))+.02,float(lim.get('upper'))-.02])
  self.tool=transform([0,0,.034],[1.579,0,0])
 def fk(self,q):
  t=np.eye(4)
  for o,a in zip(self.origins,q):t=t@o@transform(rpy=[0,0,a])
  return t@self.tool@transform(TCP)
 def ik(self,xyz,seed=None):
  xyz=np.asarray(xyz);bounds=np.asarray(self.bounds).T
  def error(q):
   t=self.fk(q);return np.r_[t[:3,3]-xyz,.08*Rotation.from_matrix(TARGET_R.T@t[:3,:3]).as_rotvec()]
  candidates=[]
  seeds=[seed] if seed is not None else []
  seeds += [np.radians(q) for q in [[0,-60,60,0,90,0],[0,-40,80,0,60,0],[0,40,-80,0,-60,0],[40,-60,60,20,90,0],[-40,60,-60,0,-90,0]]]
  for q in seeds:
   sol=least_squares(error,np.clip(q,bounds[0]+.001,bounds[1]-.001),bounds=bounds,xtol=1e-10,ftol=1e-10,gtol=1e-10,max_nfev=250)
   t=self.fk(sol.x);pos=np.linalg.norm(t[:3,3]-xyz);ang=np.linalg.norm(Rotation.from_matrix(TARGET_R.T@t[:3,:3]).as_rotvec())
   if pos<.001 and ang<.025:
    if seed is not None:return sol.x
    candidates.append(sol.x)
  if not candidates:raise ValueError(f'Pose fuera del espacio alcanzable: {xyz.tolist()}')
  ref=np.zeros(6) if seed is None else seed
  return min(candidates,key=lambda q:np.linalg.norm(q-ref))

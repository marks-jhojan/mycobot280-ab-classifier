from pathlib import Path
import copy,xml.etree.ElementTree as E
BASE=Path(__file__).resolve().parent

def crear_urdf(controladores):
 desc=BASE/'modelos_oficiales/mycobot_description'
 f=desc/'urdf/mycobot_280_jn/mycobot_280_jn_adaptive_gripper.urdf'
 r=E.fromstring(f.read_text(encoding='utf-8').replace('"-2.932"1','"-2.9321"'))
 r.set('name','mycobot280_gripper_simulacion_ideal')
 flange=r.find("link[@name='joint6_flange']")
 # Representación visual del tramo de montaje de 34 mm indicado por el URDF.
 bridge=E.SubElement(flange,'visual',name='adaptador_visual_simulado');E.SubElement(bridge,'origin',xyz='0 0 .017')
 E.SubElement(E.SubElement(bridge,'geometry'),'cylinder',radius='.010',length='.034')
 for child in list(r):
  if child.tag.startswith('{'):r.remove(child)
 for mesh in r.findall('.//mesh'):
  rel=mesh.get('filename').removeprefix('package://mycobot_description/');p=desc/rel
  if not p.is_file():raise FileNotFoundError(p)
  mesh.set('filename',p.resolve().as_uri())
 for link in r.findall('link'):
  mass=.025 if link.get('name').startswith('gripper') else .15
  inert=E.SubElement(link,'inertial');E.SubElement(inert,'mass',value=str(mass))
  v=.00002 if mass<.1 else .00024
  E.SubElement(inert,'inertia',ixx=str(v),ixy='0',ixz='0',iyy=str(v),iyz='0',izz=str(v))
  if link.find('collision') is None:
   c=E.SubElement(link,'collision')
   for tag in ['origin','geometry']:
    n=link.find('visual/'+tag)
    if n is not None:c.append(copy.deepcopy(n))
  g=E.SubElement(r,'gazebo',reference=link.get('name'))
  E.SubElement(g,'selfCollide').text='false'
  # La caja y la pinza se sujetan mediante unión ideal, no por fricción.
  E.SubElement(g,'collide_bitmask').text='2'
 for joint in r.findall('joint'):
  m=joint.find('mimic')
  if m is not None:joint.remove(m)
  lim=joint.find('limit')
  if lim is not None:
   lim.set('velocity','1.2');lim.set('effort','10')
   E.SubElement(joint,'dynamics',damping='.2',friction='.02')
 E.SubElement(r,'link',name='world');j=E.SubElement(r,'joint',name='world_to_base',type='fixed')
 E.SubElement(j,'parent',link='world');E.SubElement(j,'child',link='joint1')
 # El plugin necesita el enlace real del gripper; conservarlo al convertir a SDF.
 fixed=E.SubElement(r,'gazebo',reference='joint6output_to_gripper_base')
 E.SubElement(fixed,'preserveFixedJoint').text='true'
 ctl=E.SubElement(r,'ros2_control',name='GazeboSystem',type='system');h=E.SubElement(ctl,'hardware')
 E.SubElement(h,'plugin').text='gazebo_ros2_control/GazeboSystem'
 for joint in r.findall("joint[@type='revolute']"):
  item=E.SubElement(ctl,'joint',name=joint.get('name'));E.SubElement(item,'command_interface',name='position')
  E.SubElement(item,'state_interface',name='position');E.SubElement(item,'state_interface',name='velocity')
 g=E.SubElement(r,'gazebo');plug=E.SubElement(g,'plugin',filename='libgazebo_ros2_control.so',name='gazebo_ros2_control')
 E.SubElement(plug,'parameters').text=str(Path(controladores).resolve())
 ideal=E.SubElement(g,'plugin',filename=str(BASE.parent/'plugin/build/libagarre_ideal.so'),name='agarre_ideal')
 E.SubElement(ideal,'ros')
 return E.tostring(r,encoding='unicode')

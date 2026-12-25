"""Cinemática y mallas oficiales; dinámica APROXIMADA, solo para simulación."""
from pathlib import Path
import copy
import math
import xml.etree.ElementTree as ET

BASE = Path(__file__).resolve().parent
DESCRIPCION = BASE / 'modelos_oficiales/mycobot_description'
FUENTE = DESCRIPCION / 'urdf/mycobot_280_jn/mycobot_280_jn.urdf'

def crear_urdf(controladores):
    r = ET.parse(FUENTE).getroot()
    r.set('name', 'mycobot280_jn_aproximacion_dinamica')
    for child in list(r):
        if child.tag.startswith('{http://www.ros.org/wiki/xacro}'):
            r.remove(child)
    for mesh in r.findall('.//mesh'):
        prefix = 'package://mycobot_description/'
        uri = mesh.get('filename')
        if not uri.startswith(prefix):
            raise ValueError(f'Malla inesperada: {uri}')
        path = DESCRIPCION / uri[len(prefix):]
        if not path.is_file():
            raise FileNotFoundError(path)
        mesh.set('filename', path.resolve().as_uri())
    for link in r.findall('link'):
        # El fabricante no proporciona inercias en este URDF. Estos valores
        # numéricos estables NO representan mediciones del robot físico.
        inertial = ET.SubElement(link, 'inertial')
        ET.SubElement(inertial, 'mass', value='0.15')
        ET.SubElement(inertial, 'inertia', ixx='0.00024', ixy='0', ixz='0',
                      iyy='0.00024', iyz='0', izz='0.00024')
        visual = link.find('visual')
        collision = ET.SubElement(link, 'collision')
        for tag in ['origin', 'geometry']:
            elem = visual.find(tag)
            if elem is not None:
                collision.append(copy.deepcopy(elem))
        g = ET.SubElement(r, 'gazebo', reference=link.get('name'))
        ET.SubElement(g, 'selfCollide').text = 'false'
    for joint in r.findall('joint'):
        # Límites de posición oficiales conservados. Velocidad/esfuerzo son
        # parámetros de la simulación, no capacidades certificadas del equipo.
        joint.find('limit').set('velocity', '0.6')
        joint.find('limit').set('effort', '10')
        ET.SubElement(joint, 'dynamics', damping='0.2', friction='0.02')
    ET.SubElement(r, 'link', name='world')
    anchor = ET.SubElement(r, 'joint', name='world_to_base', type='fixed')
    ET.SubElement(anchor, 'parent', link='world')
    ET.SubElement(anchor, 'child', link='joint1')
    control = ET.SubElement(r, 'ros2_control', name='GazeboSystem', type='system')
    hardware = ET.SubElement(control, 'hardware')
    ET.SubElement(hardware, 'plugin').text = 'gazebo_ros2_control/GazeboSystem'
    for j in r.findall('joint'):
        if j.get('type') != 'revolute':
            continue
        item = ET.SubElement(control, 'joint', name=j.get('name'))
        ET.SubElement(item, 'command_interface', name='position')
        state = ET.SubElement(item, 'state_interface', name='position')
        ET.SubElement(state, 'param', name='initial_value').text = '0.0'
        ET.SubElement(item, 'state_interface', name='velocity')
    g = ET.SubElement(r, 'gazebo')
    plugin = ET.SubElement(g, 'plugin', filename='libgazebo_ros2_control.so', name='gazebo_ros2_control')
    ET.SubElement(plugin, 'parameters').text = str(Path(controladores).resolve())
    return ET.tostring(r, encoding='unicode')

def posicion_extremo(angulos_deg):
    """FK de la cadena URDF: coordenadas del origen de joint6_flange."""
    def mul(a, b):
        return [[sum(a[i][k]*b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]
    t = [[float(i == j) for j in range(4)] for i in range(4)]
    for joint, deg in zip(ET.parse(FUENTE).getroot().findall('joint'), angulos_deg):
        o = joint.find('origin')
        x,y,z = map(float, o.get('xyz','0 0 0').split())
        roll,pitch,yaw = map(float, o.get('rpy','0 0 0').split())
        cr,sr,cp,sp,cy,sy = math.cos(roll),math.sin(roll),math.cos(pitch),math.sin(pitch),math.cos(yaw),math.sin(yaw)
        origin = [[cy*cp,cy*sp*sr-sy*cr,cy*sp*cr+sy*sr,x],
                  [sy*cp,sy*sp*sr+cy*cr,sy*sp*cr-cy*sr,y],[-sp,cp*sr,cp*cr,z],[0,0,0,1]]
        # Los seis ejes oficiales son z local.
        a = math.radians(deg);c,s=math.cos(a),math.sin(a)
        rot = [[c,-s,0,0],[s,c,0,0],[0,0,1,0],[0,0,0,1]]
        t = mul(mul(t,origin),rot)
    return [t[i][3] for i in range(3)]

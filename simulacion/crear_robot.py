"""URDF original de un brazo de aula de seis ejes, sin mallas externas.

La geometría, las masas y las inercias son didácticas. No es un modelo
dinámico validado ni una reproducción exacta del myCobot280.
"""
from pathlib import Path
import xml.etree.ElementTree as ET


def crear_urdf(controladores, moderno=False):
    r = ET.Element("robot", name="brazo_aula")
    for nombre, rgba in [("rojo", "0.75 0.08 0.12 1"), ("gris", "0.65 0.68 0.72 1")]:
        m = ET.SubElement(r, "material", name=nombre)
        ET.SubElement(m, "color", rgba=rgba)
    ET.SubElement(r, "link", name="world")

    def link(nombre, longitud, radio, color):
        l = ET.SubElement(r, "link", name=nombre)
        inert = ET.SubElement(l, "inertial")
        ET.SubElement(inert, "origin", xyz=f"0 0 {longitud / 2}")
        ET.SubElement(inert, "mass", value="0.15")
        ET.SubElement(inert, "inertia", ixx="0.0005", ixy="0", ixz="0",
                      iyy="0.0005", iyz="0", izz="0.0002")
        for tag in ["visual", "collision"]:
            v = ET.SubElement(l, tag)
            ET.SubElement(v, "origin", xyz=f"0 0 {longitud / 2}")
            geom = ET.SubElement(v, "geometry")
            ET.SubElement(geom, "cylinder", radius=str(radio), length=str(longitud))
            if tag == "visual":
                ET.SubElement(v, "material", name=color)
        g = ET.SubElement(r, "gazebo", reference=nombre)
        ET.SubElement(g, "material").text = "Gazebo/Red" if color == "rojo" else "Gazebo/Grey"
        ET.SubElement(g, "selfCollide").text = "false"

    link("base", 0.08, 0.05, "rojo")
    fijo = ET.SubElement(r, "joint", name="anclaje", type="fixed")
    ET.SubElement(fijo, "parent", link="world")
    ET.SubElement(fijo, "child", link="base")
    longitudes = [0.06, 0.11, 0.096, 0.06, 0.045, 0.035]
    axes = ["0 0 1", "0 1 0", "0 1 0", "0 0 1", "0 1 0", "0 0 1"]
    limites = [(-2.93, 2.93), (-2.35, 2.35), (-2.61, 2.61), (-2.53, 2.53), (-2.70, 2.79), (-3.14, 3.14)]
    for i, longitud in enumerate(longitudes, start=1):
        nombre = f"eslabon_{i}"
        link(nombre, longitud, 0.022 if i < 4 else 0.016, "gris" if i % 2 else "rojo")
        j = ET.SubElement(r, "joint", name=f"j{i}", type="revolute")
        ET.SubElement(j, "parent", link="base" if i == 1 else f"eslabon_{i-1}")
        ET.SubElement(j, "child", link=nombre)
        ET.SubElement(j, "origin", xyz=f"0 0 {0.08 if i == 1 else longitudes[i-2]}")
        ET.SubElement(j, "axis", xyz=axes[i-1])
        ET.SubElement(j, "limit", lower=str(limites[i-1][0]), upper=str(limites[i-1][1]),
                      effort="10", velocity="0.8")
        ET.SubElement(j, "dynamics", damping="0.2", friction="0.02")
    control = ET.SubElement(r, "ros2_control", name="GazeboSystem", type="system")
    hw = ET.SubElement(control, "hardware")
    ET.SubElement(hw, "plugin").text = "gz_ros2_control/GazeboSimSystem" if moderno else "gazebo_ros2_control/GazeboSystem"
    for i in range(1, 7):
        j = ET.SubElement(control, "joint", name=f"j{i}")
        ET.SubElement(j, "command_interface", name="position")
        s = ET.SubElement(j, "state_interface", name="position")
        ET.SubElement(s, "param", name="initial_value").text = "0.0"
        ET.SubElement(j, "state_interface", name="velocity")
    g = ET.SubElement(r, "gazebo")
    plugin = ET.SubElement(g, "plugin",
                           filename="gz_ros2_control-system" if moderno else "libgazebo_ros2_control.so",
                           name="gz_ros2_control::GazeboSimROS2ControlPlugin" if moderno else "gazebo_ros2_control")
    ET.SubElement(plugin, "parameters").text = str(Path(controladores).resolve())
    return ET.tostring(r, encoding="unicode")


if __name__ == "__main__":
    print(crear_urdf(Path(__file__).parent / "controladores.yaml"))

from pathlib import Path
import xml.etree.ElementTree as E
ROOT=Path(__file__).resolve().parents[1]

def construir():
 sdf=E.Element('sdf',version='1.6');w=E.SubElement(sdf,'world',name='clasificador_cartones')
 ph=E.SubElement(w,'physics',name='ode',type='ode');E.SubElement(ph,'max_step_size').text='.001';E.SubElement(ph,'real_time_update_rate').text='1000'
 gui=E.SubElement(w,'gui');cam=E.SubElement(gui,'camera',name='vista_clasificacion');E.SubElement(cam,'pose').text='.75 -.95 .78 0 .48 2.22'
 light=E.SubElement(w,'light',name='luz',type='directional');E.SubElement(light,'pose').text='0 0 3 0 0 0';E.SubElement(light,'diffuse').text='1 1 1 1';E.SubElement(light,'direction').text='-.3 .2 -1'
 plugin=E.SubElement(w,'plugin',name='gazebo_ros_state',filename='libgazebo_ros_state.so');E.SubElement(plugin,'update_rate').text='40'
 observer=E.SubElement(w,'model',name='camara_observador');E.SubElement(observer,'static').text='true';E.SubElement(observer,'pose').text='.50 -.58 .65 0 .55 2.18'
 link=E.SubElement(observer,'link',name='camara');sensor=E.SubElement(link,'sensor',name='vista',type='camera');E.SubElement(sensor,'always_on').text='true';E.SubElement(sensor,'update_rate').text='15'
 camera=E.SubElement(sensor,'camera');E.SubElement(camera,'horizontal_fov').text='1.0';image=E.SubElement(camera,'image');E.SubElement(image,'width').text='1024';E.SubElement(image,'height').text='768';E.SubElement(image,'format').text='R8G8B8'
 clip=E.SubElement(camera,'clip');E.SubElement(clip,'near').text='.01';E.SubElement(clip,'far').text='10'
 plugin=E.SubElement(sensor,'plugin',name='vista_ros',filename='libgazebo_ros_camera.so');ros=E.SubElement(plugin,'ros');E.SubElement(ros,'namespace').text='/vista';E.SubElement(plugin,'camera_name').text='observador';E.SubElement(plugin,'frame_name').text='camara_observador'
 def box(name,xyz,size,color):
  model=E.SubElement(w,'model',name=name);E.SubElement(model,'static').text='true';E.SubElement(model,'pose').text=' '.join(map(str,xyz))+' 0 0 0';link=E.SubElement(model,'link',name='base')
  for tag in ['visual','collision']:
   v=E.SubElement(link,tag,name=tag);g=E.SubElement(v,'geometry');E.SubElement(E.SubElement(g,'box'),'size').text=' '.join(map(str,size))
   if tag=='visual':mat=E.SubElement(v,'material');E.SubElement(mat,'ambient').text=color;E.SubElement(mat,'diffuse').text=color
  return model
 box('suelo',[0,0,-.015],[100,100,.03],'.13 .17 .22 1')
 for name,x,y,col in [('entrada',.18,0,'.65 .67 .69 1'),('categoria_A',.10,.15,'.08 .65 .34 1'),('categoria_B',.10,-.15,'.12 .36 .85 1')]:
  
  if name=='entrada':
   box('base_entrada',[x,y,.004],[.11,.11,.008],col);box(name,[x,y,.0225],[.008,.008,.045],col)
  else:box(name,[x,y,.0225],[.125,.125,.045],col)
  if name!='entrada':
   for i,(dx,dy,sx,sy) in enumerate([(.065,0,.008,.14),(-.065,0,.008,.14),(0,.065,.14,.008),(0,-.065,.14,.008)]):box(name+'_borde_'+str(i),[x+dx,y+dy,.055],[sx,sy,.02],col)
 E.ElementTree(sdf).write(ROOT/'simulacion/pick_place.world',encoding='utf-8',xml_declaration=True)

if __name__=='__main__':construir()

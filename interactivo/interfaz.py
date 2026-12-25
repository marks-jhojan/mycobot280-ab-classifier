#!/usr/bin/env python3
"""Interfaz de escritorio. Enter envía una sola operación; ROS 2 informa el resultado."""
import json,time,uuid,threading,queue,csv,argparse
from pathlib import Path
import tkinter as tk
from tkinter import ttk
import rclpy
from rclpy.node import Node
from std_msgs.msg import String
from sensor_msgs.msg import Image as RosImage
from rclpy.qos import qos_profile_sensor_data
from PIL import Image,ImageTk

class Interfaz:
 def __init__(self,demo=False,limite=10,grabar=False):
  self.demo=demo;self.demo_index=0;self.demo_results=[];self.capture=None;self.demo_rows=list(csv.DictReader((Path(__file__).resolve().parents[1]/'datos/pruebas_nuevas.csv').open()))[:limite] if demo else []
  self.root=tk.Tk();self.root.title('Clasifica y coloca · Grupo 1');self.root.geometry('1320x820+0+0');self.root.configure(bg='#101c2c');self.root.minsize(1100,760)
  self.panel=tk.Frame(self.root,bg='#101c2c',width=480);self.panel.pack(side='left',fill='y');self.panel.pack_propagate(False)
  right=tk.Frame(self.root,bg='#101c2c');right.pack(side='left',fill='both',expand=True,padx=16,pady=20)
  tk.Label(right,text='SIMULACIÓN EN DIRECTO · GAZEBO',bg='#101c2c',fg='#37d0ad',font=('DejaVu Sans',12,'bold')).pack(anchor='w',pady=8)
  self.preview=tk.Label(right,bg='#17283b',fg='white',text='Esperando la imagen de Gazebo…');self.preview.pack(fill='both',expand=True)
  tk.Label(right,text='Entrada gris · Categoría A verde · Categoría B azul',bg='#101c2c',fg='#b0c5d7',font=('DejaVu Sans',11)).pack(pady=12)
  self.latest=None;self.image_key=None
  self.events=queue.Queue();self.busy=False;self.active='';self.node=Node('interfaz_clasificacion')
  self.pub=self.node.create_publisher(String,'/practica_ia/solicitud',10);self.stop=self.node.create_publisher(String,'/practica_ia/detener',10)
  self.node.create_subscription(RosImage,'/vista/observador/image_raw',lambda m:setattr(self,'latest',m),qos_profile_sensor_data)
  self.node.create_subscription(String,'/practica_ia/operacion',lambda m:self.events.put(json.loads(m.data)),20)
  threading.Thread(target=rclpy.spin,args=(self.node,),daemon=True).start()
  style=ttk.Style();style.theme_use('clam');style.configure('Treeview',background='#17283b',foreground='white',fieldbackground='#17283b',rowheight=28);style.configure('Treeview.Heading',background='#20374e',foreground='white');style.map('Treeview',background=[('selected','#285a70')])
  def label(txt,size=12,color='#dce7f2',**kw):
   w=tk.Label(self.panel,text=txt,font=('DejaVu Sans',size),bg='#101c2c',fg=color,**kw);w.pack(anchor='w',padx=28,pady=4);return w
  label('GRUPO 1 · MYCOBOT280',10,'#37d0ad');label('Clasifica y coloca',24,'white');label('Escribe las medidas del cartón y pulsa Enter.',11)
  form=tk.Frame(self.panel,bg='#101c2c');form.pack(fill='x',padx=28,pady=12);self.vars=[];self.entries=[]
  for i,txt in enumerate(['Ancho (mm)','Largo (mm)']):
   tk.Label(form,text=txt,bg='#101c2c',fg='white',font=('DejaVu Sans',12)).grid(row=0,column=i,sticky='w',padx=(0,18));v=tk.StringVar(value='20' if i==0 else '45');self.vars.append(v)
   e=tk.Entry(form,textvariable=v,width=10,font=('DejaVu Sans',22),bg='#20374e',fg='white',insertbackground='white',disabledbackground='#20374e',disabledforeground='#dce7f2',relief='flat');e.grid(row=1,column=i,padx=(0,18),pady=8);self.entries.append(e);e.bind('<Return>',self.enviar)
  label('Rango: 10–60 mm · Grosor simulado: 12 mm',10,'#a8bdd0')
  self.button=tk.Button(self.panel,text='Clasificar y mover  ↵',command=self.enviar,bg='#32c9a5',fg='#08251f',font=('DejaVu Sans',14,'bold'),relief='flat',pady=12);self.button.pack(fill='x',padx=28,pady=12)
  self.phase=label('LISTO',12,'#37d0ad');self.detail=label('Esperando conexión con la simulación…',11,wraplength=440,justify='left')
  self.pred=label('Destino: —',24,'white')
  bins=tk.Frame(self.panel,bg='#101c2c');bins.pack(fill='x',padx=28,pady=8)
  self.a=tk.Label(bins,text='A · VERDE   0',bg='#124d3c',fg='#9df0bb',font=('DejaVu Sans',12),padx=15,pady=10);self.a.pack(side='left',expand=True,fill='x',padx=(0,8))
  self.b=tk.Label(bins,text='B · AZUL   0',bg='#173c68',fg='#a9d2ff',font=('DejaVu Sans',12),padx=15,pady=10);self.b.pack(side='left',expand=True,fill='x')
  self.table=ttk.Treeview(self.panel,columns=('medidas','pred','estado'),show='headings',height=4)
  for k,title,width in [('medidas','Medidas',150),('pred','Destino',90),('estado','Resultado',180)]:self.table.heading(k,text=title);self.table.column(k,width=width,anchor='center')
  self.table.pack(fill='both',expand=True,padx=28,pady=8)
  tk.Button(self.panel,text='Detener operación',command=lambda:self.stop.publish(String(data='detener')),bg='#632e3a',fg='white',relief='flat',pady=8).pack(fill='x',padx=28,pady=6)
  label('SIMULACIÓN · Sujeción ideal por unión temporal',9,'#91a7ba');self.root.protocol('WM_DELETE_WINDOW',self.cerrar);self.entries[0].focus_set();self.root.after(100,self.actualizar)
  if demo:self.root.after(4000,self.siguiente_demo)
  if grabar:self.root.after(2500,self.iniciar_captura)
 def enviar(self,event=None):
  if self.busy:return
  try:
   vals=[float(v.get().replace(',','.')) for v in self.vars]
   if not all(10<=v<=60 for v in vals):raise ValueError()
  except ValueError:self.phase.config(text='REVISA LAS MEDIDAS',fg='#ffbb91');self.detail.config(text='Introduce ancho y largo numéricos entre 10 y 60 mm.');return
  if not any(i.node_name=='orquestador_cartones' for i in self.node.get_subscriptions_info_by_topic('/practica_ia/solicitud')):
   self.detail.config(text='El simulador aún no está listo. Inicia la escena y el orquestador.');return
  self.active='UI_'+uuid.uuid4().hex[:10];self.busy=True;self.medidas=f'{vals[0]:g} × {vals[1]:g}';self.button.config(state='disabled');self.pred.config(text='Destino: …')
  req={'id':self.active,'timestamp':time.time(),'ancho_mm':vals[0],'largo_mm':vals[1]};self.pub.publish(String(data=json.dumps(req)));[e.config(state='disabled') for e in self.entries];self.phase.config(text='ENVIANDO');self.detail.config(text='Creando la caja en la simulación.')
 def actualizar(self):
  msg=self.latest
  if msg is not None and self.image_key!=msg.header.stamp:
   self.image_key=msg.header.stamp;fmt={'rgb8':'RGB','bgr8':'BGR'}.get(msg.encoding)
   if fmt:
    im=Image.frombytes('RGB',(msg.width,msg.height),bytes(msg.data),'raw',fmt,msg.step);im.thumbnail((max(200,self.preview.winfo_width()),max(150,self.preview.winfo_height())))
    self.photo=ImageTk.PhotoImage(im);self.preview.config(image=self.photo,text='')
  while not self.events.empty():
   e=self.events.get();phase=e.get('fase','');clase=e.get('clase','')
   if e.get('id') and e['id']!=self.active:continue
   self.phase.config(text=phase.upper(),fg='#ffb0a6' if phase in ['error','rechazado'] else '#37d0ad');self.detail.config(text=e.get('detalle',''))
   if clase:self.pred.config(text='Destino: '+clase)
   if phase in ['completado','error','rechazado']:
    self.table.insert('',0,values=(getattr(self,'medidas','—'),clase or '—',phase));self.busy=False;self.button.config(state='normal');[entry.config(state='normal') for entry in self.entries];self.entries[0].focus_set()
    if self.demo and e.get('id')==self.active:
     row={**self.demo_rows[self.demo_index], 'id_ros':self.active,'prediccion':clase,'resultado':phase};self.demo_results.append(row)
     if phase=='completado':self.demo_index+=1;self.root.after(1200,self.siguiente_demo)
     else:self.terminar_demo()
   if e.get('conteos'):
    self.a.config(text='A · VERDE   '+str(e['conteos']['A']));self.b.config(text='B · AZUL   '+str(e['conteos']['B']))
  self.root.after(100,self.actualizar)
 def iniciar_captura(self):
  try:
   from captura_ventana import Captura
   self.capture=Captura(self.root,Path(__file__).resolve().parents[1]/'evidencias/pick_place')
  except Exception as exc:print('CAPTURA_NO_DISPONIBLE',exc,flush=True)
 def siguiente_demo(self):
  if not self.demo:return
  if self.demo_index>=len(self.demo_rows):self.terminar_demo();return
  r=self.demo_rows[self.demo_index];self.vars[0].set(r['ancho_mm']);self.vars[1].set(r['largo_mm']);self.enviar()
  if not self.busy:self.root.after(1500,self.siguiente_demo)
 def terminar_demo(self):
  self.demo=False;out=Path(__file__).resolve().parents[1]/'evidencias/pick_place';out.mkdir(parents=True,exist_ok=True)
  (out/'demo_gui_final.json').write_text(json.dumps(self.demo_results,ensure_ascii=False,indent=2),encoding='utf-8')
  if self.demo_results:
   with (out/'pruebas_10_interfaz.csv').open('w',newline='',encoding='utf-8') as f:w=csv.DictWriter(f,fieldnames=list(self.demo_results[0]));w.writeheader();w.writerows(self.demo_results)
  if self.capture:self.root.after(3000,self.capture.close)
 def cerrar(self):
  if self.busy:self.stop.publish(String(data='detener'))
  
  if self.capture:self.capture.close()
  self.root.destroy();rclpy.shutdown()
 def run(self):self.root.mainloop()
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--demo',action='store_true');p.add_argument('--limite',type=int,default=10);p.add_argument('--grabar',action='store_true');a=p.parse_args();rclpy.init();Interfaz(a.demo,a.limite,a.grabar).run()

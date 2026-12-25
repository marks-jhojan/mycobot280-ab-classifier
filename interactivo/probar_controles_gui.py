"""Prueba de los controles reales Tk en una escena de simulación activa."""
import json,time
from pathlib import Path
import rclpy
from interfaz import Interfaz
from std_msgs.msg import String

rclpy.init();app=Interfaz();app.root.title('Validación de Enter y parada · Grupo 1');result={};deadline=time.monotonic()+55
out=Path(__file__).resolve().parents[1]/'evidencias/pick_place/verificacion_controles.json'
def terminar(error=None):
 if error:result['error']=str(error)
 result['correcto']=not error;out.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');app.cerrar()
def enter():
 app.entries[1].focus_force();app.entries[1].event_generate('<Return>',when='tail')
def invalida():
 try:
  app.vars[0].set('70');app.vars[1].set('25');enter();app.root.after(300,comprobar_invalida)
 except Exception as exc:terminar(exc)
def comprobar_invalida():
 try:
  assert not app.busy and app.phase.cget('text')=='REVISA LAS MEDIDAS','Enter no validó el rango'
  result['enter_rechaza_70x25']=True;app.vars[0].set('20');app.vars[1].set('45');enter();app.root.after(300,comprobar_envio)
 except Exception as exc:terminar(exc)
def comprobar_envio():
 try:
  assert app.busy,'Enter no inició la operación';result['enter_envia_pieza']=True;pid=app.active
  app.enviar();assert app.active==pid,'Se aceptó otro envío mientras estaba ocupado'
  result['envio_duplicado_bloqueado']=True;result['id_operacion_cancelada']=pid;esperar_movimiento()
 except Exception as exc:terminar(exc)
def esperar_movimiento():
 if time.monotonic()>deadline:terminar('No llegó la fase de aproximación');return
 if app.phase.cget('text')=='APROXIMANDO':app.stop.publish(String(data='detener'));app.root.after(100,esperar_parada)
 else:app.root.after(30,esperar_movimiento)
def esperar_parada():
 if time.monotonic()>deadline:terminar('No llegó confirmación de parada');return
 if not app.busy:
  try:
   assert app.phase.cget('text')=='ERROR' and 'detenid' in app.detail.cget('text').lower(),app.detail.cget('text')
   result['parada_confirmada_sin_completado']=True;terminar()
  except Exception as exc:terminar(exc)
 else:app.root.after(50,esperar_parada)
app.root.after(2500,invalida);app.run()

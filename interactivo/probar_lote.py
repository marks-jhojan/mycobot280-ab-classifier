#!/usr/bin/env python3
"""Usa el mismo topic de solicitudes que la GUI; no sustituye la predicción."""
import time,json,csv,argparse
from pathlib import Path
import rclpy
from rclpy.node import Node
from std_msgs.msg import String

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--limite',type=int,default=10);args=parser.parse_args()
 root=Path(__file__).resolve().parents[1];rclpy.init();n=Node('pruebas_interactivas');pub=n.create_publisher(String,'/practica_ia/solicitud',10);events=[]
 n.create_subscription(String,'/practica_ia/operacion',lambda m:events.append(json.loads(m.data)),20)
 end=time.monotonic()+15
 while not pub.get_subscription_count() and time.monotonic()<end:rclpy.spin_once(n,timeout_sec=.1)
 if not pub.get_subscription_count():raise RuntimeError('Orquestador no disponible')
 for _ in range(10):rclpy.spin_once(n,timeout_sec=.1)
 rows=list(csv.DictReader((root/'datos/pruebas_nuevas.csv').open()))[:args.limite];results=[]
 for r in rows:
  pid='PP_'+r['id_pieza']+'_'+str(int(time.time()));req={'id':pid,'timestamp':time.time(),'ancho_mm':float(r['ancho_mm']),'largo_mm':float(r['largo_mm'])};pub.publish(String(data=json.dumps(req)))
  deadline=time.monotonic()+130;terminal=None
  while time.monotonic()<deadline:
   rclpy.spin_once(n,timeout_sec=.1)
   matching=[e for e in events if e.get('id')==pid and e.get('fase') in ['completado','error','rechazado']]
   if matching:terminal=matching[-1];break
  if terminal is None:raise TimeoutError('No se recibió fin de operación; no se continúa para evitar solapar movimientos.')
  row={**r,'id_ros':pid,'prediccion':terminal.get('clase',''),'resultado':terminal['fase'],'detalle':terminal.get('detalle','')};results.append(row);print(json.dumps(row,ensure_ascii=False),flush=True)
  if terminal['fase']!='completado':break
  for _ in range(10):rclpy.spin_once(n,timeout_sec=.1)
 out=root/'evidencias/pick_place';out.mkdir(parents=True,exist_ok=True)
 with (out/'pruebas_10.csv').open('w',newline='',encoding='utf-8') as f:w=csv.DictWriter(f,fieldnames=list(results[0]));w.writeheader();w.writerows(results)
 n.destroy_node();rclpy.shutdown()
 if len(results)!=len(rows) or any(x['resultado']!='completado' for x in results):raise SystemExit(1)
if __name__=='__main__':main()

#!/usr/bin/env python3
"""Graba imágenes reales del sensor de Gazebo; no captura ventanas ni terminales."""
import threading,time,json,subprocess,argparse
from pathlib import Path
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image as RosImage
from PIL import Image
import imageio_ffmpeg

def main():
 p=argparse.ArgumentParser();p.add_argument('--duracion',type=float,default=600);args=p.parse_args();root=Path(__file__).resolve().parents[1];out=root/'evidencias/pick_place';out.mkdir(parents=True,exist_ok=True)
 rclpy.init();node=Node('grabacion_limpia_gazebo');last=[None]
 node.create_subscription(RosImage,'/vista/observador/image_raw',lambda m:last.__setitem__(0,m),qos_profile_sensor_data)
 thread=threading.Thread(target=rclpy.spin,args=(node,),daemon=True);thread.start()
 end=time.monotonic()+30
 while last[0] is None and time.monotonic()<end:time.sleep(.1)
 if last[0] is None:raise RuntimeError('La cámara de Gazebo no publica imágenes.')
 first=last[0];w,h=first.width,first.height;fps=15
 stop=out/'detener_grabacion';stop.unlink(missing_ok=True)
 proc=subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(),'-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r',str(fps),'-i','-','-an','-c:v','libx264','-preset','ultrafast','-crf','23','-pix_fmt','yuv420p','-movflags','+faststart',str(out/'captura_limpia.mp4')],stdin=subprocess.PIPE,stderr=(out/'ffmpeg.log').open('w'))
 start=time.time();(out/'inicio_grabacion.json').write_text(json.dumps({'inicio_unix':start,'fps':fps,'fuente':'sensor real de Gazebo /vista/observador/image_raw'}),encoding='utf-8')
 count=0;next_frame=time.monotonic()
 try:
  while time.time()-start<args.duracion and not stop.exists():
   msg=last[0];fmt={'rgb8':'RGB','bgr8':'BGR','rgba8':'RGBA','bgra8':'BGRA'}.get(msg.encoding)
   if fmt is None:raise RuntimeError('Formato de cámara no soportado: '+msg.encoding)
   im=Image.frombytes('RGBA' if len(fmt)==4 else 'RGB',(w,h),bytes(msg.data),'raw',fmt,msg.step).convert('RGB')
   if count==0:im.save(out/'vista_camara.png')
   proc.stdin.write(im.tobytes());count+=1;next_frame+=1/fps;time.sleep(max(0,next_frame-time.monotonic()))
 finally:
  proc.stdin.close();rc=proc.wait(timeout=30)
  (out/'fin_grabacion.json').write_text(json.dumps({'fin_unix':time.time(),'frames':count,'codigo_ffmpeg':rc}),encoding='utf-8')
  rclpy.shutdown()
 print('VIDEO',count,'fotogramas',flush=True)
if __name__=='__main__':main()

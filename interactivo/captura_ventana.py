"""Captura únicamente la ventana Tk propia mediante su identificador X11."""
import ctypes as C
import subprocess,time,json
from pathlib import Path
from PIL import Image
import imageio_ffmpeg

class XImage(C.Structure):
 _fields_=[('width',C.c_int),('height',C.c_int),('xoffset',C.c_int),('format',C.c_int),('data',C.c_void_p),('byte_order',C.c_int),('bitmap_unit',C.c_int),('bitmap_bit_order',C.c_int),('bitmap_pad',C.c_int),('depth',C.c_int),('bytes_per_line',C.c_int),('bits_per_pixel',C.c_int),('red_mask',C.c_ulong),('green_mask',C.c_ulong),('blue_mask',C.c_ulong),('obdata',C.c_void_p)]

class Captura:
 def __init__(self,root,out):
  self.root=root;self.out=Path(out);self.x=C.CDLL('libX11.so.6');self.x.XOpenDisplay.restype=C.c_void_p;self.d=self.x.XOpenDisplay(None)
  if not self.d:raise RuntimeError('La ventana no dispone de conexión X11')
  self.handler=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_void_p)(lambda display,event:0)
  self.x.XSetErrorHandler.argtypes=[C.c_void_p];self.x.XSetErrorHandler(C.cast(self.handler,C.c_void_p))
  self.x.XGetImage.argtypes=[C.c_void_p,C.c_ulong,C.c_int,C.c_int,C.c_uint,C.c_uint,C.c_ulong,C.c_int];self.x.XGetImage.restype=C.POINTER(XImage)
  self.x.XDestroyImage.argtypes=[C.POINTER(XImage)];self.proc=None;self.count=0;self.active=True;self.start=time.time();self.next=time.monotonic();self.tick()
 def tick(self):
  if not self.active:return
  try:
   w,h=self.root.winfo_width(),self.root.winfo_height();img=self.x.XGetImage(self.d,self.root.winfo_id(),0,0,w,h,C.c_ulong(-1).value,2)
   if not img:raise RuntimeError('No se pudo leer la ventana propia')
   v=img.contents
   if v.bits_per_pixel!=32 or v.red_mask!=0xff0000:raise RuntimeError('Formato de ventana X11 no soportado')
   data=C.string_at(v.data,v.bytes_per_line*h);im=Image.frombytes('RGB',(w,h),data,'raw','BGRX',v.bytes_per_line);self.x.XDestroyImage(img)
   if self.proc is None:
    self.out.mkdir(parents=True,exist_ok=True);im.save(self.out/'interfaz_completa.png')
    self.proc=subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(),'-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r','10','-i','-','-an','-c:v','libx264','-preset','ultrafast','-crf','22','-pix_fmt','yuv420p','-movflags','+faststart',str(self.out/'interfaz_demostracion.mp4')],stdin=subprocess.PIPE,stderr=(self.out/'captura_interfaz.log').open('w'))
   self.proc.stdin.write(im.tobytes());self.count+=1
   if self.count%40==0:im.save(self.out/'interfaz_ultima.png')
   self.next+=.1;self.root.after(max(1,int((self.next-time.monotonic())*1000)),self.tick)
  except Exception as exc:
   (self.out/'error_captura.txt').write_text(str(exc),encoding='utf-8');self.close()
 def close(self):
  if not self.active:return
  self.active=False
  if self.proc:self.proc.stdin.close();self.proc.wait(timeout=30)
  (self.out/'metadatos_interfaz.json').write_text(json.dumps({'inicio_unix':self.start,'fin_unix':time.time(),'frames':self.count,'captura':'ventana propia Tk/X11; demostración automatizada si se usó --demo'}),encoding='utf-8')

"""Generate the application's original green horizon/download icon with Qt."""
from pathlib import Path
import struct,sys
from PySide6.QtCore import Qt,QRectF,QBuffer,QIODevice
from PySide6.QtGui import QGuiApplication,QImage,QPainter,QColor,QPen,QPainterPath

root=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(root))
from app.visuals import paint_logo

def generate():
 app=QGuiApplication.instance() or QGuiApplication([])
 images=[]
 for size in (16,24,32,48,64,128,256):
  image=QImage(size,size,QImage.Format.Format_ARGB32); image.fill(Qt.GlobalColor.transparent)
  p=QPainter(image); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.scale(size/256,size/256)
  p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor('#101821')); p.drawRoundedRect(QRectF(0,0,256,256),48,48)
  paint_logo(p,QRectF(14,14,228,228)); p.end()
  buffer=QBuffer(); buffer.open(QIODevice.OpenModeFlag.WriteOnly); image.save(buffer,'PNG'); images.append((size,bytes(buffer.data())))
 output=root/'assets'; output.mkdir(exist_ok=True)
 header=struct.pack('<HHH',0,1,len(images)); offset=6+16*len(images); entries=[]
 for size,png in images:
  entries.append(struct.pack('<BBBBHHII',size%256,size%256,0,0,1,32,len(png),offset)); offset+=len(png)
 (output/'horizonte.ico').write_bytes(header+b''.join(entries)+b''.join(png for _,png in images))
 image.save(str(output/'horizonte.png'))
 print(output/'horizonte.ico')

if __name__=='__main__': generate()

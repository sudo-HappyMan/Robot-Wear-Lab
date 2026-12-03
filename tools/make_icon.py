from pathlib import Path
from PIL import Image, ImageDraw

out=Path(__file__).resolve().parents[1]/'assets'/'robot_wear.ico'
out.parent.mkdir(parents=True,exist_ok=True)
im=Image.new('RGBA',(1024,1024),(0,0,0,0));d=ImageDraw.Draw(im)
d.rounded_rectangle((28,28,996,996),radius=190,fill='#101925')
d.line([(140,640),(300,640),(390,400),(480,765),(585,430),(685,575),(880,575)],fill='#63CBD4',width=58,joint='curve')
d.ellipse((680,455,890,665),outline='#F3C64E',width=38)
d.line([(775,495),(775,570)],fill='#F3C64E',width=35)
d.ellipse((756,595,793,632),fill='#F3C64E')
im.resize((256,256),Image.Resampling.LANCZOS).save(out,format='ICO',sizes=[(16,16),(24,24),(32,32),(48,48),(64,64),(128,128),(256,256)])
print(out)

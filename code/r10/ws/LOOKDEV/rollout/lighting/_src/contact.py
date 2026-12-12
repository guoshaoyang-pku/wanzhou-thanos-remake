from PIL import Image, ImageDraw
fr=list(range(0,332,14)); W,Hh=384,216; cols=6
im=Image.new('RGB',(W*cols,Hh*((len(fr)+cols-1)//cols)))
for i,f in enumerate(fr):
  a=Image.open(f'_src/s_{f:04d}.png').resize((W,Hh)); ImageDraw.Draw(a).text((4,4),str(f),fill=(255,255,0)); im.paste(a,((i%cols)*W,(i//cols)*Hh))
im.save('_src/contact.jpg',quality=85); print('saved')

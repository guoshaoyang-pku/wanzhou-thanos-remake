import sys
from PIL import Image
fs=[int(x) for x in sys.argv[2].split(',')];n=len(fs);cols=min(n,4);rows=(n+cols-1)//cols
W=Image.new('RGB',(480*cols,270*rows*2))
for i,f in enumerate(fs):
    W.paste(Image.open(f'tmp/test_{f}.png'),((i%cols)*480,(i//cols)*270))
    W.paste(Image.open(f'tmp/test_{f}_b.png'),((i%cols)*480,270*rows+(i//cols)*270))
W.save(sys.argv[1])

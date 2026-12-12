"""Build streaming IO around the verified project NGX Vulkan evaluation."""
import hashlib
from pathlib import Path
import subprocess
base=Path('/data/r10render/look4/dlss-experiment')
local=Path(__file__).resolve().parent
src=(local/'ngx_sr.cpp').read_bytes()
assert hashlib.sha256(src).hexdigest()=='971ef6d2073c0798678e7634c8978eae33ff2a0ab6212762fe0817cfbe4eb6a6'
s=src.decode().replace('#include <algorithm>','#include <algorithm>\n#include <cmath>\n#include <cstdio>')
s=s.replace('#include <cstdio>','#include <cstdio>\n#include <unistd.h>\nFILE *video_output=nullptr;')
s=s.replace('    Gpu g;', '''    video_output=fdopen(dup(STDOUT_FILENO),"wb");
    if (!video_output || dup2(STDERR_FILENO,STDOUT_FILENO)<0)
        throw std::runtime_error("unable to isolate NGX diagnostic output");
    Gpu g;''')
s=s.replace('        barrier(VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL);','        upload_staged();\n    }\n    void upload_staged() {\n        barrier(VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL);',1)
begin=s.index('    std::ifstream manifest(')
end=s.index('    if (!count)',begin)
evalpart=s[s.index('        result.barrier(VK_IMAGE_LAYOUT_GENERAL);',begin):s.index('        result.save(',begin)]
evalpart=evalpart.replace('eval.InJitterOffsetX = jx;', 'eval.InJitterOffsetX = 0;').replace('eval.InJitterOffsetY = jy;', 'eval.InJitterOffsetY = 0;').replace('1000.f / 30','1000.f / 60')
new=(local/'stream_io.inc').read_text().replace('        // NGX_EVALUATE_AND_READ_BACK',evalpart)
s=s[:begin]+new+s[end:]
out=local/'stream.cpp'
out.write_text(s)
subprocess.run(['g++','-std=c++17','-O3','-march=native','-fopenmp','-I'+str(base/'sdk/include'),'-I'+str(base/'sdk/Vulkan-Headers-1.3.239/include'),str(out),str(base/'sdk/lib/libnvsdk_ngx.a'),'-L'+str(base/'sdk/lib'),'-l:libvulkan.so.1','-ldl','-lpthread','-o',str(local/'stream')],check=True)

"""Recompute the local report from signed motion tables. No Blender or network required."""
from pathlib import Path
import hashlib,json,math,statistics
B=Path(__file__).resolve().parent
qa=B.parents[2]/'review/qa/look10_physics'
e=qa/'evidence'
def read(name):return json.loads((e/(name+'.json')).read_text())
def sha(f):
    h=hashlib.sha256()
    with f.open('rb') as fd:
        for block in iter(lambda:fd.read(1048576),b''):h.update(block)
    return h.hexdigest()
for line in (e/'hashes.sha256').read_text().splitlines():
    val,p=line.split('  ',1)
    assert sha(e/p)==val,p
def data(n):return json.loads((qa/(n+'.json')).read_text())
deliver=data('delivery');changed=data('changes');renders=data('render')
for filename,props in deliver['videos'].items():
    file=(qa.parents[1] if 'L10' in filename else qa)/filename
    assert sha(file)==props['sha256'],file
for slug,r in renders.items():
    for n,h in r['code'].items(): assert sha(e/r['run']/n)==h
assert len(changed)==deliver['patched_ticks']==read('verification')['compared']
assert all(0<=int(k)<6764 and int(k) not in (4082,4083) for k in changed)
ranges=read('shots')
assert sum(r['stop_before']-r['start'] for r in ranges)==6764
def ticks(r):return [k for k in range(r['start'],r['stop_before']) if str(k) in changed]
nshots=sum(bool(ticks(r)) for r in ranges)
def tc(k):return f'{k//3600}:{(k%3600)/60:05.2f}'
def peak(name,lo,hi):return max(r[1] for r in read(name) if lo<=r[0]<=hi)
def step(name):
    d=read(name)
    return max(math.dist(a['center'],b['center']) for a,b in zip(d,d[1:]))
def speed(name,start,axis):
    d={r['k']:r['center'] for r in read(name)}
    return sum((b-a)*w for a,b,w in zip(d[start],d[start+4],axis))*15/math.hypot(*axis)
imp=read('impulse');ratio=imp['effective_mass_ratio'];y=imp['values']
p=ratio*y[0][1]+y[0][2]
res=max(abs((ratio*(b[5]-a[5])+b[6]-a[6])*60-p)/abs(p) for a,b in zip(y,y[1:]))
orig=read('lock.original');patch=read('lock.contact')
assert len(orig)==len(patch)==117
assert res<.0001 and max(x[1] for x in patch)<.007
def plane(n,a,b):return sum(any(r[6:11]) for r in read(n) if a<=r[0]<=b)
assert not sum(plane('shield.c2',a,b) for a,b in [(2240,2270),(2524,2543)])
assert not plane('balance.final',4789,4804)
s=f"""# 挽昼 · Look10 动作校正验片

[全片 720p60](../../R10-physics-L10-720p60.mp4)　[左原版、右修正版，半速无声](R10-physics-compare-half-speed.mp4)　[原版 4K60](../../R10-full-look10-4K60-HEVC.mp4)

审看范围是原生 Look10，全长 114.733 秒。从基础场景提取了 6,764 个时刻的骨架及道具轨迹，按剪辑表拆成 {len(ranges)} 段，另有 120 帧白尾。识别出的异常先核对镜头、可见性和半帧插值。分镜表包含两帧黑场，场外角色移位和镜头切换不直接认定为物理错误。基础轨迹扫描未叠加所有后期补丁。

## 看哪里

| 成片时间 | 观察重点 | 核查结果 |
|---|---|---|
| 0:12.10–0:13.47 | 跑步时肩背随步幅扭转，头和手肘稍后跟进 | 保留原腿部关键帧 |
| 0:20.23–0:22.17 | 第一次角力，双方受压后回弹 | 117 个时刻的接触标记最大偏差从 {max(x[1] for x in orig)*100:.1f} 厘米降到 {max(x[1] for x in patch)*1000:.1f} 毫米，中位数 {statistics.median(x[1] for x in patch)*1000:.1f} 毫米 |
| 0:34–0:36 | 小挽昼持盾，头和空手随碰撞轻微回摆 | 保留盾的接触锚点 |
| 0:37.33–0:37.83 | 修正双臂和手腕间歇翻转 | 随手道具相邻帧最大转角 {peak('shield.base3',2240,2270):.1f}° → {peak('shield.c2',2240,2270):.1f}° |
| 0:42.07–0:42.38 | 修正单帧折返和下陷 | 最大转角 {peak('shield.base3',2524,2543):.1f}° → {peak('shield.c2',2524,2543):.1f}° |
| 0:46–0:50 | 高速交错与停步 | 只重算选出的中间姿势，保留脚步、剪辑和原有光效。光效接触不能据此认定有实体碰撞 |
| 1:12.57–1:14.33 | 起跳、最后一段下落和落地 | 用抛物线替换滞空平台，保留慢动作时长。1.17 米拱高对应约 0.98 秒物理时间，在画面播放 1.6 秒 |
| 1:19.80–1:20.10 | 盾冲释放，反作用与换镜 | 灭霸出镜水平速度 {speed('skid.base',4800,(1,.85,0)):.2f} → {speed('skid.v7',4800,(1,.85,0)):.2f} 米/秒，下一镜入镜 {speed('tumble.a',4806,(1,0,0)):.2f} 米/秒 |
| 1:20.10–1:21.50 | 旋转途中穿地和消失 | 估算重心最大帧间位移 {step('tumble.base'):.2f} → {step('tumble.a'):.2f} 米 |

## 动量来源与边界

跑步时脚掌与地面交换冲量。抵住时双方同时受接触力和地面支撑。空中段把重力、已有的发光蓄力和接触释放分开处理。冲量只约束速度变化，释放需要的额外动能归于画面已有的蓄能效果。后续翻滚会与地面交换冲量，质心受重力和支撑力影响。

盾冲释放的第 4788–4804 帧使用一维双体冲量模型。灭霸与小挽昼连同装备的有效质量比暂取 {ratio}∶1。先用骨架各段的加权位置估计重心和速度。沿场景水平推进轴，给双方施加等大反向冲量，前三个间隔分别占 56%、31% 和 13%。由下一个镜头开头四个间隔的平均速度反推目标。灭霸沿此轴 {y[0][1]:.2f} → {y[-1][1]:.2f} 米/秒，小挽昼 {y[0][2]:.2f} → {y[-1][2]:.2f} 米/秒。把写回骨架后的投影位置逐帧差分，相对初始总动量的最大偏差约 {res*100:.4f}%。这是对设定质量和单轴约束的回读检查。真实质量、三维角动量、肌肉驱动、足底摩擦和蓄能量没有实测。竖直起跳和翻身仍使用动画曲线。

全片有 {nshots} 段共 {len(changed)} 个展示时刻被替换，含切镜前保护帧。其余使用原版缩小画面。1:26.83 后保留 Look10 的表演，包括空中角力与倒地。未合入并行制作中的 Look11。盾与身体等五组表面在 37 秒和 42 秒所列的 51 个时刻检测到交叉的时刻数由 {plane('shield.base3',2240,2270)+plane('shield.base3',2524,2543)} 降为 0。范围不含手指、布料和全部自碰撞。

## 半速分屏定位

| 分屏开始位置 | 成片覆盖区间 |
|---|---|
"""
cursor=0
for a,b in deliver['comparison_ranges']:
    s+=f"| {tc(cursor*2)} | {tc(a)}–{tc(b)} |\n";cursor+=b-a
s+="""
## 全片清单

展示帧从 0 起算。区间含首尾，保留表示沿用母版。原始异常标记含镜外姿势，只供复查。

| 时间 | 场景 | 展示帧 | 替换时刻 |
|---|---|---|---|
"""
for r in ranges:
    s+=f"| {tc(r['start'])} | {r['tag']} | {r['start']}–{r['stop_before']-1} | {len(ticks(r)) or '保留'} |\n"
s+="""
| 1:52.73 | 白尾 | 6764–6883 | 保留 |

## 可复核记录

- [分镜与原始轨迹异常](evidence/shots.json)、[接触误差](evidence/lock.contact.json)、[冲量计算和回读](evidence/impulse.json)
- [替换帧映射](changes.json)、[渲染记录](render.json)、[文件与音频哈希](delivery.json)、[解码与亮度检查](evidence/verification.json)
- 5090dv24，Blender 4.5.17 EEVEE，1280×720，16 采样。渲染脚本按批次冻结在 evidence/r1 至 r7。源文件按场景哈希加载，保持原路径，只在内存中改姿势。
- 声音直接复制。原声数据哈希相同。全片解码 6,884 帧，分屏解码 919 帧。将每个替换时刻缩至 320×180，和对应输入图逐项核对亮度以检查接帧顺序。
- SEG2 的原场景含表达式截断的材质驱动警告。读稿镜头抽查可见，保留原光照设定。未调试材质驱动。
"""
s=s.replace('保留 |\n\n| 1:52.73','保留 |\n| 1:52.73')
(qa/'README.md').write_text(s)
print('verified',nshots,len(changed),round(res*100,6))

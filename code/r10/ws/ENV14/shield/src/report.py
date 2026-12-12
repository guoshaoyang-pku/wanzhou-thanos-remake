import json,hashlib,subprocess,math
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np
W=Path(__file__).resolve().parents[1]
keys=json.load(open(W/'logs/keys.json'))
def read(p):return np.asarray(Image.open(p).convert('RGB'),dtype=np.float32)
def y(a):return a@np.array([.2126,.7152,.0722],dtype=np.float32)
def stats(a):
 z=y(a);left=z[:180,:320];right=z[:180,-320:];bottom=z[360:];top=z[:180]
 return {'UL_med':float(np.median(left)),'UL_p90':float(np.percentile(left,90)),'UL_std':float(left.std()),'UL_white_pct':float((left>249).mean()*100),'UR_med':float(np.median(right)),'UR_std':float(right.std()),'top_med':float(np.median(top)),'bottom_med':float(np.median(bottom)),'bottom_std':float(bottom.std()),'grid3x3':[float(np.median(z[i*180:(i+1)*180,j*320:(j+1)*320])) for i in range(3) for j in range(3)]}
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  while b:=f.read(1<<20):h.update(b)
 return h.hexdigest()
m={}
for k in keys:
 f=k['frame'];shot=k['shot']
 ims=[Image.open(p).convert('RGB') for p in [W/'reference'/f'f{f:04}.png',W/'baseline'/f'f{f:04}.png',W/'render'/f'f{f:04}.png']]
 assert all(im.size==(960,540) for im in ims)
 m[shot]={'f':f,'pts':k['pts'],'images':{t:stats(np.asarray(im,dtype=np.float32)) for t,im in zip(('reference','shield_r3','env'),ims)}}
 for order,tag in [([0,2],'compare'),([0,1,2],'triplet')]:
  im=Image.new('RGB',(960*len(order),570),(14,14,14));dr=ImageDraw.Draw(im)
  for j,i in enumerate(order):
   im.paste(ims[i],(j*960,30));dr.text((j*960+10,8),['4K reference (local)','SHIELD R3 before','ENV14 shield'][i]+f' | {shot} f{f} PTS {k["pts"]:.6f}',fill='white')
  im.save(W/'compare'/f'{tag}_{shot}_f{f:04}.png',compress_level=3)
ab={}
for f in (1052,1135):
 p=W/'logs'/f'no_added_halo_f{f}.png'
 if not p.exists():continue
 a=read(W/'render'/f'f{f:04}.png');b=read(p);d=y(a)-y(b);sel=np.max(np.abs(a-b),2)>8
 ab[str(f)]={'changed_pixels':int(sel.sum()),'upper_left_changed_pixels':int(sel[:180,:320].sum()),'UL_p90_with':float(np.percentile(y(a)[:180,:320],90)),'UL_p90_without':float(np.percentile(y(b)[:180,:320],90)),'median_delta_Y_changed':float(np.median(d[sel])) if sel.any() else None}
paths=sorted((W/'render').glob('f*.png'))
assert [p.name for p in paths]==[f'f{i:04}.png' for i in range(990,1384)]
for p in paths:
 with Image.open(p) as im:assert im.size==(960,540)
probe=json.load(open(W/'logs/probe.json'))['streams'][0]
assert (probe['width'],probe['height'],probe['r_frame_rate'],int(probe['nb_read_frames']))==(960,540,'30/1',394)
freeze=json.load(open(W/'logs/reopen-freeze.json'));assert freeze['equal'],freeze
assert all(x.endswith(': OK') for x in (W/'logs/input-verify.txt').read_text().splitlines())
sky=json.load(open(W/'logs/sky-all-frames.json'))
assert len(sky)==394
cuts=[990,999,1013,1015,1089,1101,1116,1154,1166,1185,1222,1236,1262,1290,1336,1384]
for i,(a,b) in enumerate(zip(cuts,cuts[1:])):
 rows=sky[a-990:b-990];assert all(x['camera']==f'B{i:02}' for x in rows)
 assert all(x['slit']==rows[0]['slit'] and x['core_power']==rows[0]['core_power'] for x in rows)
assert all(abs(x['strength']-(.48 if 1015<=x['f']<1089 else .34 if 1116<=x['f']<1154 else .18))<1e-5 for x in sky)
# Actual sequence health: all encoded frames read in timestamp order. Report black/bright outliers, not a motion certification.
raw=subprocess.check_output(['ffmpeg','-v','error','-xerror','-i',str(W/'SHIELD_env.mp4'),'-vf','scale=160:90,format=gray','-fps_mode','passthrough','-f','rawvideo','-'])
a=np.frombuffer(raw,dtype=np.uint8).reshape(-1,90,160);assert len(a)==394
means=a.mean((1,2))
receipt={'frames':394,'source_range':[990,1383],'stream':probe,'first_sha':sha(paths[0]),'last_sha':sha(paths[-1]),'blend_sha':sha(W/'SHIELD_env.blend'),'mp4_sha':sha(W/'SHIELD_env.mp4'),'freeze':freeze,'all_input_sha_unchanged':True,'camera_shots':15,'new_env_shot_readback':True,'native_decoded_gray_mean_range':[float(means.min()),float(means.max())],'all_frame_gray_lt5':int((means<5).sum()),'reference_keys':keys}
(W/'logs/image-metrics.json').write_text(json.dumps({'shots':m,'halo_ablation':ab},indent=2))
(W/'logs/delivery-receipt.json').write_text(json.dumps(receipt,indent=2))
lines=['# ENV14 — SHIELD 风暴战场环境候选','','2026-12-09 · request r10-END-ENV14-20261209d · M5 本机。','', '## 交付','', 'SHIELD_env.blend；SHIELD_env.mp4（960×540、EEVEE 12 spp、30fps、394 个原生帧，f990–1383，13.133s）；render/f0990.png…f1383.png。compare/ 下 B00–B14 的 15 组原片/候选并排及原片/SHIELD R3/ENV14 三联对照。所有原片帧及资产保留本机，不进入任何候选渲染。','', '## 可重跑','', '脚本以 SHIELD-r3.blend 的复制件为输入，保留原 TITAN 绝对 Library Link 和 Library Override。R4 保持同一 15 镜标记和 f990–1383 范围时，复制新版进 input/ 后将命令中的输入换为 R4；云缝位置由实际新版相机在每镜锚点重新推导。未对未来 R4 实测。','', '```bash','cd ~/Desktop/workdir/Ideas/wanzhou-thanos-remake/r10/ws/ENV14/shield','B="$HOME/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender"','"$B" -b "$PWD/input/SHIELD-r3.blend" --disable-autoexec -t 3 --python-exit-code 1 --python "$PWD/src/apply_env.py" -- "$PWD/SHIELD_env.blend"','"$B" -b "$PWD/SHIELD_env.blend" --disable-autoexec -t 4 --python-exit-code 1 --python "$PWD/src/samples.py" -- "$PWD"','# 先审 6 个样帧，再全序列','bash src/render_all.sh','"$B" -b "$PWD/SHIELD_env.blend" --disable-autoexec -t 3 --python-exit-code 1 --python "$PWD/src/qa.py" -- "$PWD"','/tmp/fxvenv/bin/python -B src/report.py','```','', '## 环境实际变更','', '- 360° 世界空间风暴云穹顶，域扭曲、多频噪声与遮蔽云缝；逐镜只读相机射线给出世界方向，镜内方向固定。B03/B06 更强的真实天空辐射和原生光晕；原接触光、火花和 B06 原有 halo 不动。真实暖太阳与后侧面光世界位置固定。','- 旧地面/碎石几何保留，仅独立环境材质改为低反照率焦土、程序化 Voronoi 裂隙、多尺度灰尘/Bump；地面远暖近暗采用世界 Y 坐标。外围新增碎石，保护半径 6.5m 内地面接触几何；外部地面环带延展。','- 三层环形山体：近暗、中灰、远蓝灰；真实断墙、塔柱、残梁与开口废墟、体积空气透视和尘带、外围柔边体积火与黑烟。','- 原始摄影/动画保持；只隐藏白名单旧环境对象、保留原 FX，并新增 22 个环境对象。后期仅串接原生 Blender Fog Glow，无参考图像/视频输入。','', '## 逐镜实帧亮度读回','', "Y'=0.2126R+0.7152G+0.0722B；0–255。UL=左上1/3×1/3 P90，UR=右上1/3×1/3中位，底部=下1/3中位。这些为固定屏幕窗口，受角色遮挡影响，不是纯天空或纯地面语义分割。各项原片 / SHIELD R3 / ENV14。",'', '|镜头|4K f|PTS s|UL P90|UR Y|底部 Y|','|---|---:|---:|---|---|---|']
for k in keys:
 d=m[k['shot']]['images']
 def fmt(key):return '/'.join(f"{d[t][key]:.1f}" for t in ['reference','shield_r3','env'])
 lines.append(f"|{k['shot']}|{k['frame']}|{k['pts']:.6f}|{fmt('UL_p90')}|{fmt('UR_med')}|{fmt('bottom_med')}|")
b=m['B12']['images']
lines+=['','B12 俯视焦土：下部 Y 中位原片/旧版/候选='+ '/'.join(f"{b[t]['bottom_med']:.1f}" for t in ['reference','shield_r3','env'])+'；下部标准差='+ '/'.join(f"{b[t]['bottom_std']:.1f}" for t in ['reference','shield_r3','env'])+'。顶部中位='+ '/'.join(f"{b[t]['top_med']:.1f}" for t in ['reference','shield_r3','env'])+'。','', '## 光晕消融','', '从最终场景临时关闭新增核心辐射和新增合成光晕，不保存。原有 B06 halo、所有角色与接触特效保留。']
for f,r in ab.items():
 lines.append(f"- f{f}：左上变化像素 {r['upper_left_changed_pixels']}，UL P90 关/开 {r['UL_p90_without']:.1f}/{r['UL_p90_with']:.1f}；整图变化像素 {r['changed_pixels']}（RGB 任一通道差>8）。")
lines+=['','## 冻结与完整性','', f"全部394帧原 Action曲线、逐帧相机与标记、{freeze['input']['protected_objects']}个受保护对象结构、{freeze['input']['sampled_dynamic_objects']}个动态对象矩阵/骨骼、网格与{freeze['input']['material_count']}个受保护材质签名均独立重开匹配；TITAN 链接库路径和 SHA 同一。新增 ENV14 天空 Action 独立排除于原 Action 哈希。原文件与复制件 SHA 不变。天空节点逐帧读取确认15镜镜内云缝方向恒定、镜头切点准确，B03/B06 额外光晕强度符合设定。",'', f"编码实际解码394帧、160×90 灰度均值范围 {means.min():.1f}–{means.max():.1f}，全帧均值<5 的帧 {int((means<5).sum())}。未修改 SHIELD 原碰撞、骨架或握持，故 R3 已知内部穿模/占画差异仍可能存在，不声称重新验收几何。",'','## 风险与未过之处','', '- B03/B06 光晕已实渲，但亮云与原片形状及方向仍是程序化近似；部分镜头整体偏暗、蓝灰过冷，B06 亮区更集中，B14 左上仍比参考亮。B12 顶部远景仍偏暗。','- 废墟/塔为程序化几何，非原片精确建模；烟尘为体积近似；云缝使用镜头级艺术引导，不宣称太阳在所有镜头中是同一可见方向。','- 未把参考图像上传到聊天或云端；并排图保留本机。数值自检和样帧已完成，Lor 人工质检尚待。未合入主片。','- 首次长驱动表达式被 Blender 截断，已替换为独立环境 Action 的常量插值关键帧；最终所有15镜读回验证。','', '## SHA256','```text',f"{receipt['blend_sha']}  SHIELD_env.blend",f"{receipt['mp4_sha']}  SHIELD_env.mp4",f"{sha(W/'src/apply_env.py')}  src/apply_env.py",f"{sha(W/'src/helpers.py')}  src/helpers.py",'```']
(W/'REPORT.md').write_text('\n'.join(lines)+'\n')
print('DELIVERY_OK',json.dumps({k:v for k,v in receipt.items() if k not in ('freeze','reference_keys')}))
print('HALO_ABLATION',json.dumps(ab))
for k in keys:
 d=m[k['shot']]['images'];print(k['shot'],k['frame'],'UL_P90',*[round(d[t]['UL_p90'],1) for t in ['reference','shield_r3','env']],'UR',*[round(d[t]['UR_med'],1) for t in ['reference','shield_r3','env']],'bottom',*[round(d[t]['bottom_med'],1) for t in ['reference','shield_r3','env']])

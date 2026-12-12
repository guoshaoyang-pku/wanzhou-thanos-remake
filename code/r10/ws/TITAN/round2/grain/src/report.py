import json,hashlib,pathlib,subprocess,numpy as np
W=pathlib.Path(__file__).resolve().parents[1]
b=json.loads((W/'qa/backups.json').read_text());a=json.loads((W/'qa/applied.json').read_text());m=json.loads((W/'qa/metrics.json').read_text());renders=json.loads((W/'qa/final_renders.json').read_text())
assert set(a)=={'rig','A1','A4'} and all(v['reopen_pass'] for v in a.values())
def read(p):return np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',str(p),'-f','rawvideo','-pix_fmt','rgb24','-']),np.uint8).reshape(540,960,3).astype(float)
def hp(p):
 y=p@np.array([.2126,.7152,.0722]);h=y[1:-1,1:-1]-(y[:-2,1:-1]+y[2:,1:-1]+y[1:-1,:-2]+y[1:-1,2:])/4
 return {'mean':float(y.mean()),'std':float(h.std())}
r={}
for f in (60,61,62):
 row={}
 for k,(x,y,X,Y) in m['rois'].items():
  row[k]={v:hp(read(W/'renders'/f'A1_{f:03}_{v}.png')[y:Y,x:X]) for v in ('before','after')}
 r[str(f)]=row
(W/'qa/final_metrics.json').write_text(json.dumps(r,indent=2))
v=r['61']
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
for k,p in b.items():
 assert sha(p['backup'])==p['sha256'] and sha(p['target'])==a[k]['after_sha256']
lines=['# R10 TITAN — 金甲沙粒诊断和修复','',
'## 结论','已实际修改并重开验证用户指定的三个 .blend。根因是 EEVEE Next 软阴影的随机采样不足（12/16 spp，1 shadow ray），并非金甲 Bump / anisotropic / specular_f0 或贴图丢失。修复保留真实阴影和金甲原材质，改场景设置为 96 spp / 4 shadow rays / 原 6 steps。三份文件的角色和剑材质节点、贴图引用、模型对象、当前帧骨骼、相机与灯光指纹保存前后相同。源 rig 仅另加两个声明渲染质量要求的元数据属性。','',
'**Link 限制：** scene.eevee 是宿主场景数据，不随角色对象/Collection Link 自动传递。共享 rig 的自身场景已修，但花盾/冲刺等宿主必须同样设置 96 spp / 4 rays；不能诚实承诺只替换链接文件即可去除其颗粒。没有改其他团队的文件。r10/src/render_seq.py 会用命令行 spp 参数覆盖保存值，后续调用请传 96 而非 12。','',
'## 受控诊断（冻结 A1 4K f60 = scene frame61）','原甲片使用 Material.001_baseColor、metallicRoughness、specularf0 2048×2048 原图，三张均 packed。A1/A4 brushed bronze 的 F0 已断开；rig 仍有链接。关闭 Normal/Bump 与 anisotropy、关闭 F0、固定 MR、固定 base color、隐藏连续底层、去除 Solidify、关闭 corrective、增加 shadow pool、对象 terminator offset 等均有实渲。最强因果对照是禁用单盏光的阴影：冷色天光只消画面左肩的颗粒，背光只消画面右肩的颗粒；全阴影关闭则两边消失。增采样减颗粒且平均亮度基本不变。关闭全部角色 cast shadow 虽能去颗粒但严重改变光照，拒绝采用。','',
'ROI 为 RGB8 亮度代理 Y′=.2126R+.7152G+.0722B；四邻均值高通残差标准差（单位 0–255，包含真实纹理/边缘，不等于纯噪声）。ROI 边界 xyxy: '+str(m['rois'])+'。','',
'| 消融 | 左肩高通std | 右肩高通std | 左肩均值 | 右肩均值 |','|---|---:|---:|---:|---:|']
for name in ('base','normal_off','spec_off','MR_fixed','color_constant','all_fixed','emission','body_hidden','solidify_off','no_corrective','light_cool','light_sun','no_shadow','asset_shadow_off','asset_shell_shadow_off','asset_all_offset','rays4','spp64','spp128','spp32_rays4','spp64_rays4','spp96_rays4','spp128_rays4'):
 x=m['metrics'][name];lines.append(f"| {name} | {x['left']['std']:.3f} | {x['right']['std']:.3f} | {x['left']['mean']:.2f} | {x['right']['mean']:.2f} |")
lines+=['','## 保存后独立实渲复验','| A1 f60 ROI | before std | after std | 降幅 | mean before→after |','|---|---:|---:|---:|---:|']
for k,x in v.items():
 u,z=x['before'],x['after'];lines.append(f"| {k} | {u['std']:.3f} | {z['std']:.3f} | {(1-z['std']/u['std'])*100:.1f}% | {u['mean']:.2f}→{z['mean']:.2f} |")
lines+=['','A1 scene60/61/62（4K f59/60/61）相邻实帧；另实渲 A1 f0、A4 f248/f278/f331、rig f1。共 16 张前后 PNG。未重跑整段序列或其他镜头，未做全片时序闪烁跟踪；本报告为固定机位与相邻帧的颗粒证据。实际图像 residual 不是零；原甲面纹理、接缝等仍保留。','',
'| A1 4K frame | 左肩 before→after std | 右肩 before→after std |','|---|---:|---:|']
for f,row in r.items():
 lines.append(f"| {int(f)-1} | {row['left']['before']['std']:.2f}→{row['left']['after']['std']:.2f} | {row['right']['before']['std']:.2f}→{row['right']['after']['std']:.2f} |")
lines+=['',f"本机 warm A1 f60 实测 render+save {renders['A1_061_before']['wall_s']:.3f}s→{renders['A1_061_after']['wall_s']:.3f}s；非全流程 benchmark。96/4 较 128/4 已接近收敛。保持 6 shadow steps，因为增加 steps 在消融中改变了局部阴影均值。",'',
'## 文件与回滚','- 备份：round2/grain/backup/{rig,A1,A4}.blend；哈希核验通过。恢复对应备份即可完全回滚。','- 实渲对照：round2/grain/renders/A1_f60_armor_AB.png（左旧右新）、A1_061_AB.png、A4_020_AB.png、A4_050_AB.png、rig_001_AB.png。','- 完整消融/数值：grain/qa/{probe.log,ablate.log,shadow_test.log,shadow_test2.log,asset_vs_scene.log,metrics.json,applied.json,final_metrics.json,final_renders.json}。','- 宿主场景设置脚本：grain/src/apply_quality.py；可在 Blender 中 import apply_quality 后执行 apply_quality(bpy.context.scene)，或 Blender -b HOST.blend --python grain/src/apply_quality.py（脚本不保存，后续渲染保持 >=96 spp）。场景级修复不需要改材质、灯或角色几何。','- 不重做剑材质，不动别线，不发布/上传。','',
'## SHA256']
for k,p in b.items():
 lines.append(f"- {k} target: {p['target']}")
 lines.append(f"  - before/backup: {p['sha256']}")
 lines.append(f"  - after: {a[k]['after_sha256']}")
for name in ('qa/metrics.json','qa/applied.json','qa/final_metrics.json','renders/A1_f60_armor_AB.png','src/apply_quality.py'):
 lines.append(f"- {name}: {sha(W/name)}")
(W.parent/'REPORT-grain.md').write_text('\n'.join(lines)+'\n')
print('FINAL_METRICS',json.dumps(r,ensure_ascii=False))
print('REPORT',W.parent/'REPORT-grain.md',sha(W.parent/'REPORT-grain.md'))

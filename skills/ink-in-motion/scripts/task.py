"""One LibTV job. Default: local plan only. --quote: read only. --run: real generation."""
import argparse, hashlib, json, os, re, shutil, subprocess as sp, time, uuid
from pathlib import Path

# LibTV modelKey mapping (verified via `libtv model` on 2026-12-19).
# kind -> (modelKey, modelName, nodeType, allowed resolutions, duration range, prompt max)
MODELS = {
    'happywan': ('happywan',        'HappyWan',          'video', ['720P', '1080P'], range(2, 46),  20000),
    'premium':  ('kling-v4-5',      'Kling 4.5 Preview', 'video', ['480p', '1080p'],  range(3, 46),  20000),
    'kling':    ('kling-v4-5',      'Kling 4.5 Preview', 'video', ['480p', '1080p'],  range(3, 46),  20000),
    'wan':      ('wanx3.0',         'Wan 3.0',           'video', ['480P', '720P', '1080P'], range(2, 31), 20000),
    'magi':     ('magi-2',          'MAGI-2',            'video', ['1080P'],          range(4, 31),  15000),
    'mj':       ('mj-v8.2',         'Style Image V8.2',  'image', None,              None,          20000),
    'gpt':      ('lib-image-2.6-s', 'Lib Image 2.6 Pro', 'image', None,              None,          20000),
}
VIDEO_KINDS = ('happywan', 'premium', 'kling', 'wan', 'magi')

def lib(*args, cwd=None, timeout=240):
    """Run the libtv CLI and return parsed JSON stdout."""
    exe = shutil.which('libtv') or str(Path.home() / '.libtv' / 'libtv')
    r = sp.run([exe, *args], capture_output=True, text=True, timeout=timeout, cwd=cwd)
    if r.returncode:
        tail = (r.stderr or r.stdout or '').strip().splitlines()
        raise SystemExit(f'libtv {" ".join(args[:2])} 失败：{tail[-1] if tail else "未知错误"}。先查登录（libtv account info）和网络。')
    out = (r.stdout or '').strip()
    try:
        return json.loads(out.splitlines()[-1])
    except (ValueError, IndexError):
        return out

def digest(file):
    return hashlib.sha256(Path(file).read_bytes()).hexdigest()

def save(file, data):
    tmp = file.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    tmp.replace(file)

def find_urls(node, video=False):
    """Collect result media URLs; for video jobs only accept mp4/mov (reference images are .png/.jpg)."""
    pat = r'\.(mp4|mov)(\?|$)' if video else r'\.(mp4|mov|jpg|jpeg|png|webp)(\?|$)'
    found = []
    if isinstance(node, dict):
        for k, v in node.items():
            if isinstance(v, str) and v.startswith('https://') and re.search(pat, v, re.I):
                found.append(v)
            else:
                found.extend(find_urls(v, video))
    elif isinstance(node, list):
        for item in node:
            found.extend(find_urls(item, video))
    elif isinstance(node, str) and node.startswith('https://') and re.search(pat, node, re.I):
        found.append(node)
    return found

def ensure_canvas(directory):
    """Bind the job directory to a dedicated LibTV canvas, creating one if needed."""
    if (directory / '.libtv' / 'project.json').is_file():
        return
    name = 'ink-in-motion-' + directory.name
    created = lib('project', 'create', name, '-d', '万物入画任务画布')
    uuid_ = (created.get('uuid') or created.get('projectUuid')
             or (created.get('projectMeta') or {}).get('uuid')
             or (created.get('project') or {}).get('uuid'))
    if not uuid_:
        raise SystemExit(f'画布创建成功但未返回 UUID，请到 liblib.tv 手动绑定后重跑。原始返回：{json.dumps(created, ensure_ascii=False)[:300]}')
    lib('project', 'use', uuid_, cwd=directory)

def upload_ref(directory, path, label):
    """Upload a local file as a canvas resource node; return its nodeKey."""
    res = lib('upload', label, '-f', str(path), cwd=directory)
    key = res.get('nodeKey') or (res.get('node') or {}).get('nodeKey')
    if not key:
        raise SystemExit(f'上传 {path} 成功但未返回 nodeKey：{json.dumps(res, ensure_ascii=False)[:200]}')
    return key

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('kind', choices=MODELS, nargs='?', default='happywan', help='default: happywan 720p. premium: Kling 4.5 1080p')
    p.add_argument('directory', type=Path)
    p.add_argument('prompt', type=Path)
    p.add_argument('--ref', action='append', default=[], type=Path)
    p.add_argument('--style', action='append', default=[], type=Path)
    p.add_argument('--first', type=Path)
    p.add_argument('--last', type=Path)
    p.add_argument('--seconds', type=int)
    p.add_argument('--ratio', default='16:9')
    p.add_argument('--resolution', choices=['720p', '1080p'], help='video only, 720p by default, 1080p for premium')
    mode = p.add_mutually_exclusive_group()
    mode.add_argument('--quote', action='store_true')
    mode.add_argument('--run', action='store_true')
    a = p.parse_args()
    video = a.kind in VIDEO_KINDS
    model, model_name, node_type, resolutions, drange, pmax = MODELS[a.kind]
    prompt_text = a.prompt.read_text()
    if not prompt_text.strip():
        p.error('空提示词')
    if not video and a.resolution:
        p.error('--resolution 仅适用于视频')
    res = a.resolution or ('1080p' if a.kind in ('premium', 'kling', 'magi') else '720p')
    if resolutions and res.upper() not in [r.upper() for r in resolutions]:
        p.error(f'{model} 仅支持 {"/".join(resolutions)}，请选对应档位')
    # Per-model resolution literal casing (happywan/wan/magi use 720P, kling uses 1080p)
    res_lit = next(r for r in (resolutions or [res]) if r.upper() == res.upper())
    mats = []
    if a.kind == 'magi':
        if a.seconds not in drange or a.first or a.last or a.style or len(a.ref) > 10:
            p.error('MAGI-2 需 4–30 整秒，使用至多 10 张 --ref 图片，不接受首尾帧或风格参数')
        if a.ratio not in ('16:9', '21:9', '4:3', '1:1', '3:4', '9:16'):
            p.error('MAGI-2 不支持此画幅')
        tokens = set(re.findall(r'\{ref(\d+)\}', prompt_text))
        if tokens != {str(i + 1) for i in range(len(a.ref))} or len(prompt_text) > pmax:
            p.error(f'提示词至多 {pmax} 字符，用 {{ref1}}、{{ref2}} 等按顺序说明每张参考图的用途')
        mats = [(path, f'reference_image:{i}') for i, path in enumerate(a.ref)]
    elif video:
        if len(prompt_text.strip()) > pmax:
            p.error(f'{model} 提示词不能超过 {pmax} 字符')
        if a.seconds not in drange or a.style or (a.last and not a.first) or (a.ref and a.kind != 'magi'):
            p.error(f'{model} 需 {drange.start}–{drange.stop - 1} 整秒。此脚本支持文生视频或 --first 搭配可选 --last，不接普通图片参考')
        if a.first:
            mats.append((a.first, 'first_frame'))
        if a.last:
            mats.append((a.last, 'last_frame'))
    else:
        if a.first or a.last or a.seconds is not None or (a.style and a.kind != 'mj'):
            p.error('图片参数错误')
        if len(a.ref) + len(a.style) > (4 if a.kind == 'mj' else 16):
            p.error('超出参考数量')
        for refs, role in [(a.ref, 'reference_image'), (a.style, 'style_reference')]:
            mats.extend((path, f'{role}:{i}') for i, path in enumerate(refs))
    plan = {'model': model, 'resolution': res_lit if video else None,
            'prompt': digest(a.prompt), 'materials': [(role, digest(path)) for path, role in mats]}
    if not a.run:
        # LibTV CLI 无独立报价接口，--quote 仅输出本地计划供核对
        print(json.dumps({'plan': plan, 'note': 'LibTV 无 CLI 报价接口，费用以平台账单为准'} if a.quote else plan, ensure_ascii=False))
        return
    directory = a.directory
    directory.mkdir(parents=True, exist_ok=True)
    file = directory / 'job.json'
    signature = hashlib.sha256(json.dumps(plan, sort_keys=True).encode()).hexdigest()
    if not file.exists():
        if any(directory.iterdir()):
            p.error('请使用空任务目录')
        with file.open('x') as fp:
            json.dump({'signature': signature, 'operation': str(uuid.uuid4()), 'model': model}, fp)
    job = json.loads(file.read_text())
    if job['signature'] != signature:
        p.error('任务内容已改变，另建任务目录')
    if job.get('state') == 'saved' and all((directory / f).is_file() for f in job.get('files', [])):
        print(*[directory / f for f in job['files']])
        return
    ensure_canvas(directory)
    if 'nodeKey' not in job:
        base = directory.name.replace('"', '')
        # 上传参考素材并接线
        left_keys = []
        prompt_final = prompt_text
        for i, (path, role) in enumerate(mats):
            label = f'{base}-{role.split(":")[0]}{i}'
            key = upload_ref(directory, path, label)
            left_keys.append(key)
            if a.kind == 'magi' and role.startswith('reference_image'):
                prompt_final = prompt_final.replace('{ref%d}' % (i + 1), f'{{{{Node {key}}}}}')
            if len(prompt_final) > pmax:
                raise SystemExit('替换参考编号后提示词过长')
        prompt_path = directory / 'inputs.txt' if left_keys and a.kind == 'magi' else a.prompt
        if prompt_path != a.prompt:
            prompt_path.write_text(prompt_final)
        # 组装生成参数
        sets = [f'model={model_name}']
        if video:
            sets += [f'duration={a.seconds}', f'resolution={res_lit}', 'enableSound=on']
            if a.first:
                sets += ['modeType=frames2video']  # 首尾帧模式：节点须声明图生视频，否则图片入边校验失败
            else:
                sets += [f'ratio={a.ratio}']
        else:
            sets += [f'ratio={a.ratio}']
            if a.kind == 'mj':
                sets += ['count=4']  # mj-v8.2 固定四张候选
        job['state'] = 'submitting'
        save(file, job)
        cmd = ['node', 'create', f'{base}-gen', '-t', node_type]
        for key in left_keys:
            cmd += ['--left', key]  # 连线用 --left flag，不能作位置参数
        cmd += ['--prompt', prompt_final]
        for s in sets:
            cmd += ['-s', s]
        node = lib(*cmd, cwd=directory, timeout=3600)  # --run 同步阻塞等待终态
        key = None
        if isinstance(node, dict):
            key = node.get('nodeKey') or node.get('newNodeKey')
            if not key and isinstance(node.get('reactFlowNode'), dict):
                key = node['reactFlowNode'].get('id')
        if not key:
            raise SystemExit(f'生成返回缺 nodeKey：{json.dumps(node, ensure_ascii=False)[:300]}')
        job.update(nodeKey=key, state='submitted')
        save(file, job)
    # 已有 nodeKey（断线恢复）：只触发生成并等待
    if not isinstance(lib('node', job['nodeKey'], cwd=directory), dict):
        raise SystemExit('节点查询异常，核对画布后重跑')
    deadline = time.monotonic() + 7200
    while True:
        node = lib('node', job['nodeKey'], cwd=directory, timeout=3600)
        if not isinstance(node, dict):
            raise SystemExit('节点查询返回非 JSON，核对画布后重跑')
        job.update(state=str(node.get('status') or node.get('state') or 'running'))
        save(file, job)
        print(job['nodeKey'], job['state'], flush=True)
        urls = find_urls(node, video)
        if urls:
            break
        if str(node.get('status') or node.get('state') or '').lower() in ('failed', 'error', 'canceled'):
            raise SystemExit('任务失败，查 liblib.tv 画布节点详情与账单，本脚本不自动重投')
        if time.monotonic() > deadline:
            raise SystemExit('任务仍在运行，原命令继续查同一节点')
        time.sleep(30)
    files = []
    for i, url in enumerate(urls):
        if not url.startswith('https://'):
            raise SystemExit('检查结果地址')
        tmp = directory / f'{i}.part'
        ret = sp.run(['curl', '--proto', '=https', '-fsL', '--retry', '2', '--max-time', '600', '-o', str(tmp), url])
        if ret.returncode:
            raise SystemExit('下载失败，原命令恢复')
        codec = sp.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=codec_name', '-of', 'csv=p=0', str(tmp)], text=True).strip()
        if not codec:
            raise SystemExit('媒体无视频或图像')
        ext = 'mp4' if video else {'png': 'png', 'mjpeg': 'jpg', 'webp': 'webp'}.get(codec, 'original')
        name = f'{i}.{ext}'
        tmp.replace(directory / name)
        files.append(name)
        print(directory / name)
    job.update(state='saved', files=files)
    save(file, job)

if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""YouTube 信源封面底图检查：兼顾短视频 3:4 安全区居中 + YouTube 16:9 两侧延展（v2.3）。

用法:
  check_cover.py 图片.jpg [图片2.jpg ...] [--roles roles.json] [--mode dual|short]
roles.json 格式: {"文件名或编号": {"guest_side": "left"|"right", "guest": "姓名", "host": "姓名"}}
依赖: pillow, numpy；人脸检测需 opencv-python-headless 与同目录 YuNet 模型，缺失时跳过人脸项并警告。
退出码: 0 全部通过, 1 有不合格, 2 用法错误。
"""
import argparse, json, pathlib, sys
import numpy as np
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
MODEL = HERE / 'face_detection_yunet_2023mar.onnx'

def bright_metrics(path):
    a = np.asarray(Image.open(path).convert('L')).astype(float)
    h, w = a.shape
    mask = a > 85
    col = mask.sum(0); total = col.sum()
    if total == 0:
        return {'size': [w, h], 'error': 'no bright pixels'}
    xs = np.arange(w)
    centroid = float((col * xs).sum() / total / w)
    left_q = float(col[:w//4].sum() / total)
    right_q = float(col[3*w//4:].sum() / total)
    # safe zone x 0.289-0.711: center square crop then 3:4 editor crop (measured 2026-12-17)
    x_safe_l = int(w * 0.289)
    x_safe_r = int(w * 0.711)
    safe_left = float(col[:x_safe_l].sum() / total)
    safe_right = float(col[x_safe_r:].sum() / total)
    safe_mass = float(1.0 - safe_left - safe_right)
    upper = a[:int(h * 0.75), :]
    safe_upper_mean = float(upper[:, x_safe_l:x_safe_r].mean())
    outer_upper_mean = float(np.concatenate([upper[:, :x_safe_l], upper[:, x_safe_r:]], axis=1).mean())
    center_wing_ratio = float(safe_upper_mean / max(outer_upper_mean, 1.0))
    row = mask.sum(1); rtotal = row.sum()
    y_centroid = float((row * np.arange(h)).sum() / rtotal / h)
    bottom25 = float(row[int(h*0.75):].sum() / rtotal)
    rcum = np.cumsum(row) / rtotal
    y95 = float(np.searchsorted(rcum, 0.95) / h)
    y2 = float(np.searchsorted(rcum, 0.02) / h)
    cum = np.cumsum(col) / total
    x1 = float(np.searchsorted(cum, 0.01) / w)
    x99 = float(np.searchsorted(cum, 0.99) / w)
    return {'size': [w, h], 'centroid_x': round(centroid, 3),
            'left_quarter_mass': round(left_q, 3), 'right_quarter_mass': round(right_q, 3),
            'core_bbox_x': [round(x1, 3), round(x99, 3)],
            'outside_safe_left': round(safe_left, 3), 'outside_safe_right': round(safe_right, 3),
            'safe_zone_mass': round(safe_mass, 3),
            'safe_upper_mean': round(safe_upper_mean, 2), 'outer_upper_mean': round(outer_upper_mean, 2),
            'center_wing_ratio': round(center_wing_ratio, 2),
            'y_centroid': round(y_centroid, 3), 'bottom25_mass': round(bottom25, 3), 'core_y95': round(y95, 3), 'core_y2': round(y2, 3)}

def detect_faces(path, w, h):
    try:
        import cv2
    except ImportError:
        return None, 'opencv not installed, face check skipped'
    if not MODEL.exists():
        return None, 'YuNet model missing, face check skipped'
    try:
        det = cv2.FaceDetectorYN.create('onnx', MODEL.read_bytes(), b'', (w, h), 0.6, 0.3, 5000)
    except Exception:
        det = cv2.FaceDetectorYN_create(str(MODEL), '', (w, h), 0.6, 0.3, 5000)
    img = cv2.imdecode(np.fromfile(str(path), dtype=np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        return None, 'failed to decode image for face check'
    _, faces = det.detect(img)
    out = []
    if faces is not None:
        for f in faces:
            x, y, fw, fh = [float(v) for v in f[:4]]
            out.append({'x': round(x/w, 3), 'y': round(y/h, 3),
                        'w': round(fw/w, 3), 'h': round(fh/h, 3),
                        'cx': round((x+fw/2)/w, 3), 'area': int(fw*fh),
                        'score': round(float(f[14]), 2)})
    out.sort(key=lambda d: d['cx'])
    return out, None

def check(path, role=None, mode='dual'):
    m = bright_metrics(path)
    fails, warns = [], []
    if 'error' in m:
        return {'file': str(path), 'pass': False, 'fails': [m['error']], 'metrics': m}
    w, h = m['size']
    if (w, h) != (1920, 1080):
        warns.append(f'size {w}x{h} != 1920x1080')
    if not 0.44 <= m['centroid_x'] <= 0.56:
        fails.append(f"centroid_x {m['centroid_x']} outside 0.44-0.56 (not centered)")
    if mode == 'short':
        if m['left_quarter_mass'] > 0.06:
            fails.append(f"left quarter mass {m['left_quarter_mass']} > 0.06 (core leaks left)")
        if m['right_quarter_mass'] > 0.06:
            fails.append(f"right quarter mass {m['right_quarter_mass']} > 0.06 (core leaks right)")
        if m['core_bbox_x'][0] < 0.20 or m['core_bbox_x'][1] > 0.80:
            fails.append(f"core bbox {m['core_bbox_x']} outside 0.20-0.80")
        if m['outside_safe_left'] > 0.08:
            fails.append(f"outside safe-zone left mass {m['outside_safe_left']} > 0.08 (cut by 3:4 crop)")
        if m['outside_safe_right'] > 0.08:
            fails.append(f"outside safe-zone right mass {m['outside_safe_right']} > 0.08 (cut by 3:4 crop)")
    else:
        if m['left_quarter_mass'] < 0.05:
            fails.append(f"left quarter mass {m['left_quarter_mass']} < 0.05 (left wing too empty for YouTube 16:9)")
        elif m['left_quarter_mass'] > 0.25:
            fails.append(f"left quarter mass {m['left_quarter_mass']} > 0.25 (left wing overpowers center)")
        if m['right_quarter_mass'] < 0.05:
            fails.append(f"right quarter mass {m['right_quarter_mass']} < 0.05 (right wing too empty for YouTube 16:9)")
        elif m['right_quarter_mass'] > 0.25:
            fails.append(f"right quarter mass {m['right_quarter_mass']} > 0.25 (right wing overpowers center)")
        if m['outside_safe_left'] < 0.06 or m['outside_safe_left'] > 0.28:
            fails.append(f"outside safe-zone left mass {m['outside_safe_left']} outside 0.06-0.28")
        if m['outside_safe_right'] < 0.06 or m['outside_safe_right'] > 0.28:
            fails.append(f"outside safe-zone right mass {m['outside_safe_right']} outside 0.06-0.28")
        if m['safe_zone_mass'] < 0.48:
            fails.append(f"safe-zone mass {m['safe_zone_mass']} < 0.48 (3:4 center crop lacks hero mass)")
        if m['center_wing_ratio'] < 1.25:
            fails.append(f"center/wing brightness ratio {m['center_wing_ratio']} < 1.25 (wings compete with centered hero)")
        if m['core_bbox_x'][0] > 0.20 or m['core_bbox_x'][1] < 0.80:
            fails.append(f"core bbox {m['core_bbox_x']} too narrow for 16:9 (expected x1 <= 0.20 and x99 >= 0.80)")
        if m['core_bbox_x'][0] < 0.02 or m['core_bbox_x'][1] > 0.98:
            fails.append(f"core bbox {m['core_bbox_x']} touches outer border 0.02-0.98")
    if m['y_centroid'] > 0.52:
        fails.append(f"y_centroid {m['y_centroid']} > 0.52 (not shifted up, title space below)")
    if m['bottom25_mass'] > 0.08:
        fails.append(f"bottom 25% mass {m['bottom25_mass']} > 0.08 (title space not clear)")
    if m['core_y2'] > 0.18:
        fails.append(f"core y2 {m['core_y2']} > 0.18 (obvious blank space at top)")
    if m['core_y95'] > 0.78:
        fails.append(f"core y95 {m['core_y95']} > 0.78 (core enters title space)")
    faces, warn = detect_faces(path, w, h)
    if warn:
        warns.append(warn)
    m['faces'] = faces
    if faces:
        # ignore tiny faces (robots/icons) below 12% of largest face area; a deprioritized host may be ~20% of guest
        max_area = max(f['area'] for f in faces)
        people = [f for f in faces if f['area'] >= 0.12 * max_area]
        m['people_faces'] = len(people)
        for f in people:
            aspect = (f['w'] * w) / (f['h'] * h)
            f['aspect'] = round(aspect, 2)
            if not 0.55 <= aspect <= 0.95:
                fails.append(f"face aspect {aspect:.2f} outside 0.55-0.95 (deformed)")
        if len(people) == 1:
            if not 0.38 <= people[0]['cx'] <= 0.62:
                fails.append(f"single face cx {people[0]['cx']} outside 0.38-0.62")
            if people[0]['h'] < 0.22:
                fails.append(f"single face height {people[0]['h']} < 0.22 of frame (person too small)")
        else:
            for f in people:
                if not 0.30 <= f['cx'] <= 0.70:
                    fails.append(f"face cx {f['cx']} outside 0.30-0.70")
        if role and len(people) >= 2:
            side = role.get('guest_side')
            left = [f for f in people if f['cx'] < 0.5]
            right = [f for f in people if f['cx'] >= 0.5]
            if left and right and side in ('left', 'right'):
                guest = max(left if side == 'left' else right, key=lambda f: f['area'])
                host = max(right if side == 'left' else left, key=lambda f: f['area'])
                ratio = guest['area'] / host['area']
                m['guest_host'] = {'guest': role.get('guest'), 'host': role.get('host'),
                                   'guest_cx': guest['cx'], 'host_cx': host['cx'],
                                   'guest_host_area_ratio': round(ratio, 2)}
                if ratio < 1.20:
                    fails.append(f"guest/host face area ratio {ratio:.2f} < 1.20 (guest not prioritized)")
                if abs(guest['cx'] - 0.5) > abs(host['cx'] - 0.5) + 0.03:
                    fails.append('guest farther from center than host (guest not prioritized)')
                if guest['h'] < 0.25:
                    fails.append(f"guest face height {guest['h']} < 0.25 of frame (person too small)")
                if host['h'] < 0.14:
                    fails.append(f"host face height {host['h']} < 0.14 of frame (person too small)")
            else:
                warns.append('guest_side given but faces not split left/right')
        elif role and len(people) < 2:
            warns.append('guest_side given but fewer than 2 people faces detected')
    return {'file': str(path), 'pass': not fails, 'fails': fails, 'warns': warns, 'metrics': m}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('images', nargs='+')
    ap.add_argument('--roles')
    ap.add_argument('--mode', choices=['dual', 'short'], default='dual')
    ap.add_argument('--json', action='store_true')
    args = ap.parse_args()
    roles = json.load(open(args.roles, encoding='utf-8')) if args.roles else {}
    results = []
    for img in args.images:
        p = pathlib.Path(img)
        role = roles.get(p.name) or roles.get(p.parent.name) or roles.get(str(p))
        results.append(check(p, role, mode=args.mode))
    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        for r in results:
            print(('PASS ' if r['pass'] else 'FAIL ') + r['file'])
            m = r['metrics']
            if 'centroid_x' in m:
                print(f"  centroid {m['centroid_x']} leftQ {m['left_quarter_mass']} rightQ {m['right_quarter_mass']} safe {m['safe_zone_mass']} ratio {m['center_wing_ratio']} bbox {m['core_bbox_x']} faces {[(f['cx'], f['area']) for f in (m.get('faces') or [])]}")
            if m.get('guest_host'):
                print(f"  guest/host {m['guest_host']}")
            for f in r['fails']:
                print('  FAIL:', f)
            for w_ in r['warns']:
                print('  WARN:', w_)
    sys.exit(0 if all(r['pass'] for r in results) else 1)

if __name__ == '__main__':
    main()

"""P0 冒烟探针：随机高度场地形 + 车上相机 RGB/深度渲染。
用法: /c/Python314/python autonomy/terrain_probe.py
产出: renders/terrain_probe_rgb.png / terrain_probe_depth.png
"""
import os, struct, zlib, tempfile
import numpy as np
import mujoco

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
XML = os.path.join(ROOT, "sim", "toycar_mujoco.xml")
OUT = os.path.join(ROOT, "renders")


def write_png(path, arr):
    """arr: HxW or HxWx3, uint8."""
    arr = np.ascontiguousarray(arr.astype(np.uint8))
    if arr.ndim == 2:
        arr = np.stack([arr] * 3, axis=-1)
    h, w, _ = arr.shape
    raw = b"".join(b"\x00" + arr[r].tobytes() for r in range(h))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    sig = b"\x89PNG\r\n\x1a\n"
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    with open(path, "wb") as f:
        f.write(sig + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def make_terrain(n=129, half=1.5):
    """0..1 高度场: 缓起伏 + 碎石状粗糙 + 一条相对平整的带。"""
    rng = np.random.default_rng(7)
    y, x = np.meshgrid(np.linspace(-half, half, n), np.linspace(-half, half, n), indexing="ij")
    h = 0.25 + 0.10 * np.sin(1.3 * x) * np.cos(1.7 * y)
    # 多尺度粗糙
    for k, amp in [(3, 0.18), (7, 0.10), (15, 0.05), (31, 0.025)]:
        g = rng.standard_normal((k, k))
        gy = np.linspace(0, k - 1, n)
        gx = np.linspace(0, k - 1, n)
        iy = np.clip(gy.astype(int), 0, k - 2)
        fy = (gy - iy)[:, None]
        ix = np.clip(gx.astype(int), 0, k - 2)
        fx = (gx - ix)[None, :]
        v = (g[np.ix_(iy, ix)] * (1 - fy) * (1 - fx) + g[np.ix_(iy + 1, ix)] * fy * (1 - fx)
             + g[np.ix_(iy, ix + 1)] * (1 - fy) * fx + g[np.ix_(iy + 1, ix + 1)] * fy * fx)
        h += amp * v
    # 一条平整带 (y≈0 附近, 沿 x) 作“可走区”对比
    band = np.exp(-(y / 0.28) ** 2)
    h = h * (1 - 0.85 * band) + 0.30 * band
    # 一个 3cm 台阶 (x>0.55 处整体抬高)
    h += 0.10 * (x > 0.55)
    h = (h - h.min()) / (h.max() - h.min())
    return h  # 0..1 -> 乘 max height


def build_scene(tmp, hmax=0.10):
    h = make_terrain()
    # MuJoCo hfield: 偶数行翻转 (首行对应 +y)
    img = (np.flipud(h) * 255).astype(np.uint8)
    write_png(os.path.join(tmp, "terrain.png"), img)
    src = open(XML, "r", encoding="utf-8").read()
    asset_add = f'<hfield name="terrain" file="terrain.png" size="1.5 1.5 {hmax} 0.001" nrow="129" ncol="129"/>\n  </asset>'
    src = src.replace("</asset>", asset_add, 1)
    # ground plane -> hfield
    start = src.index('<geom name="ground"')
    end = src.index("/>", start) + 2
    src = src[:start] + ('<geom name="ground_h" type="hfield" hfield="terrain" pos="0 0 0" '
                         'material="grid_mat" friction="0.85 0.05 0.001" condim="6" '
                         'solref="0.01 1" solimp="0.9 0.95 0.001"/>') + src[end:]
    # 相机: 挂在 camera body 内 (局部 x+ 朝前), 下俯 15°
    a = np.deg2rad(15)
    cam = (f'<camera name="front" pos="0.008 0 0.000" '
           f'xyaxes="0 -1 0 {np.sin(a):.4f} 0 {np.cos(a):.4f}" fovy="78"/>\n      ')
    key = '<body name="camera" pos="0.014 0 0.0347">'
    assert key in src
    src = src.replace(key, key + "\n      " + cam, 1)
    out_xml = os.path.join(tmp, "scene.xml")
    open(out_xml, "w", encoding="utf-8").write(src)
    return out_xml, h


def main():
    tmp = tempfile.mkdtemp(prefix="toycar_terrain_")
    xml_path, h = build_scene(tmp)
    m = mujoco.MjModel.from_xml_path(xml_path)
    d = mujoco.MjData(m)
    print("nq=%d ngeom=%d ncam=%d hfield=%s" % (m.nq, m.ngeom, m.ncam, m.hfield_data.shape))

    # 落地: 从 0.15m 落到地形上并稳定
    d.qpos[2] = 0.15
    d.qpos[3:7] = [1, 0, 0, 0]
    for _ in range(int(1.5 / m.opt.timestep)):
        mujoco.mj_step(m, d)
    print("settled chassis z=%.4f  v=%.3f m/s" % (d.qpos[2], np.linalg.norm(d.qvel[:3])))
    print("terrain height range: %.3f..%.3f m" % (h.min() * 0.10, h.max() * 0.10))

    # 让车前进 0.6s (后轮驱动关节名 axle, 给点速度)
    jid = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, "axle")
    # 用简单速度伺服脉冲: 直接推 qvel 更可靠 (仅探针用)
    dof = m.jnt_dofadr[jid]
    d.qvel[dof] = -6.0
    for _ in range(int(0.6 / m.opt.timestep)):
        d.qvel[dof] = min(d.qvel[dof] - 0.05, -5.0)
        mujoco.mj_step(m, d)
    print("after drive: xyz=(%.3f,%.3f,%.3f) yaw=%.1f deg" % (
        d.qpos[0], d.qpos[1], d.qpos[2],
        np.rad2deg(2 * np.arctan2(d.qpos[4], d.qpos[3]))))

    r = mujoco.Renderer(m, height=120, width=160)
    r.update_scene(d, camera="front")
    rgb = r.render()
    r.enable_depth_rendering()
    r.update_scene(d, camera="front")
    dep = r.render()
    print("rgb", rgb.shape, "depth %.2f..%.2f m" % (dep.min(), dep.max()))
    os.makedirs(OUT, exist_ok=True)
    write_png(os.path.join(OUT, "terrain_probe_rgb.png"), rgb)
    dn = np.clip((dep - 0.3) / (2.5 - 0.3), 0, 1)
    write_png(os.path.join(OUT, "terrain_probe_depth.png"), ((1 - dn) * 255).astype(np.uint8))
    print("saved ->", OUT)


if __name__ == "__main__":
    main()

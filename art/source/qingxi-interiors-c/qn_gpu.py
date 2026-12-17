"""Cycles 用顯示卡跑（烘焙、渲染）；找不到顯示卡才退回 CPU。

2026-12-15：原本為了避開沙盒裡 OptiX／CUDA 第一次編譯核心時卡住，整批腳本都強制 CPU（加上 CUDA_VISIBLE_DEVICES=-1）。
在這台 RTX 5070 Ti、Blender 4.5.3 上實測：第一次開 OptiX 會多花約 17 秒編譯核心（之後有快取），
之後 2048 的 AO 烘焙約 3 秒，CPU 要 40–67 秒。所以改回顯示卡。
要強制 CPU（例如沒有顯示卡的電腦或要和舊結果逐像素比）：設環境變數 QN_CPU=1。
"""
import os
import bpy


def use_gpu(scene=None, verbose=True):
    """把 scene 設成 GPU 算圖；順序 OPTIX → CUDA → HIP → METAL，只開顯示卡、不把 CPU 一起拉進來。回傳實際用的裝置。"""
    sc = scene or bpy.context.scene
    sc.render.engine = 'CYCLES'
    if os.environ.get('QN_CPU') == '1':
        sc.cycles.device = 'CPU'
        return 'CPU'
    try:
        pr = bpy.context.preferences.addons['cycles'].preferences
    except KeyError:
        sc.cycles.device = 'CPU'
        return 'CPU'
    for kind in ('OPTIX', 'CUDA', 'HIP', 'METAL'):
        try:
            pr.compute_device_type = kind
        except TypeError:
            continue
        pr.get_devices()
        gpus = [d for d in pr.devices if d.type == kind]
        if not gpus:
            continue
        for d in pr.devices:
            d.use = d.type == kind
        sc.cycles.device = 'GPU'
        if verbose:
            print(f'[qn_gpu] {kind}: {", ".join(d.name for d in gpus)}')
        return kind
    sc.cycles.device = 'CPU'
    if verbose:
        print('[qn_gpu] no GPU found, using CPU')
    return 'CPU'

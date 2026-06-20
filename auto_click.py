"""
自动点击"继续"和"运行"按钮的脚本
===================================
功能：持续监控屏幕，当检测到"继续"或"运行"按钮时自动点击
支持多显示器（主屏/副屏）

适用场景：
  1. AI 助手界面中"模型思考次数已达上限"弹窗 → 自动点击"继续"
  2. IDE 安全确认对话框 → 自动点击"运行"

依赖安装：
  pip install mss opencv-python numpy pyautogui pywinauto

使用方法：
  python auto_click.py
  按 Ctrl+C 停止脚本
"""

import time
import sys
import os
import random
import ctypes
import logging
from datetime import datetime

# ============================================================
# 日志配置
# ============================================================
script_dir = os.path.dirname(os.path.abspath(__file__))
log_dir = os.path.join(script_dir, "logs")
if not os.path.exists(log_dir):
    os.makedirs(log_dir)

log_file = os.path.join(log_dir, f"auto_click_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(log_file, encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger(__name__)

# ============================================================
# DPI 感知设置（必须在 mss/pyautogui 等库导入前执行）
# Windows 默认对非 DPI 感知程序返回缩放后的逻辑分辨率，
# 调用此 API 后可获取真实物理分辨率（如 1920x1080）
# ============================================================
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    ctypes.windll.user32.SetProcessDPIAware()

# ============================================================
# 多显示器工具函数
# ============================================================
monitor_choice = "1"


def list_monitors():
    """列出所有显示器信息"""
    import mss

    with mss.mss() as sct:
        logger.info("检测到的显示器：")
        for i, mon in enumerate(sct.monitors):
            if i == 0:
                label = "虚拟全屏"
            elif i == 1:
                label = "主屏"
            else:
                label = f"副屏 {i-1}"
            w, h = mon["width"], mon["height"]
            left, top = mon["left"], mon["top"]
            logger.info(f"  [{i}] {label}: 位置=({left}, {top}), 分辨率={w}x{h}")
    return len(sct.monitors) - 1


def capture_screen(monitor_index=0):
    """
    截取指定屏幕，返回 BGR 格式的 numpy 数组（OpenCV 兼容）

    参数：
      monitor_index : int
        0 = 所有屏幕（虚拟拼接）
        1 = 主屏
        2 = 副屏1
        3 = 副屏2（如果有）
        -1 = 自动检测所有物理屏幕并逐个返回

    返回：
      list of (monitor_info, bgr_image) 或单个 (monitor_info, bgr_image)
    """
    import mss
    import numpy as np

    with mss.mss() as sct:
        if monitor_index == -1:
            # 截取所有物理屏幕
            results = []
            for i in range(1, len(sct.monitors)):
                mon = sct.monitors[i]
                shot = sct.grab(mon)
                img = np.array(shot)
                # mss 返回 BGRA，转为 BGR
                img_bgr = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR) if img.shape[2] == 4 else img
                results.append((mon, img_bgr))
            return results
        else:
            mon = sct.monitors[monitor_index]
            shot = sct.grab(mon)
            img = np.array(shot)
            img_bgr = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR) if img.shape[2] == 4 else img
            return mon, img_bgr


# ============================================================
# 方案一：基于图像识别（mss + OpenCV）
# 适用于任何界面，通过截图匹配按钮位置
# 支持多显示器选择
# ============================================================


def method1_image_recognition():
    """
    方案一：图像识别方式
    原理：截取屏幕 → 用 OpenCV 模板匹配查找按钮 → 自动点击

    使用步骤：
    1. 手动截取"继续"按钮的图片，保存为 btn_continue.png
    2. 手动截取"运行"按钮的图片，保存为 btn_run.png
    3. 将图片放在与本脚本同一目录下
    4. 运行本脚本，选择要监控的显示器
    """
    import cv2
    import numpy as np
    import mss
    import pyautogui

    # 按钮模板图片路径（需要手动截取）
    script_dir = os.path.dirname(os.path.abspath(__file__))
    # templates = {
    #     "继续": os.path.join(script_dir, "btn_continue.png"),
    #     "运行": os.path.join(script_dir, "btn_run.png"),
    # }
    templates = {
        "继续": {
            "file": os.path.join(script_dir, "btn_continue.png"),
            "x_offset": 338,  # 需要点击的位置相对模板图片左上角的x偏移量，单位像素
            "y_offset": 20,  # 需要点击的位置相对模板图片左上角的y偏移量，单位像素
        },
        "运行": {
            "file": os.path.join(script_dir, "btn_run.png"),
            "x_offset": 335,  # 需要点击的位置相对模板图片左上角的x偏移量，单位像素
            "y_offset": 18,  # 需要点击的位置相对模板图片左上角的y偏移量，单位像素
        },
        "运行_2": {
            "file": os.path.join(script_dir, "btn_run_2.png"),
            "x_offset": 334,  # 需要点击的位置相对模板图片左上角的x偏移量，单位像素
            "y_offset": 13,  # 需要点击的位置相对模板图片左上角的y偏移量，单位像素
        },
        "服务器异常": {
            "file": os.path.join(script_dir, "btn_server_error.png"),
            "x_offset": 52,
            "y_offset": 48,
        },
        "模型异常": {
            "file": os.path.join(script_dir, "btn_model_error.png"),
            "x_offset": 54,
            "y_offset": 48,
        },
        "删除_确认": {
            "file": os.path.join(script_dir, "btn_delete_confirm.png"),
            "x_offset": 160,  # 需要点击的位置相对模板图片左上角的x偏移量，单位像素
            "y_offset": 131,  # 需要点击的位置相对模板图片左上角的y偏移量，单位像素
        },
        "删除": {
            "file": os.path.join(script_dir, "btn_delete.png"),
            "x_offset": 336,  # 需要点击的位置相对模板图片左上角的x偏移量，单位像素
            "y_offset": 16,  # 需要点击的位置相对模板图片左上角的y偏移量，单位像素
        },
    }

    # 检查模板图片是否存在
    missing = [name for name, path in templates.items() if not os.path.exists(path["file"])]
    if missing:
        logger.warning(f"缺少按钮模板图片：{missing}")
        logger.warning("请手动截取对应按钮的截图，保存到脚本所在目录")
        logger.warning("命名规则：btn_continue.png（继续按钮）、btn_run.png（运行按钮）")
        logger.info("截图技巧：")
        logger.info("  1. 使用微信截图工具或 Win+Shift+S 截取按钮区域")
        logger.info("  2. 只截取按钮本身，不要包含太多周围区域")
        logger.info("  3. 截图要清晰，包含完整的按钮文字和边框")
        return

    # 设置匹配参数
    CONFIDENCE = 0.85
    CHECK_INTERVAL = 20.0
    COOLDOWN = 10.0

    # 加载模板
    template_images = {}
    for name, info in templates.items():
        img = cv2.imread(info["file"], cv2.IMREAD_COLOR)
        if img is None:
            logger.error(f"无法读取图片：{info['file']}")
            return
        template_images[name] = {
            "image": img,
            "x_offset": info["x_offset"],
            "y_offset": info["y_offset"],
        }
        h, w = img.shape[:2]
        logger.info(
            f"已加载模板 [{name}]：{w}x{h} 像素，点击偏移=({info['x_offset']}, {info['y_offset']})"
        )

    # 显示显示器列表并让用户选择
    num_monitors = list_monitors()
    logger.info("请选择要监控的显示器：")
    logger.info("  [0] 所有屏幕（虚拟拼接，同时监控所有显示器）")
    for i in range(1, num_monitors + 1):
        label = "主屏" if i == 1 else f"副屏 {i-1}"
        logger.info(f"  [{i}] {label}")

    monitor_index = int(monitor_choice)

    if monitor_index < 0 or monitor_index > num_monitors:
        logger.error(f"无效的显示器编号，请输入 0-{num_monitors}")
        return

    pyautogui.FAILSAFE = True

    if monitor_index == 0:
        logger.info(f"开始监控【所有屏幕】（每 {CHECK_INTERVAL} 秒检测一次）...")
    else:
        label = "主屏" if monitor_index == 1 else f"副屏 {monitor_index-1}"
        logger.info(f"开始监控【{label}】（每 {CHECK_INTERVAL} 秒检测一次）...")
    logger.info("按 Ctrl+C 停止，鼠标快速移到左上角可紧急停止")

    last_click_time = 0

    try:
        with mss.mss() as sct:
            while True:
                # 确定要截取的显示器列表
                if monitor_index == 0:
                    # 监控所有物理屏幕
                    monitors_to_check = list(range(1, len(sct.monitors)))
                else:
                    monitors_to_check = [monitor_index]

                for mon_idx in monitors_to_check:
                    mon = sct.monitors[mon_idx]
                    shot = sct.grab(mon)
                    screen_img = np.array(shot)
                    # mss 返回 BGRA，转为 BGR 用于 OpenCV
                    if screen_img.shape[2] == 4:
                        screen_bgr = cv2.cvtColor(screen_img, cv2.COLOR_BGRA2BGR)
                    else:
                        screen_bgr = screen_img
                    # 获取该显示器的偏移量（用于计算全局鼠标坐标）
                    offset_x = mon["left"]
                    offset_y = mon["top"]

                    for name, template_info in template_images.items():
                        template = template_info["image"]
                        screen_gray = cv2.cvtColor(screen_bgr, cv2.COLOR_BGR2GRAY)
                        template_gray = cv2.cvtColor(template, cv2.COLOR_BGR2GRAY)

                        result = cv2.matchTemplate(screen_gray, template_gray, cv2.TM_CCOEFF_NORMED)
                        min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(result)

                        result = cv2.matchTemplate(screen_gray, template_gray, cv2.TM_CCOEFF_NORMED)
                        min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(result)

                        # 获取模板尺寸
                        template_h, template_w = template_gray.shape[:2]

                        # 获取最佳匹配位置
                        top_left = max_loc
                        bottom_right = (top_left[0] + template_w, top_left[1] + template_h)

                        # 绘制矩形框（在原始彩色图像上）
                        # 如果是灰度图，可以转换为彩色以便显示彩色框
                        if len(screen_gray.shape) == 2:  # 如果是灰度图
                            screen_display = cv2.cvtColor(screen_gray, cv2.COLOR_GRAY2BGR)
                        else:
                            screen_display = screen_gray.copy()

                        logger.debug(f"{name} 匹配置信度：{max_val:.2f}")

                        if max_val >= CONFIDENCE:
                            now = time.time()
                            if now - last_click_time >= COOLDOWN:
                                local_x = max_loc[0] + template_info["x_offset"]
                                local_y = max_loc[1] + template_info["y_offset"]
                                global_x = local_x + offset_x
                                global_y = local_y + offset_y

                                mon_label = "主屏" if mon_idx == 1 else f"副屏 {mon_idx-1}"
                                logger.info(
                                    f"[{mon_label}] 检测到 [{name}] 按钮（置信度：{max_val:.2f}）"
                                )
                                logger.info(f"局部坐标：({local_x}, {local_y})")
                                logger.info(f"全局坐标：({global_x}, {global_y})")

                                result_img = screen_bgr.copy()
                                img_h, img_w = result_img.shape[:2]
                                cv2.rectangle(result_img, top_left, bottom_right, (0, 255, 0), 2)
                                cv2.circle(result_img, (local_x, local_y), 10, (0, 0, 255), -1)
                                match_text = f"Match: ({top_left[0]}, {top_left[1]})"
                                match_pos = (max(10, top_left[0]), max(20, top_left[1] - 10))
                                cv2.putText(
                                    result_img,
                                    match_text,
                                    match_pos,
                                    cv2.FONT_HERSHEY_SIMPLEX,
                                    0.6,
                                    (0, 255, 0),
                                    2,
                                )
                                click_text = f"Click: ({local_x}, {local_y})"
                                click_pos_x = min(local_x + 15, img_w - 150)
                                click_pos_y = max(20, min(local_y + 5, img_h - 10))
                                cv2.putText(
                                    result_img,
                                    click_text,
                                    (click_pos_x, click_pos_y),
                                    cv2.FONT_HERSHEY_SIMPLEX,
                                    0.6,
                                    (0, 0, 255),
                                    2,
                                )
                                name_map = {"继续": "continue", "运行": "run"}
                                file_name = name_map.get(name, name)
                                save_path = os.path.join(script_dir, f"{file_name}_click.jpg")
                                cv2.imencode(".jpg", result_img)[1].tofile(save_path)
                                logger.info(f"结果图片已保存：{save_path}")

                                time.sleep(random.randint(1, 10))
                                pyautogui.moveTo(global_x, global_y, duration=0.3)
                                pyautogui.click()
                                logger.info(f"已点击 [{name}]")

                                last_click_time = now
                                time.sleep(COOLDOWN)
                                break

                time.sleep(CHECK_INTERVAL)

    except KeyboardInterrupt:
        logger.info("已停止监控")
    except pyautogui.FailSafeException:
        logger.warning("触发安全停止（鼠标移到了屏幕角落）")


# ============================================================
# 测试函数：验证显示器分辨率 & 保存测试截图
# ============================================================


def test_monitor_resolution() -> None:
    """
    验证 mss 读取的显示器分辨率是否正确，
    同时用 Windows API 获取真实物理分辨率做对比，
    并将每个屏幕的截图保存到脚本目录。

    Parameters
    ----------
    无

    Returns
    -------
    None
    """
    import mss
    import cv2
    import numpy as np
    import ctypes.wintypes

    script_dir = os.path.dirname(os.path.abspath(__file__))

    user32 = ctypes.windll.user32

    logger.info("=" * 60)
    logger.info("【Windows API 获取的显示器信息】")
    logger.info("=" * 60)

    monitor_info_list = []

    def _monitor_enum_callback(hmon: int, hdc: int, lprect: int, lparam: int) -> int:
        rect = ctypes.wintypes.RECT()
        ctypes.memmove(ctypes.byref(rect), lprect, ctypes.sizeof(rect))
        w = rect.right - rect.left
        h = rect.bottom - rect.top
        monitor_info_list.append(
            {
                "handle": hmon,
                "left": rect.left,
                "top": rect.top,
                "width": w,
                "height": h,
            }
        )
        return 1

    MONITORENUMPROC = ctypes.WINFUNCTYPE(
        ctypes.c_int,
        ctypes.c_ulong,
        ctypes.c_ulong,
        ctypes.POINTER(ctypes.wintypes.RECT),
        ctypes.c_double,
    )

    callback = MONITORENUMPROC(_monitor_enum_callback)
    user32.EnumDisplayMonitors(None, None, callback, 0)

    for i, info in enumerate(monitor_info_list):
        label = "主屏" if i == 0 else f"副屏 {i}"
        logger.info(
            f"  [{i+1}] {label}: "
            f"位置=({info['left']}, {info['top']}), "
            f"分辨率={info['width']}x{info['height']}"
        )

    logger.info("=" * 60)
    logger.info("【mss 获取的显示器信息】")
    logger.info("=" * 60)

    with mss.mss() as sct:
        for i, mon in enumerate(sct.monitors):
            if i == 0:
                label = "虚拟全屏"
            elif i == 1:
                label = "主屏"
            else:
                label = f"副屏 {i-1}"
            w, h = mon["width"], mon["height"]
            left, top = mon["left"], mon["top"]
            logger.info(f"  [{i}] {label}: 位置=({left}, {top}), 分辨率={w}x{h}")

    logger.info("=" * 60)
    logger.info("【分辨率对比】")
    logger.info("=" * 60)

    with mss.mss() as sct:
        all_match = True
        for i in range(1, len(sct.monitors)):
            mon = sct.monitors[i]
            mss_w, mss_h = mon["width"], mon["height"]
            api_info = monitor_info_list[i - 1]
            api_w, api_h = api_info["width"], api_info["height"]
            label = "主屏" if i == 1 else f"副屏 {i-1}"
            match = (mss_w == api_w) and (mss_h == api_h)
            if not match:
                all_match = False
            status = "[OK] 一致" if match else "[!!] 不一致"
            logger.info(f"  [{i}] {label}: mss={mss_w}x{mss_h}, WinAPI={api_w}x{api_h} -> {status}")

        if all_match:
            logger.info("所有显示器分辨率一致，DPI 设置正确！")
        else:
            logger.warning("分辨率不一致，DPI 缩放可能未正确处理！")

    logger.info("=" * 60)
    logger.info("【保存测试截图】")
    logger.info("=" * 60)

    with mss.mss() as sct:
        for i in range(1, len(sct.monitors)):
            mon = sct.monitors[i]
            shot = sct.grab(mon)
            img = np.array(shot)
            if img.shape[2] == 4:
                img_bgr = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
            else:
                img_bgr = img

            label = "main" if i == 1 else f"sub{i-1}"
            save_path = os.path.join(script_dir, f"test_screenshot_{label}.png")
            cv2.imwrite(save_path, img_bgr)
            h, w = img_bgr.shape[:2]
            logger.info(f"  [{i}] {label}: 截图尺寸={w}x{h}, 保存至 {save_path}")

    logger.info("测试完成！请检查截图是否完整清晰。")


# ============================================================
# 主程序
# ============================================================

if __name__ == "__main__":
    method1_image_recognition()

"""
Computer Use MCP Server - Powered by Qwen VL via SiliconFlow
Claude Code 做大脑思考决策，千问做眼睛视觉定位
"""

import base64
import io
import json
import os
from typing import Optional

import pyautogui
from mcp.server.fastmcp import FastMCP
from openai import OpenAI
from PIL import Image

# ============ 加载 .env ============
from pathlib import Path as _Path
_env = _Path(__file__).parent / ".env"
if _env.exists():
    with open(_env, encoding="utf-8") as _f:
        for _line in _f:
            _line = _line.strip()
            if _line and not _line.startswith("#") and "=" in _line:
                _k, _, _v = _line.partition("=")
                os.environ.setdefault(_k.strip(), _v.strip())

# ============ 配置 ============
VISION_API_KEY = os.getenv("VISION_API_KEY", "")
VISION_BASE_URL = os.getenv("VISION_BASE_URL", "https://api.siliconflow.cn/v1")
VISION_MODEL = os.getenv("VISION_MODEL", "Qwen/Qwen3-VL-30B-A3B-Instruct")

if not VISION_API_KEY:
    print("❌ 请设置环境变量 VISION_API_KEY 或创建 .env 文件")
    print("   cp .env.example .env  &&  填入你的 API Key")
    exit(1)

# ============ 安全设置 ============
pyautogui.PAUSE = 0.3  # 每个动作后暂停，避免太快
pyautogui.FAILSAFE = True  # 鼠标移到左上角可紧急停止

client = OpenAI(base_url=VISION_BASE_URL, api_key=VISION_API_KEY)
mcp = FastMCP("Computer Use (Vision)")


def _screenshot_b64() -> str:
    """截图并转为 base64 data URL"""
    img = pyautogui.screenshot()
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    b64 = base64.b64encode(buf.read()).decode()
    return f"data:image/png;base64,{b64}"


def _parse_json(content: str) -> dict:
    """从模型回复中解析 JSON（处理 markdown 代码块）"""
    content = content.strip()
    if content.startswith("```"):
        lines = content.split("\n")
        content = "\n".join(lines[1:])
        if content.endswith("```"):
            content = content[:-3]
        content = content.strip()
        if content.startswith("json"):
            content = content[4:].strip()
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        return {"error": "json_parse_failed", "raw": content}


# ============ MCP 工具 ============


@mcp.tool()
def screenshot() -> str:
    """截图并用千问分析屏幕内容。返回屏幕上所有可见元素的描述和位置。"""
    b64 = _screenshot_b64()
    resp = client.chat.completions.create(
        model=VISION_MODEL,
        messages=[
            {
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": b64}},
                    {
                        "type": "text",
                        "text": "描述这个屏幕上看到的所有内容。列出每个可见的UI元素（窗口、图标、按钮、输入框、文字等），并给出它们的近似位置（像素坐标）。简洁但全面。",
                    },
                ],
            }
        ],
        temperature=0.1,
        max_tokens=1500,
    )
    return resp.choices[0].message.content


@mcp.tool()
def locate(instruction: str) -> str:
    """用 AI 视觉在屏幕上找一个元素，返回它的精确坐标。

    Args:
        instruction: 描述要找到的元素。例如："Chrome 浏览器图标"、"搜索按钮"、"地址栏"
    """
    b64 = _screenshot_b64()
    resp = client.chat.completions.create(
        model=VISION_MODEL,
        messages=[
            {
                "role": "system",
                "content": """你是一个精准的屏幕定位助手。你会收到一张屏幕截图和一个查找指令。
只回复一个 JSON 对象，格式如下：
{"found": true或false, "element": "找到的元素描述", "x": 中心x像素坐标, "y": 中心y像素坐标, "confidence": "high/medium/low"}

如果没找到元素，found 设为 false，给出最可能的估计坐标。
坐标从屏幕左上角 (0,0) 开始计算。只输出 JSON，不要其他内容。""",
            },
            {
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": b64}},
                    {"type": "text", "text": f"在屏幕上找到这个元素：{instruction}"},
                ],
            },
        ],
        temperature=0.1,
        max_tokens=300,
    )
    result = _parse_json(resp.choices[0].message.content)
    return json.dumps(result, ensure_ascii=False)


@mcp.tool()
def click(x: int, y: int, button: str = "left", clicks: int = 1) -> str:
    """在指定坐标点击。

    Args:
        x: X坐标（像素）
        y: Y坐标（像素）
        button: 鼠标按键 "left" / "right" / "middle"
        clicks: 点击次数 1=单击 2=双击
    """
    pyautogui.click(x, y, button=button, clicks=clicks)
    return f"✅ {button}键 {'双击' if clicks == 2 else '单击'} ({x}, {y})"


@mcp.tool()
def type_text(text: str, interval: float = 0.05) -> str:
    """在当前光标位置输入文字（仅支持英文和数字）。

    Args:
        text: 要输入的文字
        interval: 按键间隔（秒）
    """
    pyautogui.typewrite(text, interval=interval)
    return f"✅ 输入: {text}"


@mcp.tool()
def type_chinese(text: str) -> str:
    """输入中文文字（通过剪贴板粘贴）。

    Args:
        text: 要输入的中文
    """
    import pyperclip
    pyperclip.copy(text)
    pyautogui.hotkey("ctrl", "v")
    return f"✅ 粘贴: {text}"


@mcp.tool()
def press_key(key: str) -> str:
    """按键盘按键或组合键。

    Args:
        key: 按键名，如 "enter" / "escape" / "ctrl+c" / "alt+tab" / "win"
    """
    keys = key.split("+")
    pyautogui.hotkey(*keys)
    return f"✅ 按下: {key}"


@mcp.tool()
def scroll(amount: int) -> str:
    """滚动鼠标滚轮。

    Args:
        amount: 正数向上滚，负数向下滚。通常 ±3 是一格
    """
    pyautogui.scroll(amount)
    direction = "上" if amount > 0 else "下"
    return f"✅ 向{direction}滚动 {abs(amount)}"


@mcp.tool()
def move_to(x: int, y: int) -> str:
    """移动鼠标到指定坐标（不点击）。

    Args:
        x: X坐标
        y: Y坐标
    """
    pyautogui.moveTo(x, y)
    return f"✅ 移动到 ({x}, {y})"


@mcp.tool()
def drag(x1: int, y1: int, x2: int, y2: int) -> str:
    """从起始坐标拖拽到目标坐标。

    Args:
        x1, y1: 起始坐标
        x2, y2: 目标坐标
    """
    pyautogui.moveTo(x1, y1)
    pyautogui.drag(x2 - x1, y2 - y1, duration=0.5)
    return f"✅ 从 ({x1},{y1}) 拖拽到 ({x2},{y2})"


@mcp.tool()
def screen_size() -> str:
    """获取屏幕分辨率。"""
    w, h = pyautogui.size()
    return f"{w} x {h}"


@mcp.tool()
def see_and_act(instruction: str) -> str:
    """看屏幕，自动识别元素并执行操作。适合简单的单步操作。

    例如："点击Chrome图标"、"在搜索框输入hello"、"按回车键"

    Args:
        instruction: 用自然语言描述要做什么
    """
    b64 = _screenshot_b64()
    resp = client.chat.completions.create(
        model=VISION_MODEL,
        messages=[
            {
                "role": "system",
                "content": """你是一个电脑操作助手。根据截图和指令，确定需要执行的操作。
只回复一个 JSON 对象：
{
    "action": "click" | "double_click" | "right_click" | "type" | "press" | "scroll" | "move",
    "x": 像素X坐标（点击/移动时需要）,
    "y": 像素Y坐标（点击/移动时需要）,
    "text": "要输入的文字或按键名",
    "scroll_amount": 滚动量（正=上，负=下）,
    "description": "简要描述你在做什么"
}

坐标必须精确。只输出 JSON，不要其他内容。""",
            },
            {
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": b64}},
                    {"type": "text", "text": instruction},
                ],
            },
        ],
        temperature=0.1,
        max_tokens=300,
    )
    action = _parse_json(resp.choices[0].message.content)

    if "error" in action:
        return f"❌ 解析失败: {action.get('raw', '')}"

    act = action.get("action", "")
    desc = action.get("description", str(action))

    try:
        if act == "click":
            pyautogui.click(action["x"], action["y"])
        elif act == "double_click":
            pyautogui.doubleClick(action["x"], action["y"])
        elif act == "right_click":
            pyautogui.rightClick(action["x"], action["y"])
        elif act == "type":
            if action.get("text"):
                # 如果包含中文，用粘贴方式
                if any("一" <= c <= "鿿" for c in action["text"]):
                    import pyperclip
                    pyperclip.copy(action["text"])
                    pyautogui.hotkey("ctrl", "v")
                else:
                    pyautogui.typewrite(action["text"])
        elif act == "press":
            if action.get("text"):
                keys = action["text"].split("+")
                pyautogui.hotkey(*keys)
        elif act == "scroll":
            if action.get("scroll_amount"):
                pyautogui.scroll(action["scroll_amount"])
        elif act == "move":
            pyautogui.moveTo(action["x"], action["y"])
        else:
            return f"❌ 未知操作: {act}"

        return f"✅ {desc}"
    except Exception as e:
        return f"❌ 执行失败: {desc} — {str(e)}"


if __name__ == "__main__":
    print("🚀 Computer Use MCP Server 启动中...")
    print(f"   模型: {VISION_MODEL}")
    print(f"   屏幕: {pyautogui.size()}")
    mcp.run()

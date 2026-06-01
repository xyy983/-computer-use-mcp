# Computer Use MCP Server

让 Claude Code 获得"眼睛"和"手"——用任意多模态模型驱动桌面自动化。

**Claude Code（大脑） → 千问/GPT-4V/Gemini（眼睛） → PyAutoGUI（手）**

## 工作原理

```
用户: "打开 Chrome 搜索猫咪图片"
        │
        ▼
Claude Code 分解任务:  ① 找到 Chrome 图标  ② 双击  ③ 找到地址栏  ④ 输入网址
        │
        ▼  (每个步骤)
Claude 调用 MCP 工具 →  截图 →  千问看截图找坐标 →  PyAutoGUI 执行点击/输入
        │
        ▼
用户看到鼠标自动移动、点击、输入，就像魔法 🪄
```

## 为什么用 MCP 而不是纯 API？

| 方案 | Claude 的职责 | 视觉模型的职责 | 优势 |
|------|-------------|-------------|------|
| 纯 API Computer Use | 决策 + 看截图 | (无) | 简单 |
| **本方案 (MCP)** | **决策 + 编排** | **看截图 + 输出坐标** | **更便宜、模型选择自由** |

**关键思路**：Claude 擅长推理和规划，千问/GPT-4V 擅长视觉定位，各取所长。而且千问 API 比 Claude 便宜得多。

## 功能

| 工具 | 说明 |
|------|------|
| `screenshot` | 截图 + AI 分析屏幕内容 |
| `locate` | 用自然语言找到元素 → 返回精确坐标 |
| `see_and_act` | 一步到位：看屏幕 → 识别 → 执行 |
| `click` | 点击指定坐标 |
| `move_to` | 移动鼠标 |
| `drag` | 拖拽 |
| `type_text` | 输入英文 |
| `type_chinese` | 输入中文（自动走剪贴板） |
| `press_key` | 按键 / 组合键（ctrl+c, alt+tab 等） |
| `scroll` | 滚轮滚动 |
| `screen_size` | 获取屏幕分辨率 |

## 快速开始

### 1. 安装依赖

```bash
pip install mcp pyautogui mss pillow openai
```

### 2. 配置 API Key

支持任何 **OpenAI 兼容接口** 的多模态模型服务商：

```bash
# SiliconFlow（国内，千问系列）
export VISION_API_KEY=sk-xxx
export VISION_BASE_URL=https://api.siliconflow.cn/v1
export VISION_MODEL=Qwen/Qwen3-VL-30B-A3B-Instruct

# OpenAI
export VISION_API_KEY=sk-xxx
export VISION_BASE_URL=https://api.openai.com/v1
export VISION_MODEL=gpt-4o

# 其他兼容服务商同理
```

### 3. 配置 Claude Code

在项目根目录（或 `~/.mcp.json`）创建 `.mcp.json`：

```json
{
  "mcpServers": {
    "computer-use": {
      "command": "python",
      "args": ["C:\\Users\\xxx\\computer-use-mcp\\server.py"],
      "env": {
        "VISION_API_KEY": "sk-xxx",
        "VISION_BASE_URL": "https://api.siliconflow.cn/v1",
        "VISION_MODEL": "Qwen/Qwen3-VL-30B-A3B-Instruct"
      }
    }
  }
}
```

### 4. 重启 Claude Code

重启后 Claude Code 会提示你批准 MCP Server，选择 Allow。

### 5. 开始使用

在 Claude Code 中直接说人话：

```
"打开桌面上的 Chrome 浏览器"
"搜索 Python 教程"
"打开记事本，写一段测试文字"
"帮我把这个文件夹里的图片全部缩小"
```

## 推荐模型

| 模型 | 服务商 | 坐标精度 | 速度 | 价格 |
|------|--------|---------|------|------|
| Qwen3-VL-30B-A3B-Instruct | SiliconFlow | ⭐⭐⭐⭐ | 快 | 便宜 |
| Qwen3-VL-32B-Instruct | SiliconFlow | ⭐⭐⭐⭐⭐ | 中 | 中等 |
| GPT-4o | OpenAI | ⭐⭐⭐ | 快 | 贵 |
| Gemini 2.5 Pro | Google | ⭐⭐⭐⭐ | 快 | 中等 |

## 架构

```
┌─────────────────────────────────┐
│         Claude Code CLI         │
│  ┌───────────────────────────┐  │
│  │   用户说"打开Chrome"      │  │
│  │         ↓                │  │
│  │   Claude 规划步骤        │  │
│  │         ↓                │  │
│  │   调用 MCP 工具          │  │
│  └──────────┬───────────────┘  │
└─────────────┼──────────────────┘
              │ MCP 协议 (stdio)
┌─────────────┼──────────────────┐
│             ▼                  │
│    Computer Use MCP Server     │
│  ┌───────────────────────────┐ │
│  │ locate("Chrome图标")     │ │
│  │   → 截图                 │ │
│  │   → 发给千问VL           │ │
│  │   → 返回坐标 (150, 300)  │ │
│  └───────────┬───────────────┘ │
│              │                 │
│  ┌───────────▼───────────────┐ │
│  │ click(150, 300)          │ │
│  │   → pyautogui 执行点击   │ │
│  └───────────────────────────┘ │
└────────────────────────────────┘
```

## 安全提醒

- `pyautogui.FAILSAFE = True`：鼠标移到屏幕左上角可紧急停止
- 所有操作在 Claude Code 中可见、可中断
- API Key 走环境变量，不会提交到仓库
- 建议在虚拟机或备用电脑上测试，避免误操作

## DIY：换你自己的模型

只需修改环境变量三条：

```bash
VISION_API_KEY=你的key
VISION_BASE_URL=https://你的API地址/v1
VISION_MODEL=模型名
```

任何支持 OpenAI Vision API 格式（`image_url` + `text`）的多模态模型都能用。

## License

MIT

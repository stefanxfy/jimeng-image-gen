# jimeng-image-gen

即梦 AI 图片生成工具 Skill，支持火山引擎官方 API 和本地 free 服务两种调用方式。

## 安装

### 方式一：从 SkillHub 安装（推荐）

```bash
skillhub_install install_skill jimeng-image-gen
```

### 方式二：克隆到本地

```bash
# 克隆仓库
git clone https://github.com/stefanxfy/jimeng-image-gen.git ~/.qclaw/skills/jimeng-image-gen

# 或克隆到自定义路径后配置
```

---

## 前置要求

### Official 模式（推荐）

- 火山引擎 AK/SK，保存到 `~/.qclaw/volcengine-credentials.json`：

  ```json
  {
    "ak": "YOUR_AK",
    "sk": "YOUR_SK"
  }
  ```

- volcengine SDK（从 GitHub 克隆到 Python site-packages）：

  ```bash
  git clone https://github.com/volcengine/volc-sdk-python.git /tmp/volc-sdk-python
  cp -r /tmp/volc-sdk-python /Applications/Python\ 3.11/ --clobber
  # 或复制到你的 site-packages 目录
  ```

- Python 依赖：

  ```bash
  pip3 install pytz pycryptodome requests
  ```

### Free 模式

- jimeng-free-api 服务部署在 `~/jimeng-api`，端口 **8001**
- Cookie 保存在 `~/jimeng-api/config.json` 的 `cookie` 字段
- Cookie 有效期 1-3 天，过期后运行以下命令刷新：

  ```bash
  python3 ~/.qclaw/skills/jimeng-image-gen/scripts/update-cookie.py
  ```

---

## 使用方法

```bash
python3 '<SCRIPT_PATH>/scripts/generate.py' \
  --prompt="图片描述（中文即可）" \
  --output="/path/to/output.png"
```

### 参数说明

| 参数 | 必填 | 说明 |
|------|------|------|
| `--prompt` | 是 | 图片描述文本 |
| `--output` | 是 | 输出图片路径 |
| `--mode` | 否 | `official`（默认）或 `free` |
| `--req-key` | 否 | 官方 API 模型标识，默认 `jimeng_t2i_v40` |
| `--ratio` | 否 | 宽高比（free 模式），如 `1:1`、`16:9`，默认 `1:1` |
| `--resolution` | 否 | 分辨率（free 模式）：`1k`、`2k`、`4k`，默认 `2k` |
| `--negative-prompt` | 否 | 反向提示词（free 模式） |
| `--model` | 否 | 模型名称（free 模式），默认 `jimeng-3.0` |
| `--timeout` | 否 | 超时时间（秒），默认 120 |

### 官方 API 支持的模型

| req_key | 说明 |
|---------|------|
| `jimeng_t2i_v40` | 即梦 4.0 文生图（默认）✅ |
| `jimeng_high_aes_general_v21_L` | 高美感通用 V2.1 |
| `jimeng_high_aes_i2i_v21` | 高美感图生图 V2.1 |

---

## Prompt 编写规则（必读）

### ✅ 正确写法

- **用中文自然语言描述颜色**：`米白色背景`、`暖橙色高亮`
- **末尾必须追加防污染后缀**（防止图片出现多余文字/水印）：

  ```
  无任何文字或数字或字母出现在图片角落边缘，无水印文字，无比例标注，无版本号
  ```

### ❌ 禁止写法

- **hex 色值**：`#F5F0E8`、`#E8A85C` → 即梦会当文字渲染到图片上
- **比例数字**：`16:9`、`4:3`、`21:9` → 可能触发模型在图上标注比例
- **版本号/编号**：`v2`、`v3`、`No.1` → 可能被渲染到图片上

### 正确示例

```
左右双栏对比信息图，米白色背景，左侧灰色区域标题"过去"列出精通Java熟悉MySQL了解Redis，右侧暖橙色区域标题"现在"列出能定义清楚需求懂业务全链路会用AI工具提效10倍，中间橙色箭头从左指向右，底部圆角框写"会写代码只是入场券"，无人物扁平化专业信息图，无任何文字或数字或字母出现在图片角落边缘，无水印文字，无比例标注，无版本号
```

---

## 示例

### Official 模式

```bash
python3 ~/.qclaw/skills/jimeng-image-gen/scripts/generate.py \
  --prompt="中文信息图风格，米白色背景，极简数据可视化设计，中文文字标签，扁平化布局，无人物，圆角矩形高亮框，专业PPT演示文稿美感，无任何文字或数字或字母出现在图片角落边缘，无水印文字，无比例标注，无版本号" \
  --output="./output.png"
```

### Free 模式

```bash
python3 ~/.qclaw/skills/jimeng-image-gen/scripts/generate.py \
  --mode free \
  --prompt="三车道扇形信息图，米白色背景，上车道灰色写'继续卷技术栈'，中车道暖橙色写'用AI加速做产品'带向上箭头，下车道深橙色写'跳出技术圈找新赛道'带星星标记，底部圆角框写'破局不一定在技术局内'，无任何文字或数字或字母出现在图片角落边缘，无水印文字" \
  --output="./output.png" \
  --ratio="16:9" \
  --resolution="2k"
```

---

## 配色参考

| 用途 | 自然语言写法 |
|------|-------------|
| 底色/背景 | 米白色 / 奶油色 |
| 次要/过去/常规 | 浅灰色 / 灰色 |
| 重点/现在/推荐 | 暖橙色 / 亮橙色 |
| 核心观点/最佳选择 | 深橙色 / 浓橙色 |

---

## 常见问题

| 问题 | 处理方式 |
|------|---------|
| 图片出现 hex 色值文字 | prompt 中写了 #XXXXXX，改用中文颜色描述重新生成 |
| 图片出现多余文字/水印 | prompt 有比例数字或缺少防污染后缀，加后缀重新生成 |
| `Unauthorized` | Cookie 失效（free）或 AK/SK 错误（official） |
| 积分用尽 | 切换 official 模式（按量计费）或等次日刷新 |
| 批量生成卡住 | 改为单张串行生成，每张独立调用 |

---

## 踩坑记录

- hex 色值会被当文字渲染 → 全部改用中文自然语言描述颜色
- prompt 包含比例数字会触发模型在图上标注 → 禁止比例数字 + 末尾加防污染后缀
- 批量脚本可能卡住 → 建议单张串行生成，先做 1 张样张确认效果
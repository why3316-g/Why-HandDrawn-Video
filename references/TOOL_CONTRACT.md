# 工具与环境约定

## 必备
| 项 | 要求 | 检查 |
|---|---|---|
| 单包来源 | 手绘引擎必要子集与人物检查器；花叔/封面方法已整理为包内参考，只有一个 Skill 入口 | verify_bundle / env_check |
| Python | 3.10+，numpy、Pillow（骨架提取自带实现） | env_check |
| uv + playwright + Chromium | 渲染引擎用 `uv run --no-project --with playwright` | env_check |
| ffmpeg / ffprobe | 混音、抽帧、探测 | env_check |
| 字体 | 引擎自带 LXGWWenKai-500.woff、NotoSansSC-500.woff；封面优先使用包内 `assets/fonts/NotoSansSC-VF.ttf`，无需预装系统字体 | env_check / smoke_test |
| 生图 | 按执行工具分流：Claude 与 WorkBuddy 调用当前安装并已登录的 Codex CLI（`codex`，Windows 用 `codex.cmd`）；Codex 使用自身内置生图工具；**Gemini Antigravity 默认使用自身内置的 `image-generator` 子代理生图**；三条路径都不换渠道 | Claude/WorkBuddy 走 CLI 检查；Codex 与 Antigravity 使用各自内置能力 |
| 火山配音凭证 | `.private/volcengine.env`，只按名读取 | — |
| 全文配音 | `scripts/audio/generate_candidate.py` + `upstream/openmontage-audio/`；requests 运行库 | env_check --production |
| 独立转录 | faster-whisper + small 模型或 `HDV_ASR_MODEL` 指定本机模型 | env_check --production |

空工作区由 new_project.py 先建同步规则再建项目，不要求携带原来的项目仓库。音乐先读本工作区覆盖库，否则使用随包库；公开分享版不含原三首歌，需要接收者登记自己的授权音乐。默认预检仅检查包与渲染依赖；正式制作另跑 `--production`，△ 不是全流程就绪。

## 能力分级
- **Codex CLI 生图模型（2026-12-02 用户授权自动校正）**：调用 Codex CLI 生图前，脚本必须先读 `config.toml` 顶层 `model`，**只认 `gpt-6-luna`**。
  - 已是 `gpt-6-luna`：直接生图。
  - 不是（terra / sol / astra / pro 等）：**自动把顶层 `model` 改回 `gpt-6-luna` 再继续生图**。改前备份为 `config.toml.bak-<YYYYMMDD-HHMM>-before-luna`，只改顶层这一行，其余字段、注释、段、BOM、换行原样保留，改完读回校验。
  - 校正动作必须写入 `qc/IMAGEGEN_LOG.md` 与 `qc/imagegen-run.json`（原模型、改后模型、备份文件名），并在当轮回复里告知用户一句。
  - 仍然**不**传 `-m` / `--model` / profile，也不改 `model_reasoning_effort` 等其他字段。
  - 闸门实现在 `scripts/codex_model.py`，`gen_sprites.py` 与 `make_cover.py` 已接入。校正失败（无写权限、格式异常、找不到文件）就停止生图并报告，不带未知模型生图。只想查不改时用 `gen_sprites.py --no-fix-model` 或 `codex_model.py --no-fix`。
  - 背景：2026-10-16 用 pro 生图、2026-12-02 用 sol 生 23 张图，两次都在几十分钟内打满用量额度；12-02 那次只出了 17 张。
- **Claude / WorkBuddy**：必须能从当前环境调用已安装的 Codex CLI；有 Python 等运行依赖后跑完整 SOP。不得切换到 Claude 或 WorkBuddy 自带的生图工具。
- **Codex**：用 Codex 内置生图工具；先运行 `gen_sprites.py --emit-only` 生成提示词，再逐张通过内置工具生图并保存到提示词指定路径。不得为了生图改走 Codex CLI。
- **Gemini Antigravity（2026-10-26 新增）**：生图默认用 Antigravity 内置的 **`image-generator` 子代理**（基于 Antigravity 自带的图像生成服务），不调用 Codex CLI，也不换用 Antigravity 之外的图像服务。做法与 Codex 内置路径一致：先 `gen_sprites.py --emit-only --emit-tool "Antigravity image-generator 子代理"` 导出提示词，再逐张把该镜头 `qc/imagegen-run.json` 的 `ref` 全部作为参考图交给子代理，图存到提示词指定路径。只把这个子代理当生图执行者：提示词、参考图、画风与验收一律按本 Skill，不让它改写角色、镜头或画风要求。宽高比按提示词里的 landscape 3:2 传入（子代理只接受宽高比，不接受像素尺寸），不传分辨率参数。
- **指定生图渠道不可用**：Claude / WorkBuddy 无法调用当前 Codex CLI，Codex 内置生图工具不可用，或 Antigravity 的 `image-generator` 子代理不可用（未配置、额度耗尽、调用失败）时，停止生图并报告缺失项；不得静默改用其他渠道。只有用户明确要求更换生图渠道时才调整路径。
- **制作环境不可用**：没有 Python 或浏览器渲染环境时，停下并报告具体缺项，不假装完成。

Codex 与 Antigravity 的内置生图路径下，图像必须保存到提示词中指定的项目相对路径。生成后登记实际工具/可获得的版本信息、提示词、参考图、调用方式、对应原文与输出 SHA-256，并按本 Skill 逐图验收。不得把仅导出的提示词记作已完成生图。

## Windows 注意
- Python 路径用 `E:/...`，不用 `/e/...`；每个脚本（尤其 `mix_audio.py`、`make_cover.py`）都先设置 `PYTHONUTF8=1`、`PYTHONIOENCODING=utf-8`；`PLAYWRIGHT_BROWSERS_PATH` 指向本机浏览器目录（脚本会自动设置）。
- 大文件用写文件工具，不用超长 heredoc。
- 渲染前 `new_project.py` 会给项目内引擎副本打补丁（UTF-8 读取、本地服务队列、失败请求日志）；补丁断言上游代码模式，上游变了会报错而不是静默跳过。

## 跨 AI 工具通用执行（2026-10-28）
- 新规范的所有环节都落成了脚本和图片：`measure_panels.py`（量图）、`build_composition.py`（构图记录）、`check_composition.py`（构图检测）、`self_check.py`（渲染前/成片后自检与联系表）。Claude Code、Codex、WorkBuddy、Gemini Antigravity 等工具只需能运行 Python 脚本并查看图片，流程完全一致，没有任何工具专属步骤。
- 工具无法查看图片时：把联系表路径交给用户或说明无法目检，停在自检步骤，不以"脚本通过"代替目检，也不跳过。
- 子智能体不是流程必需：自检脚本加制作者逐张看联系表即视为完成独立审片；各工具的子智能体/第二模型复核仅在用户要求时使用。
- 不得因为某工具不会用某个命令就改写检查、手搓替代脚本或跳过闸门；缺能力就停下报告。

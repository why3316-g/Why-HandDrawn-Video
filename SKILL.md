---
name: why-handdrawn-video
description: 把标题和口播稿制作成白纸线稿、橙色强调、马克笔逐笔手绘视频；支持视频号竖屏案例与网站16:9宽屏讲解，文章可改编锁稿或按用户要求原文直转。不用于其他画风。
---

# Why-HandDrawn-Video

只用本包完成现有固定手绘工作流；保持已批准的画风、剪辑和声音。标题正文逐字锁定，受众/平台/目标/口吻不清时先确认。运行软件由 `env_check.py --install` 自动补齐；配音密钥、生图渠道与账号按 README.md 配置。

**生图模型闸门（强制）**：走 Codex CLI 生图时，脚本先确认它的默认模型是 `gpt-6-luna`；已经是就直接生图，不是（terra / sol / astra / pro 等）就自动把 `config.toml` 备份为 `config.toml.bak-<时间>-before-luna`、把顶层 `model` 改回 `gpt-6-luna` 再生图（2026-12-02 用户授权）。原模型、改后模型与备份文件名要写进 `qc/IMAGEGEN_LOG.md` 和 `qc/imagegen-run.json`；校正失败（无写权限、格式异常、找不到文件）停下不生图。始终不传 `--model`、不改其他配置项；只想查不改用 `gen_sprites.py --no-fix-model`。细则见 `references/TOOL_CONTRACT.md`。

用户提供的稿件视为已确认的事实输入，不另审真实性、不索要证明。预检只报告制作环境与配置；“已验证/未验证”仅指制作质量与验收。保留原稿保真检查，不增编情节、效果或证据。

## 画幅与输入

默认 portrait（1080×1920），网站宽屏讲解用 landscape（1920×1080）；新建时加 `--mode landscape`。宽屏先读 `references/LANDSCAPE_SPEC.md`，它覆盖竖屏专属坐标、封面构图与案例题材限制，其他画风、声音与审核规则共用。文章先留存源文；用户明确要求原文件直转时直接锁定原文，否则改编为讲解稿并经用户确认后锁定。网站只是渠道，实际受众按稿件决定。

## 开始

读取 `references/PIPELINE_SOP.md`，运行 `python <skill>/scripts/env_check.py --install`（自动安装缺失的运行依赖、不需要逐项征求同意）并告诉用户结果；正式制作再用 `--production` 检查服务配置。缺项先处理，检查失败不能继续冒充完成。

按 SOP 执行，声音锁定、人物逐图与封面审核、最终成片确认处必须等待用户；已明确的决定沿用。配乐由执行工具从已授权库自动选择，不设挑曲闸门。独立审片不得省略，默认由 `self_check.py` 加制作者逐张看联系表完成（见下文「排字测量与一次成片交付」）。

**声音闸门（强制）**：第 3 步生成全文配音并跑完 `check_voice.py` 后，向用户发试听消息（音频绝对路径、音色与选择理由、时长、红/黄项逐条），然后**结束本轮回复，等用户试听**；等待期间不做第 4 步及之后的任何事（不写表演表、不出封面底稿、不生图）。用户在对话里明确说通过/锁定后，运行 `python <skill>/scripts/lock_voice.py --audio <mp3> --user-says "<用户原话>"` 记录；没有这份记录，`gen_sprites.py` 和封面生图拒绝运行。用户没明确说通过时，不得自行运行 lock_voice.py。

**制作中不改工作流**：做视频时，原则上不得修改本 Skill 的任何内容（SKILL.md、references、scripts、template、assets），也不得改写项目里复制来的 `design/hdv/`、`engine/` 代码，或另写脚本绕过、替代包内检查。确需修改时立即停下，向用户说清：为什么要改（遇到什么问题、证据）、改什么（哪些文件、具体内容）、具体方案、对其他视频的影响和风险、不改的话有什么替代做法；用户明确回复同意修改后才能动手。批准前该视频停在当前步骤。

可选扩展：用户若在视频工作区放了自己的人物/服饰/版式参考图，并在 `design/cast.json`、`design/shots.json` 登记，则生图时必须真实附加并记录；参考图只定身份或服饰，不直接入镜，脸/发型/表情每镜头重设。没有扩展包时按 `references/workspace/CHARACTER_VISUAL_STANDARD.md` 的通用人物规范设计，references 里提到的品牌人物、妈妈/老师服饰、固定版式等条款仅在对应素材存在时适用。

每块画板 3–7 秒为目标，2.5 秒为硬下限、8.0 秒为硬上限；拆分必须跟随口播里的动作、情绪或信息转折。每张分镜图都登记源图已有物件和代码新增物件，圈/叉/勾/箭头必须写明对应原文短语及具体含义。渲染验收逐板检查过程节奏、源图重复物件、遮挡和符号误义；只看完成帧或开头自动检测通过不能放行。

`<skill>` 为本文件夹；`new_project.py <短名> --workspace <视频工作区>` 可初始化空目录。项目内记录 BRIEF、STATUS、来源与版本，不覆盖旧产物。

## 按环节读取唯一规范

| 环节 | 必读 |
|---|---|
| 动画方法、引擎与事件表 | `references/ENGINE_GUIDE.md`、`STYLE_SPEC.md`、`LAYOUT_LIBRARY.md`；节奏手感与易错点见 `WHITEBOARD_GRAMMAR_Y3.md`、`CRAFT_LESSONS.md`（公开版不带样板案例，事件表写法见这些文件与 `template/design/film.py`） |
| 关键词圈画 | `references/RING_STYLE.md`：仅 02 常规默认、03 强调关键结论；01 停用。使用随包原笔迹与对应 ring 样式，并检查断口起笔和收尾 |
| 网站宽屏、文章改口播、网站交付 | `references/LANDSCAPE_SPEC.md`（仅 landscape） |
| 开头与画板安全 | `references/OPENING_SPEC.md` |
| 全文配音（火山或免费微软）与私密配置 | `references/workspace/AUDIO_STANDARD.md` |
| 人物表演、用色与复用 | `references/workspace/CHARACTER_VISUAL_STANDARD.md`、`PROMPT_PACK.md`；有自己的参考图扩展包时按其说明使用 |
| 封面 | `references/COVER_SPEC.md`、`COVER_ART_DIRECTION.md` |
| 音乐与混音 | `references/AUDIO_MIX.md` |
| 逐项验收与独立审片 | `references/CHECKLISTS.md`、`PROMPT_PACK.md` 的审片任务 |
| 环境、工具分流与迁移 | `references/TOOL_CONTRACT.md`、`README.md` |

所有参考路径从本包根解析，同目录短名从 references/ 解析。不加载另一个 Skill；来源子集只作技术实现，不能覆盖本包专用规则。超出固定能力时按 ENGINE_GUIDE 的改编规则沟通，不静默换供应商或画风。

完成须具备全部自动检查、实际画面/声音核验、独立审片和用户确认。交付给成片绝对路径、版本、已验证与未验证项。技术测试音调/参考图不算真实作品审核。

## G端机构宣传片

学校、教育局、企业等官网宣传片用content_type=institutional_promo；默认儒雅逸辰2.0（yichen）、语速0与正式播音指令，封面用正式机构宣传片风格，正文仍手绘。唯一细则见references/INSTITUTIONAL_PROMO.md；本节覆盖其他段落旧默认，仅限机构宣传片。用户明确要求原文直接做视频时不得强制改写；明确要求先看静态图可先出美术预览，不伪造全文锁音、不进入动画渲染。

## 宽屏独立风格
landscape先读references/LANDSCAPE_LOGIC.md：全文关系策划与真实原件检索，穿插居中人物、居中逻辑/说明及左右讲解；手部按 references/HAND_POOL.md（公开版不带素材池图片，退回 assets/marker-hand-landscape-v01.png 短手），袖口原样收口、后方留白，不加左侧装饰竖色条。portrait竖屏保留自身风格与实现。

## 排字测量与一次成片交付（2026-10-28，强制）

- 排字前先 `scripts/measure_panels.py` 量图，逐板写 `design/layout-plan.json`，再 `build_composition.py`；窄人物移一侧、字写另一侧空区，全片同一左栏会被 `check_composition.py` 拦下。详见 `references/EDITING_COMPOSITION.md` 第 9 节。
- 按成品标准一次做完：渲染前 `self_check.py --stage pre` 并逐张看联系表、`--ack-viewed` 记录；成片后 `self_check.py --stage post --video <成片>`；机器项全部通过、联系表看完，才把成片和 `qc/self-check.md` 交给用户。不得把未自检的初稿交给用户审。用户闸门只有声音锁定、人物+封面审核、最终确认。
- 所有 AI 工具（Claude Code、Codex、WorkBuddy、Antigravity 等）同样执行；只靠脚本和图片，无工具专属步骤。


## 干货逻辑讲解
方法、清单、步骤类视频须按 references/KNOWLEDGE_EDITING.md 先做总览和总结卡，组织三层文字与语义进度导航，核对完整可读时间与阅读停留。方法段导航是取消常驻标题的例外，不恢复旧片名组件。

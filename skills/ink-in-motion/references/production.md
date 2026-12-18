# 制作与恢复

## 默认使用 LibTV CLI（`libtv`）

1. 确认确需生成。用户只要故事或改现有字幕时，直接完成本地工作。明确要求手动时直接给手动包。其他生成请求先检查 LibTV CLI 已登录（`libtv account info`）且有生成能力（`libtv model search --type video`）。只有分析工具不算可用。用 CLI 实际暴露的字段为准，不凭名称猜接口。
2. 未安装时按仓库 `skills/libtv-cli/scripts/install.md` 一键安装；未登录时提示 `libtv login web` 在浏览器完成登录。登录后重新检查。当前回合同时完成手动包，跳过其他付费服务。不要求用户贴密钥。
3. 先确认本次是否要生成视频。新片默认 HappyWan（`happywan`，720P，横版 1280×720，竖版 720×1280）。用户明确选择「精品版」或「可灵 4.5」时，用可灵 4.5（`kling-v4-5`，1080p）。精品版仅变更视频模型和对应分辨率。单说「精致一点」、更换题材、只改题字均不触发升级。续片优先维持已有模型与画幅，保留已验收的镜头。
   - 用户另指定模型、预算、画质或排除项时，以这些约束为准。先用 `libtv model <modelKey>` 拉取实际 schema 验证输入模式、分辨率、声音和时长。若要求精品版又限定 720p，或所选模型缺失，给出可用选项，未选定前交付可用素材和手动包。LibTV CLI 无独立报价接口，费用以平台账单为准，不把历史报价写死。
   - 说明拟用模型、片长和分辨率后再生成。仅上传获准使用且必要的素材。任务标识与状态由 task.py 写入各任务目录的 job.json，按原 nodeKey 查状态和下载，核对实际文件。连接中断时不盲重投，保留已完成片段，未完成部分给手动包。

## 相邻镜头如何接续

- 跨工艺时对照[材质融合](material.md)检查底图和实际提交的提示词。对齐形体、位置、动作和出入方向，避免把原来的表面写进全片身份描述。首尾帧可控时，复杂变化优先用半程图作共用端点，简洁变化允许在段内完成。先核对真实触点、混合态及下一镜开头的新材料，再批量续拍。
- 普通连续动作可共用同一静帧。最后动作需要自由展开时可只给首帧。明确要求独立镜头时跳过锁帧。缺少交接图时从已有镜头挑清晰帧，或在自然遮挡处接同方向动作。
- 分段输出若在端点停步，逐帧检查两侧，裁掉重复与低动量帧，按实际动作轻调各段时长、同步蹄声和接触声。保留刻意的停顿和片尾阅读时间。动作本来连贯就直接接。核对成片总帧数，45 秒 × 24 fps 应为 1080 帧。段数、动物、工艺和题字都由本片决定。

## 手动包

计划中有视频时默认 `model: happywan` 与 `resolution: 720p`。精品版可用 `tier: premium`。另选模型写入实际型号和分辨率，只有底图时跳过视频模型选择。

根据本片写一个 UTF-8 JSON 计划。用 `python3 "$S/scripts/manual.py" plan.json 新目录` 生成手动包，S 是本技能目录。格式见 [手动包工具](../scripts/manual.py)。交付一页时间表、每张图与逐段视频的独立可复制提示词、相邻镜头用图对应关系、动作、声音和片尾要求。附上允许交付的现有底图。没有图片时用文字描述构图、角色、光位和运动方向，标明待生成的图。选用材质融合时，变化过程写入对应 shots 的 prompt，底图状态写入对应 frames，避免只写在说明里。平台不支持尾帧时可用清晰末帧续拍，接触过程保持可见。只要单段或只要底图时按范围交付，省略无关环节。无法写文件时直接在对话中列出。只交材料不声称生成成功。用户带回视频后走下文拼接。

需要复用现成片尾时，可在手动计划中加 `"reuse_tail": {"source":"原片.mp4","fps":24,"start":856,"frames":224}`。要求素材与成片同一整数帧率，起帧从 0 计。`seconds` 仍为完整片长，`shots` 只列新生成段。工具给出剪辑帧数，不读取或裁切素材。先核实原片时长、音画和交接点。无保留段就省略这个字段。

## 仅明确要求使用本机 CLI 时

以下命令在新的影片工作目录运行。S 指向实际安装目录。Python 3.10+、FFmpeg、ffprobe、curl、LibTV CLI。finish.py 另需 Pillow 和 fc-match，可改传本地字库路径。macOS 已测试行楷与 Helvetica Neue。已选择 CLI 时可用下文的独立运行命令，避免系统 Python 与既有 Pillow 版本不一致。验证命令为 `env -u PYTHONPATH uv run --no-project --python 3.13 "$S/scripts/finish.py" --help`。在没有 uv 且 Pillow 可用的环境可用 python3 直接运行。不要把登录密钥写入 Skill、提示词、截图或交付包。

```sh
S="$HOME/.openclaw/skills/ink-in-motion"
for model in mj-v8.2 lib-image-2.6-s happywan kling-v4-5
do
  ~/.libtv/libtv model "$model"
done
```

只查本次需要的模型。先检查模型代号、时长、分辨率、参考角色与登录。若服务改名，核对同版可用 ID 并更新脚本映射。指定的模型不可用时保留底图、分镜、提示词与报价信息，说明具体阻塞，不暗换引擎。已有本地影片只需后期时跳过以上网络步骤。

## LibTV 实战坑清单（2026-12-19 首次全链路实战验证）

以下问题均在真实跑片过程中踩到并验证了修复方式。用 CLI 生成前先过一遍：

1. **图生图必须显式声明模式**。MJ/图片节点挂参考图入边时，必须设 `-s modeType=image2image`，否则校验直接拒绝（报「图片生成节点须为图生图模式」）。HappyWan 首尾帧同理：`-s modeType=frames2video`。
2. **模型参数用名字不用 key**。`-s model=` 只接受 modelName（如 `Style Image V8.2`、`HappyWan`），传 modelKey（`mj-v8.2`）会报错。
3. **`node create` 返回字段是 `newNodeKey`**，与查询/更新用的 `nodeKey` 不同名。状态机兼容两者，否则断线恢复失效。
4. **假提交高发**：`node create --run` 偶发节点建好但生成未受理（无 taskId、不扣费、URL 恒空）。解法：对已有节点单独执行 `libtv node <nodeKey> --run` 重触发，数秒内必有响应。job.json 停在 submitting 且无 taskId 时先查节点再决定重投。
5. **结果抓取只认对应格式**：视频任务的递归 URL 抓取只接受 mp4/mov；否则上传的参考图 PNG/JPG 会被误当结果下载成假 mp4。图片任务同理排除 mp4。
6. **MJ 固定 count=4**，不传会被拒（params.count=1 超出范围）。一次出四张候选，逐张选优。
7. **标称时长 ≠ 实拍时长**：单段 8s 实际 8.042s（多出交接帧）。拼接前必须 ffprobe 每段真实帧数，按实帧数分配「秒数=路径」，由 assemble.py 校验，直接按容器时长加会偏长。
8. **画布绑定跟随目录**：`libtv upload` / `node` 读取当前目录 `.libtv/project.json`。任务目录各自绑定专属画布，跨目录操作要显式传 `-p <uuid>`。相对路径素材在子目录执行时会失效，一律传绝对路径。
9. **身份漂移防御**：长链路多关键帧时，链式参考（每张挂上一张）会累积漂移，几帧后动物可能变物种。正确姿势：所有关键帧都直挂 K0 原图作身份参考 + 提示词逐字锁定身份特征（角形/材质/花纹），每张出图后先验收再串下一张。
10. **笔路库仅覆盖原系列 14 字**（assets/ink/xingkai.json：一跃生花云上鹤舞朝阳金猪纳福）。新题字用 `--by-character` 逐字显字模式降级，或手写 --paths JSON 补笔路。
11. **CLI 无报价接口**：`--quote` 只输出本地计划，费用以平台账单为准；「积分未扣」往往意味着假提交（见第 4 条），不是价格为零。
12. **QC 前置到底图层**：底图不过关就进视频段=烧钱重来。每张关键帧用图片评审模型按硬指标逐项打分（身份一致/动作达成/畸形/留白），不合格先修图。

## CLI 任务

scripts/task.py 一次管理一个独立任务。省略执行参数只在本地检查参数和哈希，--quote 只读本地计划（LibTV CLI 无报价接口），--run 才建画布、上传、接线、生成并下载。先把本次提示词和可用参考准备好。示例互相独立，只执行选中的路线。已有可用结果不重复计费，费用以平台账单为准。

```sh
python3 "$S/scripts/task.py" mj jobs/texture silk.txt --style sample.jpg --quote
python3 "$S/scripts/task.py" gpt jobs/end end.txt --ref hero.jpg --quote
python3 "$S/scripts/task.py" happywan jobs/v0 v0.txt --first k0.jpg --last k1.jpg --seconds 9 --resolution 720p --quote
# 仅选择精品版时改用以下报价命令
python3 "$S/scripts/task.py" premium jobs/p0 v0.txt --first k0.jpg --last k1.jpg --seconds 9 --resolution 1080p --quote
```

确认属于用户这次要求的正式制作、素材可用于生成后，将所需命令的 --quote 换成 --run。在本次授权范围内接续完成每段，不需用户逐条操作。没有参考时删去对应选项。MJ 常有四张候选，逐一看图选用。GPT（lib-image-2.6-s）用 --ref 锁定主体。静帧默认 16:9。脚本默认视频模型 happywan，2–45 整秒。premium 对应可灵 4.5（kling-v4-5），3–45 整秒。旧参数 wan 专指 Wan 3.0（wanx3.0，2–30 秒），不改变既有任务。旧参数 kling 和 magi 固定 1080p。首尾帧模式使用 first_frame 和 last_frame，不另传比例或普通图片参考。可灵原声能力以实收文件为准。没有可用图片且明确接受文生视频时可省首尾帧并用 --ratio。单帧模式只给 --first。已有图不裁掉四肢，必要时重新构图，保持相邻帧相同比例和光位。

- 每次任务使用独立目录。task.py 会为该目录自动创建并绑定专属 LibTV 画布（ink-in-motion-<目录名>），job.json 保存操作号、输入摘要、nodeKey 与状态。再执行相同 --run 会查同一节点，下载完成直接复用。出现网络异常先看状态。若显示 submitting 且没有 nodeKey，先核对平台画布记录、时间、模型和操作号，确认后补记再恢复。不要用新目录盲目再投。
- 状态停在待处理或运行中，按原 nodeKey 继续查询。失败时到 liblib.tv 对应画布（https://www.liblib.tv/canvas?projectId=<画布UUID>）查节点详情与账单。只有确认终态、确认预算和失败原因后才将输入另存等比例、与目标匹配的 JPEG、重新上传，在新目录有限重试。不要自动重做全片。
- 输入不可上传时使用本地可用成片或仅做允许的本地工作。交付不含密钥、任务账户信息或签名下载地址。

## MAGI-2 · 仅在用户指定时使用

先查 `~/.libtv/libtv model magi-2` 和 schema。此脚本支持文生视频、0–10 张有序图片参考、1080P、整秒 4–30、显式画幅。原生声音默认开启，静音交付另去音轨。没有首尾帧锁定。根据叙事把时间分给几段，45 秒可用三段 15 秒，也可调整。若要求同时严格锁帧，先说明该限制，勿暗换模型。

每一段的文本独立编号。用 `{ref1}` 指第一张图、`{ref2}` 指第二张图，并在文中描述图中实体及各自用途。示例「从 {ref1} 的玉兔胸前金铃开始，铃向右滚，小兔蹬地跟上。镜头穿过梅枝后，抵达 {ref2} 所示的剪纸拱桥，保持向右的运动」。无参考时省去全部占位符及 --ref。脚本在上传后用画布连线引用材料。只有实际制作时改用 --run。

```sh
python3 "$S/scripts/task.py" magi --resolution 1080p jobs/shot1 shot1.txt --ref hero.jpg --ref next.jpg --seconds 15 --ratio 16:9 --quote
```

把下一段接在容易匹配的落足、转身或前景遮挡处。逐帧比对真实落点、动作是否重演和主体大小，优先局部改剪，尾帧不准时按实际空区排字。先探测成片的真实帧率和时长，若与项目不同，先按真实时间转为项目帧率，保留声音同步，再拼接。回收或失败按上方相同的任务 ID 规则处理。

《小兔点春灯》实测三段标称 15 秒的素材各为 25 fps、378 帧、15.12 秒。剪掉重复动作后恰好剩下 1080 帧，故可按 24 fps 放映 45 秒，同期声同比例变速并校验铃响落点。仅在剪后总帧数匹配且轻微慢放合适时用此法，其余情况按实际时长转帧。

## 拼接

检查候选动作、实际帧率、同期声。用 `ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,nb_frames,duration -of compact FILE`。HappyWan 与可灵有时每段多出交接的一帧，直接按容器时长相加会偏长。下面仅为龙片节奏。羊片曾用 9、10、8、11、7。新片重新分配。

```sh
python3 "$S/scripts/assemble.py" clean.mp4 9=v0.mp4 9=v1.mp4 8=v2.mp4 10=v3.mp4 9=v4.mp4 --check
python3 "$S/scripts/assemble.py" clean.mp4 9=v0.mp4 9=v1.mp4 8=v2.mp4 10=v3.mp4 9=v4.mp4
```

按顺序传「秒数=路径」。相同分辨率、24 fps、每段恰好 秒数×24 或多一帧才接受。前段多出的尾帧由后段首帧承接，最后一段多帧时保住终帧。复查是否跳步。真正的切点不在整秒时按帧单独剪，保留音画同步和总 1080 帧。不要为了通过校验循环播放、冻住未完成的画面或把静图做成假视频。

按需加 --music score.wav --music-db -9 叠一条已制作好的配乐或混音轨，音量按实听修正。--no-native 关闭原声。无合适音乐时让可听的环境声与材质拟音承担节奏。无声素材要补可用声音，除非用户要求静音。终混检查是否失真、配乐截断或接点突然静音。

## 传统版题字和署名

校园场景排字、金句和片尾用 [校园排字](campus-type.md)，避免与下列贺词工具重复出字。

以下参数仅用于 finish.py 普通题词。水墨单列书法用 [落款工具](ink.md)，跳过本段。先 --preview 看 PNG 并核对末镜动态，再去掉 --preview 改用新 MP4 路径。默认在 42.3 秒开始题字、43 秒开始贺语，淡入 0.28 秒。根据动作完成帧调整 --start 和 --by。不能挡住动作。已有贺词时不传 --title 与 --greeting。--layout 可选 right、left、split、top。深底用 --light。需要时用 --font 和 --latin 指定字体。小屏检查清晰度。

```sh
env -u PYTHONPATH uv run --no-project --python 3.13 "$S/scripts/finish.py" clean.mp4 proof.png --title 三阳开泰 --greeting 羊年大吉 --layout split --preview
env -u PYTHONPATH uv run --no-project --python 3.13 "$S/scripts/finish.py" clean.mp4 final.mp4 --title 三阳开泰 --greeting 羊年大吉 --layout split
```

- 片尾不叠加创作/协作署名或第三方字标，题字区域保持干净。既不要题词时直接交无字母片。已有文字或品牌要删，回到无字母片或重剪，不在旧字上覆盖。非 45 秒版本按本次要求另做，脚本默认参数仅覆盖标准片。
- 复核最后几秒可用 `ffmpeg -v error -sseof -5 -i final.mp4 -vf 'fps=4,scale=384:-2,tile=4x5' -frames:v 1 review.jpg`。有疑点逐帧看。用 `ffmpeg -v error -sseof -0.1 -i final.mp4 -frames:v 1 end.png` 提取实际尾帧。

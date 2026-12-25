**首个正式版 · Windows Steam 版 · MG1 与 MG2 共用一个安装包**

[下载汉化补丁 ZIP](https://github.com/hktkqj/mg12-zh-cn/releases/download/v0.1.0/MG12-ZH-CN-v0.1.0-steam20367927.zip) · [SHA-256 校验文件](https://github.com/hktkqj/mg12-zh-cn/releases/download/v0.1.0/MG12-ZH-CN-v0.1.0-steam20367927.zip.sha256) · [安装与排错](https://github.com/hktkqj/mg12-zh-cn/blob/v0.1.0/installer/README.md)

## 安装与恢复

1. 准备 [PowerShell 7](https://learn.microsoft.com/powershell/scripting/install/install-powershell-on-windows)，退出游戏和合集启动器。请下载上方玩家 ZIP，GitHub 自动生成的 Source code 仅供开发。
2. 在 Steam 中选择“浏览本地文件”，将 ZIP 解压到含 `METAL GEAR.exe` 的目录，保留 `MG12-ZH` 子目录。
3. 双击 `MG12-ZH\Start.cmd`，按 **1** 安装。启动合集，选择 MG1 或 MG2，再选择 **English** 显示中文。
4. 要恢复英文，退出游戏和启动器，重新运行工具并按 **2**。请保留 `_mg12zh\20367927` 中的原版备份。

已安装 rc.1 或 rc.2 的玩家无需重复安装，译文和字形相同。使用其他汉化版本时，请先用原工具恢复英文。

## 汉化范围与兼容性

- 两作共改写 739 条记录，覆盖已提取的剧情、无线电、装备说明、拾取提示、主要菜单和战绩。保留部分专名、英文谜面和特殊语种对白。启动器、说明书、制作名单及部分 HUD 和贴图沿用原版。
- 适用于 Steam AppID 2131680。安装器校验两份 `english.raw` 的 SHA-256，不检查 Steam BuildID。20367927 为资源基准。资源不匹配时两作均不写入。
- 安装器只替换两份英文资源，不修改 EXE、DLL 或存档。无需 Python 或额外字体。

## 验证范围与已知限制

**完整补丁尚未实机通关。** 早期样本已在实机确认两作标题及 MG2 的 140.85 开场通信片段。正式包通过了本地重建、隔离安装、重复安装、异常文件拦截和逐字节恢复测试。长通信分页、战绩界面及其他 Steam 构建的实机表现仍待验证。

遇到问题请在 [Issues](https://github.com/hktkqj/mg12-zh-cn/issues) 提供作品名、游戏版本、场景或无线电频率与复现步骤。请勿上传游戏原件或存档。

**玩家 ZIP 的 SHA-256**

```text
38eef469481ec024136e03377998a33c7b2b79e81d022445b386cd861f8d9a4c
```

非官方汉化，需自行拥有游戏。游戏及商标归相应权利人所有。工具、译文与字体的许可范围见[权利声明](https://github.com/hktkqj/mg12-zh-cn/blob/v0.1.0/NOTICE.md)。

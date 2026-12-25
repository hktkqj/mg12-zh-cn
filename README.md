# MG1 & MG2 简体中文补丁

适用于 Steam 版 **METAL GEAR & METAL GEAR 2: SOLID SNAKE** 游戏本体。通过英文 EU 资源加载简体中文，保留复古点阵字体。非官方项目，需自行拥有对应游戏。

| 正式版本 | 资源基准 | 使用环境 | 游戏语言 |
|---|---|---|---|
| [v0.1.0](https://github.com/hktkqj/mg12-zh-cn/releases/tag/v0.1.0) | AppID 2131680 · Build 20367927 | Windows 11 · PowerShell 7 | **English** |

安装器按两作 `english.raw` 的 SHA-256 判断兼容性，不读取 Steam BuildID。游戏更新后，只要两份资源都匹配就能通过资源检查。其他构建的实机表现仍需验证。

本版已完成完整资源的离线重建和差分安装验证。早期样本已实测两作标题和 MG2 一段无线电。完整包尚未实机通关，建议先阅读[已知限制](CHANGELOG.md)。

## 玩家安装

1. 下载 [v0.1.0 玩家补丁 ZIP](https://github.com/hktkqj/mg12-zh-cn/releases/download/v0.1.0/MG12-ZH-CN-v0.1.0-steam20367927.zip) 和 [SHA-256 校验文件](https://github.com/hktkqj/mg12-zh-cn/releases/download/v0.1.0/MG12-ZH-CN-v0.1.0-steam20367927.zip.sha256)。GitHub 自动生成的 Source code 仅供开发。
2. 核对 SHA-256。退出两作和合集启动器。用 Steam 的“浏览本地文件”定位包含 `METAL GEAR.exe` 的游戏根目录。
3. 将 ZIP 解压到游戏根目录，得到 `MG12-ZH\Start.cmd`。运行它并选 **1** 安装。工具校验两作，备份原件后写入本地生成的中文资源。
4. 正常启动合集，选择 MG1 或 MG2，再选 **English**。启动器不会出现新的语言选项。

恢复英文时先退出游戏与合集启动器，重新运行工具选 **2**。请保留游戏目录里的 `_mg12zh\20367927`。安装、恢复都不需要 Python，不下载游戏文件，不修改 EXE、DLL 或存档。

[详细安装与排错](installer/README.md) · [PowerShell 7 安装指南](https://learn.microsoft.com/powershell/scripting/install/install-powershell-on-windows)

## 覆盖范围

| 本体 | 解析记录 | 写入中文或调整显示 | 原字节保留 | 新增 24×24 字形 |
|---|---:|---:|---:|---:|
| MG1 | 350 | 281 | 69 | 640 |
| MG2 | 528 | 458 | 70 | 1,415 |

覆盖已提取的主线、无线电、任务提示、物品、菜单、战绩和结尾。保留数字、占位符、部分专名、评级、制作名单和特定外语桥段。记录中有重复与多页对白，数量不能换算成游戏完成度。合集启动器、外部说明书与部分图片和 HUD 仍沿用原版。

## 工程入口

- [汉化复盘与资源格式](docs/engineering.md)记录实际加载路径、标题乱码原因、编码、四种字号和排版验证。
- [从源码构建和测试](docs/build.md)说明如何用个人持有的原始文件生成差分包。
- [中文术语表](data/glossary.tsv)与 [翻译维护指南](docs/translation.md)供校对和改稿，包含剧情信息。
- [发布指南](docs/publishing.md)与[本版发布说明](docs/release-notes.md)供维护者使用，可在 [GitHub Actions](https://github.com/hktkqj/mg12-zh-cn/actions/workflows/release.yml) 查看测试和发布进度。

反馈问题时请写明游戏、BuildID、补丁版本、场景或无线电频率、复现步骤。请勿附上完整游戏文件、存档、进程转储或个人信息。

## 版权与许可

自编工具及配套技术文档使用 [MIT](LICENSE)。游戏及商标权利归 KONAMI 等权利人。中文译文、第三方字体与字形分别适用[权利声明](NOTICE.md)。本项目与权利方无隶属或背书关系。

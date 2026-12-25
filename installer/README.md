# MG1 / MG2 简体中文补丁 · v0.1.0

适用于 Windows Steam AppID 2131680。安装器按两作英文 EU 资源 `english.raw` 的 SHA-256 判断兼容性，不读取 Steam BuildID。文件名和备份目录中的 20367927 标记原始资源的来源版本。其他构建的实机表现尚未验证。请先阅读 [权利声明](../NOTICE.md)。

**实机验证范围**仅包括早期样本的两作标题和 MG2 的 140.85 开场通信片段。完整补丁已通过离线重建、安装与恢复测试，尚未实机通关。已使用 rc.1 或 rc.2 的玩家无需重新安装，译文和字形相同。

## 安装与还原

1. 安装 [PowerShell 7](https://learn.microsoft.com/powershell/scripting/install/install-powershell-on-windows)。不需要安装 Python 或字体。
2. 通过 Steam 的“浏览本地文件”打开包含 `METAL GEAR.exe` 的目录。关闭两作和合集启动器。将整个压缩包解压到游戏根目录内，保留包内的 `MG12-ZH` 子目录。
3. 双击 `MG12-ZH\Start.cmd`。选 3 校验原版和补丁，再选 1 安装。每次选择后工具退出，重新打开可进行下一步。原件保存在游戏根目录下的 `_mg12zh\20367927`。请勿删除或公开这些备份。
4. 从 Steam 正常启动合集，选择任一作品和 **English**。无需修改启动参数。游戏和启动器均由玩家自行打开。
5. 恢复时退出游戏和启动器，重新运行工具选择 2。选 4 可查看状态。工具只切换两份资源，保留备份。

也可在解压目录的 PowerShell 7 中执行。按需要使用其中一行，并替换示例路径。

```powershell
.\Manage.ps1 -Action Check   -GameDir 'D:\SteamLibrary\steamapps\common\MG and MG2'
.\Manage.ps1 -Action Install -GameDir 'D:\SteamLibrary\steamapps\common\MG and MG2'
.\Manage.ps1 -Action Restore -GameDir 'D:\SteamLibrary\steamapps\common\MG and MG2'
```

## 常见问题

- 没有中文选项是预期行为。选择 English。启动器、说明书、制作名单、部分贴图和 HUD 保留原样。英文专名、通关评级以及依赖字母形状的线索按设计保留。
- 如已安装其他本地化版本，请先用原工具恢复英文原件。原开发工作区的 P3 体验版使用自己的备份，继续使用其自带的切换工具。
- 若任一份 `english.raw` 的 SHA-256 与原版和本补丁成品均不匹配，工具会停止，两作都不会写入。请先用原工具恢复其他补丁。若 Steam 更新改变了资源内容，请等待适配。恢复遇到备份问题时请保留现状并核查备份，必要时可用 Steam 验证游戏文件。验证可能还原其他本地修改。
- 如果系统阻止运行脚本，请先核对压缩包 SHA-256、来源与本机脚本策略。工具不会更改执行策略。校验值仅用于检查完整性。
- 如遇乱码、截断或异常退出，请记录作品、BuildID、场景、菜单路径或无线电频率，并尽量提供局部截图。不要上传游戏资源、存档或含个人资料的日志。

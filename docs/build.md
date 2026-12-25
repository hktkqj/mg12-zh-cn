# 从本地资源构建差分包

## 可重复构建

开发验证环境为 Windows 11、PowerShell 7、Python 3.14、Pillow 12.2.0 和 fontTools 4.69.1。切换到仓库根目录。先确认本机有合法安装的 Steam Build 20367927 和两作的英日原始资源。命令不会启动游戏或写入游戏目录。

```powershell
$game = 'D:\SteamLibrary\steamapps\common\MG and MG2'
python -m venv .venv
$python = '.\.venv\Scripts\python.exe'
& $python -m pip install -r requirements.txt
& $python -B -X utf8 -m unittest discover -s tests -v
& $python -B -X utf8 .\src\package.py --game $game
```

单元测试无需游戏文件。实际构建优先读取英文原件。若已使用发行版安装，则自动读取游戏目录下的 `_mg12zh\20367927` 备份。若使用其他本地备份，可追加 `--originals 'D:\private\originals'`。该目录下须有 `mg1\english.raw` 和 `mg2\english.raw`。日文对照始终取自游戏目录。

成品在被 Git 忽略的 `dist`。构建器会核对输入 SHA-256、空工程重建、正文指令、每个块和字形、差分往返及 ZIP 文件名单。禁止使用 Python 的 -O 优化选项。已有同名且内容不同的成品时，传入 `--out .\dist\next` 使用新目录。

## 使用隔离副本验收玩家包

```powershell
& $python -B -X utf8 .\tests\smoke.py --originals 'D:\private\originals' --work '.\private\acceptance-01'
```

要求全新工作目录，内含测试用的两份原件、重建资源及备份。测试调用 ZIP 内的 PowerShell 脚本，验证缺少 Steam 清单时可以校验、BuildID 改变时可以安装和恢复、任一原件改变一个字节时拒绝校验和安装。测试还覆盖截断补丁、重复安装、已安装状态下的离线校验、备份损坏及重复恢复。关闭游戏和合集启动器后运行。测试目录不可发布。

## 文件职责

| 模块 | 主要职责 |
|---|---|
| [mgraw.py](../src/mgraw.py) | 分块、组、记录、原文往返 |
| [p1.py](../src/p1.py) | 校验输入、构造日文参考、检查改稿、分配共用码位 |
| [fonts.py](../src/fonts.py)、[glyphs.py](../src/glyphs.py) | 读取原生图形，加载 WOFF，生成 2bpp 字模 |
| [pages.py](../src/pages.py)、[compose.py](../src/compose.py) | 提取可译正文页、保留控制头、自动换行 |
| [terminology.py](../src/terminology.py) | 语境匹配、别名及拾取模板 |
| [title_fix.py](../src/title_fix.py)、[menus.py](../src/menus.py) | 图块映射、菜单分流、单字节槽重建 |
| [build.py](../src/build.py)、[proof.py](../src/proof.py) | 合成 RAW、读回记录与位图、测量行宽 |
| [delta.py](../src/delta.py)、[package.py](../src/package.py) | 差分编码、参考解码、ZIP 与 SHA-256 |
| [Manage.ps1](../installer/Manage.ps1) | 玩家端校验、重建、备份、切换和回退 |

## 差分格式 MGZH01

以 8 字节 ASCII `MGZH01\r\n` 开头。随后是连续的两个小端无符号 32 位整数组成的指令，依次表示原件偏移和长度。偏移为 0xFFFFFFFF 时从差分流读取指定长度的新数据，其他值表示从玩家原件复制。拼接到流尾后核对预期长度和 SHA-256。

不变的块、组、记录及已有字形按原件偏移引用。仅处理显式允许的三类资源块。玩家端不会执行差分中的代码。两作都先在内存中校验，随后在原件旁暂存并逐文件替换。如其中一步失败，尝试回退本次已替换的已知文件。断电、介质故障等情况下仍需要备份。恢复路径独立于差分内容。

## 当前验收基线

| 游戏 | 成品字节数 | 成品 SHA-256 |
|---|---:|---|
| MG1 | 2,976,862 | `dcc973e65383334463c4ab748e84f0db517f323717e3bdfee18897004f918107` |
| MG2 | 3,675,144 | `2336cfeba9173d0fe5c3eaac1acbf9780567fa44c8ad08cc6efe35d8fcfc5159` |

若有意改动译文，应重新审阅输出和测试结果，更新基线与版本号。ZIP 包的压缩结果还可能受 Python、zlib 版本和文本换行影响。

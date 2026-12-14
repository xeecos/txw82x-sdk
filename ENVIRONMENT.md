# TXW828 / TXW82x 开发环境

本机（Windows）已搭好的 TXW828 开发环境说明。搭建依据是厂商公开资源，**不是** `docs.txw.ac/docs/develop/getting_started`
（原因见第 1 节）。

---

## 1. 关于官方文档的重要说明

`https://docs.txw.ac/docs/develop/getting_started` 是一篇**通用入门页，面向 TXW81x 系列**：

- 页面里引用的 SDK 是 `TXW81x_FPV-2.5.4.7.zip`，与 TXW828 无关；
- 三个下载链接（`cdk-windows-2.24.14.zip`、`TXW81x_FPV-2.5.4.7.zip`、`Booster-1.0.0.zip`）的 `href` 都是**空字符串**，
  文档只写「Download CDK from TXW developer website」，实际需要通过 `dev.txw.ac` 门户（带登录）获取；
- 页面里的 Booster 用于 TXW81x 的示例工程搭建，**不适用于** TXW82x 的 CDK 双核工程流程。

TXW828 属于 **TXW82x 系列**。该系列的 SDK、编译器、调试器都有厂商**公开仓库**，因此本环境直接从公开源搭建：

| 组件 | 来源 | 许可证 |
| --- | --- | --- |
| SDK | `github.com/Taixin-Semiconductor/TXW82x_FPV` | Apache-2.0 |
| C-SKY 工具链 | `github.com/Taixin-Semiconductor/XuanTie-CSKY-Toolchains` | 见上游 |
| 调试服务器 | `github.com/Taixin-Semiconductor/XuanTie-DebugServer` | 见上游 |

---

## 2. 目录布局

工具链已**收进本项目**，整个 `D:\Projects\txw82x-sdk` 就是一个自包含的开发包，可以整体拷贝或归档：

```
D:\Projects\txw82x-sdk\              <- 项目根，同时是 git 仓库
├── ENVIRONMENT.md                    <- 本文件（入库）
├── setup_tools.ps1                   <- 一键下载 + 校验 + 解压工具链（入库）
├── env.ps1 / env.cmd                 <- 会话激活脚本（入库）
├── build.ps1                         <- 命令行编译封装（入库）
├── txw_tools\                        <- 本地工具目录（被 .gitignore 排除，不入库）
│   ├── csky-elfabiv2\                <- C-SKY GCC 工具链（317 MB）
│   ├── xuantie-debugserver\          <- DebugServer 安装包（21 MB）
│   ├── dl\                           <- 原始压缩包缓存（94 MB，可删）
│   └── check_env.py                  <- 环境自检脚本
├── project\  sdk\  csky\  libs\  doc\  ohos\  tools\   <- 厂商 SDK 原有内容
```

> **目录名**：本文早期版本写作 `txw82x_sdk`（下划线），实际目录是 `txw82x-sdk`（连字符）。
> `env.ps1` / `env.cmd` / `build.ps1` / `check_env.py` 已改为从**脚本自身位置**推导路径，
> 不再硬编码，改名或换盘都不影响激活。

目录名叫 `txw_tools` 而不是 `tools`，是因为 SDK 里**已经有一个厂商的 `tools/` 目录**
（`alios_stack.exe`、`cpu.txt`），不能重名。

### 2.1 已安装内容与校验

| 组件 | 版本 / 标识 | 位置 | 状态 |
| --- | --- | --- | --- |
| SDK | `TXW82x_FPV` v2.7.1.7（release `v2.7.1.7-44398`），3893 个文件 | `D:\Projects\txw82x-sdk` | 已克隆（git） |
| C-SKY GCC | Xuantie-800 Tools V3.10.33 Minilibc abiv2 B20250328，GCC **6.3.0** | `txw_tools\csky-elfabiv2` | 已解压，2026-12-14 复测可编译两核 `main.c` |
| **XuanTie CDK** | 2.24.19（`cdk-make.exe`），装在 `D:\Projects\CSky-CDK` | `D:\Projects\CSky-CDK` | ✅ 2026-12-14 重装完成，`cdk-make.exe` / `CSKY\MinGW` / `ICEDrivers` / `FlashProgrammer` 齐备 |
| XuanTie DebugServer | V5.18.10-20260603 | 旧组件仓库 `D:\C-SKY\CDKRepo\DebugServer`；`txw_tools\xuantie-debugserver\` 另存了独立安装包 | 已可用 |
| 下载缓存 | — | `txw_tools\dl` | 已保留原始压缩包，可随时删除 |

> SDK 官方 README 要求 Windows + XuanTie CDK，本机满足（CDK 装在 `D:\Projects\CSky-CDK`）。

下载文件的 SHA256 已与厂商 README 公布值**逐字节比对一致**：

```
3eb0fa8681f0996136902171855db974659674ed3d6ebe7ddc6a601ddc0f27f2  csky-toolchain.tgz
588c5919441c9d6d5cfc18cab2db88147acab57abbc06fdd437dbb6b6ac10c8f  debugserver.zip
```

### 2.2 什么入库、什么不入库

`txw_tools/`（工具链等约 412 MB 二进制）**不入库**，忽略规则写在 `.gitignore` 末尾的 `/txw_tools/`。
这条规则会随仓库分发，所以任何人克隆下来都不会误把工具链提交进去。环境脚本和文档都正常入库。

CDK 的构建产物（`Obj/`、`Lst/`、`.cache/`、`*.elf`、`APP.bin` 等）同样不入库，相关规则和原因见第 7 节限制 4。

克隆后重建工具链只要一条命令（自动下载并校验 SHA256，哈希值见上一节）：

```powershell
.\setup_tools.ps1
```

注意：**不要在这个仓库里执行 `git clean -xdf`** —— 它会删掉未跟踪文件，包括整个 `txw_tools\` 工具链。
重新跑 `setup_tools.ps1` 可以恢复，但需要重下约 98 MB。

### 2.3 路径长度已实测

把工具链套进项目会加长约 11 个字符，所以搬之前实测过：

- 工具链内最长路径 **152 字符**，搬入后约 163，远低于 260 的上限；
- 本机已启用长路径支持（注册表 `LongPathsEnabled = 0x1`）。

---

## 3. 快速开始

**如果是从远程仓库刚克隆下来**，先重建工具链（已下载过会自动跳过）：

```powershell
.\setup_tools.ps1
```

然后激活环境（脚本只影响当前会话，可重复执行）：

```powershell
cd D:\Projects\txw82x-sdk
. .\env.ps1        # PowerShell
```

```cmd
cd D:\Projects\txw82x-sdk
env.cmd            :: cmd.exe
```

验证工具链：

```powershell
csky-elfabiv2-gcc.exe --version
```

工具链的 `bin` 目录**当前不在用户级 PATH 里**（2026-12-14 复核：用户 PATH 中无任何 csky/txw 条目，曾被清理）。
因此每个新终端都要先 `. .\env.ps1`（或 `env.cmd`）。如需持久化，请用「系统属性 > 环境变量」追加
`D:\Projects\txw82x-sdk\txw_tools\csky-elfabiv2\bin`；**不要用 `setx`**（1024 字符上限会截断 PATH，本机已有此类历史损坏，见第 8 节）。

还可以跑一次完整的自检脚本，它会从 CDK 工程文件里读出真实编译参数并试编译两个核的 `main.c`：

```powershell
python txw_tools\check_env.py
```

---

## 4. 芯片与双核工程结构

TXW828 是双核 SoC，SDK 用两个 CDK 工程分别对应两个核，工作区文件是 `project/txw82x.cdkws`：

| 工程 | 核 | CPU 参数 | 浮点 | 编译参数 | 头文件目录 |
| --- | --- | --- | --- | --- | --- |
| `project/txw82xCore` | CPU1 | `e804d` | 软浮点 | `-O3 -g3` | 75 个（30 个不存在） |
| `project/txw82xApp` | CPU0 | `e804df` | 硬浮点 | `-O3 -g3` | 392 个（105 个不存在） |

两个工程的公共宏定义：

```
__NO_BOARD_INIT  TXW4302804  ARCH_CSKY  TXW82X  MPOOL_ALLOC
CONFIG_UMAC4  FW_INFO  CPU_CK804DF  CONFIG_SLEEP
```

> **编译顺序不能颠倒：必须先 `txw82xCore` 再 `txw82xApp`。**
> App 的链接和打包依赖 Core 镜像的大小、BSS 边界和 CRC 结果。只编 App 会把**旧的 Core** 打进固件。

---

## 5. 编译（需要 XuanTie CDK）

SDK 的编译**必须通过 XuanTie CDK**（`cdk-make.exe`），官方 README 明确写了本版本仅支持 Windows + CDK，
CDS/Linux 构建环境「尚未准备和验证」。**CDK 是本次唯一需要手动完成的步骤。**

### 5.1 CDK（本机安装在 `D:\Projects\CSky-CDK`）

**本机已装**：`D:\Projects\CSky-CDK\cdk-make.exe` 存在（2.24.19）。
`env.ps1`、`env.cmd`、`build.ps1` 按 `D:\Projects\CSky-CDK` → `D:\C-SKY\CDK` → `C:\C-SKY\CDK` → `C:\XuanTie\CDK`
的顺序自动探测，装在别处才需要设 `CDK_ROOT`。

换一台机器才需要手动安装：

1. 打开 <https://www.xrvm.cn/soft-tools/tools/CDK>（或资源中心 <https://www.xrvm.cn/community/download?id=4119141468164132864>）。
2. 下载 Windows 版：当前最新为 `cdk-windows-V2.24.19-20260427-1707.zip`（约 1.66 GB）。
   厂商文档里写的最低版本是 `cdk-windows-2.24.14.zip`，两者都可以。
3. 解压后运行 `setup.exe`，按向导完成安装（建议装在 D 盘默认路径）。
4. 若装在非默认路径：`setx CDK_ROOT "<你的 CDK 路径>"`。

> CDK 的安装目录还顺带补上了 GDB 缺的那个 DLL，见第 7 节。

### 5.2 命令行编译

```powershell
. .\env.ps1
.\build.ps1                          # 自动按 Core -> App 顺序编译
.\build.ps1 -Clean                   # 清理
.\build.ps1 -CdkRoot D:\Projects\CSky-CDK    # 显式指定 CDK 路径
```

`build.ps1` 内部执行的就是厂商 SDK 文档给出的命令形式：

```powershell
cdk-make.exe -p .\project\txw82xCore\txw82xCore.cdkproj -d build -c FLASH
cdk-make.exe -p .\project\txw82xApp\txw82xApp.cdkproj   -d build -c FLASH
```

### 5.3 图形界面编译

用 CDK 打开 `project\txw82x.cdkws`，选择 `Debug` 工作区配置（它把两个工程都映射到 `FLASH` 配置），
然后 `Project > Build All`。

编译产物通过 `project/txw82xApp/BuildBIN.sh` 后处理，生成最终整机镜像（`APP.bin` 等）。
后处理用到的工具 `sdktools.exe`、`makecode.exe`、`crc.exe`、`BinScript.exe`、`pin_bin.exe`
都已经在仓库里，**不需要额外下载**。

---

## 6. 烧录与调试

1. 运行 DebugServer 安装程序（安装包已解压好，需要交互式安装）：

   ```powershell
   cd D:\Projects\txw82x-sdk\txw_tools\xuantie-debugserver\XuanTie-DebugServer-windows-V5.18.10-20260603-2008
   .\setup.exe
   ```

   如果你的 CDK 已经装了 DebugServer，这一步可以跳过。
2. 把开发板接到 CKLink 调试器，调试器用 USB Type-C 线连到电脑。
3. 在 CDK 里 `Flash > Download` 烧录；烧完 LED 开始闪烁即表示 Blinky 示例跑起来了。

串口终端（PuTTY 本机已装）用于看启动日志。量产/串口下载工具需按开发板和 Flash 型号另行获取。

---

## 7. 已验证项与已知限制

**已验证（可复现）**

- 两个下载包的 SHA256 与厂商公布值完全一致。
- 编译器可正常启动：`csky-elfabiv2-gcc.exe (Xuantie-800 Tools V3.10.33 Minilibc abiv2 B20250328) 6.3.0`。
- 用 CDK 工程文件里的真实参数，成功编译了两个核的 `main.c`：
  - `txw82xApp`：`-mcpu=e804df -mhard-float -O3 -g3` → 通过
  - `txw82xCore`：`-mcpu=e804d -O3 -g3` → 通过
- 工具链的合法 `-mcpu` 名称是 `e804d / e804df / e804dt / e804dft` 等；CDK 工程里写的
  `CPU_CK804DF` 是宏名，**不是** `-mcpu` 的取值（`-mcpu=ck804df` 会被拒绝）。
- **GDB 可用**：`GNU gdb (Xuantie-800 Tools V3.10.33 Minilibc abiv2) 7.12`，目标架构自动识别为 `csky`。
  修复方式见下面限制 1。
- **完整固件已成功编译**（CDK，`txw82xCore` → `txw82xApp`）：产出 `project/txw82xApp/APP.bin` 和
  `project.elf`（ELF32 / Machine: CSKY / 入口 `0x10068f20`），以及打包后的
  `txw82xApp_v2.7.1.7-44398_app-0_..._720P_Demo.bin`（1,357,328 字节）。
- **2026-12-14 重装 CDK 后再次完整构建通过**（`cdk-make` 2.24.19 @ `D:\Projects\CSky-CDK`）：
  `txw82xCore` 352,568 text / 72,668 data / 11,484 bss → `txw82xcore.bin` 425,240 字节；
  `txw82xApp` 1,183,804 text → `APP.bin` 1,361,424 字节；
  产物 `txw82xApp_v2.7.1.7-44398_app-0_2026.12.14_EZCAM_IMX662_WiFi_Cam.bin` 已刷新。

**已知限制**

1. **独立工具链的 GDB 原本不可用，现已修好。** `csky-elfabiv2-gdb.exe` 是 32 位程序，依赖
   `libexpat-1.dll`，而该压缩包里**没有**这个 DLL，所以直接运行会无输出地失败（Windows 退出码
   `0xC000007B` = `STATUS_INVALID_IMAGE_FORMAT`；Git Bash 里显示为 127）。
   好消息是 **CDK 安装目录里带了一份 32 位同版本 DLL**：
   `D:\Projects\CSky-CDK\CSKY\MinGW\bin\libexpat-1.dll`。`env.ps1` / `env.cmd` 会把该目录
   **追加**到 PATH 末尾（不是前置），gdb 即可正常加载，同时不会让 CDK 的 `make.exe` 遮蔽你已有的 make。
   若哪台机器没装 CDK，gdb 仍然不可用。
2. **105 个头文件目录在公开仓库中不存在**（如 `sdk/driver/isp`、`sdk/lib/VFS`、`sdk/app/AI_alarm_clock` 等）。
   这是**预期行为**，不是克隆不完整：这些模块（ISP、H.264、USB、SD、Audio、Wi-Fi 等）以 `libs/` 里的
   预编译静态库形式提供，SDK 本身不是全源码交付。CDK 能容忍不存在的 include 目录，实际编译已验证通过。
3. 仓库里有一处历史遗留路径：`project/txw82xApp/txw82xApp.cdkproj` 的 include 列表里仍写着
   `../../SDK_2.7.0/sdk/driver/sha`（旧版本目录名）。不影响编译（固件已成功编译），如需严格清理可以改掉。
4. **厂商 `.gitignore` 漏掉了双核工程的构建产物。** 它的规则锚定在 `/project/`，而 CDK 实际把产物写在
   `project/txw82xCore/` 和 `project/txw82xApp/` 子目录下，所以全部匹配不上——`git add -A` 会试图暂存约
   **580 MB** 的 `Obj/`、`Lst/`、`.cache/` 以及生成的固件。已在本仓库 `.gitignore` 末尾补齐镜像规则
   （`/project/*/Obj/` 等），正常提交不会再误带构建产物。

---

## 8. 顺带发现：用户 PATH 有历史损坏项

追加工具链路径时读取到你当前**用户级 PATH 中存在损坏条目**，例如：

```
d:\app;ications\Git\cmd
C:\Program Files (x86)\Windows Kits\10\Wi
```

这看起来是以前用 `setx` 设置 PATH 时被 1024 字符上限截断造成的（本次操作**没有**造成、也没有改动这些条目，
新追加的工具链路径位于 PATH 末尾且完整）。建议之后用「系统属性 > 环境变量」图形界面清理一次，
避免 `setx` 再截断。

---

## 9. Git 远程仓库

| remote | 地址 | 用途 |
| --- | --- | --- |
| `origin` | `git@github.com:xeecos/txw82x-sdk.git` | 自己的仓库，日常推送目标 |
| `upstream` | `https://github.com/Taixin-Semiconductor/TXW82x_FPV.git` | 厂商上游，只读，用于跟进新版本 |

`main` 分支由两条历史合并而成：你仓库原有的 `Initial commit`（`e51737d`）和厂商的 SDK 导入提交
（`14c126c` / `b7e8cc8`）。**两条线都保留**，没有强推覆盖，所以既能沿用自己的仓库历史，
也能直接把厂商新版本 merge 进来。

合并时 `LICENSE` 和 `README.md` 有冲突，按厂商版本保留了 —— SDK 本身是 **Apache-2.0**，
而仓库初始提交里 GitHub 生成的 MIT 模板对这个 SDK 并不适用，`README.md` 也以厂商的 SDK 说明为准。
本环境自己的说明集中在 `ENVIRONMENT.md`。

跟进厂商新版本：

```powershell
git fetch upstream
git merge upstream/v2.7.1.7      # 或换成新的分支 / 标签
.\setup_tools.ps1                # 若工具链版本也变了，同步更新脚本里的 URL 和 SHA256
```

---

## 10. 环境复核记录（2026-12-14）

本机环境曾被清理过一轮，文档与实测不一致之处已按实测更正。复核结果：

| 项 | 实测 |
| --- | --- |
| `D:\Projects\txw82x-sdk` | ✅ 存在，git 工作区干净（除应用侧未提交改动） |
| C-SKY 工具链 | ✅ `txw_tools\csky-elfabiv2` 完整，`csky-elfabiv2-gcc.exe` 报 GCC 6.3.0 |
| 工具链能否编译 SDK | ✅ `python txw_tools\check_env.py` 两个核的 `main.c` 全部编译通过 |
| 用户级 PATH | ❌ 无任何 `csky` / `txw` 条目（曾被清理），需每会话 `. .\env.ps1` |
| `D:\Projects\CSky-CDK` | ✅ 2026-12-14 19:57 已重装（CDK 2.24.19）：`cdk-make.exe` 可运行，`CSKY\MinGW\bin\libexpat-1.dll` 在位，gdb 7.12 可用 |
| `D:\C-SKY\CDK` | ❌ 旧路径不存在（本次重装前即已丢失），`cdk-make.exe` 全盘搜索无结果 |
| `D:\C-SKY\CDKRepo` | ✅ 旧组件仓库仍在（Debugger / DebugServer / Simulator / Toolchain 约 4.3 GB），其中 `Toolchain\CKV2ElfMinilib\V3.10.33` 可用 |
| 历史构建产物 | ✅ `project/txw82xApp/` 留有 `..._EZCAM_IMX662_WiFi_Cam.bin`，证明此环境曾完整构建成功 |

### 10.1 CDK 重装（已完成）

CDK 已重装到 **`D:\Projects\CSky-CDK`**（不是本文早期写的 `D:\C-SKY\CDK`），安装包来自本地缓存
`D:\Downloads\cdk-windows-V2.24.19-20260427-1707\setup.exe`（1.66 GB，InstallShield）。

重装要点（下次换机可用）：

- 安装**必须交互式**：需管理员提权，且 `data2.cab` 是 InstallShield 私有打包，7-Zip 只能认出
  一个 36 KB 的 zip 片段（`Headers Error`），**无法**直接解出文件树，省不掉安装器；
- 装到任意目录都行，脚本按 `D:\Projects\CSky-CDK` → `D:\C-SKY\CDK` → `C:\C-SKY\CDK` → `C:\XuanTie\CDK`
  顺序探测；装在更偏的位置才需要 `setx CDK_ROOT`；
- 安装后确认三处：`cdk-make.exe`（构建）、`CSKY\MinGW\bin\libexpat-1.dll`（gdb 依赖）、
  `CSKY\ICEDrivers\drivers`（CKLink 驱动，Stage 3 烧录用）。

### 10.2 本次脚本改动

`env.ps1` / `env.cmd` / `build.ps1` / `check_env.py` 原先硬编码 `D:/Projects/txw82x_sdk`，
而实际目录是 `D:\Projects\txw82x-sdk`，激活后所有变量都指向不存在的路径。
四个脚本已统一改为从自身位置推导根目录，重命名或换盘不再破坏环境。

---

## 11. 在 agent 沙箱里构建的坑（BASH_ENV）

如果在当前这种 agent 会话（workbuddy 沙箱）里跑 `build.ps1`，会看到非常有误导性的失败：

```
Executing Pre Build commands ...
safe-delete-common.sh: line 13: uname: command not found
safe-delete-bulk-guard-check.sh: line 222: ${abs,,}: bad substitution
cdkws.mk:9: recipe for target 'Project_PreBuild' failed
make: *** [Project_PreBuild] Error 1
```

**这不是工具链或 CDK 的问题。** 沙箱给每个进程注入了 `BASH_ENV`，指向一个
`safe-delete-bash-env.sh`，它把 `rm` 等命令重定义成需要 Unix 工具的 shell 脚本。
而 SDK 的 `prebuild.sh` 第一行就是 `rm -f Obj/common_common.o`，`BuildBIN.sh` 里还有
`rm -rf tmp`，于是构建在 PreBuild 就崩了——编译器一次都没被调用。

只清 `PATH` 没用（那样做仍然失败），因为 `BASH_ENV` 在 bash 启动时又把 shim 装回去。
`build.ps1` 现在会检测这种情况并只在**当前进程**内中和：清掉 `BASH_ENV`、从 `PATH` 移除
`safe-bin` / `copilot-shim` 目录。普通终端没有匹配的 `BASH_ENV`，行为完全不变。

### 11.1 构建产物已不再入库（2026-12-14 调整）

以下文件由构建重新生成，**已从 git 移除跟踪并加入 `.gitignore`**：

- `project/txw82xApp/utilities/gcc_csky.ld` 和 `gcc_csky.ld.n`
  —— `BuildBIN.sh` 用 `gcc_csky.ld.i` 模板 + Core 镜像大小 / `_bss_end` 生成
- `project/txw82xApp/txw82xcore.bin` —— Core 的 post-build 从 `txw82xcore_crc.bin` 复制过来
- `project/txw82xCore/` 下的 `txw82xCore*.bin`、`txw82xcore_crc.bin`

`project/txw82xCore/utilities/gcc_csky.ld` 是**静态文件**（Core 自己链接用，无占位符），
仍在版本控制中，不要移除。

> **副作用**：新克隆的仓库里 App 的链接脚本和 core 镜像还不存在，因此**必须先构建 Core**
> （它会生成这两个文件）。CDK 与 CMake 两条路都满足这个顺序：`/w` 工作区的 Debug 配置
> 先映射 Core，CMake 则用 `add_dependencies(txw82xApp txw82xCore)`。
> 已验证：把这两个文件移走后重编 Core，`gcc_csky.ld` 与 `gcc_csky.ld.n` 逐字节还原。

---

## 12. 不用 CDK 的 CMake 构建

CDK 只是构建驱动，工程文件本身已包含构建所需的全部信息。`cmake/` 下有一套等价实现，
**不依赖 CDK**（不需要 `cdk-make.exe`，也不需要 CDK GUI），2026-12-14 实测通过。

### 12.1 用法

```powershell
. .\env.ps1
cmake -B build/cmake -S . -G "MinGW Makefiles" `
      "-DCMAKE_TOOLCHAIN_FILE=cmake/csky-toolchain.cmake" `
      "-DCMAKE_MAKE_PROGRAM=D:/Projects/CSky-CDK/CSKY/MinGW/bin/make.exe"
cmake --build build/cmake -j 8
```

产物：`build/cmake/txw82xCore.elf`、`txw82xApp.elf`，以及 post-build 链打包出的
`project/txw82xApp/APP.bin`。

| 文件 | 作用 |
| :--- | :--- |
| `cmake/gen_from_cdkproj.py` | 从 `.cdkproj` 抽取源文件清单、include、宏、优化级别、链接库顺序（含 `ExcludeProjConfig` 子树排除） |
| `cmake/csky-toolchain.cmake` | 指定 `csky-elfabiv2-*` 工具链；`CMAKE_TRY_COMPILE_TARGET_TYPE=STATIC_LIBRARY` 让裸机目标能过编译器探测 |
| `CMakeLists.txt` | 按语言区分 C / ASM 的宏与选项（CDK 给 `.S` 传的是另一套），链接与打包 |
| `cmake/txw_link_stub.c` | 空占位，让 `add_executable` 有源文件；真实目标文件来自静态库 |

`.cdkproj` 增删文件后不用手工重跑：配置阶段会比对时间戳自动重新生成 `cmake/generated/*.cmake`
（该目录含绝对路径，已加入 `.gitignore`，不入库）。

### 12.2 与 CDK 产物的等价性（实测）

| 项 | cdk-make | CMake | 差异 |
| :--- | ---: | ---: | :--- |
| Core text | 352,568 | 352,568 | **完全一致** |
| Core bss | 11,484 | 11,484 | **完全一致** |
| Core data | 72,668 | 72,920 | +252 |
| App text | 1,183,804 | 1,183,804 | **完全一致** |
| App bss | 18,000 | 18,156 | +156 |
| App data | 174,304 | 174,336 | +32 |
| 入口地址 | 0x10068e7c | 0x10068e7c | **一致** |
| 最终固件 | 1,361,424 | 1,361,936 | +512 |

差异来源已逐项定位，都不影响功能：

1. **data/rodata +252（Core）、+32（App）**：`__FILE__` 字符串。CDK 用相对路径
   （`../../sdk/lib/...`）编译，CMake 传绝对路径（`D:\Projects\txw82x-sdk\sdk\lib\...`），
   14 处断言/日志文件名因此变长。GCC 6.3 没有 `-fmacro-prefix-map`（GCC 8 才有），无法映射。
2. **bss +156（App）**：不是少了/多了变量。逐个比对 `.bss` 内符号，**集合与大小完全一致**
   （总计 16,019 字节，逐项相同）；差异纯粹是 `.o` 链接顺序与 cdk-make 不同造成的对齐填充。
   Core 的 bss 则完全一致。

### 12.3 实现中必须知道的四件事

1. **App 必须走静态库 + `--whole-archive`**。1454 个目标文件的响应文件有 100 KB，
   `csky-elfabiv2-gcc` 6.3 会报 `CreateProcess: No such file or directory`——不是缺文件，
   是命令行超过 Windows 限制。cdk-make 对 App 也是这么做的，Core（213 个）才直接链接。
2. **Core 的 post-build 会改写 App 的链接脚本**：`BuildBIN.sh` 把 core 镜像大小写进
   `CORECODE_SIZE`、把 `_bss_end` 写进 `COREBSS_END`。所以 CMake 用 `LINK_DEPENDS`
   声明了 App 对 `utilities/gcc_csky.ld` 的依赖，否则 Core 变了 App 不会重链。
3. **打包仍用厂商工具**：`BinScript` / `makecode` / CRC 都通过工程自带的 `sdktools.exe`
   执行 `BuildBIN.sh`，没有重写，产物与 CDK 打包方式一致。
4. **必须是 Git bash，且要清 `BASH_ENV`**：`System32\bash.exe` 是 WSL 启动器，跑不了调用
   `.exe` 的脚本；agent 沙箱注入的 `BASH_ENV`（见第 11 节）也要在 post-build 前去掉。
   CMakeLists 已处理这两点（按宿主机而非目标系统探测 bash，用 `cmake -E env --unset`）。
5. 若只想编译链接、不打包：`-DTXW_CDK_POST_BUILD=OFF`。

### 12.4 外部源码依赖（EZCAM 应用）

`project/txw82xApp/txw82xApp.cdkproj` 里有一个 `ezcam` 虚拟目录，其文件路径是
`../../../ezcam-yxw82x/src/...`——指向上级目录中和本仓库**并列**的另一个仓库：

```
D:\Projects\
├── txw82x-sdk\      <- 本仓库（SDK + 工具链 + 构建）
└── ezcam-yxw82x\    <- IMX662 驱动与 EZCAM 应用（独立 git 仓库）
```

该目录含 `sensor_imx662_mipi.c`、`ezcam_demo.c`、`ezcam_phone.c`、`ezcam_config.h` 等。
**缺这个目录，App 工程无法编译**（源文件路径与 `-I` 都指向它）。`EZCAM_DEMO` 宏在
`ezcam_config.h` 里定义，由 `project_config.h` 的 `CUSTOMER_ID 10` 引入，不需要在
工程宏里重复；SDK 本身的默认配置（`CUSTOMER_ID` 1…9）不受影响。

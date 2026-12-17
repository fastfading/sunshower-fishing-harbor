# 太阳雨中的渔港 · SUNSHOWER HARBOR

一个用 **Blender 5.3 全程序化建模** 的太阳雨海港 3D 场景：低角度的金色阳光从身后照来，雨丝穿过阳光落下，一道彩虹横跨乌云与山坡小镇；港池里停着蓝色拖网渔船 **海燕号**、红色木船 **海霞号** 和彩色小艇，岸边是鱼市、木栈桥与红白灯塔。  
同时提供 **轻量 Web 实时版**（`web/index.html`，Three.js r187）与 **Cycles 高质量静帧**（`renders/`）。

> 直接双击 `web/index.html` 即可在支持 WebGL 2 的现代浏览器中实时旋转/缩放查看：无需服务器、无需联网、无需 WASM 或任何外链资源。

---

## 在线 Demo（无需下载）

**[▶ 打开 太阳雨中的渔港 · 实时 3D 场景](https://fastfading.github.io/sunshower-fishing-harbor/)**

- 由 GitHub Pages 从 `web/` 目录自动部署（`.github/workflows/pages.yml`），每次推送到 `main` 分支都会自动更新；桌面 Chrome / Edge / Safari 与手机浏览器均可直接打开。
- 打开即玩：拖动旋转、滚轮缩放、右键平移，底部 6 个机位预设：全景 / 鱼市 / 栈桥 / 灯塔 / 渔船 / 俯瞰。
- 与仓库内 `web/index.html` 完全同源：纯静态、无后端、无外链 CDN、无 WASM 依赖。桌面首次打开传输约 **3.2 MB**（gzip），手机 / 平板自动切换到轻量模型，首次约 **1.7 MB**，再次打开由 Service Worker 本地缓存加速。

---

## 1. 快速入口

| 内容 | 路径 | 说明 |
|---|---|---|
| **网页实时版（推荐先看）** | `web/index.html` | HTTP(S) 下自动选择模型（桌面完整版 / 手机轻量版）；双击 `file://` 则加载内嵌模型离线打开 |
| 桌面完整 Web 模型 | `web/scene.glb` | 量化 GLB（约 8.0 MB；gzip 约 3.05 MB），311,944 三角面，可拖进任意 glTF 查看器 |
| 手机轻量 Web 模型 | `web/scene-mobile.glb` | 量化 GLB（约 3.9 MB；gzip 约 1.52 MB），142,839 三角面，手机 / 低功耗设备自动加载 |
| 离线内嵌场景 | `web/scene-data.js` | base64(gzip(scene.glb))，仅在 `file://` 双击或 `?offline=1` 时加载（约 4.07 MB） |
| 首页体积元数据 | `web/scene-meta.js` | 记录桌面 / 手机 GLB 与查看器的 gzip 后传输体积，供 HUD 显示与进度估算 |
| 离线缓存 | `web/sw.js` | Service Worker：HTML 网络优先，静态资源缓存优先（HTTPS 下生效，手机第二次打开可秒开） |
| Blender 工程 | `sunshower_fishing_harbor.blend` | Blender 5.3 保存，默认机位 `CAM_Hero`，约 17 MB |
| 最终渲染图 | `renders/` | 6 张 Cycles 静帧（见下） |
| 可复现构建脚本 | `scripts/` | 全程序化建模，无外部贴图/模型资产 |
| Web 查看器源码 | `webtools/src/` | `main.js` + `style.css` + `index.html` + `sw.js` |
| Web 构建 | `scripts/build_web.sh` | 重新导出桌面 / 手机双 GLB、压缩并打包网页 |

本地 HTTP 方式（同样可用）：

```bash
cd sunshower-fishing-harbor
python3 -m http.server 8000
# 打开 http://localhost:8000/web/
```

---

## 2. 网页版怎么玩

### 手机加载慢的原因与优化（v2）

第一版在手机上慢，主要是两个原因叠加：

1. **首屏网络体积偏大**：HTML 里写死了约 4.27 MB 的 `scene-data.js`（gzip 后约 3.17 MB），加上 `app.js` 和 HTML/CSS，首屏实际传输约 3.35 MB；对国内手机访问 GitHub Pages 的跨境链路来说，这是一笔不小的下载。
2. **先下完大 JS 再解码、再初始化**：浏览器必须先下载并解析 4.27 MB 的 base64 字符串 → 解码 → gunzip 出 8.0 MB GLB → 实例化 31.2 万三角面 / 520 个图元 / 179 材质，之后还要开启 4× MSAA HDR 合成、Bloom 和 2048 阴影，中低端手机会明显等待并伴随掉帧。

现在的做法：

- **不再默认加载 4.27 MB 的 base64 场景 JS**。`index.html` 只加载很小的 `scene-meta.js` 和 `app.js`（gzip 约 0.18 MB），**立即显示加载动画**，再 `fetch` 流式读取 GLB 并实时显示已下载 MB 与进度条。
- **手机 / 平板 / 低内存设备自动加载 `scene-mobile.glb`**：142,839 三角面、原始 3.9 MB、gzip 后约 **1.52 MB**；加查看器后手机首屏传输约 **1.7 MB**，约为原来的 **一半**，解析与显存占用也减半。
- **手机低功耗渲染模式**：像素比上限 1.0×、取消 4× MSAA HalfFloat HDR 合成与 Bloom（改用原生抗锯齿直出并直接在着色器内做 ACES 色调映射）、跳过 5 盏暖色点光、阴影贴图 1024、雨丝减少到 620+140+120 条、涟漪 16 个；仍保留完整模型内容与全部 6 个机位。
- **Service Worker**（GitHub Pages HTTPS 下自动注册）：`index.html` 网络优先保证更新，`app.js`、`scene-mobile.glb`、`style.css` 等静态资源缓存优先，**手机第二次打开基本秒开**，弱网/离线也能回退缓存。
- 想强制切换：`?quality=low` 桌面也可预览手机轻量模式；`?quality=high` 手机可强制完整模式；`?offline=1` 可测试内嵌离线加载；双击 `web/index.html`（`file://`）仍走内嵌离线模式，不依赖网络。

> 说明：GitHub Pages 在国内移动网络下本身可能存在跨境延迟或抖动；优化后首次下载已从 ~3.35 MB 降到 ~1.7 MB、二次访问基本走本地缓存。如果仍然觉得慢，瓶颈就主要是网络线路，而不是模型本身，可考虑把 `web/` 目录镜像到国内访问更快的静态托管 / CDN。

### 操作

- **拖动**旋转 · **滚轮**缩放 · **右键拖动**平移
- 底部机位预设：`全景 HERO` / `鱼市 MARKET` / `栈桥 PIER` / `灯塔 LIGHTHOUSE` / `渔船 BOATS` / `俯瞰 OVERVIEW`（数字键 `1–6` 切换，约 1.5 s 平滑运镜）
- 右侧开关：`自动环绕`（R）、`太阳雨`（P）、`彩虹`（K）、`光晕`（B，手机轻量模式自动隐藏）；右上角全屏（F）
- 运行时生成的效果：
  - **天空与云**：GLSL 程序化穹顶 —— 暖色地平线、蓝天、被西侧阳光照亮的奶油色云团、北侧压下来的蓝灰色阵雨云，以及轨道转到南侧时才会看到的低角度太阳光晕；云层缓慢漂移
  - **彩虹**：与 Cycles 同一套反日点/色带参数（内紫外红，视半径约 40°–43°），仅在相机视线中可见、会被建筑和山体正确遮挡；可一键关闭
  - **海面**：整块海面替换为实时 GLSL 水面 —— 5 组方向波 + 噪声细纹法线、菲涅尔天空反射、太阳高光、港池浅水色差、岸线浪花与堤岸泡沫，并带指数雾
  - **太阳雨**：1350 条冷色环境雨 + 330 条被阳光染暖的亮雨丝 + 跟随相机的 260 条近景雨；34 个扩散淡出的雨滴涟漪落在码头石板、栈桥木板与海面上（手机轻量模式为 620 + 140 + 120 条雨丝、16 个涟漪）
  - **动态细节**：8 艘船随波轻晃（升沉 + 横摇/纵摇）、两群海鸥在港池上空缓慢盘旋
  - **光照与后处理**：暖色方向光（约 23° 低角度，2048 阴影贴图只烘焙一次）+ 冷色天空补光 + 半球光 + 5 盏暖色点光；程序化 PMREM 白天环境反射；ACES Filmic 色调映射、4× MSAA HDR 合成、轻微 UnrealBloom、自适应 DPR；手机轻量模式改用原生抗锯齿直出 + ACES（无 Bloom / 无 HDR 合成）、1× DPR、1024 阴影

### 已实测（OpenCode 内置 Chromium 1296×816，Apple M4）

| 项目 | 桌面完整版（HTTP 流式） | 手机轻量模式（`?quality=low` 模拟） |
|---|---|---|
| 首次传输体积（gzip 后，GitHub Pages 估算） | 约 **3.2 MB**（GLB 3.05 MB + 查看器 ~0.17 MB） | 约 **1.7 MB**（GLB 1.52 MB + 查看器 ~0.18 MB） |
| GLB 原始大小 | 8.0 MB | **3.9 MB** |
| 场景三角面 / 图元 / 材质 | **311,944** / 520 / 179（减面约 68.6%） | **142,839** / 520 / 179（减面约 85.6%） |
| 像素比 / 抗锯齿 / 后处理 | 1.5× / 4× MSAA HDR + Bloom | 1.0× / 原生抗锯齿直出，无 Bloom |
| 阴影贴图 | 2048（一次性静态烘焙） | 1024（一次性静态烘焙） |
| 帧率 | 全景 / 鱼市 / 栈桥 / 灯塔 / 渔船 / 俯瞰 **54–60 FPS** | 同等视口模拟下 **60 FPS**（真实手机视 GPU 而定，已通过 1× DPR、关闭后处理大幅降负载） |
| 控制台报错 | 0 | 0 |
| 离线 `file://` / `?offline=1` | 内嵌 gzip 场景 **4.75 MB**（index+css+app.js ~0.69 MB + 内嵌 base64 4.07 MB），解压出 8.0 MB GLB | — |

> 为何不用 Draco / Meshopt（WASM）？内置预览环境和严格 CSP 会禁止 `WebAssembly.instantiate`，所以 GLB 采用标准 **KHR_mesh_quantization** 量化（桌面与手机两份），浏览器直接流式加载，无需 WASM。
> 手机首次打开从点击到加载完的耗时主要取决于手机到 GitHub Pages 的实际网速（1.7 MB 流量 + 少量解析）；加载完成后 3D 场景运行与交互均为本地 GPU 实时渲染。第二次打开由 Service Worker 缓存静态资源，几乎无需重新下载模型。

---

## 3. 场景里有什么

**渔港与水面**
- 石砌码头（约 90 m 宽，湿石板铺装、压顶石、系船桩、排水篦、下水台阶与二十余处积水/水洼）
- T 形木栈桥：木板铺面、桩柱、缆绳、双侧栏杆、入水爬梯、桥头平台；与港内渔船相连的系泊缆
- 东西防波堤：抛石护面 + 实心砌体堤芯 + 混凝土堤顶步道 + 海侧矮墙/系缆桩；东堤端绿色灯标（太阳能板 + 发光灯罩）
- 海面、近岸浪花、成对的红绿航道浮标与球形浮子

**灯塔（西防波堤尽头）**
- 红白相间锥形塔身（5 段）、石质基座环、东南向青色大门与门廊、7 扇小窗
- 外挑环形瞭望廊（托座 + 铁艺栏杆）、发光灯室（玻璃、钢框、灯芯）、红色穹顶、金色球与风向标
- 实体砌筑基座、设备小屋（红屋顶、门窗）、长椅、油桶、三角旗；旁边的海鸥与远处帆船

**渔港鱼市（约 27 m × 8 m 木构大棚）**
- 青绿色木柱石础、人字赤陶瓦屋顶、椽子与檩条、天沟落水管、屋脊大字 **“太阳雨渔港 / SUNSHOWER HARBOR”**
- 深蓝描金主招牌 **“渔港鱼市 · SUNSHOWER HARBOR FISH MARKET · DAILY FRESH CATCH / 05:00–19:00 / PIER 7”** + 太阳海浪徽标
- 橙白条纹布雨棚（30 条扇贝垂边）、支撑木杆、46 面三角彩旗、6 只红灯笼、8 盏暖光吊灯
- 4 个鱼摊：深海银鱼 / 鲜红鲷鱼 / 海虾鱿鱼 / 螃蟹贝类 —— 碎冰床、成排鲜鱼、柠檬片、砧板、弹簧秤、价签、搪瓷台面与青瓦柜台
- 4 位戴帽围裙鱼贩、后厨备料台、塑料周转箱、冰柜、挂网、货架与保温箱
- 门前：A 字黑板（今日鲜捕 / FRESH CATCH / 海风·阳光·骤雨 / 鱼市 → 30m）、木桶、龙虾笼、救生圈、橘猫

**码头堆场与街具**
- 10 盏墨绿铸铁港灯（码头 5 盏双臂、栈桥 5 盏单臂）、巨锚（石座 + 缆绳卷）、木质指路牌（鱼市 / 灯塔 / 栈桥）
- 晾晒网架 ×2（网线网格 + 橙色浮球）、长椅 ×4、鱼筐堆、手推鱼车、成串浮标、木桶、花箱
- 3 条横跨堆场的彩旗绳；石阶街从码头直上山坡钟楼

**山坡小镇**
- 32 栋彩色房屋：珊瑚 / 芥末黄 / 奶油 / 天蓝 / 薄荷 / 陶土 / 薰衣草 / 橄榄 / 桃粉等外墙，赤陶红 / 棕 / 石板灰 / 青绿屋顶，山墙 / 人字 / 老虎窗
- 每户带窗框、玻璃、百叶、窗台花箱、阳台铁栏、门廊雨棚、烟囱、木门、石阶与基础；6 家店铺：海风民宿、海盐杂货、观雨咖啡、渔港面包、旧书店、冰淇淋（招牌 + 条纹遮阳篷 + 橱窗）
- 山顶 **钟楼**：四面钟、拱形钟室（暖光）、环形观景廊、铜绿八角尖顶、金色风向标
- 码头两端地标：**港务处**（奶油墙、红四坡顶、钟、旗杆、蓝色百叶窗）与 **网具坊**（蓝色木板墙、推拉大门、暖光小窗）
- 植被：7 棵棕榈、16 棵柏树、19 棵松树、44 丛灌木花丛，以及由高度场生成的绿色山坡与远山山脊

**渔船与海上**
- **海燕号**：15.8 m 蓝色拖网渔船 —— 蓝白船壳、防污红线、柚木甲板、奶油色驾驶室、三面舷窗、青色尾门、桅杆雷达/探照灯/号角/救生筏、吊杆与渔网堆、浮球、鱼箱、救生圈、轮胎护舷、信号旗；“海燕号 / HAIYAN - HY-108”
- **海霞号**：9.9 m 红色木质渔船；“海霞号 / HAIXIA - HY-052”
- 5 艘彩色小艇：青绿（带遮阳篷）、橙色、明黄（红白遮阳篷）、天蓝（中控台）、珊瑚红（橙白遮阳篷），均带舷外机、船桨、木凳、缆绳、浮球与护舷
- 港外帆船（白帆、条纹主帆、红色三角旗）与成串小浮标

**太阳雨天气**
- 雨丝（Cycles 中为实体细长雨线，Web 中为实时线段）：冷色环境雨、被低角度阳光照亮的暖色雨丝、近景雨
- 彩虹（内紫外红 7 色带 + 柔和边缘，Cycles 中为相机光线专用发光材质，Web 中为实时着色器几何）
- 雨滴涟漪、水花、湿石板/木甲板/船壳的高光反射、码头与屋顶的暖色灯光

**人物与动物**
- 11 个程序化人物：4 位鱼贩、撑黄伞提包的母亲、撑红伞的小孩、撑透明伞戴草帽的老人、撑青伞拿相机的摄影者、穿黄雨衣提水桶的渔夫、撑橙伞的蓝雨衣女士、拿绳圈的红雨衣男孩
- 10 只停栖海鸥（系船桩、栏杆、屋脊、网架、灯塔廊台…）与两群共 9 只盘旋飞行的海鸥

---

## 4. 最终渲染图（`renders/`）

| 文件 | 机位 | 分辨率 |
|---|---|---|
| `hero.png` | 港外高位全景：灯塔、帆船、港池、渔船、鱼市、山坡小镇与完整彩虹 | 1920×1200 |
| `market.png` | 鱼市正面：主招牌、条纹雨棚、四个鱼摊与鱼贩、橘猫、水洼倒影 | 1600×1000 |
| `pier.png` | 栈桥回望小镇：栈桥栏杆、撑伞行人、彩旗、鱼市与钟楼 | 1600×1000 |
| `lighthouse.png` | 灯塔近景：红白塔身、灯室、防波堤步道、帆船与远处小艇 | 1600×1000 |
| `boats.png` | 渔船水面视角：海燕号、小艇、栈桥灯柱与山坡房屋 | 1600×1000 |
| `overview.png` | 港区俯瞰：两条防波堤、灯塔、港池、码头、鱼市、全镇与远山 | 1600×1000 |

渲染配置：Cycles（Metal GPU）、120 / 100 采样、OIDN 降噪、AgX Punchy、Fog Glow 合成。  
Blender 中保留 6 个相机：`CAM_Hero`、`CAM_Market`、`CAM_Pier`、`CAM_Lighthouse`、`CAM_Boats`、`CAM_Overview`。

---

## 5. 工程结构与复现

```text
sunshower-fishing-harbor/
├── sunshower_fishing_harbor.blend    # 最终 Blender 工程（约 17 MB）
├── renders/                          # 6 张 Cycles 最终渲染（已清洗 PNG 元数据）
├── .github/workflows/pages.yml       # GitHub Pages 自动部署（发布 web/ 目录）
├── web/                              # 可直接打开的实时网页版
│   ├── index.html                    # 入口（HTTP(S) 流式加载；file:// 离线内嵌）
│   ├── style.css
│   ├── scene-meta.js                 # 双 GLB 与查看器的 gzip 传输体积元数据（约 0.2 KB）
│   ├── app.js                        # 打包后的 Three.js 查看器（约 680 KB，gzip 约 0.18 MB）
│   ├── scene.glb                     # 桌面完整量化 GLB（约 8.0 MB；gzip ≈ 3.05 MB）
│   ├── scene-mobile.glb              # 手机 / 低功耗量化 GLB（约 3.9 MB；gzip ≈ 1.52 MB）
│   ├── scene-data.js                 # base64(gzip(scene.glb))，仅 file:// / ?offline=1 使用（约 4.07 MB）
│   └── sw.js                         # Service Worker：静态资源缓存优先，重复访问秒开
├── webtools/
│   ├── src/{main.js, style.css, index.html, sw.js}
│   ├── build.mjs                     # esbuild 打包 + gzip/嵌入 + 多端传输体积统计
│   └── package.json / package-lock.json
└── scripts/
    ├── build_all.py                  # Blender 一键重建整场景 + 渲染配置 + 保存
    ├── sh_helpers.py                 # 公共几何/材质/合批/文字/灯光封装（202 种材质）
    ├── sh_01_harbor_base.py          # 海面、山坡地形、石砌码头、木栈桥、防波堤、水洼、码头浪花
    ├── sh_02_market.py               # 鱼市木构大棚、招牌、条纹雨棚、四个鱼摊、鲜鱼、A 字牌、灯笼
    ├── sh_03_town.py                 # 32 栋山坡房屋、港务处、网具坊、钟楼、棕榈与树木、远山
    ├── sh_04_lighthouse.py           # 西防波堤灯塔与设备小屋、东防波堤绿色灯标
    ├── sh_05_boats.py                # 海燕号、海霞号、5 艘小艇、帆船、浮标、系泊缆
    ├── sh_06_props_people.py         # 港灯、巨锚、路牌、长椅、晾网架、堆场道具、11 个人物、海鸥、猫
    ├── sh_07_weather.py              # 彩虹、太阳雨雨丝、涟漪与水花
    ├── sh_08_render.py               # 世界天空、太阳与补光、合成器、相机、最终渲染
    ├── web_export.py                 # Blender -> 合并/减面/简化材质；SH_WEB_VARIANT=mobile 导出手机轻量 GLB
    ├── build_web.sh                  # 一键重建 Web 版（桌面 + 手机双 GLB + 查看器）
    ├── clean_png_meta.py             # 清洗 PNG 文本元数据
    ├── render_only.py                # 从 .blend 重新渲染预览或最终图
    ├── blender_kit.py / nm_helpers.py# 基础建模与文字/合批工具（沿用自同系列工程）
```

### 重建 Blender 场景

```bash
# macOS + Blender 5.3（文字使用 macOS 系统字体，其它系统请改 sh_helpers.py 里的 FONT_* 路径）
cd sunshower-fishing-harbor
env -u PYTHONHOME -u PYTHONPATH /Applications/Blender.app/Contents/MacOS/Blender -b -P scripts/build_all.py
# 或同时渲染最终静帧：
SH_RENDER=1 env -u PYTHONHOME -u PYTHONPATH /Applications/Blender.app/Contents/MacOS/Blender -b -P scripts/build_all.py
```

`build_all.py` 会清空场景并从零构建全部 685 个物体（663 个网格、约 99.4 万三角面、202 种材质、16 盏灯、6 个相机），然后保存 `sunshower_fishing_harbor.blend`（约 4 秒）。

### 重建 Web 版

```bash
cd sunshower-fishing-harbor
bash scripts/build_web.sh     # 需要 Node.js 20+；会自动 npm install、导出、量化、打包、内嵌 gzip
```

或手动分步（桌面 + 手机各跑一次导出）：

```bash
BL=/Applications/Blender.app/Contents/MacOS/Blender
cd webtools && npm install && cd ..
# 桌面完整版
env -u PYTHONHOME -u PYTHONPATH "$BL" -b sunshower_fishing_harbor.blend -P scripts/web_export.py
(cd webtools && npx gltf-transform optimize ../web/_raw_scene.glb ../web/scene.glb --compress quantize --texture-compress false --palette false --simplify false --join false --flatten true)
rm web/_raw_scene.glb
# 手机轻量版
SH_WEB_VARIANT=mobile env -u PYTHONHOME -u PYTHONPATH "$BL" -b sunshower_fishing_harbor.blend -P scripts/web_export.py
(cd webtools && npx gltf-transform optimize ../web/_raw_mobile.glb ../web/scene-mobile.glb --compress quantize --texture-compress false --palette false --simplify false --join false --flatten true)
rm web/_raw_mobile.glb
# 打包查看器、生成 scene-meta.js 与离线 scene-data.js
(cd webtools && node build.mjs)
```

Web 导出流程：
1. 丢弃 Blender 倒角/加权法线修改器，将 663 个网格合并为 25 个逻辑组并按组减面；桌面版总计 **311,944 三角面**（房屋 0.22、鱼市 0.38、摊位货品 0.23、渔船 0.42…），手机版通过 `SH_WEB_VARIANT=mobile` 使用更激进的减面比例（鱼市 0.18、房屋 0.09、货品 0.085、渔船 0.18–0.22…），总计 **142,839 三角面**；
2. 把程序化节点材质（海、石板、山草、木纹、屋瓦、木桶、船甲板、远山）替换为等效 PBR 参数，其余读取 Principled 基础色/粗糙度/金属度/自发光/透明度；
3. 不导出贴图与灯；雨、彩虹、海浪、天空云层、涟漪、太阳光晕均由查看器运行时生成；
4. 8 艘船与两群飞鸥以包围盒中心为原点，方便在 Three.js 中做浮沉/盘旋动画；
5. glTF-Transform 焊接、去重、量化出两份 GLB；Node 端计算 gzip 体积写入 `scene-meta.js`，并把桌面 GLB 的 gzip+base64 写进 `scene-data.js` 仅作 `file://` 离线回退；`index.html` 默认只加载 `scene-meta.js` 与 `app.js`。

---

## 6. 备注与已知差异

- Web 版为了首屏速度对模型减面、去掉倒角修改器并使用简化 PBR 材质；招牌小字与船名在近看时不如 Cycles 静帧细腻，最终画质以 `renders/` 为准。
- 手机轻量模式使用 `scene-mobile.glb`（142,839 三角面），关闭了 Bloom / 4× MSAA HDR 合成 / 点光并使用 1024 静态阴影；船、鱼市、人物与小镇内容与桌面版一致，近看细节会略粗，这是为手机首屏流量与帧率做的取舍。桌面若想体验完整模式可加 `?quality=high`，手机想强制完整模式同理。
- Service Worker 使用缓存优先策略提供静态资源；以后更新 `web/` 资源时请同步提升 `webtools/src/sw.js` 顶部的 `CACHE` 版本号（当前 `sunshower-harbor-v4`），以确保旧缓存被替换。
- 关于手机加载：首屏传输已从 ~3.35 MB 降至 ~1.7 MB（手机轻量版），且第二次访问命中 Service Worker 缓存；若首次打开仍慢，瓶颈通常是手机到 GitHub Pages 的跨境链路，可考虑把 `web/` 同步部署到国内访问更快的静态托管/CDN。
- Web 端不运行光线追踪 GI / 平面镜像反射：海面是实时 GLSL 着色器（菲涅尔天空反射 + 方向波法线 + 太阳高光 + 岸线浪花），码头水洼使用高反射 PBR 材质 + 环境贴图，建筑阴影由一次性烘焙的方向光阴影贴图提供（船与海鸥的微动不会更新阴影）。
- 内置浏览器 / 严格 CSP 环境无法使用 WASM，因此 GLB 未采用 Draco/Meshopt 扩展；`scene.glb` 使用标准 `KHR_mesh_quantization` 与 `KHR_materials_emissive_strength`，Three.js r187 原生支持。
- 所有模型、几何、排版文字与程序化材质均由脚本生成；未使用任何外部模型、贴图或生成式 3D 服务。字体为 macOS 自带 DIN Alternate Bold、Heiti SC / Arial Unicode；Three.js（MIT）与 glTF-Transform（MIT）仅作为查看器/压缩工具。
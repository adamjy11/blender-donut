# Sugar Tide · 草莓糖霜甜甜圈

参考 [arjun988/blender-skills](https://github.com/arjun988/blender-skills) 的 blender-director、prop-artist、realistic-style、materials、lighting、rendering 和 qa-review。使用独立的 Blender 后台进程，保留本机正在编辑的场景。

## 制作计划
- 一枚约 11 cm 的手工炸甜甜圈，真实米制比例，底部原点。金褐色面团保留浅色油炸腰线，覆草莓糖霜，点缀彩色糖针和小糖珠。
- 分层构建环形面团、内外滴边、配料，按比例展开 UV。先检查剪影，再加入表皮气孔、糖衣的细微起伏与反光。
- 青瓷盘搭配暖色细边。85 mm 近摄，左侧窗光、右侧补光和后方轮廓光。静帧用 Cycles，1800 × 1500。
- 可编辑母版使用程序材质，Web 版独立导出，目标 10 万三角面内、贴图上限 2048。核查正侧顶及斜视图、线框、面法线、接地、UV 和 GLB。

![成品渲染](donut.png)

## 文件与复现

- `blender/donut.blend` 包含面团、糖霜、彩糖、青瓷盘以及相机和灯光。打开后按 F12 渲染。
- `public/models/donut.glb` 仅含甜甜圈。面团和糖霜各自烘焙颜色、粗糙度与切线空间法线。彩糖采用顶点色。
- `blender/donut.py` 控制几何、材质、随机种子和布景。`blender/web.py` 仅在生成 GLB 时调用。

在项目根目录运行以下命令会重新生成成品。验收脚本使用本机安装的 blender-asset-qa。

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
"$B" -b --factory-startup --python-exit-code 1 -P blender/donut.py -- final
"$B" -b --factory-startup --python-exit-code 1 -P blender/donut.py -- web
npm run blender:qa
bash blender/review.sh blender/donut.blend SM_Brioche SM_Glaze SM_Sprinkles
```

## 面数与质检

| 组成 | Cycles 三角面 | Web 三角面 |
| --- | ---: | ---: |
| 面团 | 161,280 | 16,384 |
| 糖霜 | 322,560 | 18,816 |
| 彩糖 | 48,960 | 14,280 |
| 合计 | 532,800 | 49,480 |

上述数值只统计甜甜圈的三个网格。检查范围包括底部接地、封闭性、法线方向、UV 和 GLB 回读。多角度检查图位于临时目录 `_qa`，可按需重建。

## Amber Dusk · 暮色卧室

[打开卧室预览](bedroom.html) · [原图](bedroom.png) · [Blender 工程](blender/bedroom.blend) · [GLB](public/models/bedroom.glb)

![暮色卧室](bedroom.png)

这是同一目录下的独立卧室场景，按米建模。室内宽 5.4 米，净高 3.12 米。暖木床头搭配亚麻床品，阅读角靠窗。镜头一侧敞开，便于布光和拍摄。画面是室内设计效果图，未依据实际户型测绘。

在 Blender 5.2 中打开 bedroom.blend，按 F12 可重渲染 1920 × 1440 主图。木纹、织物、墙面颜色及高度贴图已打包。网页版按材质合并大部分网格，保留杯具与墙板的接缝。GLB 只包含室内模型，窗外远景、摄影灯光和 Cycles 材质细节保留在 Blender 工程中。

在项目根目录运行下方命令可重建卧室。验收脚本会重新打开工程并导入 GLB，按几何接缝检查封闭性，核对床架与地毯的接触高度。

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
"$B" -b --factory-startup --python-exit-code 1 -P blender/bedroom.py -- final
"$B" -b --factory-startup --python-exit-code 1 -P blender/bedroom.py -- web
npm run blender:qa:bedroom
```

## Afternoon Light · 午后光影

[新版卧室](sunroom.html) · [2400 × 1600 原图](sunroom.png) · [Blender 工程](blender/sunroom.blend) · [室内 GLB](public/models/sunroom.glb) · [上一版](bedroom.html)

![午后光影](sunroom.png)

[正面视角 · 窗格与树影](sunroom-front.png)

日光从左窗入射。窗框、窗外的枝叶和室内绿植共同投影，床头阅读灯只保留局部暖光。盖毯通过射线检测贴合被面，床品加入细褶与织物法线。相机使用 36 mm 焦距与轻微景深。

可直接打开 sunroom.blend 并按 F12 重新渲染，材质和环境贴图已经内嵌。GLB 用于查看室内模型，未烘入 Cycles 日光、窗外林景和景深。场景是按原卧室布局制作的室内效果图。

### 素材与复现

本版采用 Poly Haven 的 [Forest Slope](https://polyhaven.com/a/forest_slope) 窗外全景、[Wood Table 001](https://polyhaven.com/a/wood_table_001) 木纹和 [Fabric Pattern 07](https://polyhaven.com/a/fabric_pattern_07) 织物法线，按 [CC0](https://polyhaven.com/license) 使用。脚本从原卧室布局重新建模时会把上述素材下载到临时目录，直接打开工程无需下载。

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
"$B" -b --factory-startup --python-exit-code 1 -P blender/sunroom.py -- sun-final
"$B" -b --factory-startup --python-exit-code 1 -P blender/sunroom.py -- sun-web
"$B" -b --factory-startup blender/sunroom.blend --python-exit-code 1 -P blender/sunroom_front.py
npm run blender:qa:sunroom
```

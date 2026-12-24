# avnav · Webots 自动驾驶感知与导航

[English](README_EN.md) · [我的车道感知工作](docs/lane-map.md) · [离线回放](examples/lane-replay.ipynb)

悉尼大学 ELEC5308 · Group 6 · 2026 年第二学期  
五人团队在 Webots 城市场景中实现从相机感知到车辆控制的闭环驾驶。车辆能按规划路线通过路口、绕行停放车辆，并根据信号灯和交通标志调整车速。

[![车辆开始绕行前方停放车辆，下方展示目标检测和规划路径](assets/avnav-demo.jpg)](assets/videos/avnav-demo.mp4)

[从 01:24 看绕行](assets/videos/avnav-demo.mp4#t=84) · [完整视频 MP4](assets/videos/avnav-demo.mp4)

## 5 分 21 秒演示导览

演示由团队制作，原上传频道为 P F2APP。仓库中的 720p 视频无声，右侧有英文解说。以下是各段内的观察点，时间近似。

| 时间 | 画面 | 观察重点 |
|---|---|---|
| 01:24 | 城市路线 | 车辆绕行时，观察当前车道、历史车道点和规划路径的区别 |
| 02:23 | 切换目的地 | 同一路口的转向选择如何改变 |
| 03:20 | 行人遮挡 | 对比两种跟踪器在目标消失前后的 ID |
| 03:49 | 限速与停车标志 | 识别结果怎样影响目标速度 |
| 04:46 | 红绿灯 | 从红灯停车到绿灯放行 |

## 个人贡献 · 王麒皓（Workstream A）

- **车道感知**　我用 [SegFormer-B0](avnav/core/perception/segmenter.py) 分割道路与车道线，结合相机标定将像素投影到地面，估计[横向偏移和航向偏差](avnav/core/perception/lane_tracker.py)，并实现了 [OpenCV 备用方案](avnav/core/perception/classical_lane.py)。
- **弯道处理**　为减少急弯处从远处车道线推算车身位置的误差，我用轮速和陀螺仪数据将历史车道点转换到当前车身坐标系，构建[局部车道地图](avnav/core/navigation/local_lane_map.py)。
- **路线跟踪**　我用里程计和路口通行事件[跟踪路线进度](avnav/core/localisation/map_position.py)，无需 GPS。车辆行驶距离超出当前路段的容许范围或经过计划外路口时，模块报告地图失配并请求停车。
- **故障排查**　一次闭环测试中，第 227 帧的拟合置信度仅为 0.041，系统仍采纳了 −6.336 m 的偏移估计，转向指令达到上限。我在 A1 中引入 0.10 的置信度阈值，并将这帧分割掩码保存为[回归测试用例](tests/test_lane_tracker.py)。

[车道感知与弯道测试详解](docs/lane-map.md) · [回放第 227 帧](examples/lane-replay.ipynb)

## 从跟随车道到驶向目的地

第一阶段（A1）把相机、深度和车辆运动信息接入统一接口。车辆在急左弯曾驶离车道。由于最近的有效车道点也在车前约 6.6 m，仅用当前帧向车身位置外推容易产生偏差。

第二阶段（A2）用轮速与陀螺仪估计车辆运动，将历史车道点更新到当前车辆坐标系。团队同时加入 A* 路线规划、目标遮挡跟踪、交通规则和 MPC 控制。车辆在路口按计划转向，遇到停放车辆时可以绕行，出现危险或地图失配时停车。

## 系统结构

```mermaid
flowchart TD
  W[Webots 仿真环境] --> S[传感器数据]
  S --> A[车道感知与局部地图]
  S --> B[目标检测与跟踪]
  S --> C[交通标志与信号灯识别]
  R[道路地图与目的地] --> P[路线规划与位置跟踪]
  S --> P
  A --> D[驾驶决策与控制]
  B --> D
  C --> D
  P --> D
  D --> V[车辆转向、油门与制动]
  V --> W
```

[适配层](avnav/adapters/)负责循环读取传感器并执行指令。[核心流水线](avnav/core/pipeline.py)每次接收一个 `SensorFrame`，返回一个 `ControlCommand`，核心模块不直接导入 Webots。图中回路表示车辆运动影响下一帧观测。

**两个控制目录**　[controllers/](controllers/avnav_pedestrian/avnav_pedestrian.py) 中的行人脚本在车辆接近时触发过街。它读取仿真位置来安排场景，这些位置不会传给驾驶算法。[avnav/core/control/](avnav/core/control/) 为自车计算转向、油门和制动，默认使用 MPC，保留 Pure Pursuit 对照方案。

**坐标与单位**　[接口定义](avnav/core/common/types.py)采用车体前向 x、左向 y、上向 z，原点在后轴中心。车道点从相机地面投影点量起，融合前需补偿 1.72 m 前向安装偏移。障碍物距离采用相机前向平面深度。核心使用米、秒和弧度，速度单位为 m/s。

## 如何验证

| 团队闭环场景 | 记录结果 |
|---|---|
| 左右弯道，目标速度 8 m/s | 左右各五次，MPC 与 Pure Pursuit 分别通过 10/10 |
| 城市基础路线 | 5/5 通过 |
| 经过两个路口的目标路线 | 5/5 完成，未触发地图失配 |
| 绕行停放车辆 | 5/5 通过 |

每组五次分别从标准状态、左右各偏移 0.3 m、左右各偏航 2° 出发。上述记录来自不同开发阶段的团队仿真。路线进度依靠里程计和路口事件计算，GPS 用于事后评分。正常路线未触发停车，不能说明所有异常均能被识别。

[第 227 帧回放](examples/lane-replay.ipynb)展示一次真实的仿真故障排查。早期算法曾估计出 −6.336 m 的横向偏移。团队改进拟合后，当前代码从同一掩码得到约 +0.481 m。这里用传统算法结果交叉检查，该帧没有真实偏移标签。

## 本地运行

在仓库根目录使用 Python 3.12 虚拟环境。安装开发依赖后，以下检查不需要 Webots 或模型权重。

```bash
python -m pip install -e ".[dev]"
python -m pytest tests/test_lane_tracker.py tests/test_map_position.py
python -m pytest -m "not inference and not webots" -rs
```

可选安装 `python -m pip install -e ".[presentation]"`，然后运行 `jupyter lab examples/lane-replay.ipynb`。示例只读取单帧掩码，不需要启动整个驾驶系统。

团队演示使用 Webots R2025a。实时入口为 [run_webots_pipeline.py](tools/run_webots_pipeline.py)，场景位于 [worlds/](worlds/)。本版省略完整录制数据和三个团队权重，无法直接重跑完整演示。外部资源、检查方式与安装说明见[英文指南](README_EN.md#setup-and-data-boundaries)。

## 离线测试

**本地验证**　Python 3.12 独立开发环境下，1,710 项通过，47 项录制数据测试及 1 项权重测试跳过，6 项推理测试未选中。Ruff 检查与 Sphinx 文档构建通过。

## 团队分工

| 分工 | 实现与代码 |
|---|---|
| A · Qihao Wang | [SegFormer-B0 和 OpenCV 车道检测](avnav/core/perception/)、[局部地图](avnav/core/navigation/local_lane_map.py)、[路线位置跟踪](avnav/core/localisation/map_position.py) |
| B · Jiaxing Xie | [目标检测与跟踪](avnav/core/perception/)、距离和碰撞时间估计 |
| C · Yang Yang | 交通标志、信号识别与[速度规划](avnav/core/navigation/speed_planner.py) |
| D · Weiyi Wang | [车辆控制](avnav/core/control/)、共享接口及评估 |
| E · Liaoyuan Peng | [Webots 适配](avnav/adapters/)、[场景](worlds/)、导航与系统集成 |

## 来源

基于团队 avnav 快照 `8f354a1` 整理。项目保留 [AGPL-3.0-only](LICENSE) 与 [A1 MIT 声明](LICENSE-MIT-A1.txt)。Webots 派生场景与行人脚本保留原作者和 [Apache-2.0 声明](LICENSE-Apache-2.0.txt)。演示视频由团队提供，使用范围与代码许可分开。

# avnav · Autonomous driving in Webots

[中文](README.md) · [Lane replay](examples/lane-replay.ipynb)

University of Sydney · ELEC5308 · Group 6 · Semester 2, 2026

Our five-person team built a car that follows a planned route through a simulated city, passes parked vehicles and responds to signs and traffic lights.

[![The car begins a pass. The lower panels show detections and the planned path.](assets/avnav-demo.jpg)](assets/videos/avnav-demo.mp4)

[Watch the pass at 01:24](assets/videos/avnav-demo.mp4#t=84) · [Full video, 5:21, silent with English captions](assets/videos/avnav-demo.mp4)

## My contributions · Qihao Wang

- **Lane perception.** I projected [SegFormer-B0 masks](avnav/core/perception/segmenter.py) onto the road plane to estimate [lateral offset and heading](avnav/core/perception/lane_tracker.py). I also implemented an [OpenCV fallback](avnav/core/perception/classical_lane.py).
- **Bends and route progress.** I used wheel speed and yaw rate to move earlier observations into the current vehicle frame in the [local lane map](avnav/core/navigation/local_lane_map.py). My [route tracker](avnav/core/localisation/map_position.py) checks distance and intersection events against the planned route without GPS and requests a stop on mismatch.
- **Regression testing.** I saved the segmentation mask from frame 227 as a [test case](tests/test_lane_tracker.py). At confidence 0.041, an estimated offset of −6.336 m was accepted and steering saturated. I added a 0.10 confidence gate in A1. After subsequent team changes to the fit, the [offline replay](examples/lane-replay.ipynb) returns about +0.481 m.

## From lane following to route navigation

We built a closed-loop urban driving system in two stages. A1 connected image segmentation, object ranging, driving decisions and vehicle actuation. On a tight left bend the vehicle left its lane. The closest useful lane samples were about 6.6 m ahead, making a single-frame extrapolation unreliable.

In A2 we carried lane points between frames using wheel speed and yaw rate. A road graph and A* supplied a route through intersections. Object tracking, traffic rules, overtaking and steering then had to agree on a path and a safe speed. The silent, captioned team video covers the city route, replanning, occlusion, speed signs and traffic lights.

## System architecture

```mermaid
flowchart TD
  W[Webots] --> S[Sensor data]
  S --> A[Lane perception and local map]
  S --> B[Detection and tracking]
  S --> C[Signs and lights]
  R[Road map and destination] --> P[Route planning and localisation]
  S --> P
  A --> D[Driving decisions and control]
  B --> D
  C --> D
  P --> D
  D --> V[Steering, throttle and brakes]
  V --> W
```

## Reading the code

The [adapter](avnav/adapters/webots_adapter.py) owns the loop. Each call to [Pipeline.process](avnav/core/pipeline.py) maps one SensorFrame to a ControlCommand. [The import test](tests/test_import_guard.py) enforces the simulator boundary.

**Two control layers.** [Vehicle control](avnav/core/control/) includes the default MPC and the pure pursuit comparison path. The [pedestrian controller](controllers/avnav_pedestrian/avnav_pedestrian.py) is a Webots scenario actor. It watches the approaching car to time a crossing. Its privileged simulation data never enters the driving core.

**Geometry.** The [contracts](avnav/core/common/types.py) place the vehicle origin at the rear axle, with x forward, y left and z up. Add the camera's 1.72 m forward offset to lane samples before transporting them with ego-motion. Depth is measured along the optical axis. Closing speed uses that same axis. Distances, times, angles and speeds use metres, seconds, radians and m/s respectively.

**Location checks.** The tracker integrates odometry along each route leg and advances when the navigator completes a crossing. Unexpected crossings or excess travel beyond a leg's allowance latch a mismatch and request a stop. GPS traces are used for offline scoring.

## Evidence and limits

The team used five starts per scenario, including the nominal pose, lateral shifts of ±0.3 m and yaw shifts of ±2°. Both controllers passed ten bend runs each at a target of 8 m/s. City, destination and overtaking routes passed five runs each in their respective configurations. The destination runs had zero mismatch events. These are historical simulation results across development milestones. They do not measure fault detection recall or real-world driving safety.

The [frame 227 notebook](examples/lane-replay.ipynb) decodes a stored segmentation mask and exercises the current lane geometry code. It compares against an independent historical estimate because this frame has no ground-truth lane offset. [Bend measurements](docs/bend-offsets.svg) are system-level data.

## Setup and data boundaries

Use Python 3.12 in a fresh virtual environment. On Windows activate with `.venv\Scripts\Activate.ps1` in PowerShell. On macOS or Linux use `source .venv/bin/activate`.

```bash
python -m venv .venv
# Activate the environment before continuing.
python -m pip install -e ".[dev]"
python -m pytest -m "not inference and not webots" -rs
python tools/run_ci_checks.py
```

For the optional notebook install `python -m pip install -e ".[presentation]"` and run `jupyter lab examples/lane-replay.ipynb`. The article and notebook use the small regression fixtures under [tests/data](tests/data/).

- The original recordings are omitted. Replay tests skip if `tests/data/recordings/` is absent. Restore the complete original directory only if you have access. A partial dataset may fail.
- The detector, traffic-light colour and speed-limit checkpoints are omitted. The checkpoint test checks for `models/avnav_speed_limit_value_calibrated.pt`. Inference requires the relevant assets and optional dependencies. SegFormer fetches pretrained weights on first use.
- The original stack used Webots R2025a, the inference extra and Ultralytics 8.4.184. [Worlds](worlds/), [runner](tools/run_webots_pipeline.py), [bend checks](tools/bend_acceptance.py) and [city checks](tools/city_acceptance.py) document how the integration works. A full live replay requires assets beyond this distribution.

## Offline tests

**Local check.** In a fresh Python 3.12 development environment, 1,710 tests passed. The absent recordings account for 47 skips and a missing checkpoint for one. Six inference tests were deselected. Ruff and the Sphinx build passed. [Apache 2.0 text for derived Webots assets](LICENSE-Apache-2.0.txt).

## Team

| Contributor | Responsibilities |
|---|---|
| Qihao Wang (portfolio author) | [Segmentation](avnav/core/perception/segmenter.py), [lane geometry](avnav/core/perception/lane_tracker.py), [classical fallback](avnav/core/perception/classical_lane.py), [local lane map](avnav/core/navigation/local_lane_map.py), [route progress](avnav/core/localisation/map_position.py) and overlays |
| Jiaxing Xie | Detection, tracking, ranging and time to collision |
| Yang Yang | Traffic signs and lights, speed planning and longitudinal arbitration |
| Weiyi Wang | Control, common interfaces and evaluation |
| Liaoyuan Peng | Webots adapter, worlds, navigation, CI and integration |

## Credits and licensing

Adapted from Group 6's avnav snapshot `8f354a1`. Portfolio changes include bilingual documentation, a standalone replay and optional-data checks. See [AGPL-3.0-only](LICENSE) and the [A1 MIT notice](LICENSE-MIT-A1.txt). Derived Webots material retains its source notices. The team demonstration is credited separately to the team and uploader P F2APP.

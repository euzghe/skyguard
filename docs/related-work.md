# Related work

A first literature survey of UAV geofencing done while planning a benchmark paper: how geofence strategies behave on a real autopilot (PX4) under wind and command latency. Each entry says what the work does and how it relates to SkyGuard.

Status: survey in progress (December 2026). Claims marked *(abstract only)* still need to be checked against the full text.

## Breach prevention close to SkyGuard's approach

- **Balachandran, Narkawicz, Muñoz, Consiglio (2018).** [A Geofence Violation Prevention Mechanism for Small UAS](https://www.icas.org/icas_archive/ICAS2018/data/papers/ICAS2018_0393_paper.pdf). ICAS Congress. Closure-rate constraints and a warning distance built from position uncertainty and braking distance, enforced by a reference governor; simulation only. Its warning distance is very close to SkyGuard's stopping-distance check.
- **Cavanini, Ferracuti, Ippoliti, Orlando (2023).** [Model Predictive Control for UAV Geofencing](https://iris.univpm.it/handle/11566/325414). CoDIT. MPC that recomputes speed limits from the maximum deceleration so the vehicle stops at the fence; simulation. *(abstract only)*
- **Zhang et al. (2017).** [Model Predictive Control Based Dynamic Geofence System for UAVs](https://doi.org/10.2514/6.2017-0675). AIAA Infotech. Speed-scaled circular soft geofences with a braking controller for a quadcopter. *(known from citations)*
- **Hermand, Nguyen, Hosseinzadeh, Garone (2018).** [Constrained Control of UAVs in Geofencing Applications](https://pantheon.inf.uniroma3.it/images/Publications/8.pdf). IEEE MED. Explicit reference governor; indoor AR.Drone flights; [code](https://github.com/ehermand/saas-uav-ulb).
- **Singletary, Swann, Chen, Ames (2022).** [Onboard Safety Guarantees for Racing Drones: High-Speed Geofencing with Control Barrier Functions](https://arxiv.org/abs/2201.04331). IEEE RA-L. Implicit CBF with a backup controller on a racing drone above 100 km/h; [code](https://github.com/DrewSingletary/racing_drone_geofencing); no wind tests.

## Wind and buffer sizing

- **Stevens, Atkins (2020).** [Generating Airspace Geofence Boundary Layers in Wind](https://par.nsf.gov/servlets/purl/10165605). JAIS. Warning and override layers sized from braking distance plus a wind-direction buffer; geometry only, constant wind, no flight.
- **D'Souza, Ishihara, Nikaido, Hasseeb (NASA Ames).** [Feasibility of Varying Geo-Fence around an Unmanned Aircraft Operation based on Vehicle Performance and Wind](https://ntrs.nasa.gov/citations/20180008739). Fence size from vehicle performance and wind (forecast, sensor and CFD wind); simplified quadrotor + PID simulation.
- **Torens, Nikodem, Dauer, Schirmer, Dittrich (2020).** [Geofencing requirements for onboard safe operation monitoring](https://core.ac.uk/download/395063772.pdf). CEAS Aeronautical Journal. Requirements and a taxonomy of geofencing; notes that dynamic, predictive buffers for weather are still open.

## Monitoring, guidance and geometry

- **Young, Dill, Hayhurst, Gilabert (2017).** [Safeguard: Progress and Test Results for a Reliable Independent On-Board Safety Net for UAS](https://ntrs.nasa.gov/citations/20170009617). NASA. Independent onboard geofence; HIL, Monte Carlo and flight tests.
- **Yoon, Chou, Chen, Frew, Sankaranarayanan.** [Predictive Runtime Monitoring for Linear Stochastic Systems and Applications to Geofence Enforcement for UAVs](https://par.nsf.gov/servlets/purl/10171862). Data-driven stochastic monitor; alarms only, no braking.
- **Stevens, Atkins (2016).** [Multi-Mode Guidance for an Independent Multicopter Geofencing System](https://deepblue.lib.umich.edu/bitstream/2027.42/140607/1/6.2016-3150.pdf). AIAA AVIATION. Shared control, return home and loiter modes in simulation.
- **Thomas, Sarhadi (2024).** [Geofencing Motion Planning for UAVs Using an Anticipatory Range Control Algorithm](https://doi.org/10.3390/machines12010036). MDPI Machines. Fixed-wing anticipatory turns; simulation; wind and ArduPilot integration left as future work.
- **Vagal, Markantonakis, Shepherd (2021).** [A New Approach to Complex Dynamic Geofencing for UAVs](https://arxiv.org/abs/2110.09453). IEEE/AIAA DASC. Alpha shapes and Voronoi geometry; AirSim and an ArduPilot quadcopter.
- **Hosseinzadeh (2021).** [UAV geofencing: navigation of UAVs in constrained environments](https://www.sciencedirect.com/science/chapter/edited-volume/abs/pii/B9780128202760000297). Book chapter surveying geofencing as constrained control. *(abstract only)*

## Latency and benchmarks

- **Molnar, Kiss, Ames, Orosz (2023).** [Safety-Critical Control with Input Delay in Dynamic Environment](https://arxiv.org/abs/2112.08445). IEEE TCST. Shows that controllers designed safe without delay can lose safety with delay; the theory behind the latency experiments.
- **Azeem, Tareen, Ullah (2026).** [GPS-Triggered Adaptive Trajectory Control and SDR-Based RF Jamming for UAV Geofencing](https://arxiv.org/abs/2611.12671). Measures about 1 s end-to-end enforcement latency, but does not vary it.
- **Yuan et al. (2022).** [safe-control-gym](https://arxiv.org/abs/2109.06325). Open benchmark for safe control with disturbance injection (PyBullet quadrotors); no real autopilot, no geofence.
- **Llanes, Coogan (2023).** [A ROS Package for UAV Run Time Assurance with In-the-Loop Reachability](https://coogan.ece.gatech.edu/papers/pdf/llanes2023scitech.pdf). AIAA SciTech. Open-source ROS2 safety layer interfacing PX4 (collision avoidance).

## Autopilot baselines

- [PX4 geofence](https://docs.px4.io/main/en/flying/geofence.html): the action triggers after the breach; a contingency geofence acts before it. Behaviour differs between versions, so the version must be pinned.
- [ArduPilot simple avoidance with fences](https://ardupilot.org/copter/docs/common-simple-object-avoidance.html): stops at the fence in manual modes such as Loiter.

## Gap this project targets

In this survey no study compared geofence strategies head to head on a real autopilot under wind and command latency, with open code. "Not found" is not "does not exist": the survey is still being checked.

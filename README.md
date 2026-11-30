# 🚀 Autonomous Rocket Landing Simulator

A powered-descent simulator in which a controller lands a rocket on Earth, the Moon or Mars.
The project has two parts: a **C++ simulation engine** that writes flight telemetry, and a
**Streamlit dashboard** (pure Python) where you set the starting conditions and watch the landing.

**Live demo:** https://autonomous-rocket-landing-simulator-1-4h8qctbajwriz3a74ztagc.streamlit.app/

| Earth | Moon | Mars |
|---|---|---|
| ![Earth soft landing](screenshots/live-earth-soft-landing.png) | ![Moon soft landing](screenshots/live-moon-soft-landing.png) | ![Mars soft landing](screenshots/live-mars-soft-landing.png) |

---

## What it does

- Simulates a one-dimensional vertical descent under planetary gravity (Earth 9.81, Moon 1.62, Mars 3.71 m/s²).
- A controller decides the thrust at every time step: the rocket free-falls while high up, then
  burns hard and slows down so it reaches the ground gently.
- Judges the result at touchdown: **soft landing**, **hard impact**, or **did not reach the ground**.
- Plots altitude, velocity and thrust against time, and shows the raw simulation data.

## Two implementations of the same idea

| Part | Language | Where | Purpose |
|---|---|---|---|
| Simulation engine | C++20 (CMake) | `src/` | Runs a full descent from 5,000 m and writes `telemetry.csv` |
| Dashboard | Python, Streamlit | `dashboard/app.py` | Interactive hosted demo with adjustable mass, altitude, speed and time step |

The dashboard contains its own Python version of the rocket and controller (originally from
`simulation/` and `ai/`), so it deploys as a single file. The hosted app does not run the C++
program; the two implementations use the same landing approach with slightly different details.

## How the controller works

The controller follows an altitude-dependent speed profile instead of aiming for one fixed speed:

1. **Wanted speed from altitude.** `v_wanted = -sqrt(2 · a_brake · altitude)`, where `a_brake` is half of
   the deceleration the engine can add on top of gravity. High up the rocket may fall fast; near the
   ground the wanted speed shrinks towards the touchdown speed.
2. **Touchdown speed.** The wanted speed never gets closer to zero than the chosen touchdown speed
   (at least 0.5 m/s in the dashboard, 2 m/s in the C++ engine), so the rocket always reaches the ground.
3. **Correction.** Thrust = gravity compensation plus a correction proportional to the speed error,
   limited between zero and the engine maximum (30 m/s² of thrust acceleration at full throttle).
4. **C++ engine extras.** A full PID controller with anti-windup (the integral only accumulates
   while the throttle is not saturated), and thrust is cut when the fuel is empty.

## Results

Dashboard, default settings (1,000 kg, 1,000 m start, -50 m/s initial speed, 0.1 s time step):

| Planet | Outcome | Touchdown speed | Flight time |
|---|---|---|---|
| Earth | Soft landing | 1.58 m/s | 15.8 s |
| Moon | Soft landing | 1.22 m/s | 18.2 s |
| Mars | Soft landing | 1.16 m/s | 16.6 s |

The raw data shows the burn: thrust is zero while the rocket accelerates, then rises to about
20,000 N as it slows down, and the last row ends at altitude 0.

![Earth burn data](screenshots/live-earth-burn-data.png)

C++ engine (start at 5,000 m, 0 m/s, 1,000 kg fuel budget, 0.01 s steps):

| Planet | Touchdown speed |
|---|---|
| Earth (9.81) | 2.32 m/s |
| Moon (1.62) | 2.27 m/s |
| Mars (3.71) | 2.17 m/s |

The Earth run is saved as `telemetry.csv` (about 4,400 rows: time, altitude, velocity,
acceleration, fuel, throttle).

If the starting conditions are impossible, for example 100 m up at -200 m/s, the engine cannot
stop the rocket in time and the dashboard reports a hard impact.

## Run it

### Dashboard

```bash
pip install streamlit pandas
streamlit run dashboard/app.py
```

### C++ engine

```bash
cmake -S . -B build
cmake --build build
./build/rocket_sim 9.81        # gravity in m/s²; writes telemetry.csv in the current folder
```

On Windows with the MinGW compiler that ships with CLion, run the program from CLion, or add
MinGW's `bin` folder to `PATH` first; otherwise Windows cannot find the compiler's runtime libraries.

## Limitations

- One-dimensional (vertical only): no horizontal motion, steering or tilt.
- Constant gravity and no atmosphere, so no drag or wind.
- The dashboard's rocket has constant mass and no fuel limit. In the C++ engine fuel is tracked but
  does not change the vehicle's mass, and thrust is modelled directly as an acceleration. Neither
  model includes engine lag.
- Simple Euler integration. The dashboard's time step is limited to 0.1 s because the controller
  becomes unstable at larger steps (the thrust flickers between low and maximum values).
- No automated tests yet.

## Version notes

An earlier version of the dashboard drove the rocket's speed to the target speed at every altitude,
so with the default settings it settled into a hover about 95 m below the start and still reported a "soft landing". The
controller and the outcome check were rewritten: the outcome is now judged only when the rocket
reaches the ground, and a rocket that never gets there is reported as such. The original C++ engine
also crawled down at a constant 2 m/s for about 40 minutes and kept thrusting after its fuel ran
out; both problems were fixed.

## Project structure

```
src/                 C++ engine: physics, controller, telemetry writer, main
CMakeLists.txt       Build configuration for the C++ engine
dashboard/app.py     Streamlit dashboard (the hosted demo)
config/settings.py   Planet gravity values
simulation/, ai/     Earlier Python modules the dashboard code was taken from
screenshots/         Images used in this README
telemetry.csv        Sample output of the C++ engine (Earth)
```

## Roadmap

- Plot the C++ telemetry in the dashboard.
- Add tests for the controller and the physics.
- Two-dimensional motion, atmospheric drag, fuel mass and a throttle limit.
- Compare the controller with a PID tuned on randomised starting conditions.

## Author

Jones
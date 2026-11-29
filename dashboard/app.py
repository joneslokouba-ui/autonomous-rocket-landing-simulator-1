import streamlit as st
import pandas as pd
import math
import os
import sys

# Allow imports from repo root (config/) since this file runs from dashboard/
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.append(project_root)

from config.settings import PLANET_GRAVITY, DEFAULT_PLANET


# --- Simulation core (from simulation/rocket.py) ---
class Rocket:
    def __init__(self, mass=1000.0, thrust=15000.0, altitude=0.0, velocity=0.0):
        self.mass = mass
        self.thrust = thrust
        self.velocity = velocity
        self.altitude = altitude

    def update(self, dt, gravity=9.81):
        acceleration = (self.thrust / self.mass) - gravity
        self.velocity += acceleration * dt
        self.altitude += self.velocity * dt
        return self.altitude, self.velocity


# --- Landing controller: follows a descent-speed profile that depends on altitude ---
MAX_ACCEL = 30.0   # maximum thrust acceleration (m/s^2), same value as the C++ engine
GAIN = 10.0        # speed-error gain (1/s); needs a time step of 0.2 s or less
MIN_SINK = 0.5     # smallest touchdown sink rate (m/s) so the rocket always lands


class LandingController:
    def __init__(self, target_velocity=0.0):
        self.target_velocity = target_velocity

    def compute_thrust(self, rocket, gravity):
        # Braking deceleration: half of what the engine can add on top of gravity
        a_brake = max(0.5 * (MAX_ACCEL - gravity), 0.5)
        altitude = max(rocket.altitude, 0.0)
        # Fast when high, slower as the ground gets closer
        profile_speed = -math.sqrt(2.0 * a_brake * altitude)
        touchdown_speed = min(self.target_velocity, -MIN_SINK)
        wanted_velocity = min(touchdown_speed, profile_speed)
        error = wanted_velocity - rocket.velocity
        thrust = rocket.mass * (gravity + GAIN * error)
        return min(max(0.0, thrust), rocket.mass * MAX_ACCEL)


# --- Streamlit UI ---
st.set_page_config(page_title="Autonomous Rocket Landing Simulator", layout="wide")
st.title("🚀 Autonomous Rocket Landing Simulator")
st.caption("Proportional-control landing simulation — mass, thrust, and planetary gravity driven.")

with st.sidebar:
    st.header("Planet Selection")
    planet = st.selectbox(
        "Select Planet",
        list(PLANET_GRAVITY.keys()),
        index=list(PLANET_GRAVITY.keys()).index(DEFAULT_PLANET),
    )
    gravity = PLANET_GRAVITY[planet]
    st.metric(label="Surface gravity (m/s²)", value=f"{gravity:.2f}")

    st.header("Initial Conditions")
    mass = st.slider("Mass (kg)", 500.0, 5000.0, 1000.0, step=50.0)
    altitude = st.slider("Initial altitude (m)", 100.0, 5000.0, 1000.0, step=50.0)
    velocity = st.slider("Initial velocity (m/s, negative = descending)", -200.0, 50.0, -50.0, step=1.0)
    target_velocity = st.slider("Target landing velocity (m/s)", -20.0, 5.0, 0.0, step=0.5)
    dt = st.slider("Time step (s)", 0.01, 0.1, 0.1, step=0.01)
    max_steps = st.slider("Max simulation steps", 100, 5000, 1000, step=100)
    run = st.button("Run Simulation", type="primary")

if run:
    rocket = Rocket(mass=mass, thrust=0.0, altitude=altitude, velocity=velocity)
    controller = LandingController(target_velocity=target_velocity)

    history = {"time": [], "altitude": [], "velocity": [], "thrust": []}
    t = 0.0
    landed = False

    for step in range(max_steps):
        thrust = controller.compute_thrust(rocket, gravity)
        rocket.thrust = thrust
        alt, vel = rocket.update(dt, gravity)

        if alt <= 0:
            alt = 0.0
            landed = True

        history["time"].append(t)
        history["altitude"].append(alt)
        history["velocity"].append(vel)
        history["thrust"].append(thrust)

        t += dt

        if landed:
            break

    df = pd.DataFrame(history)
    touchdown_speed = abs(df["velocity"].iloc[-1])

    if not landed:
        outcome = "⏱ Did not reach the ground"
    elif touchdown_speed < 5.0:
        outcome = "✅ Soft landing"
    else:
        outcome = "💥 Hard impact"

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Planet", planet)
    col2.metric("Outcome", outcome)
    col3.metric("Final velocity (m/s)", f"{df['velocity'].iloc[-1]:.2f}")
    col4.metric("Time to landing (s)", f"{df['time'].iloc[-1]:.1f}" if landed else "N/A")

    st.subheader("Altitude vs Time")
    st.line_chart(df.set_index("time")["altitude"])

    st.subheader("Velocity vs Time")
    st.line_chart(df.set_index("time")["velocity"])

    st.subheader("Thrust vs Time")
    st.line_chart(df.set_index("time")["thrust"])

    with st.expander("Raw simulation data"):
        st.dataframe(df, use_container_width=True)
else:
    st.info("Select a planet and initial conditions in the sidebar, then click **Run Simulation** to begin descent.")
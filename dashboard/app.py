import streamlit as st
import pandas as pd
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


# --- AI controller (from ai/controller.py) ---
class LandingController:
    def __init__(self, target_velocity=0):
        self.target_velocity = target_velocity

    def compute_thrust(self, rocket, gravity):
        error = rocket.velocity - self.target_velocity
        kp = 500
        thrust = rocket.mass * (gravity - kp * error / 1000)
        return max(0, thrust)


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
    dt = st.slider("Time step (s)", 0.01, 1.0, 0.1, step=0.01)
    max_steps = st.slider("Max simulation steps", 100, 5000, 1000, step=100)
    run = st.button("Run Simulation", type="primary")

if run:
    rocket = Rocket(mass=mass, thrust=0.0, altitude=altitude, velocity=velocity)
    controller = LandingController(target_velocity=target_velocity)

    history = {"time": [], "altitude": [], "velocity": [], "thrust": []}
    t = 0.0

    for step in range(max_steps):
        thrust = controller.compute_thrust(rocket, gravity)
        rocket.thrust = thrust
        alt, vel = rocket.update(dt, gravity)

        history["time"].append(t)
        history["altitude"].append(alt)
        history["velocity"].append(vel)
        history["thrust"].append(thrust)

        t += dt

        if alt <= 0:
            break

    df = pd.DataFrame(history)

    landed_safely = abs(df["velocity"].iloc[-1]) < 5.0 if len(df) else False
    outcome = "✅ Soft landing" if landed_safely else "💥 Hard impact"

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Planet", planet)
    col2.metric("Outcome", outcome)
    col3.metric("Final velocity (m/s)", f"{df['velocity'].iloc[-1]:.2f}" if len(df) else "N/A")
    col4.metric("Time to landing (s)", f"{df['time'].iloc[-1]:.1f}" if len(df) else "N/A")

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

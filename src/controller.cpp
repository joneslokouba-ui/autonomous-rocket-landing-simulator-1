#include <cmath>
#include "controller.h"

Controller::Controller(double kp, double ki, double kd, bool autopilot)
{
    this->kp = kp;
    this->ki = ki;
    this->kd = kd;

    this->autopilot = autopilot;

    integral = 0;
    prev_error = 0;
}

void Controller::update(State& state, double dt)
{
    if (!autopilot)
        return;

    // Descent profile: fast when high, slowing to a 2 m/s touchdown.
    // 30.0 is the maximum thrust acceleration used in physics.cpp.
    double usable_decel = 0.5 * (30.0 - state.gravity);
    if (usable_decel < 0.5)
        usable_decel = 0.5;

    double target_velocity = -std::sqrt(2.0 * usable_decel * state.altitude);
    if (target_velocity > -2.0)
        target_velocity = -2.0;

    double error = target_velocity - state.velocity;
    double derivative = (error - prev_error) / dt;

    double unclamped = kp * error + ki * integral + kd * derivative;
    double output = unclamped;

    if (output < 0)
        output = 0;

    if (output > 1)
        output = 1;

    // Anti-windup: only accumulate the integral while the throttle is not saturated
    if (output == unclamped)
        integral += error * dt;

    prev_error = error;

    state.throttle = output;
}
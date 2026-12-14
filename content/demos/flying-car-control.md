---
title: "Flying-car control with K-MBRL"
date: 2026-12-11
summary: "Exploring K-MBRL for midair maneuvers, collision avoidance, and soft landings in simulation."
media: "/demos/media/flying-car-cliff.gif"
share_image: "/demos/media/flying-car-2x2.webp"
media_alt: "K-MBRL simulation of a vehicle recovering after going over a cliff"
media_natural: true
---

What can a vehicle do once its wheels leave the road? If it unexpectedly becomes airborne, could actively controlling its motion help it recover its orientation and land more gently?

Inspired by Tesla's flying Roadster demonstrations, we explored this question in simulation using our Koopman Model-Based Reinforcement Learning (K-MBRL) algorithm. We started with midair rotations, then extended the experiments to two more challenging situations: jumping over an oncoming vehicle and recovering after going over a cliff.

## From midair maneuvers to recovery

These scenarios share a common challenge: the controller must shape the vehicle's motion before it returns to the ground. Completing a rotation is not enough. The vehicle also needs to approach touchdown with an appropriate orientation and a controlled descent.

K-MBRL uses learned Koopman dynamics to support policy learning. Here, we use that framework to explore how learning-based control can handle both deliberate airborne maneuvers and recovery from a fall.

## Four scenarios side by side

The 18-second video below brings the experiments together in a 2-by-2 view:

<video controls autoplay muted loop playsinline preload="metadata" poster="/demos/media/flying-car-2x2.webp" width="1920" height="1080" style="display: block; width: 100%; height: auto; margin: 20px 0;" aria-label="Four K-MBRL vehicle-control simulations in a 2 by 2 layout">
  <source src="/demos/media/flying-car-2x2.mp4" type="video/mp4">
  <p>Your browser does not support embedded video. <a href="/demos/media/flying-car-2x2.mp4">Watch the simulation demo</a>.</p>
</video>

- **Single rotation:** complete one midair turn and recover for landing.
- **Double rotation:** coordinate two turns while still reaching a suitable landing orientation.
- **Collision-avoidance jump:** clear an oncoming vehicle and return to the road.
- **Cliff recovery:** regain an upright orientation and control the descent after leaving the road.

## What the demonstrations show

The simulated vehicle completes the illustrated maneuvers and lands upright, showing how the same learning framework can be applied to distinct motion-control challenges. The broader motivation is not simply to perform a stunt, but to explore whether active airborne control could offer additional recovery options when a vehicle loses contact with the road.

These results are a simulation proof of concept, not evidence of improved passenger safety in a real vehicle. Establishing that would require validated vehicle and actuator models, realistic disturbances, and physical testing.

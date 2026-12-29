---
paths:
  - "backend/app/services/lane_pressure*"
  - "backend/app/domain/lane_pressure.py"
  - "backend/tests/*lane_pressure*"
  - "frontend/src/**/*anePressure*"
---
# Lane pressure

The reasons behind the calculation, which the code cannot show.

- **Objectives are looked up by lane and team, never by distance.** A creep belongs to one lane from spawn (`m_iLane`) and targets only that lane. Distance breaks near lane junctions, base entrances and team fights.
- **Lane length is measured every second**, between each team's outermost living objective. As objectives fall the lane shortens, so pressure stays meaningful late in a match. A fixed length was tried and removed.
- **Whether an objective is alive comes from its health timeline.** One absent from a window is a gap in the data: treat it as alive.
- **Order in each lane:** Guardian, Walker, Base Guardian, Shrine, Patron.
- **A dead creep that still appears is a parser bug.** Do not filter still creeps here: melee creeps standing at an objective hold still too.
- **Null is not zero.** A second with no living wave has no pressure value.

Pressure is the wave's progress along the lane times living creeps times 0.25.

Not on `main`: `feature/player-lane-pressure` adds players to the calculation, weighted by phase of the match, and reads `death_time_s` before the health timeline. Its weights were tuned on one match and no coach has calibrated them. Look there before building either again.

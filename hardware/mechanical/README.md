# Mechanical Mounting Bracket

> **Status: Concept / Community Help Wanted (WIP).**
> No 3D CAD model exists yet, and the project maintainer does not plan to author the 3D model directly. Community CAD contributions (STEP, FreeCAD, OpenSCAD, or STL) are strongly welcomed once Stage 0 measurements and the Main PCB outline are frozen.

## Design rationale

Removing the Wii Mini's top-loading DVD optical drive leaves a large open cavity (~130 × 120 × 25 mm) and exposes the factory DVD mounting bosses. A 3D-printed internal mounting bracket anchored to those original screw holes solves multiple mechanical, electrical, and thermal issues at once:

- **Rigid isolation above the RF shield:** Suspends the Main PCB (and the optional Stage 6 Pi add-on) securely above the motherboard and metal RF shield without double-sided tape or hot glue, eliminating vibration and short-circuit risk.
- **External port alignment and strain relief:** Holds USB-C, Mini-HDMI, external USB-A, and microSD ports at a fixed height relative to the rear shell (or supports an optional passive rear I/O daughterboard), absorbing plug/unplug forces through the chassis instead of stressing PCB solder joints or FFC connectors.
- **Cable and flex management:** Provides smooth routing channels and strain relief for `FFC-1`, `FFC-2`, and the 18 AWG `12V_WII` power leads so closing the shell cannot pinch or tug them.
- **Integrated fan mount and airflow shroud:** Mounts the 40 × 40 × 10 mm Noctua NF-A4x10 5V PWM fan and channels airflow across the `TPS54560B` buck converters and `RP2350B`. Leave a clear path for the ESP32 U.FL antenna to a vent, and reserve space and cable routing for the Wii Wi-Fi card's two U.FL antennas in case network option W (restored native Wi-Fi) is chosen.
- **Clean top-lid access:** Because the Wii Mini has a hinged top DVD lid, the bracket can double as a clean internal cover while keeping the internal USB flash drive, microSD slot, or `BOOTSEL` button accessible simply by opening the lid—no disassembly required.

## Material recommendation

Print in **PETG, ABS, or ASA** rather than PLA. Internal temperatures near the 12 V / 5.1 V buck converters and the Wii Mini heatsink can soften PLA over time.

## Measurements needed before CAD capture

Before finalizing a bracket design, record the following in Stage 0:

1. Exact XY positions, thread sizes, and Z heights of the factory DVD drive mounting bosses.
2. Vertical clearance between the RF shield, motherboard tall components, and the closed top DVD lid.
3. Rear shell cutout geometry and wall thickness for external I/O alignment.
4. Final Main PCB outline, mounting-hole coordinates, and connector keep-outs (from Stage 4).

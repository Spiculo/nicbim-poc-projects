# Graphic standard: identity and changes

This project follows the [shared graphic standard](../../../docs/graphic-standard.md). This page sets the
project's own identity, and lists the shared rules that this project changes. The machine-readable form is
[`identity.json`](../identity.json): the build script applies it to the NicBim project.

## Identity

| Item | Choice |
|---|---|
| Name | Pool |
| Style | 1940s sports modernism: white planes, round corners, tiles, water. |
| Heading font | Archivo Expanded (Bold, `wdth` 125) |
| Body font | Archivo |
| Base colours | Neptune blue `#1C3F6E`, Tile white `#F2F2EE` (contrast 9.4:1) |
| Accent 1 | Pool aqua `#2BB3C0` (pen 26, glass lines in plans, room lines) |
| Accent 2 | Sun yellow `#F4B942` (the entrance canopy, the roof pergola) |
| Render mood | Midday sun, light on the water, people seen from the street through the glass |

### Pens: "Pool print"

Based on NicBim's Presentation pen set. Cut lines are Neptune blue instead of black; glazing is a dark
aqua so the open ground floor reads at a glance.

| Pen | Role | Colour | Weight (mm) |
|---|---|---|---|
| 10 | Walls cut | `#1C3F6E` | 0.50 |
| 11 | Walls projection | `#4A5F7E` | 0.18 |
| 12 | Walls fill (poché) | `#D5DEE8` | — |
| 13 | Structure cut | `#1C3F6E` | 0.70 |
| 15 | Structure fill | `#B8C6D6` | — |
| 16 | Doors and windows | `#1E8F9A` | 0.25 |
| 22 | Rooms | `#2BB3C0` | 0.13 |
| 23 | Annotations | `#1C3F6E` | 0.18 |
| 24 | Grids | `#C98F12` | 0.13 |

Purposes: **Pool presentation** (Pool print, everything visible, renovation filter *Planned*: existing and
new shown, demolished hidden) for the sheet set and renders; **Pool renovation** (Permit pens, renovation
filter *Everything*) for the demolition study.

### Identity surfaces

| Surface | Colour | Notes |
|---|---|---|
| Tile white | `#F2F2EE` | Fins, partitions, the 1940s tile |
| Neptune blue | `#1C3F6E` | The changing-room wall that faces the pool |
| Pool water | `#2BB3C0`, 25 % transparent | The pool |
| Sun yellow | `#F4B942` | Entrance canopy, pergola |
| Old render | `#E3DED3` | The existing masonry |
| Clear glass | `#9CC9D3`, 65 % transparent | The new glass base |

## Changes to the shared base

| Rule | Shared value | Project value | Reason |
|---|---|---|---|
| Default paper | A3 landscape | A1 landscape | The block is 64 m long: plans and elevations at 1:100 need A1 |
| Upper floor plans | 1:100 | 1:200 | Three plans on one A1 sheet; they repeat the ground floor grid |
| Cut line colour | Black | Neptune blue `#1C3F6E` | Identity; still dark enough to print in black and white |
